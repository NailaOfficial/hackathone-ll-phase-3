# Test imports
print("Testing imports...")

try:
    from src.services.tasks import TasksService
    print('✅ TasksService import successful')
except Exception as e:
    print(f'❌ TasksService import error: {e}')

try:
    from src.mcp.tools import add_task
    print('✅ mcp.tools import successful')
except Exception as e:
    print(f'❌ mcp.tools import error: {e}')

try:
    from src.services.chat import process_user_message
    print('✅ chat service import successful')
except Exception as e:
    print(f'❌ chat service import error: {e}')

try:
    from src.mcp.agent import ChatAgent
    print('✅ ChatAgent import successful')
except Exception as e:
    print(f'❌ ChatAgent import error: {e}')

print("\nImport test complete.")