# Employee Task Manager System

A RESTful backend application built with **Python, FastAPI, MySQL, and SQLAlchemy** to manage employees and their assigned tasks.

The application provides employee and task management, JWT-based authentication, role-based access control, database migrations, pagination, filtering, sorting, application logging, Docker containerization, and automated testing.

## Features

### Employee Management
- Create, retrieve, update, and delete employees.
- Retrieve employees with pagination.
- Filter employees by role.
- Sort employees by supported fields.
- Prevent deletion of employees who have assigned tasks.
- Validate employee details and prevent duplicate email addresses.

### Task Management
- Create, retrieve, update, and delete tasks.
- Assign tasks to employees.
- Retrieve tasks with pagination.
- Filter tasks by status.
- Sort tasks by supported fields.
- Validate task details and employee assignments.

### Authentication and Authorization
- User registration and login.
- Password hashing using Argon2.
- JWT-based authentication.
- Token expiration validation.
- Role-based access control (RBAC).
- Two roles: Admin and User.
- Admin-only permissions for creating, updating, and deleting employees and tasks.
- Normal users can retrieve employee and task information.

### Additional Features
- SQLAlchemy ORM for database operations.
- Alembic for database migrations.
- Pydantic request and response validation.
- Centralized exception handling.
- Database transaction handling.
- Application logging.
- Automated tests using pytest.
- Docker containerization using Docker Compose.
- Continuous Integration using GitHub Actions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API framework |
| MySQL | Relational database |
| SQLAlchemy | ORM and database operations |
| Alembic | Database schema migrations |
| Pydantic | Request and response validation |
| PyJWT | JWT authentication |
| pwdlib | Password hashing |
| Argon2 | Password hashing algorithm |
| pytest | Automated testing |
| Uvicorn | ASGI application server |
| Docker | Application containerization |
| Docker Compose | Multi-container management |
| GitHub Actions | Continuous Integration |
| Git and GitHub | Version control |

## Project Structure

```text
employee-task-manager-system/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── migrations/
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
│
├── routers/
│   ├── __init__.py
│   ├── auth.py
│   ├── employees.py
│   └── tasks.py
│
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── config.py
├── create_admin.py
├── database.py
├── db_models.py
├── dependencies.py
├── docker-compose.yml
├── Dockerfile
├── exceptions.py
├── logging_config.py
├── main.py
├── models.py
├── requirements.txt
├── schemas.py
├── security.py
├── services.py
├── test_api.py
├── test_database.py
├── test_schema.py
├── test_security.py
└── utils.py
```

## Architecture

The application follows a layered structure:

- **Routers:** Define API endpoints and handle HTTP requests.
- **Services:** Contain business logic and database operations.
- **Schemas:** Define request validation and response structures.
- **DB Models:** Define SQLAlchemy database models.
- **Dependencies:** Handle database sessions and authentication dependencies.
- **Security:** Handle password hashing and JWT operations.
- **Exceptions:** Define custom application exceptions and error handling.
- **Migrations:** Maintain database schema changes using Alembic.
- **Logging:** Configure application logging and request logging.

## Database Design

The application uses MySQL with three primary tables.

### Employees

Stores employee information such as:
- Employee ID
- Name
- Email
- Role
- Created timestamp

### Tasks

Stores task information such as:
- Task ID
- Title
- Description
- Status
- Employee ID
- Created timestamp

Task statuses:
- Pending
- In Progress
- Completed

Each task belongs to an employee through a foreign key relationship.

An index is configured on `tasks.employee_id` to support queries involving employee-task relationships.

### Users

Stores authentication and authorization information:
- User ID
- Email
- Hashed password
- Role
- Created timestamp

Newly registered users receive the `user` role by default. Administrative accounts are created separately.

## Prerequisites

### For Local Development
- Python 3.14
- MySQL Server 8.0
- Git
- Visual Studio Code (recommended)

### For Docker
- Docker Desktop
- Docker Compose

## Installation and Setup — Local Development

