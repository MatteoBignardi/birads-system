from typing import Annotated
from fastapi import FastAPI, Query, Security
from fastapi.responses import PlainTextResponse
from fastapi.security import HTTPAuthorizationCredentials
from birads_common.runtime import (authorize, bearer, check_health, check_interval,
                                get_metrics, invoke)
from birads_common.validation import HealthResponse, Timestamp
from . import schemas


def register_routes(app: FastAPI):
    @app.post(
        "/responses",
        operation_id="generateResponse",
        status_code=200,
        response_model=schemas.GenerationResponse,
    )
    async def generateResponse(payload: schemas.GenerationRequest):
        return await invoke(app, "generateResponse", payload)

    @app.get(
        "/health",
        operation_id="healthCheck",
        status_code=200,
        response_model=HealthResponse,
    )
    async def healthCheck():
        return await check_health(app)

