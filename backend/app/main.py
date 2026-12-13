from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routers import auth
from app.routers import maintenance


APP_VERSION = "0.0.1"


async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.auth_config = auth.initialize_auth()
    maintenance.initialize_maintenance()
    yield


app = FastAPI(
    title="HomeKeep API",
    version=APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect",
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(maintenance.router)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
    # Validation errors must not echo input such as raw passwords.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": item["loc"],
                    "msg": item["msg"],
                    "type": item["type"]
                }
            for item in error.errors()
        ]},
    )


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse(status_code=200, content={"status": "ok"})


@app.get("/api/version")
def get_version() -> JSONResponse:
    return JSONResponse(status_code=200, content={"version": APP_VERSION})
