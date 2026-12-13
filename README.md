# HomeKeep

HomeKeep is a Vue 3 single-page app written in TypeScript, backed by a Python FastAPI service.

## Run locally

With Docker Desktop (or Docker Engine with Compose) running, start both services from this directory:

```sh
docker compose up
```

`docker-compose up` also works if you use the standalone command.

- Web app: <http://localhost:5173>
- Interactive API docs: <http://localhost:5173/api/docs>
- API health endpoint: <http://localhost:5173/api/health>

The home screen shows the API connection status and, when available, the API version in the top-right corner. Only the frontend publishes a host port. Vite forwards browser requests under `/api` to FastAPI on the Compose network, so the frontend can use relative URLs instead of configuring CORS. This setup is for local development.

After changing source or dependencies, run `docker compose up --build` to rebuild the images. Run `docker compose down` to stop and remove the containers.

## Accounts and profiles

From the home page, create an account with an email address, a display name, and a password of at least 12 characters. Creating an account or signing in takes you to `/app`, the placeholder dashboard. There you can see your email, update your display name, or sign out.

Sign-up and login return a signed JWT. The browser keeps it in local storage across browser restarts and sends it as `Authorization: Bearer <token>`. Tokens expire after seven days, and signing out revokes the current token on the server.

SQLite stores accounts, session records, and the signing key generated on first startup. Compose keeps the database in the `homekeep-data` volume across rebuilds and restarts; `docker compose down -v` removes the volume and deletes the accounts. When running FastAPI outside Compose, the database defaults to `backend/homekeep.sqlite3`; use `HOMEKEEP_DB_PATH` to choose another file. Keep the database and its backups private.

The Compose setup is for local development. Before exposing this app publicly, serve the frontend and API on the same HTTPS origin, configure rate limits for sign-up and login, and add email verification and account recovery. Scripts running on the site's origin can read local storage, so protect against cross-site scripting and avoid untrusted scripts.

### Test the account API

From `backend`, in a Python virtual environment:

```sh
python -m pip install -r requirements-test.txt
python -m unittest -v
```

## PWA

Add PWA features when there is a concrete installability or offline use case, so the service worker's caching behavior can be designed around it.

