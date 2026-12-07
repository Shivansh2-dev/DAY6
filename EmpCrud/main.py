import os
import secrets
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Numeric, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from fastapi.staticfiles import StaticFiles

load_dotenv()

database_url = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME", "employee_db"),
)
engine = create_engine(database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[str] = mapped_column(String(255), nullable=False)
    salary: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class EmployeeInput(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: str = Field(min_length=1, max_length=255)
    position: str = Field(min_length=1, max_length=255)
    salary: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class EmployeeOutput(EmployeeInput):
    model_config = ConfigDict(from_attributes=True)

    id: int


class UserInput(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=255)


def get_db():
    with SessionLocal() as session:
        yield session


def invalid_credentials():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Basic"},
    )


class BasicAuth(HTTPBasic):
    async def __call__(self, request: Request) -> HTTPBasicCredentials | None:
        try:
            return await super().__call__(request)
        except HTTPException as error:
            if error.status_code == status.HTTP_401_UNAUTHORIZED:
                raise invalid_credentials() from error
            raise


security = BasicAuth(auto_error=False)
Database = Annotated[Session, Depends(get_db)]


def authenticate(
    credentials: Annotated[HTTPBasicCredentials | None, Depends(security)], db: Database
):
    if credentials is None:
        raise invalid_credentials()

    user = db.scalar(select(User).where(User.username == credentials.username))
    if (
        user is None
        or not secrets.compare_digest(user.username.encode(), credentials.username.encode())
        or not secrets.compare_digest(user.password.encode(), credentials.password.encode())
    ):
        raise invalid_credentials()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()


app = FastAPI(title="Employee CRUD API", lifespan=lifespan)
auth = APIRouter(prefix="/auth", tags=["authentication"])
employees = APIRouter(prefix="/employees", tags=["employees"], dependencies=[Depends(authenticate)])


@auth.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(data: UserInput, db: Database):
    user = User(**data.model_dump())
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username is already registered") from error
    return {"username": user.username}


@auth.post("/login")
def login_user(credentials: Annotated[HTTPBasicCredentials | None, Depends(security)], db: Database):
    authenticate(credentials, db)
    return {"username": credentials.username}


def get_employee(employee_id: int, db: Session) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@employees.post("/", response_model=EmployeeOutput, status_code=status.HTTP_201_CREATED)
def create_employee(data: EmployeeInput, db: Database):
    employee = Employee(**data.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@employees.get("/", response_model=list[EmployeeOutput])
def list_employees(db: Database):
    return db.scalars(select(Employee).order_by(Employee.id)).all()


@employees.get("/{employee_id}", response_model=EmployeeOutput)
def read_employee(employee_id: int, db: Database):
    return get_employee(employee_id, db)


@employees.put("/{employee_id}", response_model=EmployeeOutput)
def update_employee(employee_id: int, data: EmployeeInput, db: Database):
    employee = get_employee(employee_id, db)
    for field, value in data.model_dump().items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return employee


@employees.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: int, db: Database):
    employee = get_employee(employee_id, db)
    db.delete(employee)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


app.include_router(employees)
app.include_router(auth)
app.mount("/", StaticFiles(directory="static", html=True), name="frontend")