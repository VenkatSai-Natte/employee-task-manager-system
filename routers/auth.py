from fastapi import APIRouter, status

from schemas import UserCreate, UserResponse, UserLogin, TokenResponse
from services import create_user_service, login_user_service
from dependencies import DbSession


router = APIRouter(
    prefix="/auth",
    tags=["Users"]
)


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse
)
def create_user(
    user: UserCreate,
    db: DbSession
):
    return create_user_service(db, user)

@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=TokenResponse
)
def login_user(
    user: UserLogin,
    db: DbSession
):
   return login_user_service(db, user)