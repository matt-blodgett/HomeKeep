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

## Database and PWA

There is no database yet. SQLite is a good starting point for a single FastAPI service: no third container is needed, and a named Docker volume can keep the database file across container rebuilds. Revisit PostgreSQL if the app needs multiple backend replicas or more concurrent writes.

Add PWA features when there is a concrete installability or offline use case, so the service worker's caching behavior can be designed around it.

