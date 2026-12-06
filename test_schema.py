import pytest
from pydantic import ValidationError
from schemas import EmployeeCreate, EmployeeResponse, TaskResponse, TaskStatus
from types import SimpleNamespace
from datetime import datetime


def test_create_employee():
    employee = EmployeeCreate(
        name="Venkat",
        email="venkat@test.com",
        role="Developer"
    )

    assert employee.name == "Venkat"
    assert employee.email == "venkat@test.com"
    assert employee.role == "Developer"


def test_invalid_employee_email():
    with pytest.raises(ValidationError):
        EmployeeCreate(
            name="Venkat",
            email="invalid-email",
            role="Developer"
        )


def test_empty_employee_name():
    with pytest.raises(ValidationError):
        EmployeeCreate(
            name="",
            email="venkat@test.com",
            role="Developer"
        )


def test_empty_employee_role():
    with pytest.raises(ValidationError):
        EmployeeCreate(
            name="Venkat",
            email="venkat@test.com",
            role=""
        )


def test_employee_strips_whitespace():
    employee = EmployeeCreate(
        name=" Venkat ",
        email="venkat@test.com",
        role=" Developer "
    )

    assert employee.name == "Venkat"
    assert employee.role == "Developer"


def test_employee_response():
    employee = SimpleNamespace(
        id=1,
        name="Venkat",
        email="venkat@test.com",
        role="Developer",
        created_at=datetime(2026, 11, 22)
    )

    employee_response = EmployeeResponse.model_validate(employee)

    assert employee_response.id == 1
    assert employee_response.name == "Venkat"
    assert employee_response.email == "venkat@test.com"
    assert employee_response.role == "Developer"
    assert employee_response.created_at == datetime(2026, 11, 22)


def test_task_response():
    task = SimpleNamespace(
        id=1,
        title="Complete API testing",
        description="Write automated tests",
        status=TaskStatus.PENDING,
        employee_id=1,
        created_at=datetime(2026, 11, 22)
    )

    task_response = TaskResponse.model_validate(task)

    assert task_response.id == 1
    assert task_response.title == "Complete API testing"
    assert task_response.description == "Write automated tests"
    assert task_response.status == TaskStatus.PENDING
    assert task_response.employee_id == 1
    assert task_response.created_at == datetime(2026, 11, 22)