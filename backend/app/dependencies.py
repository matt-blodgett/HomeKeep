from fastapi import Request, Response, HTTPException


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def require_json(request: Request) -> None:
    # Cross-origin forms cannot send JSON, and the API does not allow CORS.
    media_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if media_type != "application/json":
        raise HTTPException(status_code=415, detail="Expected application/json.")
