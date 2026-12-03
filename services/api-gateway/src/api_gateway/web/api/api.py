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
        "/api/v1/classifications",
        operation_id="classifyReport",
        status_code=200,
        response_model=schemas.ClassificationResponse,
    )
    async def classifyReport(
        payload: schemas.ClassificationRequest,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)] = None,
    ):
        await authorize(app, credentials, "Radiologo")
        return await invoke(app, "classifyReport", payload, credentials.credentials)

    @app.post(
        "/api/v1/answers",
        operation_id="answerQuestion",
        status_code=200,
        response_model=schemas.AnswerResponse,
    )
    async def answerQuestion(
        payload: schemas.AnswerRequest,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)] = None,
    ):
        await authorize(app, credentials, "Radiologo")
        return await invoke(app, "answerQuestion", payload, credentials.credentials)

    @app.get(
        "/api/v1/drift/results",
        operation_id="getDriftResults",
        status_code=200,
        response_model=schemas.DriftResultsResponse,
    )
    async def getDriftResults(start_time: Annotated[Timestamp | None, Query()] = None,
        end_time: Annotated[Timestamp | None, Query()] = None,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)] = None):
        await authorize(app, credentials, "ML Engineer")
        check_interval(start_time, end_time)
        return await invoke(app, "getDriftResults", start_time, end_time, credentials.credentials)

    @app.get(
        "/api/v1/drift/alerts",
        operation_id="getDriftAlerts",
        status_code=200,
        response_model=schemas.DriftAlertsResponse,
    )
    async def getDriftAlerts(start_time: Annotated[Timestamp | None, Query()] = None,
        end_time: Annotated[Timestamp | None, Query()] = None,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)] = None):
        await authorize(app, credentials, "ML Engineer")
        check_interval(start_time, end_time)
        return await invoke(app, "getDriftAlerts", start_time, end_time, credentials.credentials)

    @app.get(
        "/health",
        operation_id="healthCheck",
        status_code=200,
        response_model=HealthResponse,
    )
    async def healthCheck():
        return await check_health(app)

