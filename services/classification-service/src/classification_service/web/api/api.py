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
        "/classifications",
        operation_id="classifyReport",
        status_code=200,
        response_model=schemas.ClassificationResponse,
    )
    async def classifyReport(
        payload: schemas.ClassificationRequest,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)] = None,
    ):
        await authorize(app, credentials, "Radiologo")
        return await invoke(app, "classifyReport", payload)

    @app.get(
        "/health",
        operation_id="healthCheck",
        status_code=200,
        response_model=HealthResponse,
    )
    async def healthCheck():
        return await check_health(app)

    @app.get(
        "/metrics",
        operation_id="getMetrics",
        status_code=200,
        response_class=PlainTextResponse,
    )
    async def getMetrics():
        return await get_metrics(app)

