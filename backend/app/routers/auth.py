import time
import hashlib
import secrets
from dataclasses import dataclass
from typing import Annotated, Literal

import sqlite3

import jwt
from jwt.exceptions import InvalidTokenError

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, StringConstraints
from pwdlib import PasswordHash

from app.dependencies import no_store, require_json
from app.database import db


API_PATH_AUTH = "/api/auth"
SESSION_SECONDS = 60 * 60 * 6  # 6 hours
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "homekeep"
JWT_AUDIENCE = "homekeep-api"
password_hasher = PasswordHash.recommended()
dummy_password_hash = password_hasher.hash(secrets.token_urlsafe(32))


DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Credentials(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Registration(Credentials):
    password: Annotated[str, StringConstraints(min_length=12, max_length=128)]
    display_name: DisplayName


class ProfileUpdate(BaseModel):
    display_name: DisplayName


class Profile(ProfileUpdate):
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


@dataclass(frozen=True)
class AuthConfig:
    signing_key: bytes


def initialize_auth() -> AuthConfig:
    with db.connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                email TEXT NOT NULL,
                email_key TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY NOT NULL,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS jwt_signing_key (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                secret BLOB NOT NULL
            );
            """
        )
        connection.execute(
            "INSERT INTO jwt_signing_key (id, secret) VALUES (1, ?) ON CONFLICT(id) DO NOTHING",
            (secrets.token_bytes(32),),
        )
        key = connection.execute("SELECT secret FROM jwt_signing_key WHERE id = 1").fetchone()
        if key is None:
            raise RuntimeError("Could not load the JWT signing key.")
    return AuthConfig(key["secret"])


def get_auth_config(request: Request) -> AuthConfig:
    return request.app.state.auth_config


def session_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(
    connection: sqlite3.Connection,
    user_id: int,
    signing_key: bytes,
    previous: HTTPAuthorizationCredentials | None,
) -> TokenResponse:
    now = int(time.time())
    expires_at = now + SESSION_SECONDS
    token = jwt.encode(
        {
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "sub": str(user_id),
            "iat": now,
            "exp": expires_at,
            "jti": secrets.token_urlsafe(32),
        },
        signing_key,
        algorithm=JWT_ALGORITHM,
    )
    connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    if previous:
        connection.execute("DELETE FROM sessions WHERE token_hash = ?", (session_digest(previous.credentials),))
    connection.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (session_digest(token), user_id, expires_at),
    )
    return TokenResponse(access_token=token)


def sign_in_required() -> HTTPException:
    return HTTPException(
        status_code=401, detail="Sign in to continue.", headers={"WWW-Authenticate": "Bearer"},
    )


def verify_token(token: str, signing_key: bytes) -> str:
    try:
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=[JWT_ALGORITHM],
            audience=JWT_AUDIENCE,
            issuer=JWT_ISSUER,
            options={"require": ["iss", "aud", "sub", "iat", "exp", "jti"]},
        )
    except InvalidTokenError as error:
        raise sign_in_required() from error
    return claims["sub"]


def get_current_user(
    connection: sqlite3.Connection,
    token: str,
    signing_key: bytes,
) -> sqlite3.Row:
    subject = verify_token(token, signing_key)
    user = connection.execute(
        """
        SELECT users.id, users.display_name, users.email
        FROM users JOIN sessions ON sessions.user_id = users.id
        WHERE users.id = ? AND sessions.token_hash = ? AND sessions.expires_at > ?
        """,
        (subject, session_digest(token), int(time.time())),
    ).fetchone()
    if user is None:
        raise sign_in_required()
    return user


OptionalBearer = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(HTTPBearer(auto_error=False, bearerFormat="JWT")),
]


def require_bearer(bearer: OptionalBearer) -> str:
    if bearer is None:
        raise sign_in_required()
    return bearer.credentials


Auth = Annotated[AuthConfig, Depends(get_auth_config)]
BearerToken = Annotated[str, Depends(require_bearer)]
router = APIRouter(prefix=API_PATH_AUTH, tags=["accounts"], dependencies=[Depends(no_store)])


@router.post(
    "/signup", status_code=201, dependencies=[Depends(require_json)], openapi_extra={"security": [{}]},
)
def signup(
    registration: Registration,
    auth: Auth,
    bearer: OptionalBearer,
) -> TokenResponse:
    email = registration.email
    password_hash = password_hasher.hash(registration.password)
    with db.connect() as connection:
        user = connection.execute(
            """
            INSERT INTO users (email, email_key, display_name, password_hash)
            VALUES
            (?, ?, ?, ?)
            ON CONFLICT(email_key) DO NOTHING RETURNING id
            """,
            (email, email.casefold(), registration.display_name, password_hash),
        ).fetchone()
        if user is None:
            raise HTTPException(status_code=409, detail="This email is already registered.")
        return create_session(connection, user["id"], auth.signing_key, bearer)


@router.post("/login", dependencies=[Depends(require_json)], openapi_extra={"security": [{}]})
def login(
    credentials: Credentials,
    auth: Auth,
    bearer: OptionalBearer,
) -> TokenResponse:
    with db.connect() as connection:
        user = connection.execute(
            "SELECT id, password_hash FROM users WHERE email_key = ?",
            (credentials.email.casefold(),),
        ).fetchone()
        password_hash = user["password_hash"] if user is not None else dummy_password_hash
        if not password_hasher.verify(credentials.password, password_hash) or user is None:
            raise HTTPException(status_code=401, detail="Email or password is incorrect.")
        return create_session(connection, user["id"], auth.signing_key, bearer)


@router.post("/logout", status_code=204)
def logout(auth: Auth, token: BearerToken) -> None:
    verify_token(token, auth.signing_key)
    with db.connect() as connection:
        connection.execute("DELETE FROM sessions WHERE token_hash = ?", (session_digest(token),))


@router.get("/profile")
def get_profile(auth: Auth, token: BearerToken) -> Profile:
    with db.connect() as connection:
        user = get_current_user(connection, token, auth.signing_key)
    return Profile(display_name=user["display_name"], email=user["email"])


@router.patch("/profile", dependencies=[Depends(require_json)])
def update_profile(profile: ProfileUpdate, auth: Auth, token: BearerToken) -> Profile:
    with db.connect() as connection:
        user = get_current_user(connection, token, auth.signing_key)
        connection.execute(
            "UPDATE users SET display_name = ? WHERE id = ?",
            (profile.display_name, user["id"]),
        )
    return Profile(display_name=profile.display_name, email=user["email"])
