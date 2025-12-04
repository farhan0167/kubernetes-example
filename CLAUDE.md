# URL Shortener Service

A FastAPI application with PostgreSQL database, deployed on Kubernetes using Helm charts. Built as a learning project for Kubernetes concepts.

## Project Overview

Simple URL shortener service that:
- Creates short URLs from long URLs
- Redirects short URLs to original destinations
- Tracks click/visit statistics

## Tech Stack

- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL
- **Deployment**: Kubernetes via Helm charts
- **Container**: Docker

## Project Structure

```
k8_playground/
├── app/                    # FastAPI application
│   ├── main.py            # Application entrypoint
│   ├── api/               # API routes
│   ├── models/            # SQLAlchemy models
│   ├── schemas/           # Pydantic schemas
│   ├── crud/              # Database operations
│   └── core/              # Config, dependencies
├── helm/                   # Helm charts
│   └── url-shortener/
├── Dockerfile
├── docker-compose.yml      # Local development
├── pyproject.toml
└── README.md
```

## Development Commands

```bash
# Run locally with uvicorn
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
uv run pytest

# Build Docker image
docker build -t url-shortener:latest .

# Local k8s deployment (after helm chart is ready)
helm install url-shortener ./helm/url-shortener
```

## API Endpoints

- `POST /shorten` - Create a short URL
- `GET /{short_code}` - Redirect to original URL
- `GET /stats/{short_code}` - Get click statistics
- `GET /health` - Health check endpoint

## Database Schema

**urls** table:
- `id`: Primary key
- `short_code`: Unique short identifier
- `original_url`: The destination URL
- `created_at`: Timestamp
- `click_count`: Number of redirects

## Kubernetes Learning Goals

1. **Deployments**: Scaling FastAPI pods horizontally
2. **Services**: Load balancing between pods
3. **ConfigMaps**: Application configuration
4. **Secrets**: Database credentials
5. **PersistentVolumeClaims**: PostgreSQL data persistence
6. **Ingress**: External traffic routing
7. **HPA**: Horizontal Pod Autoscaler based on load
8. **Helm**: Templating and managing K8s resources

## Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `SECRET_KEY`: Application secret for any signing needs
- `ENVIRONMENT`: dev/staging/prod

## Code Style

- Use type hints throughout
- Pydantic for validation
- Async database operations where beneficial
- Keep functions focused and small
