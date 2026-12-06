from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from main import app
from database import get_db
from test_database import test_engine
from db_models import User as UserModel
from security import verify_password, hash_password, create_access_token


@pytest.fixture
def client(db_session):
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


@pytest.fixture
def db_session():
    connection = test_engine.connect()

    transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


def test_openapi_endpoint(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "openapi" in response.json()



@pytest.fixture
def auth_headers(client):
    client.post(
        "/auth/register",
        json={
            "email": "authtest@test.com",
            "password": "MySecurePass123"
        }
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": "authtest@test.com",
            "password": "MySecurePass123"
        }
    )

    token = login_response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def admin_auth_headers(client, db_session):
    admin_email = "admin_test@test.com"
    admin_password = "AdminSecurePass123"

    existing_admin = db_session.scalar(
        select(UserModel).where(
            UserModel.email == admin_email
        )
    )

    if existing_admin is None:
        existing_admin = UserModel(
            email=admin_email,
            hashed_password=hash_password(admin_password),
            role="admin"
        )
        db_session.add(existing_admin)

    else:
        existing_admin.hashed_password = hash_password(admin_password)
        existing_admin.role = "admin"

    db_session.commit()

    login_response = client.post(
        "/auth/login",
        json={
            "email": admin_email,
            "password": admin_password
        }
    )

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_get_employees(client, auth_headers):
    response = client.get("/employees", headers=auth_headers)

    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
    assert set(response.json().keys()) == {
        "items",
        "total",
        "page",
        "limit",
        "total_pages"
    }


