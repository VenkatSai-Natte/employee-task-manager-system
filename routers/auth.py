from fastapi import APIRouter, status

from schemas import UserCreate, UserResponse, UserLogin, TokenResponse
from services import create_user_service, login_user_service
from dependencies import DbSession


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
    summary="Register a new user",
    description=(
        "Create a new user account. "
        "New accounts are assigned the user role by default."
    ),
    responses={
        409: {
            "description": "A user with this email already exists."
        },
        422: {
            "description": "Request validation error."
        }
    }
)
def create_user(
    user: UserCreate,
    db: DbSession
):
    return create_user_service(db, user)


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=TokenResponse,
    summary="Authenticate a user",
    description=(
        "Authenticate using email and password. "
        "Returns a JWT access token that can be used "
        "to access protected API endpoints."
    ),
    responses={
        401: {
            "description": "Invalid email or password."
        },
        422: {
            "description": "Request validation error."
        }
    }
)
def login_user(
    user: UserLogin,
    db: DbSession
):
   return login_user_service(db, user)