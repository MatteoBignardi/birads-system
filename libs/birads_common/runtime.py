from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import ValidationError

from .validation import HTTPValidationError, HealthResponse

Handler = Callable[..., Awaitable[Any]]
Authorizer = Callable[[str, str], Awaitable[None]]
bearer = HTTPBearer(auto_error=False)

MESSAGES = {
    401: "Authentication required",
    403: "Forbidden",
    404: "Not found",
    405: "Method not allowed",
    500: "Internal server error",
    503: "Service unavailable",
    504: "Gateway timeout",
}


def validation_response(loc, code, msg):
    return HTTPValidationError(detail=[{"loc": loc, "type": code, "msg": msg}])


def new_app(contract_path: Path, handlers: Mapping[str, Handler] | None,
            authorizer: Authorizer | None) -> FastAPI:
    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    app = FastAPI(title=contract["info"]["title"], version=contract["info"]["version"])
    app.state.handlers = dict(handlers or {})
    app.state.authorizer = authorizer
    # Field names from the contract are safe; never echo unknown input keys/values.
    known = {"body", "query", "path", "header", "cookie", "start_time", "end_time"}
    for schema in contract["components"]["schemas"].values():
        known.update(schema.get("properties", {}).keys())

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        detail = []
        for error in exc.errors():
            loc = [x if isinstance(x, int) or x in known else "field"
                   for x in error.get("loc", ())]
            detail.append({"loc": loc, "type": error["type"],
                           "msg": "Missing required field" if error["type"] == "missing"
                           else "Invalid request value"})
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.exception_handler(ResponseValidationError)
    @app.exception_handler(ValidationError)
    async def invalid_response(request: Request, exc):
        return JSONResponse(status_code=500, content={"detail": MESSAGES[500]})

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        headers = {k: v for k, v in (exc.headers or {}).items()
                   if k.lower() in {"allow", "www-authenticate"}}
        if exc.status_code == 401:
            headers.setdefault("WWW-Authenticate", "Bearer")
        # Our interval validation is the sole explicit 422 in the routes.
        if exc.status_code == 422:
            return JSONResponse(status_code=422, content=validation_response(
                ["query", "end_time"], "value_error", "end_time must follow start_time"
            ).model_dump())
        return JSONResponse(status_code=exc.status_code, headers=headers,
                            content={"detail": MESSAGES.get(exc.status_code, "Request failed")})

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"detail": MESSAGES[500]})

    app.openapi = lambda: contract
    return app


async def invoke(app: FastAPI, operation_id: str, *args):
    handler = app.state.handlers.get(operation_id)
    if handler is None:
        raise HTTPException(status_code=503)
    return await handler(*args)


async def authorize(app: FastAPI, credentials: HTTPAuthorizationCredentials | None,
                    role: str):
    if credentials is None:
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"})
    if app.state.authorizer is None:
        raise HTTPException(status_code=503)
    await app.state.authorizer(credentials.credentials, role)


async def check_health(app: FastAPI) -> HealthResponse:
    handler = app.state.handlers.get("healthCheck")
    if handler is None or not await handler():
        raise HTTPException(status_code=500)
    return HealthResponse(status="ok")


async def get_metrics(app: FastAPI) -> str:
    handler = app.state.handlers.get("getMetrics")
    if handler is None:
        raise HTTPException(status_code=500)
    result = await handler()
    if not isinstance(result, str):
        raise HTTPException(status_code=500)
    return result


def check_interval(start_time, end_time):
    if start_time is not None and end_time is not None and start_time >= end_time:
        raise HTTPException(status_code=422)
