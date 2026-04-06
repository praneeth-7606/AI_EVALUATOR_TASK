from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.evaluate import router as evaluate_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Workflow Evaluator",
        version="1.0.0",
        description="Deterministic pipeline for evaluating AI-assisted coding workflows.",
    )
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:3000",
            "http://127.0.0.1:3000"
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"]
    )
    
    app.include_router(evaluate_router)
    return app


app = create_app()

