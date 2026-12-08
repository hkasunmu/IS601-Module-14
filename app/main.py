
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.calculations import router as calculations_router
from app.users import router as users_router, get_engine
from app.jwt_routes import router as jwt_router


app = FastAPI(
    title="IS601 Module 14: BREAD Calculator API",
    description="Secure calculator with complete BREAD functionality",
    version="1.0.0",
)

app.include_router(users_router)
app.include_router(calculations_router)
app.include_router(jwt_router)

BASE_DIR = Path(__file__).resolve().parent


@app.get("/")
def home():
    return {
        "message": "IS601 Module 14 API is running",
        "docs": "/docs",
        "register": "/register.html",
        "login": "/login.html",
        "dashboard": "/dashboard.html",
    }


@app.get("/health")
def health():
    try:
        with Session(get_engine()) as session:
            session.execute(text("SELECT 1"))

        return {
            "app": "running",
            "database": "connected",
        }

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc


@app.get("/register.html")
def register_page():
    return FileResponse(BASE_DIR / "register.html")


@app.get("/login.html")
def login_page():
    return FileResponse(BASE_DIR / "login.html")


@app.get("/dashboard.html")
def dashboard_page():
    return FileResponse(BASE_DIR / "dashboard.html")
