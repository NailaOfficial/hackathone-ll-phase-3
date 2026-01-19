"""
Tasks service layer.
Handles task CRUD operations with user isolation.
"""
from sqlmodel import Session, select
from fastapi import HTTPException, status
from typing import List, Optional, Dict, Any
from uuid import UUID
import logging

from models.task import Task
from models.user import User
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class TasksService:
    """Service class for task operations."""

    @staticmethod
    def get_user_tasks(
        session: Session, 
        user_id: UUID,
        completed: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = 0
    ) -> List[Task]:
        """
        Get all tasks for a specific user, with optional filters.
        
        Args:
            session: Database session
            user_id: User's UUID
            completed: Filter by completion status (True/False/None for all)
            limit: Maximum number of tasks to return
            offset: Number of tasks to skip
            
        Returns:
            List of tasks belonging to the user
        """
        try:
            statement = select(Task).where(Task.user_id == user_id)
            
            # Apply completion filter if specified
            if completed is not None:
                statement = statement.where(Task.is_completed == completed)
            
            # Order by creation date (newest first)
            statement = statement.order_by(Task.created_at.desc())
            
            # Apply limit and offset if specified
            if limit is not None:
                statement = statement.limit(limit).offset(offset)
            
            tasks = session.exec(statement).all()
            logger.info(f"Found {len(tasks)} tasks for user {user_id}, filter: {completed}")
            return list(tasks)
            
        except Exception as e:
            logger.error(f"Error fetching tasks for user {user_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error fetching tasks: {str(e)}"
            )

    @staticmethod
    def get_task_by_id(session: Session, task_id: UUID, user_id: UUID) -> Optional[Task]:
        """
        Get a specific task by ID, verifying ownership.
        
        Args:
            session: Database session
            task_id: Task's UUID
            user_id: User's UUID for ownership verification
            
        Returns:
            Task object or None if not found
        """
        try:
            statement = select(Task).where(
                Task.id == task_id, 
                Task.user_id == user_id
            )
            task = session.exec(statement).first()
            
            if not task:
                logger.warning(f"Task {task_id} not found for user {user_id}")
                return None
                
            logger.info(f"Task {task_id} found for user {user_id}")
            return task
            
        except Exception as e:
            logger.error(f"Error getting task {task_id}: {e}")
            return None

    @staticmethod
    def create_task(
        session: Session,
        user_id: UUID,
        title: str,
        description: str | None = None
    ) -> Task:
        """
        Create a new task for a user.
        
        Args:
            session: Database session
            user_id: User's UUID
            title: Task title
            description: Optional task description
            
        Returns:
            Created task object
            
        Raises:
            HTTPException: 400 if validation fails
        """
        try:
            # Validation
            if not title or not title.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Title cannot be empty"
                )

            if len(title) > 200:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Title must be 200 characters or less"
                )

            if description and len(description) > 2000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Description must be 2000 characters or less"
                )

            # Check if user exists
            user = session.get(User, user_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            # Create task
            task = Task(
                user_id=user_id,
                title=title.strip(),
                description=description.strip() if description else None,
                is_completed=False,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )

            session.add(task)
            session.commit()
            session.refresh(task)
            
            logger.info(f"Task created: {task.id} for user {user_id}")
            return task
            
        except HTTPException:
            raise
        except Exception as e:
            session.rollback()
            logger.error(f"Error creating task for user {user_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating task: {str(e)}"
            )

    @staticmethod
    def update_task(
        session: Session,
        task_id: UUID,
        user_id: UUID,
        title: str | None = None,
        description: str | None = None,
        is_completed: bool | None = None
    ) -> Optional[Task]:
        """
        Update an existing task.
        
        Args:
            session: Database session
            task_id: Task's UUID
            user_id: User's UUID for ownership verification
            title: Optional new title
            description: Optional new description
            is_completed: Optional new completion status
            
        Returns:
            Updated task object or None if not found
        """
        try:
            task = TasksService.get_task_by_id(session, task_id, user_id)
            if not task:
                return None

            # Validate and update fields
            if title is not None:
                if not title.strip():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Title cannot be empty"
                    )
                if len(title) > 200:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Title must be 200 characters or less"
                    )
                task.title = title.strip()

            if description is not None:
                if len(description) > 2000:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Description must be 2000 characters or less"
                    )
                task.description = description.strip() if description else None

            if is_completed is not None:
                task.is_completed = is_completed

            task.updated_at = datetime.now(timezone.utc)

            session.add(task)
            session.commit()
            session.refresh(task)
            
            logger.info(f"Task updated: {task_id}")
            return task
            
        except HTTPException:
            raise
        except Exception as e:
            session.rollback()
            logger.error(f"Error updating task {task_id}: {e}")
            return None

    @staticmethod
    def toggle_task_completion(session: Session, task_id: UUID, user_id: UUID) -> Optional[Task]:
        """
        Toggle a task's completion status.
        
        Args:
            session: Database session
            task_id: Task's UUID
            user_id: User's UUID for ownership verification
            
        Returns:
            Updated task object or None if not found
        """
        try:
            task = TasksService.get_task_by_id(session, task_id, user_id)
            if not task:
                return None

            task.is_completed = not task.is_completed
            task.updated_at = datetime.now(timezone.utc)

            session.add(task)
            session.commit()
            session.refresh(task)
            
            logger.info(f"Task toggled: {task_id}, new status: {task.is_completed}")
            return task
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error toggling task {task_id}: {e}")
            return None

    @staticmethod
    def delete_task(session: Session, task_id: UUID, user_id: UUID) -> bool:
        """
        Delete a task.
        
        Args:
            session: Database session
            task_id: Task's UUID
            user_id: User's UUID for ownership verification
            
        Returns:
            True if deleted, False if not found
        """
        try:
            task = TasksService.get_task_by_id(session, task_id, user_id)
            if not task:
                return False

            session.delete(task)
            session.commit()
            
            logger.info(f"Task deleted: {task_id}")
            return True
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error deleting task {task_id}: {e}")
            return False

    @staticmethod
    def get_task_stats(session: Session, user_id: UUID) -> Dict[str, Any]:
        """
        Get task statistics for a user.
        
        Args:
            session: Database session
            user_id: User's UUID
            
        Returns:
            Dictionary with task statistics
        """
        try:
            all_tasks = TasksService.get_user_tasks(session, user_id)
            completed_tasks = [t for t in all_tasks if t.is_completed]
            pending_tasks = [t for t in all_tasks if not t.is_completed]
            
            total = len(all_tasks)
            completed = len(completed_tasks)
            pending = len(pending_tasks)
            completion_rate = (completed / total) * 100 if total > 0 else 0
            
            stats = {
                "total": total,
                "completed": completed,
                "pending": pending,
                "completion_rate": round(completion_rate, 2),
                "recent_tasks": [
                    {
                        "id": str(t.id),
                        "title": t.title,
                        "is_completed": t.is_completed,
                        "created_at": t.created_at.isoformat() if t.created_at else None
                    }
                    for t in all_tasks[:5]  # Last 5 tasks
                ]
            }
            
            logger.info(f"Task stats for user {user_id}: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting task stats for user {user_id}: {e}")
            return {
                "total": 0,
                "completed": 0,
                "pending": 0,
                "completion_rate": 0,
                "recent_tasks": []
            }

    @staticmethod
    def search_tasks(
        session: Session,
        user_id: UUID,
        query: str,
        completed: Optional[bool] = None
    ) -> List[Task]:
        """
        Search tasks by title or description.
        
        Args:
            session: Database session
            user_id: User's UUID
            query: Search query string
            completed: Filter by completion status
            
        Returns:
            List of matching tasks
        """
        try:
            statement = select(Task).where(
                Task.user_id == user_id,
                (Task.title.ilike(f"%{query}%")) | 
                (Task.description.ilike(f"%{query}%"))
            )
            
            if completed is not None:
                statement = statement.where(Task.is_completed == completed)
            
            statement = statement.order_by(Task.created_at.desc())
            tasks = session.exec(statement).all()
            
            logger.info(f"Found {len(tasks)} tasks matching '{query}' for user {user_id}")
            return list(tasks)
            
        except Exception as e:
            logger.error(f"Error searching tasks for user {user_id}: {e}")
            return []