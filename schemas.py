from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    EmailStr,
    model_validator,
    field_validator,
)
from enum import Enum
from datetime import datetime


# --------------------------------------------------
# Employee Validation
# --------------------------------------------------

def validate_employee_name(value: str):
    if any(char.isdigit() for char in value):
        raise ValueError("Name must not contain numeric digits.")

    return value


# --------------------------------------------------
# Employee Schemas
# --------------------------------------------------

class EmployeeCreate(BaseModel):
    """Schema for creating a new employee."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(
        min_length=1,
        description="Employee's full name.",
        examples=["John Doe"]
    )

    email: EmailStr = Field(
        description="Employee's unique email address.",
        examples=["john@example.com"]
    )

    role: str = Field(
        min_length=1,
        description="Employee's job role.",
        examples=["Backend Developer"]
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        return validate_employee_name(value)


class EmployeeUpdate(BaseModel):
    """Schema for partially updating an employee."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(
        default=None,
        min_length=1,
        description="Updated employee name.",
        examples=["John Smith"]
    )

    email: EmailStr | None = Field(
        default=None,
        description="Updated employee email address.",
        examples=["john.smith@example.com"]
    )

    role: str | None = Field(
        default=None,
        min_length=1,
        description="Updated employee job role.",
        examples=["Senior Backend Developer"]
    )

    @model_validator(mode="before")
    @classmethod
    def reject_null_values(cls, data):
        if isinstance(data, dict):
            for field, value in data.items():
                if value is None:
                    raise ValueError(f"{field} cannot be null.")

        return data

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        return validate_employee_name(value)


class EmployeeResponse(BaseModel):
    """Schema for employee API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Unique employee ID.")
    name: str = Field(description="Employee's full name.")
    email: EmailStr = Field(description="Employee's email address.")
    role: str = Field(description="Employee's job role.")
    created_at: datetime = Field(description="Employee creation timestamp.")


class EmployeeListResponse(BaseModel):
    """Schema for paginated employee responses."""

    items: list[EmployeeResponse] = Field(
        description="Employees returned on the current page."
    )
    total: int = Field(description="Total number of matching employees.")
    page: int = Field(description="Current page number.")
    limit: int = Field(description="Maximum number of employees per page.")
    total_pages: int = Field(description="Total number of available pages.")


# --------------------------------------------------
# Task Schemas
# --------------------------------------------------

class TaskStatus(Enum):
    """Available task statuses."""

    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(
        min_length=1,
        description="Short title describing the task.",
        examples=["Implement authentication"]
    )

    description: str = Field(
        min_length=1,
        description="Detailed description of the task.",
        examples=["Implement JWT-based authentication using FastAPI."]
    )

    status: TaskStatus = Field(
        description="Current task status."
    )

    employee_id: int = Field(
        gt=0,
        description="ID of the employee assigned to the task.",
        examples=[1]
    )


class TaskReplace(BaseModel):
    """Schema for replacing all editable task fields."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(
        min_length=1,
        description="Updated task title.",
        examples=["Implement employee authentication"]
    )

    description: str = Field(
        min_length=1,
        description="Updated task description.",
        examples=["Complete JWT authentication and authorization."]
    )

    status: TaskStatus = Field(
        description="Updated task status."
    )

    employee_id: int = Field(
        gt=0,
        description="ID of the employee assigned to the task.",
        examples=[1]
    )


class TaskUpdate(BaseModel):
    """Schema for partially updating a task."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(
        default=None,
        min_length=1,
        description="Updated task title.",
        examples=["Improve API performance"]
    )

    description: str | None = Field(
        default=None,
        min_length=1,
        description="Updated task description.",
        examples=["Optimize database queries."]
    )

    status: TaskStatus | None = Field(
        default=None,
        description="Updated task status."
    )

    employee_id: int | None = Field(
        default=None,
        gt=0,
        description="Updated assigned employee ID.",
        examples=[2]
    )

    @model_validator(mode="before")
    @classmethod
    def reject_null_values(cls, data):
        if isinstance(data, dict):
            for field, value in data.items():
                if value is None:
                    raise ValueError(f"{field} cannot be null.")

        return data


class TaskResponse(BaseModel):
    """Schema for task API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Unique task ID.")
    title: str = Field(description="Task title.")
    description: str = Field(description="Task description.")
    status: TaskStatus = Field(description="Current task status.")
    employee_id: int = Field(description="Assigned employee ID.")
    created_at: datetime = Field(description="Task creation timestamp.")


class TaskListResponse(BaseModel):
    """Schema for paginated task responses."""

    items: list[TaskResponse] = Field(
        description="Tasks returned on the current page."
    )
    total: int = Field(description="Total number of matching tasks.")
    page: int = Field(description="Current page number.")
    limit: int = Field(description="Maximum number of tasks per page.")
    total_pages: int = Field(description="Total number of available pages.")


# --------------------------------------------------
# Authentication Schemas
# --------------------------------------------------

class UserCreate(BaseModel):
    """Schema for registering a new user."""

    email: EmailStr = Field(
        description="Email address used for registration.",
        examples=["john@example.com"]
    )

    password: str = Field(
        min_length=8,
        description="Account password (minimum 8 characters).",
        examples=["StrongPassword123"]
    )


class UserResponse(BaseModel):
    """Schema for user API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Unique user ID.")
    email: EmailStr = Field(description="Registered email address.")
    role: str = Field(description="User authorization role.")
    created_at: datetime = Field(description="Account creation timestamp.")


class UserLogin(BaseModel):
    """Schema for user login."""

    email: EmailStr = Field(
        description="Registered email address.",
        examples=["john@example.com"]
    )

    password: str = Field(
        min_length=8,
        description="Account password.",
        examples=["StrongPassword123"]
    )


class TokenResponse(BaseModel):
    """Schema for successful authentication responses."""

    access_token: str = Field(
        description="JWT access token used for authentication."
    )

    token_type: str = Field(
        description="Token type used for authorization.",
        examples=["bearer"]
    )