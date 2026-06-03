# Docker Deployment Guide for HELPDESK.AI

This guide covers multi-stage Docker deployment for HELPDESK.AI backend, optimized for production use.

## Overview

The HELPDESK.AI backend uses a **multi-stage Docker build** to minimize image size and optimize build times:

1. **base-deps**: System dependencies (cached layer)
2. **python-deps**: Python virtual environment (cached layer)
3. **production**: Final runtime image (minimal size)
4. **development**: Optional development environment

## Quick Start

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- At least 4GB RAM (8GB recommended for ML models)

### Development Environment

```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f backend

# Stop services
docker compose down
```

### Production Environment

```bash
# Create .env file with your configuration
cp .env.example .env
# Edit .env with your Supabase URL, API keys, etc.

# Start production stack
docker compose -f docker-compose.production.yml up -d

# View logs
docker compose -f docker-compose.production.yml logs -f backend

# Stop services
docker compose -f docker-compose.production.yml down
```

## Multi-Stage Build Details

### Stage 1: Base Dependencies

Installs system-level dependencies required for building Python packages:
- Build tools (gcc, g++, make)
- Runtime libraries (libgomp1, libgl1, libglib2.0-0)
- Utilities (curl)

This stage is cached and reused across builds unless system dependencies change.

### Stage 2: Python Dependencies

Creates a Python virtual environment and installs all Python packages:
- Heavy ML dependencies (PyTorch, sentence-transformers) installed first
- FastAPI and web framework installed second
- Remaining dependencies from requirements.txt

This layering strategy optimizes Docker cache utilization:
- ML dependencies rarely change → cached across builds
- Application code changes frequently → rebuilt each time

### Stage 3: Production

Minimal runtime image containing only:
- Python runtime (no build tools)
- Virtual environment from Stage 2
- Application code
- Runtime libraries

**Image size optimization:**
- Base image: `python:3.11-slim` (~120MB)
- Final image: ~2.5GB (including ML models)
- Without ML models: ~800MB

### Stage 4: Development (Optional)

Extended image with development tools:
- pytest, pytest-asyncio, pytest-cov
- black, ruff, mypy
- Additional debugging utilities

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-key

# AI/ML Configuration
GEMINI_API_KEY=your-gemini-api-key
SENTENCE_TRANSFORMER_MODEL_PATH=/app/backend/models/sentence-transformer

# Redis Configuration
REDIS_URL=redis://redis:6379/0

# Security
TICKET_ENCRYPTION_KEY=your-32-character-encryption-key
METRICS_TOKEN=your-metrics-token
METRICS_ALLOWED_IPS=127.0.0.1,10.0.0.0/8

# Rate Limiting
RATE_LIMIT_AI=10/minute
RATE_LIMIT_AUTH=5/minute

# CORS
ALLOWED_ORIGINS=https://helpdeskaiv1.vercel.app,https://your-domain.com

# Webhook Integrations (optional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
TEAMS_WEBHOOK_URL=https://outlook.office.com/webhook/...
```

### Docker Compose Profiles

The production compose file supports profiles for optional services:

```bash
# Start with Redis GUI
docker compose -f docker-compose.production.yml --profile tools up -d

# Access Redis GUI at http://localhost:8081
```

## Build Optimization

### Layer Caching Strategy

The Dockerfile is structured to maximize cache hits:

1. **System dependencies** (rarely change) → cached
2. **ML dependencies** (rarely change) → cached
3. **Web framework** (occasionally change) → cached
4. **Application code** (frequently change) → rebuilt

### Build Arguments

Customize builds with arguments:

```bash
# Use different Python version
docker build --build-arg PYTHON_VERSION=3.10 -t helpdesk-ai:py310 .

# Build for development
docker build --build-arg APP_ENV=development --target development -t helpdesk-ai:dev .
```

### BuildKit Cache Mounts

For faster builds, enable BuildKit:

```bash
# Enable BuildKit
export DOCKER_BUILDKIT=1

# Build with cache mounts
docker build -t helpdesk-ai:latest .
```

## Resource Management

### Memory Limits

The production compose file sets resource limits:

```yaml
deploy:
  resources:
    limits:
      memory: 4G
      cpus: "2.0"
    reservations:
      memory: 2G
      cpus: "1.0"
```

Adjust these based on your deployment environment:
- **Small deployment** (single tenant): 2GB RAM, 1 CPU
- **Medium deployment** (multi-tenant): 4GB RAM, 2 CPUs
- **Large deployment** (high traffic): 8GB RAM, 4 CPUs

### Volume Management

Persistent volumes store:
- `model_cache`: ML models and embeddings
- `ticket_data`: Ticket history and case data
- `app_logs`: Application logs
- `redis_data`: Redis persistence

Backup volumes regularly:

```bash
# Backup ticket data
docker run --rm -v helpdesk_ticket_data:/data -v $(pwd):/backup alpine \
  tar czf /backup/ticket_data_backup.tar.gz /data

# Restore ticket data
docker run --rm -v helpdesk_ticket_data:/data -v $(pwd):/backup alpine \
  tar xzf /backup/ticket_data_backup.tar.gz -C /
```

## Health Checks

### Backend Health

The backend includes a comprehensive health check:

```bash
# Check health endpoint
curl http://localhost:7860/health

