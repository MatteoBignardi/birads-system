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
        "/chunks/search",
        operation_id="retrieveChunks",
        status_code=200,
        response_model=schemas.ChunkSearchResponse,
    )
    async def retrieveChunks(payload: schemas.ChunkSearchRequest):
        return await invoke(app, "retrieveChunks", payload)

    @app.get(
        "/health",
        operation_id="healthCheck",
        status_code=200,
        response_model=HealthResponse,
    )
    async def healthCheck():
        return await check_health(app)

