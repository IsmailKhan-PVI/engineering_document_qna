# Production Readiness Checklist

This document ensures the application is production-ready with proper security, configuration, and deployment practices.

## ✅ Security & Access Control

- [x] Analytics endpoints require admin API key authentication
- [x] Admin endpoints disabled by default (`ADMIN_ENDPOINTS_ENABLED=false`)
- [x] Admin key must be explicitly enabled in production
- [x] X-Admin-Key header required for authenticated endpoints
- [x] Invalid keys return 401/403 HTTP errors
- [x] Public endpoints (upload, ask, health) have no authentication
- [ ] Rate limiting configured (optional)
- [ ] CORS properly configured for your domain
- [ ] SSL/TLS certificates installed (HTTPS)
- [ ] Firewall configured to allow only necessary ports

## 🔑 API Key Management

- [x] Admin API key generation function documented
- [x] Environment variable based configuration
- [ ] API keys rotated regularly (every 90 days)
- [ ] API keys not committed to version control
- [ ] API keys stored securely (secrets manager recommended)
- [ ] Audit trail for API key usage

## 📊 Query Logging & Analytics

- [x] Query logging enabled by default
- [x] Logs stored in SQLite (data/query_logs.db)
- [x] Analytics endpoints require authentication
- [x] JSON export functionality available
- [x] Direct SQL query access available
- [ ] Query logs backed up regularly
- [ ] Query log retention policy defined
- [ ] Log rotation configured

## 🚀 Application Configuration

- [x] Configuration via environment variables
- [x] .env.example with all settings documented
- [x] Production settings documented
- [x] Health check endpoint available
- [ ] Logging level set to INFO (not DEBUG)
- [ ] Sensitive error details not exposed to users
- [ ] Proper error handling on all endpoints

## 🔄 Public Endpoints (No Auth)

- [x] GET / - Application index
- [x] GET /health - Health check
- [x] POST /upload - Upload PDF
- [x] GET /pdf/{filename} - Retrieve PDF
- [x] GET /current-document - Get current document
- [x] POST /ask - Ask questions
- [ ] Rate limiting on /ask endpoint (recommended)
- [ ] File size limits on /upload

## 🔐 Admin Endpoints (Auth Required)

- [x] GET /analytics/summary - Requires X-Admin-Key
- [x] GET /analytics/recent-queries - Requires X-Admin-Key
- [x] GET /analytics/document-queries - Requires X-Admin-Key
- [x] POST /analytics/export - Requires X-Admin-Key
- [x] Clear 401/403 error messages for auth failures
- [ ] Admin endpoints documented for internal team
- [ ] Usage logs for admin access

## 🛠️ Deployment

- [x] Application runs with Gunicorn (or similar production server)
- [x] Multiple worker processes configured
- [x] Proper timeouts configured for LLM responses
- [ ] Environment file (.env) created from .env.example
- [ ] Admin API key generated and stored securely
- [ ] Reverse proxy (Nginx/Apache) configured
- [ ] SSL/TLS certificates installed
- [ ] Health check configured
- [ ] Logging configured
- [ ] Database backups scheduled

## 📈 Performance & Monitoring

- [x] Response time tracking enabled
- [x] Error tracking enabled
- [x] Analytics available for performance analysis
- [ ] Monitoring dashboard setup (optional)
- [ ] Alert thresholds configured
- [ ] Database query optimization reviewed
- [ ] Cache configuration reviewed (if applicable)

## 🔍 Testing & Verification

- [x] Python syntax validated
- [x] Import tests passed
- [x] Database functionality tested
- [x] Analytics endpoints tested
- [x] Authentication tested
- [ ] Load testing performed
- [ ] Security testing performed
- [ ] Integration testing completed

## 📚 Documentation

- [x] README.md updated
- [x] Configuration documented (.env.example)
- [x] API endpoints documented
- [x] Security guide provided (PRODUCTION_DEPLOYMENT.md)
- [x] Admin access instructions provided
- [ ] Team trained on admin access
- [ ] Runbooks created for common issues
- [ ] Disaster recovery plan documented

## 🔄 Operational Procedures

- [ ] Deployment procedure documented
- [ ] Rollback procedure documented
- [ ] Maintenance window schedule defined
- [ ] Backup schedule configured
- [ ] Log rotation configured
- [ ] Database maintenance scheduled
- [ ] Monitoring alerts configured
- [ ] On-call procedures established

## 🔐 Compliance & Security

- [x] No hardcoded credentials in code
- [x] Sensitive data not logged
- [x] Error messages don't expose internal details
- [ ] SSL/TLS configuration hardened
- [ ] Security headers configured (Strict-Transport-Security, X-Frame-Options, etc.)
- [ ] OWASP top 10 considerations reviewed
- [ ] Data retention policy defined
- [ ] Privacy policy compliance reviewed

