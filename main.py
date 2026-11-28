from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import logging
import os
import socket
import time
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.orm import Session

from auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from database import Base, SessionLocal, check_db_connection, engine, get_db
from models import Student

load_dotenv()

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
APP_ENV = os.getenv("APP_ENV", "development")

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("student-api")


def seed_initial_students() -> None:
    """Insert starter students when the database is initially empty."""
    db = SessionLocal()
    try:
        if db.query(Student).count() == 0:
            starter_records = [
                Student(
                    name="Aarav Sharma",
                    email="aarav@upes.ac.in",
                    branch="CSE",
                    year=3,
                    hashed_password=get_password_hash("StarterPass123!"),
                    role="student",
                ),
                Student(
                    name="Diya Verma",
                    email="diya@upes.ac.in",
                    branch="Backend Engineering",
                    year=3,
                    hashed_password=get_password_hash("StarterPass123!"),
                    role="student",
                ),
            ]
            db.add_all(starter_records)
            db.commit()
            logger.info("Seeded %d starter student records", len(starter_records))
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database schema and starter rows at startup."""
    Base.metadata.create_all(bind=engine)
    seed_initial_students()
    logger.info("Student Management API started in env=%s", APP_ENV)
    yield
    logger.info("Student Management API shutting down")


app = FastAPI(
    title="DockerAPI — Student Management Service",
    description=(
        "Containerized FastAPI Student Management API with JWT authentication, "
        "SQLAlchemy persistence, structured request logging, and health monitoring."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Emit structured latency and status logs for every HTTP request."""
    start = time.perf_counter()
    try:
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "method=%s path=%s status=%s duration_ms=%.2f",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.exception(
            "method=%s path=%s status=500 duration_ms=%.2f",
            request.method,
            request.url.path,
            duration_ms,
        )
        raise


class StudentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    branch: str = Field(..., min_length=2, max_length=100)
    year: int = Field(default=3, ge=1, le=5)
    password: str = Field(..., min_length=6, max_length=128)


class StudentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    branch: Optional[str] = Field(default=None, min_length=2, max_length=100)
    year: Optional[int] = Field(default=None, ge=1, le=5)


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    branch: str
    year: int
    role: str
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in_minutes: int


@app.get("/")
def root():
    """Return service metadata and available endpoint paths."""
    return {
        "application": "Student Management API",
        "repository": "DockerAPI",
        "framework": "FastAPI",
        "status": "running",
        "version": "1.0.0",
        "environment": APP_ENV,
        "instance": socket.gethostname(),
        "endpoints": {
            "health": "GET /health",
            "register": "POST /register",
            "login": "POST /login",
            "me": "GET /me",
            "protected": "GET /protected",
            "students_list": "GET /students",
            "students_create": "POST /students",
            "students_get": "GET /students/{student_id}",
            "students_update": "PUT /students/{student_id}",
            "students_delete": "DELETE /students/{student_id}",
            "docs": "GET /docs",
        },
    }


@app.get("/health")
def health():
    """Liveness and database readiness probe for Docker and load balancers."""
    db_ok = check_db_connection()
    if not db_ok:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "unhealthy", "database": "disconnected"},
        )
    return {
        "status": "healthy",
        "database": "connected",
        "instance": socket.gethostname(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _create_student_record(payload: StudentCreate, db: Session) -> Student:
    existing = db.query(Student).filter(Student.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A student with this email is already registered",
        )

    student = Student(
        name=payload.name.strip(),
        email=payload.email.lower(),
        branch=payload.branch.strip(),
        year=payload.year,
        hashed_password=get_password_hash(payload.password),
        role="student",
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@app.post("/register", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def register_student(payload: StudentCreate, db: Session = Depends(get_db)):
    """Register a new student account with a bcrypt-hashed password."""
    return _create_student_record(payload, db)


@app.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    """Create a new student account (alias for /register)."""
    return _create_student_record(payload, db)


@app.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a student by email and password and issue a JWT token."""
    user = db.query(Student).filter(Student.email == payload.email.lower()).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": user.role},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in_minutes": ACCESS_TOKEN_EXPIRE_MINUTES,
    }


@app.get("/me", response_model=StudentOut)
def read_current_student(current_user: Student = Depends(get_current_user)):
    """Return the profile of the currently authenticated student."""
    return current_user


@app.get("/protected")
def protected_route(current_user: Student = Depends(get_current_user)):
    """Sample JWT-protected endpoint confirming token verification."""
    return {
        "message": f"Hello, {current_user.name}!",
        "user_id": current_user.id,
        "role": current_user.role,
    }


@app.get("/students", response_model=List[StudentOut])
def list_students(
    branch: Optional[str] = Query(default=None, description="Filter by branch"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """List registered students with optional branch filtering and pagination."""
    query = db.query(Student)
    if branch:
        query = query.filter(Student.branch.ilike(f"%{branch.strip()}%"))
    return query.order_by(Student.id.asc()).offset(offset).limit(limit).all()


@app.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: Session = Depends(get_db)):
    """Fetch a single student record by numeric ID."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )
    return student


@app.put("/students/{student_id}", response_model=StudentOut)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Update student metadata; allowed for the account owner or an admin."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )

    if current_user.id != student.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own student record",
        )

    if payload.name is not None:
        student.name = payload.name.strip()
    if payload.branch is not None:
        student.branch = payload.branch.strip()
    if payload.year is not None:
        student.year = payload.year

    db.commit()
    db.refresh(student)
    return student


@app.delete("/students/{student_id}")
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Delete a student account; allowed for the account owner or an admin."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )

    if current_user.id != student.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own student account",
        )

    db.delete(student)
    db.commit()
    return {"message": "Student deleted successfully", "deleted_id": student_id}
