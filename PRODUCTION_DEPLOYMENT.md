# Production Deployment Guide

This guide covers deploying the Engineering Document RAG FastAPI application to production with proper security and configuration.

## 🔒 Security Configuration

### 1. Enable Admin Endpoints

Admin endpoints (analytics) are **disabled by default** for security. To enable them in production:

```bash
# Generate a strong random API key
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Output example: "9L-5kX_8Qz9pM2vN7hJ3kL_qW6xY5aB1cD4eF8gH"

# Set in your environment
export ADMIN_ENDPOINTS_ENABLED=true
export ADMIN_API_KEY="your-generated-key-here"
```

Or in `.env` file:
```bash
ADMIN_ENDPOINTS_ENABLED=true
ADMIN_API_KEY=9L-5kX_8Qz9pM2vN7hJ3kL_qW6xY5aB1cD4eF8gH
```

### 2. Access Admin Endpoints

Once enabled, include the API key in requests:

```bash
# Using curl
curl -H "X-Admin-Key: your-api-key" \
  http://localhost:8000/analytics/summary

# Using Python
import requests
headers = {"X-Admin-Key": "your-api-key"}
response = requests.get("http://localhost:8000/analytics/summary", headers=headers)
```

### 3. Security Best Practices

✅ **DO:**
- Use HTTPS in production (not HTTP)
- Rotate API keys regularly
- Use strong, randomly generated keys (32+ chars)
- Store keys in environment variables, not in code
- Restrict who has access to the admin key
- Use CORS properly to restrict origins
- Enable SSL/TLS certificates

❌ **DON'T:**
- Use weak or predictable API keys
- Commit API keys to version control
- Expose the key in client-side code
- Use admin endpoints from untrusted networks
- Leave admin endpoints enabled if not needed

## 🚀 Deployment Steps

### Step 1: Prepare Environment

```bash
# Create production environment file
cp .env.example .env

# Generate secure admin key
ADMIN_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
echo "ADMIN_API_KEY=$ADMIN_KEY" >> .env

# Edit .env to configure
nano .env
```

### Step 2: Configure Settings

Required configuration:
```bash
# RAG Settings
EMBEDDING_MODEL=BAAI/bge-m3
QWEN_MODEL=Qwen/Qwen3-4B-Instruct-2507
EMBEDDING_DEVICE=cuda  # or cpu

# Logging & Analytics (enabled by default)
QUERY_LOGGING_ENABLED=true

# Admin Access (optional, default disabled)
ADMIN_ENDPOINTS_ENABLED=false
# ADMIN_API_KEY=your-key-here
```

### Step 3: Deploy with Gunicorn (Production Server)

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn (4 workers, production-ready)
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

### Step 4: Setup SSL/TLS (HTTPS)

```bash
# Using Let's Encrypt with Certbot
sudo certbot certonly --standalone -d your-domain.com

# Configure Nginx reverse proxy
# See: https://docs.gunicorn.org/en/stable/deploy.html
```

### Step 5: Monitor & Log

```bash
# Log queries
QUERY_LOGGING_ENABLED=true

# Check analytics (with valid admin key)
curl -H "X-Admin-Key: $ADMIN_KEY" \
  https://your-domain.com/analytics/summary
```

## 📊 Public Endpoints (No Auth)

These endpoints are accessible to all users:

- `GET /` - Application index/UI
- `GET /health` - Health check
- `POST /upload` - Upload PDF
- `GET /pdf/{filename}` - Retrieve uploaded PDF
- `GET /current-document` - Get current document
- `POST /ask` - Ask questions (main feature)

## 🔐 Admin Endpoints (Auth Required)

These endpoints require `X-Admin-Key` header:

- `GET /analytics/summary` - Query statistics
- `GET /analytics/recent-queries` - Recent queries
- `GET /analytics/document-queries` - By document
- `POST /analytics/export` - Export to JSON

## 🐳 Docker Deployment

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["gunicorn", "app.main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120"]
```

Build and run:

```bash
# Build image
docker build -t rag-fastapi .

# Run container
docker run -d \
  --name rag-app \
  -p 8000:8000 \
  -e ADMIN_ENDPOINTS_ENABLED=true \
  -e ADMIN_API_KEY="your-secure-key" \
  -e QUERY_LOGGING_ENABLED=true \
  -v ./data:/app/data \
  rag-fastapi
```

## 🔍 Health Checks

Monitor application health:

```bash
# Simple health check
curl http://localhost:8000/health

# In production (with retry logic)
curl -f http://localhost:8000/health || exit 1
```

Add to Docker health check:

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
```

