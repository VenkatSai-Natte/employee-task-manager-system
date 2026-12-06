from fastapi import FastAPI, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse

from exceptions import AppException

from routers.employees import router as employee_router
from routers.tasks import router as task_router
from routers.auth import router as auth_router
from database import get_db


app = FastAPI()

@app.exception_handler(AppException)
def app_exception_handler(
    request: Request,
    exc: AppException
):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


app.include_router(employee_router)
app.include_router(task_router)
app.include_router(auth_router)


@app.get("/")
def home():
    return {"message" : "Employee & Task Management API"}

@app.get("/health")
def health():
    return {"status" : "healthy"}


@app.get("/test-db")
def test_db(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT 1"))

    return {
        "message": "Database connection successful!",
        "result": result.scalar()
    }