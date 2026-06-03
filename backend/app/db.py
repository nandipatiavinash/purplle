from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.logger import logger

# SQLite specific argument connect_args={"check_same_thread": False} 
# is needed because SQLite only allows one thread to communicate with it by default,
# but FastAPI handles requests in multiple threads.
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

try:
    logger.info("Initializing database connection", extra={"database_url": settings.DATABASE_URL})
    engine = create_engine(
        settings.DATABASE_URL, 
        connect_args=connect_args,
        echo=False
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error("Failed to initialize database engine", exc_info=True)
    raise e

Base = declarative_base()

def get_db():
    """
    FastAPI dependency that yields a database session and closes it when the request is done.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
