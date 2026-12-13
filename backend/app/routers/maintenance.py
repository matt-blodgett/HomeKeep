from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Annotated

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import AwareDatetime, BaseModel, ConfigDict, StringConstraints, field_validator

from app.routers.auth import Auth, AuthConfig, BearerToken, get_current_user
from app.dependencies import no_store, require_json
from app.database import db


SQL_NOW = "strftime('%Y-%m-%dT%H:%M:%fZ', 'now')"
ITEM_FIELDS = "id, category, description, frequency, created_at, updated_at"
LOG_FIELDS = "id, item_id, description, completed_at, created_at, updated_at"
OWNED_ITEM = "SELECT id FROM maintenance_items WHERE id = ? AND user_id = ?"

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
RecordId = Annotated[int, Path(ge=1, le=2**63 - 1)]


class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Label
    description: Description
    frequency: Label


class LogInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: Description
    completed_at: AwareDatetime

    @field_validator("completed_at")
    @classmethod
    def normalize_completion(cls, value: datetime) -> datetime:
        try:
            return value.astimezone(UTC)
        except OverflowError as error:
            raise ValueError("Completion time is outside the supported date range.") from error


class MaintenanceItem(ItemInput):
    id: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


class MaintenanceLog(LogInput):
    id: int
    item_id: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


def initialize_maintenance() -> None:
    with db.connect() as connection:
        connection.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS maintenance_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                frequency TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT ({SQL_NOW}),
                updated_at TEXT NOT NULL DEFAULT ({SQL_NOW})
            );
            CREATE INDEX IF NOT EXISTS maintenance_items_by_user ON maintenance_items (user_id, id);
            CREATE TABLE IF NOT EXISTS maintenance_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES maintenance_items(id) ON DELETE CASCADE,
                description TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT ({SQL_NOW}),
                updated_at TEXT NOT NULL DEFAULT ({SQL_NOW})
            );
            CREATE INDEX IF NOT EXISTS maintenance_logs_by_item
                ON maintenance_logs (item_id, completed_at DESC, id DESC);
            """
        )


@contextmanager
def owner_connection(auth: AuthConfig, token: str) -> Generator[tuple[sqlite3.Connection, int], None, None]:
    with db.connect() as connection:
        user = get_current_user(connection, token, auth.signing_key)
        yield connection, user["id"]


def require_item(row: sqlite3.Row | None) -> sqlite3.Row:
    if row is None:
        raise HTTPException(status_code=404, detail="Maintenance item not found.")
    return row


def require_log(row: sqlite3.Row | None) -> sqlite3.Row:
    if row is None:
        raise HTTPException(status_code=404, detail="Maintenance log not found.")
    return row


def completion_timestamp(log: LogInput) -> str:
    return log.completed_at.isoformat(timespec="microseconds")


router = APIRouter(
    prefix="/api/maintenance-items", tags=["maintenance"], dependencies=[Depends(no_store)],
)


@router.get("")
def list_items(auth: Auth, token: BearerToken) -> list[MaintenanceItem]:
    with owner_connection(auth, token) as (connection, user_id):
        rows = connection.execute(
            f"SELECT {ITEM_FIELDS} FROM maintenance_items WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return [MaintenanceItem.model_validate(dict(row)) for row in rows]


@router.post("", status_code=201, dependencies=[Depends(require_json)])
def create_item(item: ItemInput, auth: Auth, token: BearerToken) -> MaintenanceItem:
    with owner_connection(auth, token) as (connection, user_id):
        row = connection.execute(
            f"""
            INSERT INTO maintenance_items (user_id, category, description, frequency)
            VALUES (?, ?, ?, ?) RETURNING {ITEM_FIELDS}
            """,
            (user_id, item.category, item.description, item.frequency),
        ).fetchone()
        return MaintenanceItem.model_validate(dict(row))


@router.put("/{item_id}", dependencies=[Depends(require_json)])
def update_item(item_id: RecordId, item: ItemInput, auth: Auth, token: BearerToken) -> MaintenanceItem:
    with owner_connection(auth, token) as (connection, user_id):
        row = connection.execute(
            f"""
            UPDATE maintenance_items
            SET category = ?, description = ?, frequency = ?, updated_at = {SQL_NOW}
            WHERE id = ? AND user_id = ? RETURNING {ITEM_FIELDS}
            """,
            (item.category, item.description, item.frequency, item_id, user_id),
        ).fetchone()
        return MaintenanceItem.model_validate(dict(require_item(row)))


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: RecordId, auth: Auth, token: BearerToken) -> None:
    with owner_connection(auth, token) as (connection, user_id):
        require_item(connection.execute(
            "DELETE FROM maintenance_items WHERE id = ? AND user_id = ? RETURNING id",
            (item_id, user_id),
        ).fetchone())


@router.get("/{item_id}/logs")
def list_logs(item_id: RecordId, auth: Auth, token: BearerToken) -> list[MaintenanceLog]:
    with owner_connection(auth, token) as (connection, user_id):
        rows = connection.execute(
            """
            SELECT logs.*
            FROM maintenance_items AS items
            LEFT JOIN maintenance_logs AS logs ON logs.item_id = items.id
            WHERE items.id = ? AND items.user_id = ?
            ORDER BY logs.completed_at DESC, logs.id DESC
            """,
            (item_id, user_id),
        ).fetchall()
        require_item(rows[0] if rows else None)
        return [MaintenanceLog.model_validate(dict(row)) for row in rows if row["id"] is not None]


@router.post("/{item_id}/logs", status_code=201, dependencies=[Depends(require_json)])
def create_log(item_id: RecordId, log: LogInput, auth: Auth, token: BearerToken) -> MaintenanceLog:
    with owner_connection(auth, token) as (connection, user_id):
        row = connection.execute(
            f"""
            INSERT INTO maintenance_logs (description, completed_at, item_id)
            SELECT ?, ?, owned.id FROM ({OWNED_ITEM}) AS owned RETURNING {LOG_FIELDS}
            """,
            (log.description, completion_timestamp(log), item_id, user_id),
        ).fetchone()
        return MaintenanceLog.model_validate(dict(require_item(row)))


@router.put("/{item_id}/logs/{log_id}", dependencies=[Depends(require_json)])
def update_log(
    item_id: RecordId, log_id: RecordId, log: LogInput, auth: Auth, token: BearerToken,
) -> MaintenanceLog:
    with owner_connection(auth, token) as (connection, user_id):
        row = connection.execute(
            f"""
            UPDATE maintenance_logs
            SET description = ?, completed_at = ?, updated_at = {SQL_NOW}
            WHERE id = ? AND item_id IN ({OWNED_ITEM}) RETURNING {LOG_FIELDS}
            """,
            (log.description, completion_timestamp(log), log_id, item_id, user_id),
        ).fetchone()
        return MaintenanceLog.model_validate(dict(require_log(row)))


@router.delete("/{item_id}/logs/{log_id}", status_code=204)
def delete_log(item_id: RecordId, log_id: RecordId, auth: Auth, token: BearerToken) -> None:
    with owner_connection(auth, token) as (connection, user_id):
        require_log(connection.execute(
            f"DELETE FROM maintenance_logs WHERE id = ? AND item_id IN ({OWNED_ITEM}) RETURNING id",
            (log_id, item_id, user_id),
        ).fetchone())
