"""FastAPI application entry point."""

import logging

from dotenv import load_dotenv
from fastapi import FastAPI

from presentation.api import router


load_dotenv()

logging.basicConfig(level=logging.INFO)


app = FastAPI(
    title="Company Research Agent",
)

app.include_router(router)