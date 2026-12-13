"""Database engine, session factory and the base class for all models."""
from sqlalchemy import Numeric, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

engine = create_engine(get_settings().sqlalchemy_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """All models inherit from this. Tables are created by db/schema_v2.sql, not by Python."""


def Num(precision: int, scale: int) -> Numeric:
    """NUMERIC column that returns plain floats (not Decimal), so JSON stays numeric."""
    return Numeric(precision, scale, asdecimal=False)


def get_db():
    """FastAPI dependency: one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
