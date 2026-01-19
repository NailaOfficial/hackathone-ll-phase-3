"""
Chat orchestration service.
Handles message processing, AI agent invocation, and response storage.
"""
import asyncio
import json
import logging
from uuid import UUID
from sqlmodel import Session
from typing import List, Dict

from models.message import Message
from services.conversations import (
    store_message,
    get_recent_messages
)
from mcp.agent import ChatAgent

logger = logging.getLogger(__name__)

def process_user_message(session: Session, user_id: UUID, message_content: str, conversation_id: UUID) -> Message:
    """
    Process a user message: persist it, invoke AI agent, and persist response.
    WITH FIXED ASYNC TIMEOUT HANDLING
    """
    try:
        # 1. Store the user's message
        logger.info(f"Storing user message for conversation {conversation_id}")
        store_message(session, conversation_id, "user", message_content)
        
        # 2. Get conversation history for context
        recent_messages = get_recent_messages(session, conversation_id)
        history = [{"role": m.role, "content": m.content} for m in recent_messages]
        
        # 3. Initialize AI agent
        logger.info(f"Initializing ChatAgent for user {user_id}")
        agent = ChatAgent(session, user_id)
        
        # 4. Get agent response WITH TIMEOUT
        logger.info("Getting agent response...")
        response_content = get_agent_response_with_timeout(agent, history)
        
        # 5. Store assistant's response
        logger.info(f"Storing assistant response: {response_content[:50]}...")
        assistant_message = store_message(session, conversation_id, "assistant", response_content)
        
        return assistant_message
        
    except Exception as e:
        logger.error(f"Error in process_user_message: {e}")
        # Create fallback response
        fallback_response = "I'm having trouble processing your request. Please try again or use the task form."
        assistant_message = store_message(session, conversation_id, "assistant", fallback_response)
        return assistant_message

def get_agent_response_with_timeout(agent: ChatAgent, history: List[Dict[str, str]], timeout: int = 25) -> str:
    """
    Get agent response with timeout protection.
    """
    try:
        # Try to use async method if available
        if hasattr(agent, 'process_message_async'):
            logger.info("Using async agent method")
            try:
                # Run async method with timeout
                response = asyncio.run(
                    async_timeout_wrapper(
                        agent.process_message_async(history),
                        timeout
                    )
                )
                return response
            except asyncio.TimeoutError:
                logger.warning("Agent async response timeout")
                return "I'm taking too long to respond. Please try again or use the task form."
            except Exception as async_error:
                logger.error(f"Async agent error: {async_error}")
                # Fall back to sync method
                pass
        
        # Use sync method as fallback
        logger.info("Using sync agent method")
        try:
            # Run sync method in thread with timeout
            response = run_sync_with_timeout(
                agent.process_message,
                history,
                timeout
            )
            return response
        except TimeoutError:
            logger.warning("Agent sync response timeout")
            return "I'm taking too long to respond. Please try again or use the task form."
        except Exception as sync_error:
            logger.error(f"Sync agent error: {sync_error}")
            raise
            
    except Exception as e:
        logger.error(f"Agent response error: {e}")
        # Use fallback response
        return generate_fallback_response(history)

async def async_timeout_wrapper(coroutine, timeout: int):
    """
    Wrapper for async coroutine with timeout.
    """
    try:
        return await asyncio.wait_for(coroutine, timeout=timeout)
    except asyncio.TimeoutError:
        logger.error(f"Async timeout after {timeout} seconds")
        raise

def run_sync_with_timeout(func, *args, timeout: int = 25, **kwargs):
    """
    Run sync function with timeout using threads.
    """
    import concurrent.futures
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(func, *args, **kwargs)
        try:
            return future.result(timeout=timeout)
        except concurrent.futures.TimeoutError:
            logger.error(f"Sync timeout after {timeout} seconds")
            future.cancel()
            raise TimeoutError(f"Function {func.__name__} timed out after {timeout} seconds")

def generate_fallback_response(history: List[Dict[str, str]]) -> str:
    """
    Generate a fallback response when AI fails.
    """
    if not history:
        return "Hello! I'm your task assistant. How can I help you today?"
    
    # Get last user message
    user_messages = [msg for msg in history if msg.get("role") == "user"]
    if not user_messages:
        return "I didn't catch that. Could you please repeat?"
    
    last_message = user_messages[-1]["content"].lower()
    
    # Simple intent detection
    if any(word in last_message for word in ["hello", "hi", "hey"]):
        return "Hello! I can help you manage your tasks. You can create, view, or mark tasks as complete."
    
    elif any(word in last_message for word in ["add", "create", "new", "make"]):
        return "To create a task, please use the task form on the left side of the screen."
    
    elif any(word in last_message for word in ["show", "list", "view", "see", "tasks"]):
        return "Your tasks are displayed on the right side of the screen. You can also use the 'Get Organized' button."
    
    elif any(word in last_message for word in ["complete", "done", "mark"]):
        return "To mark a task as complete, click on the task in your list and use the complete button."
    
    else:
        return "I can help you with task management. Try saying 'Add a task', 'Show my tasks', or use the buttons on the screen."