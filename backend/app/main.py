from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.database import Base, engine, ensure_project_image_columns

# Import model modules to register tables in Base.metadata
from app.models import project, contact, skill 
from app.routers import projects, contact as contact_router, skills, cloudinary
from app.schemas.contact import ContactResponse

# Create database tables if they don't exist
try:
    Base.metadata.create_all(bind=engine)
    ensure_project_image_columns()
except SQLAlchemyError as exc:
    # Render should remain responsive while a database connection recovers.
    import logging
    logging.getLogger(__name__).exception(
        "Database initialization failed; the API will retry on requests.",
        exc_info=exc,
    )

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# Parse allowed origins cleanly from settings or fallback list
origins = [
    origin.strip()
    for origin in settings.ALLOWED_ORIGINS.split(",")
    if origin.strip()
] if hasattr(settings, "ALLOWED_ORIGINS") else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=settings.ALLOWED_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError,
):
    return JSONResponse(
        status_code=503,
        content={
            "success": False,
            "detail": "Database temporarily unavailable.",
        },
    )

# Include routers with explicit API V1 prefixes
app.include_router(projects.router, prefix=f"{settings.API_V1_STR}", tags=["Projects"])
app.include_router(contact_router.router, prefix=f"{settings.API_V1_STR}", tags=["Contact"])
# Keep the requested public endpoint while preserving the existing API-v1 route.
app.add_api_route(
    "/api/contact",
    contact_router.create_contact_message,
    methods=["POST"],
    response_model=ContactResponse,
    status_code=201,
    tags=["Contact"],
)
app.include_router(skills.router, prefix=f"{settings.API_V1_STR}", tags=["Skills"])
app.include_router(
    cloudinary.router,
    prefix=f"{settings.API_V1_STR}",
    tags=["Cloudinary"],
)

@app.get("/")
def root():
    return {"status": "online", "message": "API Server Operational"}


@app.get(f"{settings.API_V1_STR}/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database_status = "ok"
    except SQLAlchemyError:
        database_status = "unavailable"

    return {
        "status": "ok" if database_status == "ok" else "degraded",
        "database": database_status,
    }
