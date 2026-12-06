import math
from collections.abc import Sequence
from typing import Literal, TypedDict

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db_models import Employee as EmployeeModel, Task as TaskModel, TaskStatus, User as UserModel
from schemas import (
    EmployeeCreate,
    EmployeeUpdate,
    TaskCreate,
    TaskReplace,
    TaskUpdate,
    UserCreate,
    TokenResponse,
)
from exceptions import (
    EmployeeHasTasksError,
    EmployeeNotFoundError,
    TaskNotFoundError,
    TaskUpdateError,
    TaskEmptyUpdateError,
    EmployeeEmailAlreadyExistsError,
    EmployeeEmptyUpdateError,
    EmployeeDeleteError,
    TaskCreateError,
    TaskDeleteError,
    UserEmailAlreadyExistsError,
    UnauthorizedUserError,
)
from security import hash_password, verify_password, create_access_token


class EmployeeListResult(TypedDict):
    items: Sequence[EmployeeModel]
    total: int
    page: int
    limit: int
    total_pages: int

class TaskListResult(TypedDict):
    items: Sequence[TaskModel]
    total: int
    page: int
    limit: int
    total_pages: int


def create_employee_service(
    db: Session,
    employee_data: EmployeeCreate
) -> EmployeeModel:

    employee_model = EmployeeModel(
        name=employee_data.name,
        email=employee_data.email,
        role=employee_data.role
    )

    try:
        db.add(employee_model)
        db.commit()
        db.refresh(employee_model)

    except IntegrityError as exc:
        db.rollback()
        raise EmployeeEmailAlreadyExistsError(
            "Employee email already exists."
        ) from exc

    return employee_model


def get_all_employees_service(
    db: Session,
    page: int,
    limit: int,
    role: str | None,
    sort_by: Literal["id", "name", "role", "created_at"],
    sort_order: Literal["asc", "desc"]
) -> EmployeeListResult:

    sort_columns = {
        "id": EmployeeModel.id,
        "name": EmployeeModel.name,
        "role": EmployeeModel.role,
        "created_at": EmployeeModel.created_at
    }

    sort_column = sort_columns[sort_by]

    order_clause = (
        sort_column.asc()
        if sort_order == "asc"
        else sort_column.desc()
    )

    offset = (page - 1) * limit

    statement = select(EmployeeModel)
    count_statement = select(func.count()).select_from(EmployeeModel)

    if role is not None:
        statement = statement.where(
            func.lower(EmployeeModel.role) == role.lower()
        )

        count_statement = count_statement.where(
            func.lower(EmployeeModel.role) == role.lower()
        )

    statement = (
        statement
        .order_by(order_clause, EmployeeModel.id.asc())
        .offset(offset)
        .limit(limit)
    )

    total = db.scalar(count_statement) or 0

    total_pages = math.ceil(total / limit)

    result = db.scalars(statement).all()

    return {
        "items": result,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages
    }


def get_employee_service(
    db: Session,
    employee_id: int
) -> EmployeeModel:

    employee = db.get(EmployeeModel, employee_id)

    if employee is None:
        raise EmployeeNotFoundError("Employee not found.")

    return employee


def update_employee_service(
    db: Session,
    employee_id: int,
    employee_data: EmployeeCreate
) -> EmployeeModel:

    employee_model = db.get(EmployeeModel, employee_id)

    if employee_model is None:
        raise EmployeeNotFoundError("Employee not found.")

    employee_model.name = employee_data.name
    employee_model.email = employee_data.email
    employee_model.role = employee_data.role

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise EmployeeEmailAlreadyExistsError(
            "Employee email already exists."
        ) from exc

    db.refresh(employee_model)

    return employee_model


def partial_update_employee_service(
    db: Session,
    employee_id: int,
    employee_data: EmployeeUpdate
) -> EmployeeModel:

    employee_model = db.get(EmployeeModel, employee_id)

    if employee_model is None:
        raise EmployeeNotFoundError("Employee not found.")

    update_data = employee_data.model_dump(exclude_unset=True)

    if not update_data:
        raise EmployeeEmptyUpdateError(
            "At least one field is required for update."
        )

    for field, value in update_data.items():
        setattr(employee_model, field, value)

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise EmployeeEmailAlreadyExistsError(
            "Employee email already exists."
        ) from exc

    db.refresh(employee_model)

    return employee_model


def delete_employee_service(
    db: Session,
    employee_id: int
) -> None:

    employee_model = db.get(EmployeeModel, employee_id)

    if employee_model is None:
        raise EmployeeNotFoundError("Employee ID not found")

    if employee_model.tasks:
        raise EmployeeHasTasksError(
            "Cannot delete employee because tasks are assigned to them."
        )

    try:
        db.delete(employee_model)
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise EmployeeDeleteError(
            "Unable to delete employee due to a database constraint violation."
        ) from exc



