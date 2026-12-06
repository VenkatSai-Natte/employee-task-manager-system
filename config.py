import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing from environment variables")

if ALGORITHM != "HS256":
    raise ValueError("ALGORITHM must be HS256")

if not ALGORITHM:
    raise ValueError("ALGORITHM is missing from environment variables")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )

except ValueError:
    raise ValueError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be a valid integer"
    )

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise ValueError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be greater than 0"
    )