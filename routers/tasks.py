from typing import Literal, Annotated
from fastapi import APIRouter, status, Query, Depends


from schemas import (
    TaskStatus,
    TaskCreate,
    TaskUpdate,
    TaskReplace,
    TaskResponse,
    TaskListResponse
)
from services import(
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


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskResponse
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



@router.get("", response_model=TaskListResponse)
def get_all_tasks(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    status: TaskStatus | None = Query(default=None),
    sort_by: Literal[
        "id", "title", "status", "created_at"
    ] = Query(default="id"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
):
    return get_all_tasks_service(
        db=db,
        page=page,
        limit=limit,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order
    )


@router.get(
    "/{task_id}",
    response_model=TaskResponse
)
def get_task(
    current_user: CurrentUser,
    task_id: int,
    db: DbSession
):
    return get_task_service(db, task_id)


@router.put(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponse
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


@router.patch(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=TaskResponse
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



@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT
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