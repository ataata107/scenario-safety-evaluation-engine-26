from fastapi import FastAPI

from app.config.settings import get_settings
from app.controllers.health_controller import router as health_router
from app.controllers.scenario_controller import router as scenario_router

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.include_router(health_router)
app.include_router(scenario_router)