### 1. Clone the repository

```bash
git clone https://github.com/VenkatSai-Natte/employee-task-manager-system.git
```

### 2. Navigate to the project directory

```bash
cd employee-task-manager-system
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Create the MySQL databases

Open MySQL Workbench or your MySQL client and execute:

```sql
CREATE DATABASE employee_task_manager;

CREATE DATABASE employee_task_manager_test;
```

The application database and test database are kept separate to prevent automated tests from modifying application data.

Ensure the configured MySQL user has the necessary privileges on both databases.

### 7. Configure environment variables

Create a `.env` file in the project root.

Add the following configuration:

```env
# Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_NAME=employee_task_manager
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password

# JWT Configuration
SECRET_KEY=your_secure_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Replace the database username, password, and secret key with your own values.

**Important:** Never commit your `.env` file or expose your database credentials and JWT secret.

### 8. Apply database migrations

```bash
alembic upgrade head
```

This creates and updates the database tables according to the Alembic migration history.

### 9. Create an administrator account

Run:

```bash
python create_admin.py
```

Follow the prompts to create an administrator account.

Administrator accounts are created separately rather than through public registration.

### 10. Start the application

```bash
python -m uvicorn main:app --reload
```

The application will start locally at:

http://127.0.0.1:8000

## Docker Setup

The application can also be run using Docker Compose.

Docker Compose manages two services:

- **API:** Runs the FastAPI application.
- **Database:** Runs MySQL 8.0.

The API connects to MySQL through the Docker Compose service name `db`.

The Docker database uses a named volume to persist data across container restarts.

### 1. Configure Docker environment variables

Add the following variables to your root `.env` file in addition to the local development variables:

```env
# Docker Database Configuration
DOCKER_DB_PASSWORD=your_docker_database_password
DOCKER_DB_ROOT_PASSWORD=your_docker_root_password
```

Use secure passwords of your own.

### 2. Build and start the containers

```bash
docker compose up -d --build
```

This builds the API image and starts the API and MySQL containers.

### 3. Check container status

```bash
docker compose ps
```

The MySQL container should show a healthy status.

### 4. Apply database migrations

```bash
docker compose exec api alembic upgrade head
```

This creates the application tables inside the Docker MySQL database.

### 5. Create an administrator account

```bash
docker compose exec api python create_admin.py
```

Follow the prompts to create an administrator account inside the Docker database.

### 6. Access the application

The Dockerized application is available at:

http://localhost:8000

Swagger documentation:

http://localhost:8000/docs

### Useful Docker Commands

| Command | Purpose |
|---|---|
| `docker compose ps` | View container status |
| `docker compose logs api` | View API logs |
| `docker compose logs db` | View database logs |
| `docker compose restart` | Restart containers |
| `docker compose down` | Stop and remove containers |
| `docker compose up -d` | Start containers |
| `docker compose exec db mysql -u app_user -p employee_task_manager` | Open MySQL client inside the database container |

**Database persistence:** The named Docker volume preserves database records when containers are restarted or removed using `docker compose down`.

**Warning:** Avoid `docker compose down -v` unless you intentionally want to delete the database volume and its stored data.

## API Documentation

FastAPI automatically generates interactive API documentation.

Once the application is running, access:

| Resource | URL |
|---|---|
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI JSON | http://127.0.0.1:8000/openapi.json |
| Health Check | http://127.0.0.1:8000/health |

Swagger UI can be used to explore and test the available API endpoints.

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Authenticate a user and obtain a JWT |

### Employees

| Method | Endpoint | Description |
|---|---|---|
| POST | `/employees` | Create an employee |
| GET | `/employees` | Retrieve employees |
| GET | `/employees/{employee_id}` | Retrieve an employee |
| PUT | `/employees/{employee_id}` | Replace employee details |
| PATCH | `/employees/{employee_id}` | Partially update an employee |
| DELETE | `/employees/{employee_id}` | Delete an employee |

### Tasks