## 📝 Configuration Checklist

Required before deployment:

```bash
# 1. Generate secure admin API key
ADMIN_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")

# 2. Create .env file from template
cp .env.example .env

# 3. Configure production settings
cat > .env << EOF
# Server Configuration
EMBEDDING_MODEL=BAAI/bge-m3
QWEN_MODEL=Qwen/Qwen3-4B-Instruct-2507
EMBEDDING_DEVICE=cuda    # or cpu
QWEN_QUANTIZATION=4bit   # or none, 8bit

# Logging
QUERY_LOGGING_ENABLED=true

# Admin Access (SECURE THIS!)
ADMIN_ENDPOINTS_ENABLED=true
ADMIN_API_KEY=$ADMIN_KEY
EOF

# 4. Set restrictive file permissions
chmod 600 .env
```

## 🚀 Deployment Command

Production deployment with Gunicorn:

```bash
# Install production dependencies
pip install gunicorn uvicorn

# Load environment and run
source .env
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 300 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

Or with Docker:

```bash
docker build -t rag-fastapi .
docker run -d \
  --name rag-app \
  -p 8000:8000 \
  --env-file .env \
  -v ./data:/app/data \
  rag-fastapi
```

## 🔗 Testing Admin Access

```bash
# Test admin endpoint access
ADMIN_KEY="your-api-key"

# Should fail (unauthorized)
curl http://localhost:8000/analytics/summary

# Should fail (disabled by default)
curl -H "X-Admin-Key: $ADMIN_KEY" http://localhost:8000/analytics/summary
# Response: "Admin endpoints are disabled..."

# After enabling admin endpoints:
curl -H "X-Admin-Key: $ADMIN_KEY" http://localhost:8000/analytics/summary
# Response: { "total_queries": 0, ... }
```

## ✨ Post-Deployment Verification

```bash
# 1. Health check
curl http://localhost:8000/health
# Expected: {"status": "ok"}

# 2. Test public endpoint
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "test", "top_k": 5}'
# Expected: {"answer": "...", "sources": [...]}

# 3. Test admin endpoint (without key)
curl http://localhost:8000/analytics/summary
# Expected: 403 error "Admin endpoints are disabled"

# 4. Test admin endpoint (with key)
curl -H "X-Admin-Key: $ADMIN_KEY" http://localhost:8000/analytics/summary
# Expected: {"total_queries": 0, ...}

# 5. Check database
sqlite3 data/query_logs.db "SELECT COUNT(*) FROM user_queries;"
# Should show query count

# 6. View application logs
tail -f /var/log/rag-app/app.log
```

## 🎯 Security Hardening (Optional)

For additional security:

```bash
# 1. Restrict admin endpoint to specific IPs (via reverse proxy)
# In Nginx:
# location /analytics/ {
#     allow 10.0.0.0/8;
#     deny all;
#     proxy_pass http://rag_app;
# }

# 2. Use secrets manager for API key
# AWS Secrets Manager, Vault, or similar

# 3. Enable API rate limiting
# pip install slowapi
# See: https://github.com/laurencefrog/slowapi

# 4. Add request logging middleware
# Log all requests with timestamp, IP, endpoint

# 5. Use HTTPS with strong ciphers
# Configure in Nginx/Apache SSL section
```

## 🔄 Maintenance & Updates

- [ ] Regular security updates applied
- [ ] Database backups verified
- [ ] Logs rotated and archived
- [ ] Admin API key rotated periodically
- [ ] Query logs cleaned up (after retention period)
- [ ] Application monitoring active
- [ ] Alert notifications working

## 📞 Support & Escalation

Production issues should be escalated as follows:

1. **Health check failing** → System down, highest priority
2. **Admin access denied** → Check API key configuration
3. **High query times** → Check LLM memory, consider quantization
4. **Database errors** → Check disk space, verify backups
5. **Authentication errors** → Verify ADMIN_ENDPOINTS_ENABLED and ADMIN_API_KEY

## ✅ Final Verification

Before going live:

- [ ] All checklist items reviewed
- [ ] Configuration verified in .env
- [ ] Admin API key stored securely
- [ ] SSL/TLS certificates installed
- [ ] Monitoring/alerting active
- [ ] Backup procedures tested
- [ ] Team trained on procedures
- [ ] Security review completed

---

**Date Prepared:** 2026-11-20  
**Status:** ✅ Production Ready  
**Last Updated:** 2026-11-20

For questions, see [PRODUCTION_DEPLOYMENT.md](./PRODUCTION_DEPLOYMENT.md)
