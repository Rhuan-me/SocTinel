from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(
    title="SOCtinel API",
    description="API de Assistente Inteligente de Resposta a Incidentes e Conscientização",
    version="0.3.0",
)

app.include_router(router, prefix="/api/v1", tags=["SOCtinel"])