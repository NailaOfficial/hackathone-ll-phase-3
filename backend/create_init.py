import os

print("Creating __init__.py files...")

# Create __init__.py in src folder
with open("src/__init__.py", "w") as f:
    f.write("# src package\n")
print("Created: src/__init__.py")

# Create __init__.py in src/models folder
with open("src/models/__init__.py", "w") as f:
    f.write("""# Models package
from .user import User
from .task import Task
from .conversation import Conversation
from .message import Message

__all__ = ["User", "Task", "Conversation", "Message"]
""")
print("Created: src/models/__init__.py")

# Create __init__.py in src/services folder
with open("src/services/__init__.py", "w") as f:
    f.write("""# Services package
from .tasks import TasksService
from .chat import process_user_message
from .conversations import (
    get_or_create_conversation,
    store_message,
    get_recent_messages
)

__all__ = [
    "TasksService",
    "process_user_message",
    "get_or_create_conversation",
    "store_message",
    "get_recent_messages"
]
""")
print("Created: src/services/__init__.py")

# Create __init__.py in src/core folder
with open("src/core/__init__.py", "w") as f:
    f.write("""# Core package
from .config import settings
from .database import engine, get_session, create_db_and_tables
from .security import get_current_user, create_access_token

__all__ = [
    "settings",
    "engine",
    "get_session",
    "create_db_and_tables",
    "get_current_user",
    "create_access_token"
]
""")
print("Created: src/core/__init__.py")

# Create __init__.py in src/mcp folder
with open("src/mcp/__init__.py", "w") as f:
    f.write("""# MCP package
from .agent import ChatAgent
from .tools import (
    add_task,
    list_tasks,
    complete_task,
    update_task,
    delete_task
)

__all__ = [
    "ChatAgent",
    "add_task",
    "list_tasks",
    "complete_task",
    "update_task",
    "delete_task"
]
""")
print("Created: src/mcp/__init__.py")

# Create __init__.py in src/api folder
with open("src/api/__init__.py", "w") as f:
    f.write("""# API package
from . import auth
from . import tasks
from . import chat

__all__ = ["auth", "tasks", "chat"]
""")
print("Created: src/api/__init__.py")

print("\n✅ All __init__.py files created successfully!")