# Check readiness (all services loaded)
curl http://localhost:7860/ready
```

Docker health check configuration:

```yaml
healthcheck:
  test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:7860/health')"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 180s  # Allow time for ML model loading
```

### Redis Health

```bash
# Check Redis connectivity
docker exec helpdesk_redis_prod redis-cli ping
```

## Monitoring

### Logs

```bash
# View all logs
docker compose -f docker-compose.production.yml logs

# View specific service
docker compose -f docker-compose.production.yml logs backend

# Follow logs in real-time
docker compose -f docker-compose.production.yml logs -f backend

# View logs with timestamps
docker compose -f docker-compose.production.yml logs -f -t backend
```

### Metrics

Enable Prometheus metrics:

```bash
# Set metrics token in .env
METRICS_TOKEN=your-secure-token

# Access metrics endpoint
curl -H "Authorization: Bearer your-secure-token" http://localhost:7860/metrics
```

### Resource Usage

```bash
# View container stats
docker stats helpdesk_backend_prod helpdesk_redis_prod

# View specific container
docker stats helpdesk_backend_prod
```

## Troubleshooting

### Common Issues

#### 1. Model Loading Timeout

**Symptom:** Health check fails during startup

**Solution:** Increase `start_period` in health check:

```yaml
healthcheck:
  start_period: 300s  # Increase to 5 minutes
```

#### 2. Out of Memory

**Symptom:** Container killed with OOM error

**Solution:** Increase memory limit:

```yaml
deploy:
  resources:
    limits:
      memory: 8G
```

#### 3. Redis Connection Failed

**Symptom:** Backend logs show Redis connection errors

**Solution:** Check Redis health and network:

```bash
# Check Redis status
docker exec helpdesk_redis_prod redis-cli ping

# Check network connectivity
docker exec helpdesk_backend_prod ping redis
```

#### 4. Permission Denied

**Symptom:** Application cannot write to volumes

**Solution:** Fix volume permissions:

```bash
# Fix permissions
docker exec helpdesk_backend_prod chown -R helpdesk:helpdesk /app
```

### Debugging

```bash
# Enter container shell
docker exec -it helpdesk_backend_prod /bin/bash

# View application logs inside container
docker exec helpdesk_backend_prod tail -f /app/logs/app.log

# Check Python environment
docker exec helpdesk_backend_prod python -c "import sys; print(sys.path)"
```

## Security Considerations

### Non-Root User

The production image runs as a non-root user (`helpdesk`):

```dockerfile
RUN groupadd -r helpdesk && useradd -r -g helpdesk -d /app -s /sbin/nologin helpdesk
USER helpdesk
```

### Secrets Management

**Never commit secrets to version control.** Use:

1. **Environment variables** (for development)
2. **Docker secrets** (for production)
3. **External secret managers** (Vault, AWS Secrets Manager)

Example with Docker secrets:

```yaml
services:
  backend:
    secrets:
      - supabase_key
      - gemini_key

secrets:
  supabase_key:
    file: ./secrets/supabase_key.txt
  gemini_key:
    file: ./secrets/gemini_key.txt
```

### Network Security

- Backend only exposes port 7860
- Redis not exposed to host in production
- Use reverse proxy (nginx, Traefik) for HTTPS termination

## CI/CD Integration

### GitHub Actions

```yaml
name: Build and Push Docker Image

on:
  push:
    branches: [main, gssoc]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Login to Container Registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          file: ./Dockerfile.multi-stage
          target: production
          push: true
          tags: |
            ghcr.io/${{ github.repository }}:latest
            ghcr.io/${{ github.repository }}:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
```

## Performance Tuning

### Uvicorn Workers

Adjust worker count based on CPU cores:

```yaml
command: ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "4"]
```

**Guidelines:**
- 1 CPU: 1-2 workers
- 2 CPUs: 2-4 workers
- 4 CPUs: 4-8 workers

### Redis Optimization

```yaml
command: >
  redis-server
  --maxmemory 1gb
  --maxmemory-policy allkeys-lru
  --save 60 1
  --appendonly yes
```

## Scaling

### Horizontal Scaling

Use a load balancer to distribute traffic:

```yaml
services:
  backend:
    deploy:
      replicas: 3
```

### Vertical Scaling

Increase resources for single instance:

```yaml
deploy:
  resources:
    limits:
      memory: 8G
      cpus: "4.0"
```

## Maintenance

### Updating Images

```bash
# Pull latest image
docker compose -f docker-compose.production.yml pull

# Recreate containers
docker compose -f docker-compose.production.yml up -d

# Remove old images
docker image prune -f
```

### Database Migrations

```bash
# Run migrations inside container
docker exec helpdesk_backend_prod python -m backend.migrations.run
```

### Backup Strategy

```bash
# Backup all volumes
for vol in ticket_data model_cache redis_data; do
  docker run --rm -v helpdesk_${vol}:/data -v $(pwd)/backup:/backup alpine \
    tar czf /backup/${vol}_$(date +%Y%m%d).tar.gz /data
done
```

## Additional Resources

- [Docker Best Practices](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/docker/)
- [HELPDESK.AI Documentation](https://helpdeskaiv1.vercel.app/docs)

## Support

For issues or questions:
- GitHub Issues: https://github.com/ritesh-1918/HELPDESK.AI/issues
- Documentation: https://helpdeskaiv1.vercel.app/docs
