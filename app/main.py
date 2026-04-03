from __future__ import annotations

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.db import Base, SessionLocal, engine
from app.routers import auth_routes, dashboard, records, users
from app.services import seed_defaults


app = FastAPI(
    title="Finance Data Processing and Access Control Backend",
    version="1.0.0",
    description=(
        "A small backend for managing finance records, user roles, and dashboard analytics. "
        "Authentication is mocked using the X-User-Id header for local evaluation."
    ),
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "message": "Validation failed.",
            "errors": exc.errors(),
        },
    )


@app.get("/", tags=["Health"])
def health_check():
    return {
        "message": "Finance backend is running.",
        "docs": "/docs",
        "auth_hint": "Pass X-User-Id with a seeded user ID such as 1, 2, or 3.",
    }


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_defaults(db)
        db.commit()


app.include_router(auth_routes.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(records.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
