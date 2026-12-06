from getpass import getpass
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database import SessionLocal
from db_models import User as UserModel
from security import hash_password


def create_admin():
    db = SessionLocal()

    try:
        email = input("Enter admin email: ").strip()

        existing_user = db.scalar(
            select(UserModel).where(
                UserModel.email == email
            )
        )

        if existing_user:
            print("An account with this email already exists.")
            return

        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm admin password: ")

        if password != confirm_password:
            print("Passwords do not match.")
            return

        if len(password) < 8:
            print("Password must be at least 8 characters long.")
            return

        admin_user = UserModel(
            email=email,
            hashed_password=hash_password(password),
            role="admin"
        )

        try:
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)

            print(f"Admin account created successfully. User ID: {admin_user.id}")

        except IntegrityError:
            db.rollback()
            print("Unable to create admin due to a database constraint violation.")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()