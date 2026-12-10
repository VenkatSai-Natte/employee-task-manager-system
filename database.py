import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

load_dotenv()

db_host = os.getenv("DB_HOST")
db_name = os.getenv("DB_NAME")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")

try:
    db_port = int(os.getenv("DB_PORT", "3306"))
except ValueError:
    raise ValueError("DB_PORT must be a valid integer")

if not all([db_host, db_name, db_user, db_password]):
    raise ValueError(
        "Database environment variables are missing"
    )

if not 1 <= db_port <= 65535:
    raise ValueError("DB_PORT must be between 1 and 65535")

database_url = URL.create(
    drivername="mysql+pymysql",
    username=db_user,
    password=db_password,
    host=db_host,
    port=db_port,
    database=db_name
)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=2
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()