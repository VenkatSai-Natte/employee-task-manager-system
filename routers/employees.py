from typing import Literal, Annotated

from fastapi import APIRouter, status, Query, Depends

from schemas import (
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeResponse,
    EmployeeListResponse,
)

from services import (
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


# Create Employee
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EmployeeResponse,
    summary="Create an employee",
    description=(
        "Create a new employee record. "
        "Only administrators can create employees."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        409: {"description": "Employee email already exists."},
        422: {"description": "Request validation error."}
    }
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


# Get All Employees
@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeListResponse,
    summary="Get all employees",
    description=(
        "Retrieve employees with pagination, optional role filtering, "
        "and sorting. Authenticated users can access this endpoint."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        422: {"description": "Invalid query parameters."}
    }
)
def get_all_employees(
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
        description="Number of employees per page (1–100)."
    ),
    role: str | None = Query(
        default=None,
        description="Filter employees by role."
    ),
    sort_by: Literal["id", "name", "role", "created_at"] = Query(
        default="id",
        description="Field used to sort employees."
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="asc",
        description="Sorting direction: ascending or descending."
    ),
):
    return get_all_employees_service(
        db=db,
        page=page,
        limit=limit,
        role=role,
        sort_by=sort_by,
        sort_order=sort_order
    )


# Get Single Employee
@router.get(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeResponse,
    summary="Get an employee",
    description=(
        "Retrieve a single employee using their employee ID. "
        "Authenticated users can access this endpoint."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        404: {"description": "Employee not found."},
        422: {"description": "Invalid employee ID."}
    }
)
def get_employee(
    current_user: CurrentUser,
    employee_id: int,
    db: DbSession
):
    return get_employee_service(db, employee_id)


# Replace Employee
@router.put(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeResponse,
    summary="Replace an employee",
    description=(
        "Replace an employee's editable information. "
        "All required employee fields must be provided. "
        "Only administrators can perform this operation."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Employee not found."},
        409: {"description": "Employee email already exists."},
        422: {"description": "Request validation error."}
    }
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


# Partially Update Employee
@router.patch(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmployeeResponse,
    summary="Partially update an employee",
    description=(
        "Update one or more employee fields without replacing "
        "the entire employee record. Empty updates are not allowed. "
        "Only administrators can perform this operation."
    ),
    responses={
        400: {"description": "Empty update request."},
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Employee not found."},
        409: {"description": "Employee email already exists."},
        422: {"description": "Request validation error."}
    }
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


# Delete Employee
@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an employee",
    description=(
        "Delete an employee by ID. "
        "An employee with assigned tasks cannot be deleted. "
        "Only administrators can perform this operation."
    ),
    responses={
        401: {"description": "Authentication required or invalid token."},
        403: {"description": "Admin privileges required."},
        404: {"description": "Employee not found."},
        409: {"description": "Employee has assigned tasks and cannot be deleted."},
        422: {"description": "Invalid employee ID."}
    }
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