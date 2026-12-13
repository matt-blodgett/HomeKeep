import os
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.database import db
from app.main import app

ITEMS = "/api/maintenance-items"
ITEM = {"category": "Garden", "description": "Clean the shed", "frequency": "Every spring"}
LOG = {"description": "Swept the floor", "completed_at": "2026-05-01T11:30:00-04:00"}


class MaintenanceTests(TestCase):
    def setUp(self) -> None:
        directory = self.enterContext(TemporaryDirectory())
        self.database = Path(directory) / "test.sqlite3"
        self.enterContext(patch.dict(os.environ, {"HOMEKEEP_DB_PATH": str(self.database)}))

    def sign_up(self, client: TestClient, name: str) -> dict[str, str]:
        response = client.post("/api/auth/signup", json={
            "email": f"{name}@example.com", "password": "example-test-password", "display_name": name,
        })
        self.assertEqual(response.status_code, 201)
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def test_items_and_logs_persist_and_track_timestamps(self) -> None:
        with TestClient(app) as client:
            owner = self.sign_up(client, "owner")
            empty = client.get(ITEMS, headers=owner)
            self.assertEqual(empty.status_code, 200)
            self.assertEqual(empty.json(), [])
            self.assertEqual(empty.headers["cache-control"], "no-store")

            created = client.post(ITEMS, json={**ITEM, "description": "  Clean the shed  "}, headers=owner)
            self.assertEqual(created.status_code, 201)
            item = created.json()
            self.assertEqual(item, {
                **ITEM, "id": item["id"], "created_at": item["created_at"], "updated_at": item["created_at"],
            })
            item_path = f"{ITEMS}/{item['id']}"
            logs_path = f"{item_path}/logs"
            self.assertEqual(client.get(logs_path, headers=owner).json(), [])

            logged = client.post(logs_path, json=LOG, headers=owner)
            self.assertEqual(logged.status_code, 201)
            log = logged.json()
            self.assertEqual(log, {
                **LOG, "id": log["id"], "item_id": item["id"], "completed_at": "2026-05-01T15:30:00Z",
                "created_at": log["created_at"], "updated_at": log["created_at"],
            })
            earlier = client.post(logs_path, json={**LOG, "completed_at": "2026-04-30T09:00:00Z"}, headers=owner)
            self.assertEqual(earlier.status_code, 201)
            self.assertEqual(client.get(logs_path, headers=owner).json(), [log, earlier.json()])

            sleep(0.03)  # SQLite generates timestamps with millisecond precision.
            updated = client.put(item_path, json={**ITEM, "frequency": "Monthly"}, headers=owner)
            self.assertEqual(updated.status_code, 200)
            updated_log = client.put(
                f"{logs_path}/{log['id']}", headers=owner,
                json={"description": "Swept and mopped", "completed_at": "2026-04-15T11:30:00Z"},
            )
            self.assertEqual(updated_log.status_code, 200)
            self.assertEqual(updated.json()["frequency"], "Monthly")
            self.assertEqual(updated_log.json()["description"], "Swept and mopped")
            self.assertEqual(updated_log.json()["completed_at"], "2026-04-15T11:30:00Z")
            for before, after in [(item, updated.json()), (log, updated_log.json())]:
                self.assertEqual(before["created_at"], after["created_at"])
                self.assertGreater(
                    datetime.fromisoformat(after["updated_at"]), datetime.fromisoformat(before["updated_at"]),
                )

        with TestClient(app) as client:
            self.assertEqual(client.get(ITEMS, headers=owner).json(), [updated.json()])
            self.assertEqual(client.get(logs_path, headers=owner).json(), [earlier.json(), updated_log.json()])
            self.assertEqual(client.delete(f"{logs_path}/{log['id']}", headers=owner).status_code, 204)
            self.assertEqual(client.get(logs_path, headers=owner).json(), [earlier.json()])
            self.assertEqual(client.delete(item_path, headers=owner).status_code, 204)
            self.assertEqual(client.get(ITEMS, headers=owner).json(), [])
            self.assertEqual(client.get(logs_path, headers=owner).status_code, 404)
            with db.connect(self.database) as connection:
                self.assertIsNone(connection.execute("SELECT id FROM maintenance_logs").fetchone())

    def test_every_route_enforces_session_and_resource_ownership(self) -> None:
        with TestClient(app) as client:
            owner = self.sign_up(client, "owner")
            other = self.sign_up(client, "other")
            item = client.post(ITEMS, json=ITEM, headers=owner).json()
            item_path = f"{ITEMS}/{item['id']}"
            logs_path = f"{item_path}/logs"
            log = client.post(logs_path, json=LOG, headers=owner).json()
            log_path = f"{logs_path}/{log['id']}"
            other_item = client.post(ITEMS, json=ITEM, headers=other).json()
            self.assertEqual(client.get(ITEMS, headers=other).json(), [other_item])

            routes = [
                ("PUT", item_path, ITEM), ("DELETE", item_path, None),
                ("GET", logs_path, None), ("POST", logs_path, LOG),
                ("PUT", log_path, LOG), ("DELETE", log_path, None),
            ]
            for method, path, body in routes:
                with self.subTest(method=method, path=path):
                    self.assertEqual(client.request(method, path, json=body).status_code, 401)
                    self.assertEqual(client.request(method, path, json=body, headers=other).status_code, 404)

            mismatched_path = f"{ITEMS}/{other_item['id']}/logs/{log['id']}"
            self.assertEqual(client.put(mismatched_path, json=LOG, headers=other).status_code, 404)
            self.assertEqual(client.delete(mismatched_path, headers=other).status_code, 404)
            self.assertEqual(client.get(logs_path, headers=owner).json(), [log])
            self.assertEqual(client.get(ITEMS, headers=owner).json(), [item])
            self.assertEqual(client.get(ITEMS).status_code, 401)
            self.assertEqual(client.post(ITEMS, json=ITEM).status_code, 401)
            self.assertEqual(client.post("/api/auth/logout", headers=owner).status_code, 204)
            self.assertEqual(client.get(ITEMS, headers=owner).status_code, 401)

    def test_rejects_invalid_and_read_only_fields(self) -> None:
        with TestClient(app) as client:
            owner = self.sign_up(client, "owner")
            self.assertEqual(client.post(ITEMS, json={**ITEM, "category": " "}, headers=owner).status_code, 422)
            self.assertEqual(client.post(ITEMS, json={**ITEM, "user_id": 2}, headers=owner).status_code, 422)
            item = client.post(ITEMS, json=ITEM, headers=owner).json()
            item_path = f"{ITEMS}/{item['id']}"
            logs_path = f"{item_path}/logs"
            for field in ("created_at", "updated_at"):
                with self.subTest(field=field):
                    self.assertEqual(
                        client.put(item_path, json={**ITEM, field: LOG["completed_at"]}, headers=owner).status_code,
                        422,
                    )
                    self.assertEqual(
                        client.post(logs_path, json={**LOG, field: LOG["completed_at"]}, headers=owner).status_code,
                        422,
                    )
            self.assertEqual(
                client.post(logs_path, json={**LOG, "completed_at": "2026-05-01T11:30:00"}, headers=owner).status_code,
                422,
            )
            self.assertEqual(client.post(logs_path, json={**LOG, "item_id": 2}, headers=owner).status_code, 422)
            self.assertEqual(client.delete(f"{ITEMS}/{2**63}", headers=owner).status_code, 422)
