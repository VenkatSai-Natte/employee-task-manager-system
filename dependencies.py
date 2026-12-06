from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import get_db
from security import verify_access_token
from exceptions import UnauthorizedUserError
from db_models import User as UserModel


DbSession = Annotated[
    Session,
    Depends(get_db)
]

bearer_scheme = HTTPBearer()


def get_current_user_id(
    credentials: Annotated[
        HTTPAuthorizationCredentials,
        Depends(bearer_scheme)
    ]
):
    token = credentials.credentials

    payload = verify_access_token(token)

    if payload is None:
        raise UnauthorizedUserError(
            "Invalid or expired token."
        )

    user_id = payload.get("sub")

    if user_id is None:
        raise UnauthorizedUserError(
            "Invalid token payload."
        )

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        raise UnauthorizedUserError(
            "Invalid token payload."
        )

    if user_id <= 0:
        raise UnauthorizedUserError(
            "Invalid token payload."
        )

    return user_id


def get_current_user(
    user_id: Annotated[
        int,
        Depends(get_current_user_id)
    ],
    db: DbSession
):
    user = db.scalar(
        select(UserModel).where(
            UserModel.id == user_id
        )
    )

    if user is None:
        raise UnauthorizedUserError(
            "User doesn't exist."
        )

    return user


def require_admin(
    current_user: CurrentUser
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required."
        )

    return current_user


CurrentUser = Annotated[
    UserModel,
    Depends(get_current_user)
]