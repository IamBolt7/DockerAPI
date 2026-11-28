from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, String
from database import Base


class Student(Base):
    """SQLAlchemy model representing a registered student account."""

    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    branch = Column(String(100), nullable=False)
    year = Column(Integer, default=3, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), default="student", nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