## 📈 Performance Tuning

### Memory Configuration

```bash
# For GPU with VRAM < 10GB (uses quantization)
QWEN_QUANTIZATION=4bit  # 4-bit quantization (8-bit available)
EMBEDDING_DEVICE=cpu    # Keep embeddings on CPU

# For GPU with VRAM > 10GB (no quantization)
QWEN_QUANTIZATION=none
EMBEDDING_DEVICE=cuda   # Move embeddings to GPU if needed
```

### Worker Configuration

```bash
# Gunicorn workers (rule of thumb: 2 * CPU_cores + 1)
# For 4-core machine:
gunicorn app.main:app --workers 9

# Worker timeout (adjust based on your LLM response time)
gunicorn app.main:app --timeout 300  # 5 minutes for large models
```

## 🔐 Reverse Proxy (Nginx)

Setup Nginx for HTTPS and load balancing:

```nginx
upstream rag_app {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Proxy to Gunicorn
    location / {
        proxy_pass http://rag_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for LLM responses
        proxy_connect_timeout 60s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
}
```

## 🛠️ Systemd Service

Create `/etc/systemd/system/rag-fastapi.service`:

```ini
[Unit]
Description=Engineering Document RAG FastAPI Service
After=network.target

[Service]
Type=notify
User=appuser
WorkingDirectory=/opt/rag-fastapi
Environment="PATH=/opt/rag-fastapi/venv/bin"
EnvironmentFile=/opt/rag-fastapi/.env
ExecStart=/opt/rag-fastapi/venv/bin/gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 300
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable rag-fastapi
sudo systemctl start rag-fastapi
sudo systemctl status rag-fastapi
```

## 📊 Monitoring

### Application Logs

```bash
# View service logs
sudo journalctl -u rag-fastapi -f

# View query logs
sqlite3 data/query_logs.db "SELECT * FROM user_queries LIMIT 10;"
```

### Admin Monitoring (with auth)

```bash
#!/bin/bash
ADMIN_KEY="your-api-key"
DOMAIN="your-domain.com"

# Check stats
echo "Analytics Summary:"
curl -H "X-Admin-Key: $ADMIN_KEY" \
  https://$DOMAIN/analytics/summary | jq .

# Check recent queries
echo "Recent Queries:"
curl -H "X-Admin-Key: $ADMIN_KEY" \
  "https://$DOMAIN/analytics/recent-queries?limit=5" | jq .

# Check health
echo "Health Status:"
curl https://$DOMAIN/health | jq .
```

## 🚨 Troubleshooting

### Admin endpoints returning 401/403

```bash
# Verify admin is enabled
curl http://localhost:8000/analytics/summary
# Should return: "Admin endpoints are disabled..."

# Enable and provide key
curl -H "X-Admin-Key: your-key" http://localhost:8000/analytics/summary
```

### Admin key not set

```bash
# Error: "Admin API key not configured"
# Solution: Set ADMIN_API_KEY environment variable
export ADMIN_API_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
```

### High memory usage

```bash
# Use quantization for large models
QWEN_QUANTIZATION=4bit

# Keep embeddings on CPU
EMBEDDING_DEVICE=cpu

# Reduce Gunicorn workers
gunicorn app.main:app --workers 2
```

## 📋 Production Checklist

- [ ] SSL/TLS certificates installed (HTTPS)
- [ ] Admin API key generated and stored securely
- [ ] `ADMIN_ENDPOINTS_ENABLED=true` set
- [ ] Query logging enabled (`QUERY_LOGGING_ENABLED=true`)
- [ ] Gunicorn or similar production server configured
- [ ] Reverse proxy (Nginx/Apache) setup
- [ ] Database backups configured
- [ ] Monitoring/alerting setup
- [ ] Security headers configured
- [ ] Rate limiting considered
- [ ] Logs rotated and monitored
- [ ] CORS configured appropriately
- [ ] Health checks configured
- [ ] Firewall rules configured
- [ ] Admin access restricted to trusted IPs (optional)

## 🔗 Additional Resources

- FastAPI Production: https://fastapi.tiangolo.com/deployment/
- Gunicorn Configuration: https://docs.gunicorn.org/en/stable/settings.html
- Nginx Configuration: https://nginx.org/en/docs/
- Let's Encrypt SSL: https://letsencrypt.org/getting-started/

## 📞 Support

For deployment issues:
1. Check application logs: `journalctl -u rag-fastapi -f`
2. Verify environment variables: `env | grep ADMIN_`
3. Test health endpoint: `curl http://localhost:8000/health`
4. Check database: `sqlite3 data/query_logs.db ".tables"`