| Method | Endpoint | Description |
|---|---|---|
| POST | `/tasks` | Create a task |
| GET | `/tasks` | Retrieve tasks |
| GET | `/tasks/{task_id}` | Retrieve a task |
| PUT | `/tasks/{task_id}` | Replace task details |
| PATCH | `/tasks/{task_id}` | Partially update a task |
| DELETE | `/tasks/{task_id}` | Delete a task |

### Authorization Rules

| Operation | User | Admin |
|---|---|---|
| View employees | Allowed | Allowed |
| View tasks | Allowed | Allowed |
| Create employees | Not allowed | Allowed |
| Update employees | Not allowed | Allowed |
| Delete employees | Not allowed | Allowed |
| Create tasks | Not allowed | Allowed |
| Update tasks | Not allowed | Allowed |
| Delete tasks | Not allowed | Allowed |

Protected endpoints require a valid JWT access token.

Use the Swagger UI **Authorize** option to provide the bearer token when testing protected endpoints.

## Pagination, Filtering, and Sorting

Employee and task listing endpoints support pagination, filtering, and sorting.

The paginated response includes:

- `items`
- `total`
- `page`
- `limit`
- `total_pages`

Pagination parameters:

| Parameter | Description |
|---|---|
| `page` | Requested page number |
| `limit` | Number of records per page |

Filtering:
- Employees can be filtered by role.
- Tasks can be filtered by status.

Sorting supports configured fields and ascending or descending order.

Refer to `/docs` for the exact available query parameters.

## Running Tests

The project uses pytest for automated testing.

### 1. Configure the test database

Ensure the `employee_task_manager_test` database exists and the configured database user has the necessary privileges.

### 2. Run the complete test suite

```bash
python -m pytest -v
```

The tests cover:
- API endpoints.
- Request and response validation.
- Authentication and authorization.
- Invalid and expired JWT tokens.
- Employee and task operations.
- Database behavior.
- Password hashing and security functionality.

The test suite uses a separate test database and transaction rollback to isolate test data.

## Continuous Integration — GitHub Actions

The project uses GitHub Actions to automatically execute the test suite.

Workflow file:

`.github/workflows/tests.yml`

### CI Workflow

The workflow is triggered when:

- Code is pushed to the `main` branch.
- A pull request is created targeting the `main` branch.

### Workflow Steps

1. Check out the repository.
2. Set up Python.
3. Start a MySQL 8.0 service.
4. Install project dependencies.
5. Apply Alembic database migrations.
6. Execute the pytest test suite.
7. Report the workflow result on GitHub.

The CI workflow uses a separate test database and test-only credentials.

This ensures that database migrations and automated tests are executed against a clean MySQL environment without accessing local development or production databases.

## Database Migrations

Alembic is used to manage database schema changes.

Useful commands:

```bash
# Check the current database migration
alembic current

# Display migration history
alembic history

# Generate a new migration
alembic revision --autogenerate -m "migration description"

# Apply migrations
alembic upgrade head

# Roll back one migration
alembic downgrade -1
```

Review autogenerated migration files before applying them.

When running inside Docker, execute Alembic commands using:

```bash
docker compose exec api alembic upgrade head
```

## Security Considerations

- Passwords are stored as secure hashes rather than plaintext.
- JWT tokens are used for authentication.
- Administrative permissions are enforced through role-based authorization.
- Public registration does not allow users to assign themselves the admin role.
- Sensitive environment variables are stored in `.env`.
- `.env` and `.venv` are excluded through `.gitignore`.
- `.env` is excluded from Docker build context through `.dockerignore`.
- Application request logging avoids logging passwords and authentication headers.

## Future Improvements

Potential future enhancements include:

- Production deployment.
- Additional monitoring and observability.
- Rate limiting and further API security hardening.
- Enhanced application monitoring.

## Author

**Venkat Sai Natte**

GitHub: https://github.com/VenkatSai-Natte

## License

This project is currently available as a personal portfolio project. No open-source license has been specified.