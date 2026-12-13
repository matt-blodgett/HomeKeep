# Run the backend server on port 9000 (without health checks)
docker compose -f docker-compose.yml -f compose.no-healthcheck.yml run --build --rm -p 127.0.0.1:9000:8000 backend