def create_task_service(
    db: Session,
    task_data: TaskCreate
) -> TaskModel:
    employee_model = db.get(EmployeeModel, task_data.employee_id)

    if employee_model is None:
        raise EmployeeNotFoundError("Employee ID not found")

    task_model = TaskModel(
        title=task_data.title,
        description=task_data.description,
        status=task_data.status.value,
        employee_id=task_data.employee_id
    )

    try:
        db.add(task_model)
        db.commit()
        db.refresh(task_model)

    except IntegrityError as exc:
        db.rollback()
        raise TaskCreateError(
            "Unable to create task due to a database constraint violation."
        ) from exc

    return task_model


def get_all_tasks_service(
    db: Session,
    page: int,
    limit: int,
    status: TaskStatus | None,
    sort_by: Literal["id", "title", "status", "created_at"],
    sort_order: Literal["asc", "desc"]
) -> TaskListResult:
    sort_columns = {
        "id": TaskModel.id,
        "title": TaskModel.title,
        "status": TaskModel.status,
        "created_at": TaskModel.created_at
    }

    sort_column = sort_columns[sort_by]

    order_clause = (
        sort_column.asc()
        if sort_order == "asc"
        else sort_column.desc()
    )

    offset = (page - 1) * limit

    statement = select(TaskModel)
    count_statement = select(func.count()).select_from(TaskModel)

    if status is not None:
        statement = statement.where(
            TaskModel.status == status.value
        )

        count_statement = count_statement.where(
            TaskModel.status == status.value
        )

    statement = (
        statement
        .order_by(order_clause, TaskModel.id.asc())
        .offset(offset)
        .limit(limit)
    )

    total = db.scalar(count_statement) or 0
    total_pages = math.ceil(total / limit)

    tasks = db.scalars(statement).all()

    return {
        "items": tasks,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages
    }



def get_task_service(
    db: Session,
    task_id: int
)-> TaskModel:
    task_model = db.get(TaskModel, task_id)

    if task_model is None:
        raise TaskNotFoundError("Task not found")

    return task_model



def update_task_service(
    db: Session,
    task_id: int,
    task_data: TaskReplace
) -> TaskModel:
    task_model = db.get(TaskModel, task_id)

    if task_model is None:
        raise TaskNotFoundError("Task not found")

    employee_model = db.get(EmployeeModel, task_data.employee_id)

    if employee_model is None:
        raise EmployeeNotFoundError("Employee ID not found")

    task_model.title = task_data.title
    task_model.description = task_data.description
    task_model.status = task_data.status.value
    task_model.employee_id = task_data.employee_id

    try:
        db.commit()

    except IntegrityError as error:
        db.rollback()
        raise TaskUpdateError(
            "Unable to update task due to a database constraint violation."
        ) from error

    db.refresh(task_model)

    return task_model



def partial_update_task_service(
    db: Session,
    task_id: int,
    task_data: TaskUpdate
) -> TaskModel:
    task_model = db.get(TaskModel, task_id)

    if task_model is None:
        raise TaskNotFoundError("Task not found")

    update_data = task_data.model_dump(exclude_unset=True)

    if not update_data:
        raise TaskEmptyUpdateError(
            "At least one field is required for update."
        )

    if "employee_id" in update_data:
        employee_model = db.get(
            EmployeeModel,
            update_data["employee_id"]
        )

        if employee_model is None:
            raise EmployeeNotFoundError("Employee ID not found")

    for field, value in update_data.items():
        if field == "status":
            value = value.value

        setattr(task_model, field, value)

    try:
        db.commit()

    except IntegrityError as error:
        db.rollback()
        raise TaskUpdateError(
            "Unable to update task due to a database constraint violation."
        ) from error

    db.refresh(task_model)

    return task_model



def delete_task_service(
    db: Session,
    task_id: int
) -> None:

    task_model = db.get(TaskModel, task_id)

    if task_model is None:
        raise TaskNotFoundError("Task not found")

    try:
        db.delete(task_model)
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise TaskDeleteError(
            "Unable to delete task due to a database constraint violation."
        ) from exc


def create_user_service(
    db: Session,
    user_data: UserCreate
) -> UserModel:

    user_model = UserModel(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role="user"
    )

    try:
        db.add(user_model)
        db.commit()
        db.refresh(user_model)

    except IntegrityError as exc:
        db.rollback()
        raise UserEmailAlreadyExistsError(
            "User email already exists."
        ) from exc

    return user_model


def login_user_service(
    db: Session,
    user_data: UserLogin
):
    user = db.scalar(
        select(UserModel).where(
            UserModel.email == user_data.email
        )
    )

    if user is None:
        raise UnauthorizedUserError(
            "Incorrect email or password."
        )

    if not verify_password(
        user_data.password,
        user.hashed_password
    ):
        raise UnauthorizedUserError(
            "Incorrect email or password."
        )

    token = create_access_token(user.id)

    login_response = TokenResponse(
        access_token=token,
        token_type="bearer"
    )

    return login_response
