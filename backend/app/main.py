"""MeritSphere API: creates the app, CORS, error handling and registers every router."""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.core.config import get_settings
from app.routers import admin, auth, catalog, geo, health, me
from app.routers import engine as engine_router

settings = get_settings()

app = FastAPI(title="MeritSphere API", version="0.1.0",
              description="University admission advisor: eligibility, required marks, chance and recommendations.")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(DBAPIError)
async def database_error_handler(request: Request, exc: DBAPIError):
    """Turns database rule violations (duplicates, wrong cycle, formula weights not 100) into clear answers."""
    diag = getattr(exc.orig, "diag", None)
    message = getattr(diag, "message_primary", None) or str(exc.orig)
    constraint = getattr(diag, "constraint_name", None)
    status = 409 if isinstance(exc, IntegrityError) else 422
    return JSONResponse(status_code=status, content={"detail": message, "constraint": constraint})


app.include_router(health.router)                       # /, /health, /health/db
for router in (geo.router, catalog.router, engine_router.router, auth.router, me.router, admin.router):
    app.include_router(router, prefix=settings.api_prefix)
