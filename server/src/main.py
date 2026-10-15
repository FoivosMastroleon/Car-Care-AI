from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from src.routes.auth import router as auth_router
from src.routes.vehicles import router as vehicles_router
from src.routes.maintenance_rules import router as maintenance_rules_router
from src.routes.maintenance_records import router as maintenance_records_router
from src.routes.maintenance_status import router as maintenance_status_router
from src.routes.expenses import router as expenses_router
from src.routes.reminders import router as reminders_router
from src.routes.admin import router as admin_router
from src.config import settings
from src.database import create_all_tables
from src.utils.app_error import AppError
from src.routes.assistant import router as assistant_router

app = FastAPI()
app.include_router(auth_router)
app.include_router(vehicles_router)
app.include_router(maintenance_rules_router)
app.include_router(maintenance_records_router)
app.include_router(maintenance_status_router)
app.include_router(expenses_router)
app.include_router(reminders_router)
app.include_router(admin_router)
app.include_router(assistant_router)



app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Retry-After"],
)

@app.exception_handler(AppError)
def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message}, headers=exc.headers)


@app.on_event("startup")
def on_startup():
    create_all_tables()

@app.get("/health")
def health():
    return {"status": "ok"}

    