def test_create_employee(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert response.status_code == 201
    assert response.json()["name"] == employee["name"]
    assert response.json()["email"] == employee["email"]
    assert response.json()["role"] == employee["role"]

    employee_id = response.json()["id"]

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["email"] == employee["email"]


def test_employee_not_persisted_after_rollback(client, auth_headers):
    response = client.get("/employees", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_create_employee_invalid_email(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test",
        "role": "Developer"
    }

    response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_employee_duplicate_email(client, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    response1 = client.post("/employees", json=employee1, headers=admin_auth_headers)

    assert response1.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    response2 = client.post("/employees", json=employee2, headers=admin_auth_headers)

    assert response2.status_code == 409


def test_create_employee_invalid_name(client, admin_auth_headers):
    employee = {
        "name": "",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_employee_invalid_role(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": ""
    }

    response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert response.status_code == 422


def test_get_employee(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["email"] == employee["email"]


def test_get_employee_not_found(client, auth_headers):
    employee_id = 999999
    response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found."



def test_update_employee(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_employee = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }

    put_response = client.put(f"/employees/{employee_id}", json=updated_employee, headers=admin_auth_headers)

    assert put_response.status_code == 200

    updated_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert updated_response.status_code == 200
    assert updated_response.json()["name"] == updated_employee["name"]
    assert updated_response.json()["email"] == updated_employee["email"]
    assert updated_response.json()["role"] == updated_employee["role"]


def test_update_employee_not_found(client, admin_auth_headers):
    employee_id = 999999
    employee = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }

    response = client.put(f"/employees/{employee_id}", json=employee, headers=admin_auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found."


def test_update_employee_invalid_email(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_employee = {
        "name": "sai",
        "email": "invalid-email",
        "role": "testing"
    }

    put_response = client.put(f"/employees/{employee_id}", json=updated_employee, headers=admin_auth_headers)

    assert put_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_update_employee_invalid_name(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_employee = {
        "name": "",
        "email": "venkat@test.com",
        "role": "testing"
    }

    put_response = client.put(f"/employees/{employee_id}", json=updated_employee, headers=admin_auth_headers)

    assert put_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_update_employee_invalid_role(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": ""
    }

    put_response = client.put(f"/employees/{employee_id}", json=updated_employee, headers=admin_auth_headers)

    assert put_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_update_employee_duplicate_email(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    assert employee1_response.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }

    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)

    assert employee2_response.status_code == 201

    employee_id = employee2_response.json()["id"]

    updated_employee2 = {
        "name": "sai",
        "email": "venkat@test.com",
        "role": "testing"
    }

    put_response = client.put(f"/employees/{employee_id}", json=updated_employee2, headers=admin_auth_headers)

    assert put_response.status_code == 409

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "sai"
    assert get_response.json()["email"] == "sai@test.com"
    assert get_response.json()["role"] == "testing"


def test_patch_employee(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {
        "role": "Senior Developer"
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 200

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Senior Developer"


def test_patch_employee_multiple_fields(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {
        "name": "sai",
        "role": "Senior Developer"
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 200

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "sai"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Senior Developer"


def test_patch_employee_not_found(client, auth_headers, admin_auth_headers):
    employee_id = 999999

    updated_data = {
        "role": "Senior Developer"
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 404
    assert patch_response.json()["detail"] == "Employee not found."


def test_patch_employee_empty_data(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {}

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 400
    assert patch_response.json()["detail"] == "At least one field is required for update."

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_patch_employee_invalid_email(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {
        "email": "invalid-email"
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_patch_employee_invalid_name(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {
        "name": ""
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_patch_employee_invalid_role(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {
        "role": ""
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_patch_employee_null_name(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    updated_data = {
        "name": None
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_data, headers=admin_auth_headers)

    assert patch_response.status_code == 422

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"
    assert get_response.json()["email"] == "venkat@test.com"
    assert get_response.json()["role"] == "Developer"


def test_patch_employee_duplicate_email(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    assert employee1_response.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }

    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)

    assert employee2_response.status_code == 201

    employee_id = employee2_response.json()["id"]

    updated_employee2 = {
        "email": "venkat@test.com"
    }

    patch_response = client.patch(f"/employees/{employee_id}", json=updated_employee2, headers=admin_auth_headers)

    assert patch_response.status_code == 409

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "sai"
    assert get_response.json()["email"] == "sai@test.com"
    assert get_response.json()["role"] == "testing"


def test_delete_employee(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    delete_response = client.delete(f"/employees/{employee_id}", headers=admin_auth_headers)

    assert delete_response.status_code == 204

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 404


def test_delete_employee_not_found(client, auth_headers, admin_auth_headers):
    employee_id = 999999

    delete_response = client.delete(f"/employees/{employee_id}", headers=admin_auth_headers)

    assert delete_response.status_code == 404
    assert delete_response.json()["detail"] == "Employee ID not found"


def test_delete_employee_with_assigned_tasks(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    post_response = client.post("/employees", json=employee, headers=admin_auth_headers)

    assert post_response.status_code == 201

    employee_id = post_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    task_response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert task_response.status_code == 201

    delete_response = client.delete(f"/employees/{employee_id}", headers=admin_auth_headers)

    assert delete_response.status_code == 409

    get_response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "venkat"



def test_create_task(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    assert employee_response.status_code == 201

    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 201
    assert response.json()["title"] == task["title"]
    assert response.json()["description"] == task["description"]
    assert response.json()["status"] == task["status"]
    assert response.json()["employee_id"] == employee_id
    assert set(response.json().keys()) == {
        "id",
        "title",
        "description",
        "status",
        "employee_id",
        "created_at"
    }


def test_create_task_employee_not_found(client, admin_auth_headers):
    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": 999999
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee ID not found"


def test_create_task_empty_title(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_task_empty_description(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "",
        "status": "Pending",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_task_invalid_status(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Started",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_task_missing_status(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_task_invalid_employee_id(client, admin_auth_headers):
    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": 0
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 422


def test_create_task_null_title(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": None,
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert response.status_code == 422



def test_get_tasks(client, auth_headers):
    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)


def test_get_tasks_empty(client, auth_headers):
    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_get_single_task(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)

    assert post_response.status_code == 201

    task_id = post_response.json()["id"]

    response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["title"] == task["title"]
    assert response.json()["employee_id"] == employee_id


def test_get_task_not_found(client, auth_headers):
    task_id = 999999

    response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"



def test_update_task(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    assert post_response.status_code == 201

    task_id = post_response.json()["id"]

    updated_task = {
        "title": "Complete database testing",
        "description": "Write database integration tests",
        "status": "In Progress",
        "employee_id": employee_id
    }

    response = client.put(f"/tasks/{task_id}", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 200
    assert response.json()["title"] == updated_task["title"]
    assert response.json()["description"] == updated_task["description"]
    assert response.json()["status"] == updated_task["status"]
    assert response.json()["employee_id"] == employee_id


def test_update_task_not_found(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    updated_task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    response = client.put("/tasks/999999", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_update_task_invalid_title(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    updated_task = {
        "title": "",
        "description": "Updated description",
        "status": "In Progress",
        "employee_id": employee_id
    }

    response = client.put(f"/tasks/{task_id}", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["title"] == "Complete API testing"
    assert get_response.json()["status"] == "Pending"


def test_update_task_invalid_description(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    updated_task = {
        "title": "Updated title",
        "description": "",
        "status": "In Progress",
        "employee_id": employee_id
    }

    response = client.put(f"/tasks/{task_id}", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["description"] == "Write automated tests"
    assert get_response.json()["title"] == "Complete API testing"


def test_update_task_invalid_status(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    updated_task = {
        "title": "Updated title",
        "description": "Updated description",
        "status": "Started",
        "employee_id": employee_id
    }

    response = client.put(f"/tasks/{task_id}", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["status"] == "Pending"


def test_update_task_employee_not_found(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    updated_task = {
        "title": "Updated title",
        "description": "Updated description",
        "status": "In Progress",
        "employee_id": 999999
    }

    response = client.put(f"/tasks/{task_id}", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee ID not found"

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["employee_id"] == employee_id
    assert get_response.json()["title"] == "Complete API testing"


def test_update_task_invalid_employee_id(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    updated_task = {
        "title": "Updated title",
        "description": "Updated description",
        "status": "In Progress",
        "employee_id": 0
    }

    response = client.put(f"/tasks/{task_id}", json=updated_task, headers=admin_auth_headers)

    assert response.status_code == 422



def test_patch_task_single_field(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "In Progress"},
        headers=admin_auth_headers
    )

    assert response.status_code == 200

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["status"] == "In Progress"
    assert get_response.json()["title"] == "Complete API testing"
    assert get_response.json()["description"] == "Write automated tests"


def test_patch_task_multiple_fields(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    updated_data = {
        "title": "Complete database testing",
        "status": "In Progress"
    }

    response = client.patch(f"/tasks/{task_id}", json=updated_data, headers=admin_auth_headers)

    assert response.status_code == 200

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["title"] == "Complete database testing"
    assert get_response.json()["status"] == "In Progress"
    assert get_response.json()["description"] == "Write automated tests"
    assert get_response.json()["employee_id"] == employee_id


def test_patch_task_employee_not_found(client, admin_auth_headers):
    response = client.patch(
        "/tasks/999999",
        json={"status": "Completed"},
        headers=admin_auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_patch_task_empty_data(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={}, headers=admin_auth_headers)

    assert response.status_code == 400
    assert response.json()["detail"] == "At least one field is required for update."

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["status"] == "Pending"


def test_patch_task_invalid_title(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={"title": ""}, headers=admin_auth_headers)

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["title"] == "Complete API testing"


def test_patch_task_invalid_description(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"description": ""},
        headers=admin_auth_headers
    )

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["description"] == "Write automated tests"


def test_patch_task_invalid_status(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "Started"},
        headers=admin_auth_headers
    )

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["status"] == "Pending"


def test_patch_task_null_value(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"title": None},
        headers=admin_auth_headers
    )

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["title"] == "Complete API testing"


def test_patch_task_employee_not_found_for_update(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"employee_id": 999999},
        headers=admin_auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee ID not found"

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["employee_id"] == employee_id


def test_patch_task_invalid_employee_id(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"employee_id": 0},
        headers=admin_auth_headers
    )

    assert response.status_code == 422

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["employee_id"] == employee_id


def test_patch_task_change_employee(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    employee1_id = employee1_response.json()["id"]

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "Tester"
    }

    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)
    employee2_id = employee2_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee1_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"employee_id": employee2_id},
        headers=admin_auth_headers
    )

    assert response.status_code == 200

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.json()["employee_id"] == employee2_id



def test_delete_task(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee_response = client.post("/employees", json=employee, headers=admin_auth_headers)
    employee_id = employee_response.json()["id"]

    task = {
        "title": "Complete API testing",
        "description": "Write automated tests",
        "status": "Pending",
        "employee_id": employee_id
    }

    post_response = client.post("/tasks", json=task, headers=admin_auth_headers)
    task_id = post_response.json()["id"]

    delete_response = client.delete(f"/tasks/{task_id}", headers=admin_auth_headers)

    assert delete_response.status_code == 204

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)

    assert get_response.status_code == 404


def test_delete_task_not_found(client, admin_auth_headers):
    response = client.delete("/tasks/999999", headers=admin_auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_get_employees_default_pagination(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    assert employee1_response.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }

    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)

    assert employee2_response.status_code == 201

    response = client.get("/employees", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 2
    assert response.json()["total"] == 2
    assert response.json()["page"] == 1
    assert response.json()["limit"] == 10
    assert response.json()["total_pages"] == 1
    assert response.json()["items"][0]["email"] == "venkat@test.com"
    assert response.json()["items"][1]["email"] == "sai@test.com"


def test_get_employees_custom_pagination(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }
    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    assert employee1_response.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }
    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)
    assert employee2_response.status_code == 201

    employee3 = {
        "name": "abc",
        "email": "abc@test.com",
        "role": "Developer"
    }
    employee3_response = client.post("/employees", json=employee3, headers=admin_auth_headers)
    assert employee3_response.status_code == 201

    response = client.get("/employees?page=1&limit=2", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 2
    assert response.json()["total"] == 3
    assert response.json()["page"] == 1
    assert response.json()["limit"] == 2
    assert response.json()["total_pages"] == 2
    assert response.json()["items"][0]["email"] == "venkat@test.com"
    assert response.json()["items"][1]["email"] == "sai@test.com"


def test_get_employees_second_page(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }
    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    assert employee1_response.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }
    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)
    assert employee2_response.status_code == 201

    employee3 = {
        "name": "abc",
        "email": "abc@test.com",
        "role": "Developer"
    }
    employee3_response = client.post("/employees", json=employee3, headers=admin_auth_headers)
    assert employee3_response.status_code == 201

    response = client.get("/employees?page=2&limit=2", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["total"] == 3
    assert response.json()["page"] == 2
    assert response.json()["limit"] == 2
    assert response.json()["total_pages"] == 2
    assert response.json()["items"][0]["email"] == "abc@test.com"


def test_get_employees_page_beyond_available_records(client, auth_headers, admin_auth_headers):
    employee1 = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }
    employee1_response = client.post("/employees", json=employee1, headers=admin_auth_headers)
    assert employee1_response.status_code == 201

    employee2 = {
        "name": "sai",
        "email": "sai@test.com",
        "role": "testing"
    }
    employee2_response = client.post("/employees", json=employee2, headers=admin_auth_headers)
    assert employee2_response.status_code == 201

    employee3 = {
        "name": "abc",
        "email": "abc@test.com",
        "role": "Developer"
    }
    employee3_response = client.post("/employees", json=employee3, headers=admin_auth_headers)
    assert employee3_response.status_code == 201

    response = client.get("/employees?page=3&limit=2", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 3
    assert response.json()["page"] == 3
    assert response.json()["limit"] == 2
    assert response.json()["total_pages"] == 2


def test_get_employees_invalid_pagination_parameters(client, auth_headers):
    page = [0, -1, "abc"]
    limit = [0, 101, "abc"]
    for value in page:
        response = client.get(f"/employees?page={value}", headers=auth_headers)
        assert response.status_code == 422

    for value in limit:
        response = client.get(f"/employees?limit={value}", headers=auth_headers)
        assert response.status_code == 422


def test_get_employees_empty_database(client, auth_headers):
    response = client.get("/employees", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0
    assert response.json()["page"] == 1
    assert response.json()["limit"] == 10
    assert response.json()["total_pages"] == 0


def create_employee_for_pagination(client, admin_auth_headers):
    employee = {
        "name": "venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    response = client.post("/employees", json=employee, headers=admin_auth_headers)
    assert response.status_code == 201

    return response.json()["id"]


def create_task_for_pagination(client, employee_id, number, admin_auth_headers):
    task = {
        "title": f"Task {number}",
        "description": f"Description {number}",
        "status": "Pending",
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)
    assert response.status_code == 201

    return response.json()


def test_get_tasks_default_pagination(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    task1 = create_task_for_pagination(client, employee_id, 1, admin_auth_headers)
    task2 = create_task_for_pagination(client, employee_id, 2, admin_auth_headers)

    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 2
    assert response.json()["total"] == 2
    assert response.json()["page"] == 1
    assert response.json()["limit"] == 10
    assert response.json()["total_pages"] == 1

    assert [task["id"] for task in response.json()["items"]] == [
        task1["id"], task2["id"]
    ]


def test_get_tasks_custom_pagination(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    tasks = [
        create_task_for_pagination(client, employee_id, number, admin_auth_headers)
        for number in range(1, 4)
    ]

    response = client.get("/tasks?page=1&limit=2", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 2
    assert response.json()["total"] == 3
    assert response.json()["page"] == 1
    assert response.json()["limit"] == 2
    assert response.json()["total_pages"] == 2

    assert [task["id"] for task in response.json()["items"]] == [
        tasks[0]["id"], tasks[1]["id"]
    ]


def test_get_tasks_second_page(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    tasks = [
        create_task_for_pagination(client, employee_id, number, admin_auth_headers)
        for number in range(1, 4)
    ]

    response = client.get("/tasks?page=2&limit=2", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["total"] == 3
    assert response.json()["page"] == 2
    assert response.json()["limit"] == 2
    assert response.json()["total_pages"] == 2

    assert response.json()["items"][0]["id"] == tasks[2]["id"]


def test_get_tasks_page_beyond_available_records(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    for number in range(1, 4):
        create_task_for_pagination(client, employee_id, number, admin_auth_headers)

    response = client.get("/tasks?page=3&limit=2", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 3
    assert response.json()["page"] == 3
    assert response.json()["limit"] == 2
    assert response.json()["total_pages"] == 2


def test_get_tasks_invalid_pagination_parameters(client, auth_headers):
    page = [0, -1, "abc"]
    limit = [0, 101, "abc"]

    for value in page:
        response = client.get(f"/tasks?page={value}", headers=auth_headers)
        assert response.status_code == 422

    for value in limit:
        response = client.get(f"/tasks?limit={value}", headers=auth_headers)
        assert response.status_code == 422


def test_get_tasks_empty_database(client, auth_headers):
    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0
    assert response.json()["page"] == 1
    assert response.json()["limit"] == 10
    assert response.json()["total_pages"] == 0



def test_get_employees_filter_by_role(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Developer"},
        {"name": "abc", "email": "abc@test.com", "role": "Tester"}
    ]

    for employee in employees:
        response = client.post("/employees", json=employee, headers=admin_auth_headers)
        assert response.status_code == 201

    response = client.get("/employees?role=Developer", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert all(
        employee["role"] == "Developer"
        for employee in data["items"]
    )


def test_get_employees_filter_case_insensitive(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "Venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    client.post("/employees", json=employee, headers=admin_auth_headers)

    response_lower = client.get("/employees?role=developer", headers=auth_headers)
    response_upper = client.get("/employees?role=DEVELOPER", headers=auth_headers)

    assert response_lower.status_code == 200
    assert response_upper.status_code == 200

    assert response_lower.json()["total"] == 1
    assert response_upper.json()["total"] == 1


def test_get_employees_filter_no_matching_role(client, auth_headers, admin_auth_headers):
    employee = {
        "name": "Venkat",
        "email": "venkat@test.com",
        "role": "Developer"
    }

    client.post("/employees", json=employee, headers=admin_auth_headers)

    response = client.get("/employees?role=Manager", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 0
    assert data["total_pages"] == 0


def test_get_employees_filter_with_pagination(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Developer"},
        {"name": "Rahul", "email": "rahul@test.com", "role": "Developer"},
        {"name": "Kiran", "email": "kiran@test.com", "role": "Tester"}
    ]

    for employee in employees:
        response = client.post("/employees", json=employee, headers=admin_auth_headers)
        assert response.status_code == 201

    response = client.get(
        "/employees?role=Developer&page=2&limit=2",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["page"] == 2
    assert data["limit"] == 2
    assert data["total_pages"] == 2
    assert len(data["items"]) == 1
    assert data["items"][0]["role"] == "Developer"



def test_get_tasks_filter_by_status(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    tasks = [
        {
            "title": "Task 1",
            "description": "First task",
            "status": "Pending",
            "employee_id": employee_id
        },
        {
            "title": "Task 2",
            "description": "Second task",
            "status": "Completed",
            "employee_id": employee_id
        },
        {
            "title": "Task 3",
            "description": "Third task",
            "status": "Pending",
            "employee_id": employee_id
        }
    ]

    for task in tasks:
        response = client.post("/tasks", json=task, headers=admin_auth_headers)
        assert response.status_code == 201

    response = client.get("/tasks?status=Pending", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert all(task["status"] == "Pending" for task in data["items"])


def test_get_tasks_filter_by_in_progress_status(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    task = {
        "title": "Task 1",
        "description": "First task",
        "status": "In Progress",
        "employee_id": employee_id
    }

    client.post("/tasks", json=task, headers=admin_auth_headers)

    response = client.get("/tasks?status=In%20Progress", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "In Progress"


def test_get_tasks_filter_no_matching_status(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    task = {
        "title": "Task 1",
        "description": "First task",
        "status": "Pending",
        "employee_id": employee_id
    }

    client.post("/tasks", json=task, headers=admin_auth_headers)

    response = client.get("/tasks?status=Completed", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["total"] == 0
    assert data["total_pages"] == 0


def test_get_tasks_filter_with_pagination(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    statuses = ["Pending", "Pending", "Pending", "Completed"]

    for number, task_status in enumerate(statuses, start=1):
        task = {
            "title": f"Task {number}",
            "description": f"Description {number}",
            "status": task_status,
            "employee_id": employee_id
        }

        response = client.post("/tasks", json=task, headers=admin_auth_headers)
        assert response.status_code == 201

    response = client.get(
        "/tasks?status=Pending&page=2&limit=2",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["page"] == 2
    assert data["limit"] == 2
    assert data["total_pages"] == 2
    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "Pending"



def test_get_employees_sort_by_name_ascending(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Developer"},
        {"name": "Rahul", "email": "rahul@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Tester"},
        {"name": "Kiran", "email": "kiran@test.com", "role": "Tester"}
    ]

    for employee in employees:
        client.post("/employees", json=employee, headers=admin_auth_headers)

    response = client.get("/employees?sort_by=name&sort_order=asc", headers=auth_headers)

    assert response.status_code == 200

    names = [employee["name"] for employee in response.json()["items"]]

    assert names == ["Kiran", "Rahul", "Sai", "Venkat"]


def test_get_employees_sort_by_name_descending(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Developer"},
        {"name": "Rahul", "email": "rahul@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Tester"}
    ]

    for employee in employees:
        client.post("/employees", json=employee, headers=admin_auth_headers)

    response = client.get("/employees?sort_by=name&sort_order=desc", headers=auth_headers)

    assert response.status_code == 200

    names = [employee["name"] for employee in response.json()["items"]]

    assert names == ["Venkat", "Sai", "Rahul"]


def test_get_employees_sort_by_role(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Tester"},
        {"name": "Rahul", "email": "rahul@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Manager"}
    ]

    for employee in employees:
        client.post("/employees", json=employee, headers=admin_auth_headers)

    response = client.get("/employees?sort_by=role&sort_order=asc", headers=auth_headers)

    assert response.status_code == 200

    roles = [employee["role"] for employee in response.json()["items"]]

    assert roles == ["Developer", "Manager", "Tester"]


def test_get_employees_sort_by_id_descending(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Developer"},
        {"name": "Rahul", "email": "rahul@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Tester"}
    ]

    created_ids = []

    for employee in employees:
        response = client.post("/employees", json=employee, headers=admin_auth_headers)
        created_ids.append(response.json()["id"])

    response = client.get("/employees?sort_by=id&sort_order=desc", headers=auth_headers)

    assert response.status_code == 200

    returned_ids = [
        employee["id"] for employee in response.json()["items"]
    ]

    assert returned_ids == created_ids[::-1]


def test_get_employees_invalid_sort_by(client, auth_headers):
    response = client.get("/employees?sort_by=salary", headers=auth_headers)

    assert response.status_code == 422


def test_get_employees_invalid_sort_order(client, auth_headers):
    response = client.get("/employees?sort_order=random", headers=auth_headers)

    assert response.status_code == 422


def test_get_employees_filter_sort_and_pagination(client, auth_headers, admin_auth_headers):
    employees = [
        {"name": "Venkat", "email": "venkat@test.com", "role": "Developer"},
        {"name": "Rahul", "email": "rahul@test.com", "role": "Developer"},
        {"name": "Kiran", "email": "kiran@test.com", "role": "Developer"},
        {"name": "Sai", "email": "sai@test.com", "role": "Tester"}
    ]

    for employee in employees:
        client.post("/employees", json=employee, headers=admin_auth_headers)

    response = client.get(
        "/employees?role=Developer&sort_by=name&sort_order=asc&page=2&limit=2",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["page"] == 2
    assert data["limit"] == 2
    assert data["total_pages"] == 2
    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "Venkat"


def create_task_for_sorting(client, employee_id, title, status, admin_auth_headers):
    task = {
        "title": title,
        "description": f"Description for {title}",
        "status": status,
        "employee_id": employee_id
    }

    response = client.post("/tasks", json=task, headers=admin_auth_headers)
    assert response.status_code == 201

    return response.json()



def test_sort_tasks_by_title_ascending(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    create_task_for_sorting(client, employee_id, "Zebra", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Apple", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Mango", "Pending", admin_auth_headers)

    response = client.get("/tasks?sort_by=title&sort_order=asc", headers=auth_headers)

    assert response.status_code == 200

    titles = [task["title"] for task in response.json()["items"]]

    assert titles == ["Apple", "Mango", "Zebra"]


def test_sort_tasks_by_title_descending(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    create_task_for_sorting(client, employee_id, "Zebra", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Apple", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Mango", "Pending", admin_auth_headers)

    response = client.get("/tasks?sort_by=title&sort_order=desc", headers=auth_headers)

    assert response.status_code == 200

    titles = [task["title"] for task in response.json()["items"]]

    assert titles == ["Zebra", "Mango", "Apple"]


def test_sort_tasks_by_status_ascending(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    # Intentionally create tasks in a different order.
    create_task_for_sorting(client, employee_id, "Task 1", "Completed", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Task 2", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Task 3", "In Progress", admin_auth_headers)

    response = client.get("/tasks?sort_by=status&sort_order=asc", headers=auth_headers)

    assert response.status_code == 200

    statuses = [task["status"] for task in response.json()["items"]]

    assert statuses == ["Pending", "In Progress", "Completed"]


def test_sort_tasks_by_id_descending(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    task1 = create_task_for_sorting(client, employee_id, "Task 1", "Pending", admin_auth_headers)
    task2 = create_task_for_sorting(client, employee_id, "Task 2", "Pending", admin_auth_headers)
    task3 = create_task_for_sorting(client, employee_id, "Task 3", "Pending", admin_auth_headers)

    response = client.get("/tasks?sort_by=id&sort_order=desc", headers=auth_headers)

    assert response.status_code == 200

    task_ids = [task["id"] for task in response.json()["items"]]

    assert task_ids == [
        task3["id"],
        task2["id"],
        task1["id"]
    ]


def test_sort_tasks_invalid_sort_by(client, auth_headers):
    response = client.get("/tasks?sort_by=invalid", headers=auth_headers)

    assert response.status_code == 422


def test_sort_tasks_invalid_sort_order(client, auth_headers):
    response = client.get("/tasks?sort_order=invalid", headers=auth_headers)

    assert response.status_code == 422


def test_sort_tasks_with_filter_and_pagination(client, auth_headers, admin_auth_headers):
    employee_id = create_employee_for_pagination(client, admin_auth_headers)

    create_task_for_sorting(client, employee_id, "Zebra", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Apple", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Mango", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Banana", "Pending", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Orange", "Completed", admin_auth_headers)
    create_task_for_sorting(client, employee_id, "Grapes", "Completed", admin_auth_headers)

    response = client.get(
        "/tasks?status=Pending&sort_by=title&sort_order=asc&page=1&limit=2",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    titles = [task["title"] for task in data["items"]]

    assert titles == ["Apple", "Banana"]
    assert data["total"] == 4
    assert data["page"] == 1
    assert data["limit"] == 2
    assert data["total_pages"] == 2



def test_register_user(client, db_session, auth_headers):
    user = {
        "email": "newuser@test.com",
        "password": "MySecurePass123"
    }

    response = client.post("/auth/register", json=user)

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == user["email"]
    assert data["role"] == "user"
    assert "id" in data
    assert "created_at" in data
    assert "password" not in data
    assert "hashed_password" not in data

    saved_user = db_session.query(UserModel).filter_by(
        email=user["email"]
    ).first()

    assert saved_user is not None
    assert saved_user.hashed_password != user["password"]
    assert verify_password(
        user["password"],
        saved_user.hashed_password
    )


def test_register_user_duplicate_email(client, auth_headers):
    user = {
        "email": "duplicate@test.com",
        "password": "MySecurePass123"
    }

    response1 = client.post("/auth/register", json=user)

    assert response1.status_code == 201

    response2 = client.post("/auth/register", json=user)

    assert response2.status_code == 409
    assert response2.json()["detail"] == "User email already exists."


def test_register_user_invalid_email(client, auth_headers):
    user = {
        "email": "invalid-email",
        "password": "MySecurePass123"
    }

    response = client.post("/auth/register", json=user)

    assert response.status_code == 422


def test_register_user_short_password(client, auth_headers):
    user = {
        "email": "shortpass@test.com",
        "password": "short"
    }

    response = client.post("/auth/register", json=user)

    assert response.status_code == 422



def test_login_user(client, auth_headers):
    # Register a user
    register_response = client.post(
        "/auth/register",
        json={
            "email": "loginuser@test.com",
            "password": "MySecurePass123"
        }
    )

    assert register_response.status_code == 201

    # Login with valid credentials
    response = client.post(
        "/auth/login",
        json={
            "email": "loginuser@test.com",
            "password": "MySecurePass123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 0


def test_login_user_wrong_password(client, auth_headers):
    client.post(
        "/auth/register",
        json={
            "email": "wrongpass@test.com",
            "password": "MySecurePass123"
        }
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "wrongpass@test.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password."


def test_login_user_unknown_email(client, auth_headers):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@test.com",
            "password": "MySecurePass123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password."



def test_get_employee_without_token(client):
    response = client.get("/employees/1")

    assert response.status_code == 401


def test_get_employee_with_invalid_token(client):
    response = client.get(
        "/employees/1",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401



def test_get_employee_with_valid_token(client, auth_headers, admin_auth_headers):
    # Register user
    client.post(
        "/auth/register",
        json={
            "email": "authuser@test.com",
            "password": "MySecurePass123"
        }
    )

    # Login
    login_response = client.post(
        "/auth/login",
        json={
            "email": "authuser@test.com",
            "password": "MySecurePass123"
        }
    )

    token = login_response.json()["access_token"]

    # Create employee
    employee_response = client.post(
        "/employees",
        json={
            "name": "Venkat",
            "email": "employee@test.com",
            "role": "Developer"
        },
        headers=admin_auth_headers
    )

    employee_id = employee_response.json()["id"]

    # Get employee using valid token
    response = client.get(
        f"/employees/{employee_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "employee@test.com"


def test_create_employee_rejects_normal_user(client, auth_headers):
    response = client.post(
        "/employees",
        json={
            "name": "John Doe",
            "email": "john@example.com",
            "role": "Developer"
        },
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_require_admin_allows_admin_user(client, admin_auth_headers):
    response = client.get(
        "/employees",
        headers=admin_auth_headers
    )

    assert response.status_code == 200


def test_update_employee_rejects_normal_user(
    client,
    auth_headers
):
    response = client.put(
        "/employees/1",
        json={
            "name": "Updated Name"
        },
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_delete_employee_rejects_normal_user(client, auth_headers):
    response = client.delete(
        "/employees/1",
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_patch_employee_rejects_normal_user(client, auth_headers):
    response = client.patch(
        "/employees/1",
        json={
            "name": "Updated Name"
        },
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_create_task_rejects_normal_user(client, auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "Test Task",
            "description": "Testing authorization",
            "status": "Pending",
            "employee_id": 1
        },
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_update_task_rejects_normal_user(client, auth_headers):
    response = client.put(
        "/tasks/1",
        json={
            "title": "Updated task",
            "description": "Updated description",
            "status": "In Progress",
            "employee_id": 1
        },
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_patch_task_rejects_normal_user(client, auth_headers):
    response = client.patch(
        "/tasks/1",
        json={
            "title": "Updated task"
        },
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_delete_task_rejects_normal_user(client, auth_headers):
    response = client.delete(
        "/tasks/1",
        headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


@pytest.mark.parametrize("user_id", [0, -5])
def test_get_current_user_id_rejects_invalid_user_id(
    client,
    user_id
):
    token = create_access_token(user_id)

    response = client.get(
        "/employees",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token payload."


def test_deleted_user_cannot_access_protected_endpoint(
    client,
    db_session
):
    user = UserModel(
        email="deleted_user@test.com",
        hashed_password=hash_password("SecurePass123"),
        role="user"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token(user.id)

    db_session.delete(user)
    db_session.commit()

    response = client.get(
        "/employees",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "User doesn't exist."


def test_user_gets_admin_access_after_role_update(
    client,
    db_session
):
    user = UserModel(
        email="role_update@test.com",
        hashed_password=hash_password("SecurePass123"),
        role="user"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    # Generate token while the user is still a normal user
    token = create_access_token(user.id)

    # Promote the user to admin
    user.role = "admin"
    db_session.commit()

    # Use the same token to access an admin-only endpoint
    response = client.post(
        "/employees",
        json={
            "name": "Test Employee",
            "email": "employee_role_test@test.com",
            "role": "Developer"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201


def test_admin_loses_access_after_role_downgrade(
    client,
    db_session
):
    user = UserModel(
        email="admin_downgrade@test.com",
        hashed_password=hash_password("SecurePass123"),
        role="admin"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    # Generate token while the user is an admin
    token = create_access_token(user.id)

    # Demote the user to normal user
    user.role = "user"
    db_session.commit()

    # Try accessing an admin-only endpoint using the same token
    response = client.post(
        "/employees",
        json={
            "name": "Test Employee",
            "email": "employee_downgrade@test.com",
            "role": "Developer"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required."


def test_update_task_rejects_missing_fields(
    client,
    admin_auth_headers
):
    response = client.put(
        "/tasks/1",
        json={
            "title": "Updated task title"
        },
        headers=admin_auth_headers
    )

    assert response.status_code == 422