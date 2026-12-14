# HomeKeep

HomeKeep is a Vue 3 single-page app written in TypeScript, backed by a Python FastAPI service.

## Run locally

With Docker Desktop (or Docker Engine with Compose) running, start both services from this directory:

```sh
docker compose up --build
```

`docker-compose up --build` also works if you use the standalone command.

- Web app: <http://localhost:5173>
- Interactive API docs: <http://localhost:5173/api/docs>
- API health endpoint: <http://localhost:5173/api/health>

The home screen shows the API connection status and, when available, the API version in the top-right corner. Only the frontend publishes a host port. Vite forwards browser requests under `/api` to FastAPI on the Compose network, so the frontend can use relative URLs instead of configuring CORS. This setup is for local development.

Keep `--build` after changing source or dependencies so Compose uses the updated images. Run `docker compose down` to stop and remove the containers.

The frontend includes [Quasar](https://quasar.dev/) through its [Vite plugin](https://quasar.dev/start/vite-plugin), so you can use components like `<q-btn>` directly in Vue templates. Account screens use Quasar forms, inputs, buttons, and status banners; maintenance screens still use native controls. Keep using the existing Vite commands; Quasar CLI is not required.

## Accounts and profiles

Vue Router serves the landing page at `/`, sign-in at `/login`, and sign-up at `/signup`. Signing in with your email and password or creating an account opens the maintenance dashboard at `/app/home`. Select **Account** from the app menu to see your login email, edit your display name, or sign out at `/app/account`. The dashboard and account page both send you to sign-in if you don't have a valid session. To create an account, enter an email address, a display name, and a password of at least 12 characters.

When hosting the built frontend outside Vite, serve `index.html` for client-side routes so direct links and refreshes work. Continue routing `/api` requests to FastAPI.

Sign-up and login return a signed JWT. The browser keeps it in local storage across browser restarts and sends it as `Authorization: Bearer <token>`. Tokens expire after seven days, and signing out revokes the current token on the server.

SQLite stores accounts, maintenance items and logs, session records, and the signing key generated on first startup. Compose keeps the database in the `homekeep-data` volume across rebuilds and restarts; `docker compose down -v` removes the volume and deletes the accounts. When running FastAPI outside Compose, the database defaults to `backend/homekeep.sqlite3`; use `HOMEKEEP_DB_PATH` to choose another file. Keep the database and its backups private.

The Compose setup is for local development. Before exposing this app publicly, serve the frontend and API on the same HTTPS origin, configure rate limits for sign-up and login, and add email verification and account recovery. Scripts running on the site's origin can read local storage, so protect against cross-site scripting and avoid untrusted scripts.

## Maintenance items

Add an item with a category, description, and frequency. Category and frequency offer suggestions (such as House and Monthly), but you can enter your own labels. Frequency is descriptive; it does not schedule reminders or calculate due dates.

Open **View history** on an item to record, edit, or delete completions. Each log has a description and a completion date and time, displayed in your local timezone. The server sets the read-only creation and update times for both items and logs. Deleting an item also deletes its logs.

The SQLite tables are created on startup alongside existing account data. The `/api/maintenance-items` collection and its per-item log routes require a bearer token and only allow access to the signed-in user's own records.

## Test the API

From `backend`, in a Python virtual environment:

```sh
python -m pip install -r requirements-test.txt
python -m unittest -v
```

When starting the backend directly from `backend`, use `python -m uvicorn app.main:app`.

## PWA

Add PWA features when there is a concrete installability or offline use case, so the service worker's caching behavior can be designed around it.

