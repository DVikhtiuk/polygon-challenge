from app.core.settings import settings
from app.api import main_router
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI

import uvicorn

app = FastAPI(title="Content API", description="API for polygon challenge")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(main_router)


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app", host=settings.app_host, port=settings.app_port, reload=True
    )
