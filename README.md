# URL Shortener Service

A FastAPI-based URL shortener with PostgreSQL, designed for learning Kubernetes deployment concepts.

## Features

- Create short URLs from long URLs
- Redirect short URLs to original destinations
- Track click/visit statistics
- Health check endpoint

## Tech Stack

- **Backend**: FastAPI (Python 3.10+)
- **Database**: PostgreSQL
- **Deployment**: Docker, Kubernetes (Helm)
- **Package Manager**: uv

## Project Structure

```
k8_playground/
|-- app/
|   |-- main.py        # FastAPI application entrypoint
|   |-- api/           # API routes
|   |-- models/        # SQLAlchemy models
|   |-- schemas/       # Pydantic schemas
|   |-- crud/          # Database operations
|   +-- core/          # Config, database setup
|-- helm/              # Helm charts (coming soon)
|-- Dockerfile
|-- docker-compose.yml
|-- Makefile
+-- pyproject.toml
```

## Getting Started

### Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) package manager
- Docker and Docker Compose (for containerized development)

### Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd k8_playground
   ```

2. Install dependencies:
   ```bash
   make dev
   ```

### Running Locally

#### With Docker Compose (recommended)

Start the app and PostgreSQL:
```bash
make up
```

View logs:
```bash
make logs
```

Stop services:
```bash
make down
```

#### Without Docker

Requires a PostgreSQL instance. Set the `DATABASE_URL` environment variable:
```bash
export DATABASE_URL=postgresql://user:password@localhost:5432/urlshortener
make run
```

### API Usage

Once running, the API is available at `http://localhost:8000`.

**Create a short URL:**
```bash
curl -X POST http://localhost:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/very/long/url"}'
```

Response:
```json
{
  "short_code": "abc123",
  "short_url": "http://localhost:8000/abc123"
}
```

**Redirect to original URL:**
```bash
curl -L http://localhost:8000/abc123
```

**Get URL statistics:**
```bash
curl http://localhost:8000/stats/abc123
```

Response:
```json
{
  "short_code": "abc123",
  "original_url": "https://example.com/very/long/url",
  "created_at": "2025-01-15T10:30:00Z",
  "click_count": 5
}
```

**Health check:**
```bash
curl http://localhost:8000/health
```

## Development

### Available Make Commands

| Command         | Description                        |
|-----------------|------------------------------------|
| `make help`     | Show all available commands        |
| `make dev`      | Install all dependencies           |
| `make install`  | Install production dependencies    |
| `make run`      | Run app locally with hot reload    |
| `make lint`     | Run ruff linter                    |
| `make format`   | Format code with ruff              |
| `make check`    | Run all checks (lint + format)     |
| `make build`    | Build Docker image                 |
| `make up`       | Start docker-compose services      |
| `make down`     | Stop docker-compose services       |
| `make logs`     | Show docker-compose logs           |
| `make clean`    | Clean up volumes and cache         |

### Environment Variables

| Variable       | Description                     | Default                                            |
|----------------|---------------------------------|----------------------------------------------------|
| `DATABASE_URL` | PostgreSQL connection string    | `postgresql://postgres:postgres@localhost:5432/urlshortener` |
| `SECRET_KEY`   | Application secret key          | `dev-secret-key-change-in-production`              |
| `ENVIRONMENT`  | Environment (dev/staging/prod)  | `dev`                                              |

## API Endpoints

| Method | Endpoint              | Description                |
|--------|-----------------------|----------------------------|
| POST   | `/shorten`            | Create a short URL         |
| GET    | `/{short_code}`       | Redirect to original URL   |
| GET    | `/stats/{short_code}` | Get click statistics       |
| GET    | `/health`             | Health check               |

## License

MIT
# kubernetes-example
