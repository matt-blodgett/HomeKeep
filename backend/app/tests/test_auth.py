import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time
from unittest import TestCase
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient
from httpx2 import Response

from app.routers import auth
from app.routers.auth import SESSION_SECONDS
from app.main import app

API_PATH_AUTH = "/api/auth"
PASSWORD = "example-test-password"
ACCOUNT = {"email": "Owner@example.com", "password": PASSWORD, "display_name": "Owner"}

class AccountTests(TestCase):
    def setUp(self) -> None:
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {
            "HOMEKEEP_DB_PATH": str(Path(directory) / "test.sqlite3"),
        }))

    def bearer_headers(self, response: Response) -> dict[str, str]:
        self.assertEqual(response.headers["cache-control"], "no-store")
        result = response.json()
        self.assertEqual(result["token_type"], "bearer")
        return {"Authorization": f"Bearer {result['access_token']}"}

    def test_account_and_profile_persist_across_app_restart(self) -> None:
        with TestClient(app, base_url="https://testserver") as client:
            response = client.post(f"{API_PATH_AUTH}/signup", json=ACCOUNT)
            self.assertEqual(response.status_code, 201)
            headers = self.bearer_headers(response)
            claims = jwt.decode(
                response.json()["access_token"],
                app.state.auth_config.signing_key,
                algorithms=["HS256"],
                audience="homekeep-api",
                issuer="homekeep",
            )
            self.assertEqual(claims["exp"] - claims["iat"], SESSION_SECONDS)

            response = client.patch(f"{API_PATH_AUTH}/profile", json={"display_name": "  Household  "}, headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"email": ACCOUNT["email"], "display_name": "Household"})
            self.assertEqual(response.headers["cache-control"], "no-store")

        with TestClient(app, base_url="https://testserver") as client:
            response = client.get(f"{API_PATH_AUTH}/profile", headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["display_name"], "Household")
            duplicate = client.post(f"{API_PATH_AUTH}/signup", json={**ACCOUNT, "email": "owner@example.com"})
            self.assertEqual(duplicate.status_code, 409)
            wrong_password = client.post(f"{API_PATH_AUTH}/login", json={**ACCOUNT, "password": "wrong"})
            self.assertEqual(wrong_password.status_code, 401)
            self.assertEqual(client.get(f"{API_PATH_AUTH}/profile").status_code, 401)

            response = client.post(f"{API_PATH_AUTH}/login", json={"email": "owner@example.com", "password": PASSWORD})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.get(f"{API_PATH_AUTH}/profile", headers=self.bearer_headers(response)).json(), {
                "email": ACCOUNT["email"],
                "display_name": "Household",
            })

    def test_profile_requires_bearer_token_and_logout_revokes_it(self) -> None:
        with TestClient(app, base_url="https://testserver") as client:
            response = client.get(f"{API_PATH_AUTH}/profile")
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.headers["www-authenticate"], "Bearer")
            self.assertEqual(client.patch(f"{API_PATH_AUTH}/profile", json={"display_name": "New"}).status_code, 401)
            self.assertEqual(client.post(f"{API_PATH_AUTH}/logout").status_code, 401)

            response = client.post(f"{API_PATH_AUTH}/signup", json=ACCOUNT)
            self.assertEqual(response.status_code, 201)
            headers = self.bearer_headers(response)
            self.assertEqual(client.get(f"{API_PATH_AUTH}/profile", headers=headers).status_code, 200)
            self.assertEqual(client.post(f"{API_PATH_AUTH}/logout", headers=headers).status_code, 204)
            replay = client.get(f"{API_PATH_AUTH}/profile", headers=headers)
            self.assertEqual(replay.status_code, 401)

    def test_expired_and_invalid_tokens_are_rejected(self) -> None:
        with TestClient(app, base_url="https://testserver") as client:
            with patch.object(auth, "time", return_value=int(time()) - SESSION_SECONDS):
                response = client.post(f"{API_PATH_AUTH}/signup", json=ACCOUNT)
            self.assertEqual(response.status_code, 201)
            expired = client.get(f"{API_PATH_AUTH}/profile", headers=self.bearer_headers(response))
            self.assertEqual(expired.status_code, 401)
            invalid = client.get(f"{API_PATH_AUTH}/profile", headers={"Authorization": "Bearer not-a-jwt"})
            self.assertEqual(invalid.status_code, 401)

    def test_validation_does_not_echo_password(self) -> None:
        with TestClient(app, base_url="https://testserver") as client:
            response = client.post(f"{API_PATH_AUTH}/signup", json={**ACCOUNT, "display_name": "   "})
            self.assertEqual(response.status_code, 422)
            self.assertNotIn(PASSWORD, response.text)
            response = client.post(f"{API_PATH_AUTH}/signup", json={**ACCOUNT, "password": "too-short"})
            self.assertEqual(response.status_code, 422)
            self.assertNotIn("too-short", response.text)
            self.assertEqual(client.get(f"{API_PATH_AUTH}/profile").status_code, 401)
