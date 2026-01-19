"""
AI Agent configuration.
Configures the agent with MCP tools and system instructions.
"""
import json
import logging
from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlmodel import Session, select
from models.task import Task
import uuid
from datetime import datetime
import asyncio

# Try to import OpenAI, but handle if not available or rate limited
try:
    from openai import OpenAI
    from openai import AsyncOpenAI  # Async client for timeout handling
    from core.config import settings
    HAS_OPENAI = True
except (ImportError, AttributeError):
    HAS_OPENAI = False
    print("⚠️ OpenAI not available or settings missing")

from mcp.tools import add_task, list_tasks, complete_task, update_task, delete_task

# Setup logging
logger = logging.getLogger(__name__)

class ChatAgent:
    def __init__(self, session: Session, user_id: UUID):
        self.session = session
        self.user_id = user_id
        
        # Initialize OpenAI client only if available
        if HAS_OPENAI and hasattr(settings, 'OPENAI_API_KEY') and settings.OPENAI_API_KEY:
            try:
                self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
                self.async_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                self.model = getattr(settings, 'OPENAI_MODEL', 'gpt-3.5-turbo')
                self.openai_enabled = True
                logger.info(f"✅ OpenAI enabled with model: {self.model}")
            except Exception as e:
                logger.error(f"⚠️ OpenAI initialization failed: {e}")
                self.client = None
                self.async_client = None
                self.openai_enabled = False
        else:
            self.client = None
            self.async_client = None
            self.openai_enabled = False
            logger.info("ℹ️ OpenAI disabled - using fallback mode")
        
        # Define available tools
        self.tools_definitions = [
            {
                "type": "function",
                "function": {
                    "name": "add_task",
                    "description": "Create a new todo task with a title and optional description.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "title": {
                                "type": "string",
                                "description": "The title of the task"
                            },
                            "description": {
                                "type": "string",
                                "description": "Optional details about the task"
                            }
                        },
                        "required": ["title"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_tasks",
                    "description": "List all tasks for the user.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "completed": {
                                "type": "boolean",
                                "description": "Filter by completion status (true for completed, false for incomplete)"
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "complete_task",
                    "description": "Mark a task as completed using its title or ID.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_identifier": {
                                "type": "string",
                                "description": "The task title (partial match supported) or exact ID"
                            }
                        },
                        "required": ["task_identifier"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "update_task",
                    "description": "Update a task's title or description.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_identifier": {
                                "type": "string",
                                "description": "The task title (partial match supported) or exact ID"
                            },
                            "title": {
                                "type": "string",
                                "description": "New title"
                            },
                            "description": {
                                "type": "string",
                                "description": "New description"
                            }
                        },
                        "required": ["task_identifier"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "delete_task",
                    "description": "Delete a task permanently.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "task_identifier": {
                                "type": "string",
                                "description": "The task title (partial match supported) or exact ID"
                            }
                        },
                        "required": ["task_identifier"]
                    }
                }
            }
        ]

    def _get_system_prompt(self) -> str:
        return """You are a helpful Todo Assistant. 
You help users manage their tasks using the available tools.
When specific tasks are referenced by name, try to find them using the tools.
Always confirm the action to the user in a friendly manner.
If the tool execution fails, explain why.
"""

    def _fallback_response(self, history: List[Dict[str, str]]) -> str:
        """Generate response without OpenAI."""
        if not history:
            return "Hello! I'm your task assistant. How can I help you today?"
        
        # Get last user message
        user_messages = [msg for msg in history if msg["role"] == "user"]
        if not user_messages:
            return "I didn't catch that. Could you please repeat?"
        
        last_message = user_messages[-1]["content"].lower()
        
        # Simple intent detection
        if any(word in last_message for word in ["hello", "hi", "hey", "greetings"]):
            return "Hello! I can help you manage your tasks. You can create tasks, view them, or mark them as complete."
        
        elif any(word in last_message for word in ["add", "create", "new", "make", "remember"]):
            # Extract task title
            title = "a task"
            if "task" in last_message:
                parts = last_message.split("task")
                if len(parts) > 1:
                    title = parts[1].strip(":,. to").title()
            elif "add" in last_message:
                title = last_message.replace("add", "").strip(":,. a").title()
            
            # Create task using tool
            try:
                result = add_task(self.session, self.user_id, title=title if title != "a task" else "New Task")
                if result.get("success"):
                    return f"I've created a task for you: '{result.get('task', {}).get('title', 'New Task')}'"
                else:
                    return "I tried to create a task but encountered an issue. Please try using the task form on the left."
            except Exception as e:
                logger.error(f"Fallback add_task error: {e}")
                return "To create a task, please use the task form on the left side of the screen."
        
        elif any(word in last_message for word in ["show", "list", "view", "see", "what", "tasks"]):
            try:
                result = list_tasks(self.session, self.user_id)
                if result.get("success"):
                    tasks = result.get("tasks", [])
                    if tasks:
                        pending = [t for t in tasks if not t.get("is_completed")]
                        completed = [t for t in tasks if t.get("is_completed")]
                        
                        response = f"You have {len(pending)} pending and {len(completed)} completed tasks.\n"
                        if pending:
                            response += "\nPending tasks:\n"
                            for i, task in enumerate(pending[:3], 1):
                                response += f"{i}. {task.get('title')}\n"
                            if len(pending) > 3:
                                response += f"... and {len(pending) - 3} more\n"
                        
                        return response
                    else:
                        return "You don't have any tasks yet. Create one by saying 'Add a task' or using the form."
                else:
                    return "I couldn't retrieve your tasks. Please try again."
            except Exception as e:
                logger.error(f"Fallback list_tasks error: {e}")
                return "Your tasks are displayed on the right side of the screen. Click 'Get Organized' to view them."
        
        elif any(word in last_message for word in ["complete", "done", "finished", "mark"]):
            return "To mark a task as complete, please specify which task. Example: 'Complete the groceries task' or use the checkboxes in your task list."
        
        elif any(word in last_message for word in ["delete", "remove"]):
            return "To delete a task, please specify which one. Example: 'Delete task 2' or use the delete button in your task list."
        
        elif any(word in last_message for word in ["help", "what can you do"]):
            return """I can help you with:
• Creating tasks - Say "add a task to buy groceries"
• Viewing tasks - Say "show my tasks" 
• Completing tasks - Say "mark task 3 as complete"
• Deleting tasks - Say "delete the meeting task"

You can also use the buttons on the welcome screen or the task form on the left."""
        
        else:
            return "I'm your task assistant. You can ask me to create, view, or manage your tasks. What would you like to do?"

    async def process_message_async(self, history: List[Dict[str, str]]) -> str:
        """
        Async version with proper timeout handling.
        """
        # Use fallback if OpenAI is disabled or unavailable
        if not self.openai_enabled:
            logger.info("OpenAI disabled, using fallback response")
            return self._fallback_response(history)
        
        try:
            # Ensure async client is available
            if self.async_client is None:
                logger.warning("Async client not available, using fallback")
                return self._fallback_response(history)
            
            messages = [{"role": "system", "content": self._get_system_prompt()}] + history
            
            # First call to LLM with timeout
            try:
                logger.info(f"Calling OpenAI API with {len(messages)} messages")
                response = await asyncio.wait_for(
                    self.async_client.chat.completions.create(
                        model=self.model,
                        messages=messages,
                        tools=self.tools_definitions,
                        tool_choice="auto"
                    ),
                    timeout=20.0  # 20 seconds timeout for initial response
                )
                logger.info("OpenAI API call successful")
            except asyncio.TimeoutError:
                logger.warning("OpenAI API timeout after 20 seconds")
                return "I'm taking too long to respond. Please try again or use the task form."
            except Exception as api_error:
                logger.error(f"OpenAI API error: {api_error}")
                return self._fallback_response(history)
            
            response_message = response.choices[0].message
            
            # Handle tool calls
            if response_message.tool_calls:
                logger.info(f"Processing {len(response_message.tool_calls)} tool calls")
                messages.append(response_message)
                
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    logger.info(f"Executing tool: {function_name} with args: {function_args}")
                    
                    tool_output = {"success": False, "message": "Tool not found"}
                    
                    try:
                        # TOOL EXECUTION WITH SESSION
                        if function_name == "add_task":
                            tool_output = add_task(self.session, self.user_id, **function_args)
                        elif function_name == "list_tasks":
                            tool_output = list_tasks(self.session, self.user_id, **function_args)
                        elif function_name == "complete_task":
                            tool_output = complete_task(self.session, self.user_id, **function_args)
                        elif function_name == "update_task":
                            tool_output = update_task(self.session, self.user_id, **function_args)
                        elif function_name == "delete_task":
                            tool_output = delete_task(self.session, self.user_id, **function_args)
                        else:
                            logger.warning(f"Unknown tool: {function_name}")
                            tool_output = {"success": False, "message": f"Unknown tool: {function_name}"}
                        
                        logger.info(f"Tool {function_name} result: {tool_output.get('success', False)}")
                        
                    except Exception as e:
                        logger.error(f"Tool execution error for {function_name}: {e}")
                        tool_output = {"success": False, "message": f"Error executing {function_name}: {str(e)}"}
                    
                    # Append tool result to history
                    messages.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": json.dumps(tool_output)
                    })
                
                # Second call to LLM with timeout for final response
                try:
                    logger.info("Getting final response from OpenAI")
                    final_response = await asyncio.wait_for(
                        self.async_client.chat.completions.create(
                            model=self.model,
                            messages=messages
                        ),
                        timeout=15.0  # 15 seconds for final response
                    )
                    logger.info("Final response received")
                    return final_response.choices[0].message.content
                except asyncio.TimeoutError:
                    logger.warning("Final response timeout")
                    return "Tasks were processed successfully! Check your task list for updates."
                except Exception as final_error:
                    logger.error(f"Final response error: {final_error}")
                    return "Tasks processed, but had trouble generating response. Check your task list."
                
            logger.info("No tool calls, returning direct response")
            return response_message.content
            
        except Exception as e:
            logger.error(f"Unexpected error in process_message_async: {e}")
            return self._fallback_response(history)
    
    def process_message(self, history: List[Dict[str, str]]) -> str:
        """
        Sync wrapper for async method with error handling.
        """
        try:
            # Check if we can use async method
            if hasattr(self, 'process_message_async') and self.openai_enabled:
                try:
                    # Create new event loop if needed
                    try:
                        loop = asyncio.get_event_loop()
                    except RuntimeError:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                    
                    # Run async method
                    return loop.run_until_complete(self.process_message_async(history))
                except Exception as async_error:
                    logger.error(f"Async method failed: {async_error}")
                    # Fall through to sync fallback
                    pass
            
            # Fallback to basic response
            logger.info("Using fallback response")
            return self._fallback_response(history)
            
        except Exception as e:
            logger.error(f"Error in process_message: {e}")
            return self._fallback_response(history)
    
    def process_message_safe(self, history: List[Dict[str, str]]) -> str:
        """
        Extra-safe version that never raises exceptions.
        """
        try:
            return self.process_message(history)
        except Exception as e:
            logger.error(f"process_message_safe error: {e}")
            return "I'm having trouble responding right now. Please try using the task form instead."