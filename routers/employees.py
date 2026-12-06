from typing import Literal, Annotated
from fastapi import APIRouter, status, Query, Depends

from schemas import (
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeResponse,
    EmployeeListResponse,
)
from services import(
    create_employee_service,
    get_all_employees_service,
    get_employee_service,
    update_employee_service,
    partial_update_employee_service,
    delete_employee_service,
)
from dependencies import DbSession, CurrentUser, require_admin
from db_models import User as UserModel


router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EmployeeResponse
)
def create_employee(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    employee: EmployeeCreate,
    db: DbSession
):
    return create_employee_service(db, employee)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeListResponse
)
def get_all_employees(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    role: str | None = Query(default=None),
    sort_by: Literal["id", "name", "role", "created_at"] = Query(default="id"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
):

    return get_all_employees_service(
        db=db,
        page=page,
        limit=limit,
        role=role,
        sort_by=sort_by,
        sort_order=sort_order
    )


@router.get(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeResponse
)
def get_employee(
    current_user: CurrentUser,
    employee_id: int,
    db: DbSession
):
    return get_employee_service(db, employee_id)


@router.put(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeResponse
)
def update_employee(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    employee_id: int,
    employee_data: EmployeeCreate,
    db: DbSession
):
    return update_employee_service(db, employee_id, employee_data)


@router.patch(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeResponse
)
def partial_update_employee(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    employee_id: int,
    employee_data: EmployeeUpdate,
    db: DbSession
):
    return partial_update_employee_service(
        db,
        employee_id,
        employee_data
    )


@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_employee(
    current_admin: Annotated[
        UserModel,
        Depends(require_admin)
    ],
    employee_id: int,
    db: DbSession
):
    delete_employee_service(db, employee_id)