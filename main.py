import logging
import time
from fastapi import FastAPI, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse

from exceptions import AppException

from routers.employees import router as employee_router
from routers.tasks import router as task_router
from routers.auth import router as auth_router
from database import get_db
from logging_config import setup_logging


setup_logging()

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Employee & Task Management System",
    description="""
    REST API for managing employees and tasks.

    ## Features

    - Employee management
    - Task management
    - JWT-based authentication
    - Role-based access control (RBAC)
    - Pagination, filtering and sorting
    - MySQL database integration
    """,
    version="1.0.0"
)



@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        process_time = time.perf_counter() - start_time

        logger.info(
            "%s %s | Status: %s | Duration: %.4f seconds",
            request.method,
            request.url.path,
            response.status_code,
            process_time
        )

        return response

    except Exception:
        process_time = time.perf_counter() - start_time

        logger.exception(
            "%s %s | Unhandled exception | Duration: %.4f seconds",
            request.method,
            request.url.path,
            process_time
        )

        raise


@app.exception_handler(AppException)
def app_exception_handler(
    request: Request,
    exc: AppException
):
    logger.warning(
        "Application exception: %s %s - %s",
        request.method,
        request.url.path,
        exc.detail
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


app.include_router(employee_router)
app.include_router(task_router)
app.include_router(auth_router)


@app.get("/", tags=["General"])
def home():
    logger.info("Home endpoint accessed")
    return {"message": "Employee & Task Management API"}


@app.get("/health", tags=["General"])
def health():
    logger.info("Health check requested")
    return {"status": "healthy"}


@app.get("/test-db", tags=["General"])
def test_db(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT 1"))

    logger.info("Database connection test successful")

    return {
        "message": "Database connection successful!",
        "result": result.scalar()
    }