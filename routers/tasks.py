from typing import Literal, Annotated

from fastapi import APIRouter, status, Query, Depends

from schemas import (
    TaskStatus,
    TaskCreate,
    TaskUpdate,
    TaskReplace,
    TaskResponse,
    TaskListResponse,
)

from services import (
    create_task_service,
    get_all_tasks_service,
    get_task_service,
    update_task_service,
    partial_update_task_service,
    delete_task_service,
)

from dependencies import DbSession, CurrentUser, require_admin
from db_models import User as UserModel


router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


# Create Task
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskResponse,
    summary="Create a task",
    description=(
        "Create a new task and assign it to an employee. "
        "Only administrators can create tasks."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Assigned employee not found."},
        422: {"description": "Request validation error."}
    }
)
def create_task(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    task: TaskCreate,
    db: DbSession
):
    return create_task_service(db, task)


# Get All Tasks
@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=TaskListResponse,
    summary="Get all tasks",
    description=(
        "Retrieve tasks with pagination, optional status filtering, "
        "and sorting. Authenticated users can access this endpoint."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        422: {"description": "Invalid query parameters."}
    }
)
def get_all_tasks(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(
        default=1,
        ge=1,
        description="Page number (minimum 1)."
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of tasks per page (1–100)."
    ),
    status: TaskStatus | None = Query(
        default=None,
        description="Filter tasks by status."
    ),
    sort_by: Literal[
        "id", "title", "status", "created_at"
    ] = Query(
        default="id",
        description="Field used to sort tasks."
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="asc",
        description="Sorting direction: ascending or descending."
    ),
):
    return get_all_tasks_service(
        db=db,
        page=page,
        limit=limit,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order
    )


# Get Single Task
@router.get(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponse,
    summary="Get a task",
    description=(
        "Retrieve a single task using its task ID. "
        "Authenticated users can access this endpoint."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        404: {"description": "Task not found."},
        422: {"description": "Invalid task ID."}
    }
)
def get_task(
    current_user: CurrentUser,
    task_id: int,
    db: DbSession
):
    return get_task_service(db, task_id)


# Replace Task
@router.put(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponse,
    summary="Replace a task",
    description=(
        "Replace all editable fields of an existing task. "
        "All required task fields must be provided. "
        "Only administrators can perform this operation."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Task or assigned employee not found."},
        409: {"description": "Task update conflict."},
        422: {"description": "Request validation error."}
    }
)
def update_task(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    task_id: int,
    task: TaskReplace,
    db: DbSession
):
    return update_task_service(db, task_id, task)


# Partially Update Task
@router.patch(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponse,
    summary="Partially update a task",
    description=(
        "Update one or more fields of an existing task "
        "without replacing the entire task. "
        "Empty updates are not allowed. "
        "Only administrators can perform this operation."
    ),
    responses={
        400: {"description": "Empty update request."},
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Task or assigned employee not found."},
        409: {"description": "Task update conflict."},
        422: {"description": "Request validation error."}
    }
)
def partial_update_task(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    task_id: int,
    task: TaskUpdate,
    db: DbSession
):
    return partial_update_task_service(db, task_id, task)


# Delete Task
@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
    description=(
        "Delete an existing task using its task ID. "
        "Only administrators can perform this operation."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Task not found."},
        422: {"description": "Invalid task ID."}
    }
)
def delete_task(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    task_id: int,
    db: DbSession
):
    delete_task_service(db, task_id)