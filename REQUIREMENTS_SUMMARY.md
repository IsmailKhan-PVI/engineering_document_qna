# Requirements Files Summary

## Overview

Comprehensive dependency management for the Engineering RAG FastAPI project with three purpose-built requirements files and a detailed guide.

---

## Files Created

### 1. **requirements.txt** (3.8 KB)
**Purpose:** Core dependencies - everything needed to run the RAG application

**Key Packages:**
- **Web Framework:** FastAPI, Uvicorn, Pydantic
- **Document Processing:** Docling, PyArrow, Pandas
- **Vector Search:** LanceDB, Sentence Transformers (BGE-M3)
- **LLM:** Transformers (Qwen), Accelerate, BitsAndBytes
- **GPU:** PyTorch 2.14.0 with CUDA 13.0 support

**When to use:**
```bash
pip install -r requirements.txt
```
- Running locally with `uvicorn app.main:app --reload`
- Creating Docker images
- Minimal installation

---

### 2. **requirements-dev.txt** (2.0 KB)
**Purpose:** Complete development environment with testing, linting, and documentation

**Adds to core requirements:**
- **Testing:** pytest, pytest-asyncio, pytest-cov
- **Formatting:** black, ruff, pylint, mypy
- **Development Tools:** ipython, jupyter, python-dotenv
- **Documentation:** mkdocs, mkdocs-material

**When to use:**
```bash
pip install -r requirements-dev.txt
```
- Local development
- Running tests
- Code quality checks
- Contributing to project

---

### 3. **requirements-prod.txt** (1.8 KB)
**Purpose:** Production deployment with server, monitoring, and security

**Adds to core requirements:**
- **Production Server:** Gunicorn, uvloop
- **Monitoring:** prometheus-client, python-json-logger
- **Security:** cryptography, python-dotenv
- **Performance:** redis (optional), aiofiles

**When to use:**
```bash
pip install -r requirements-prod.txt
```
- Production deployment
- Docker containers
- Gunicorn setup
- Behind reverse proxy
- Monitoring/metrics

---

### 4. **REQUIREMENTS_GUIDE.md** (6.6 KB)
**Purpose:** Comprehensive guide with setup instructions for all scenarios

**Covers:**
- Quick start for each environment
- Detailed dependency matrix
- Environment-specific setup (local, prod, Docker)
- GPU/CUDA configuration options
- Troubleshooting guide
- Version pinning strategy

---

## Quick Reference

| Scenario | Command |
|----------|---------|
| **Local Development** | `pip install -r requirements-dev.txt` |
| **Production Deployment** | `pip install -r requirements-prod.txt` |
| **Docker Container** | `pip install -r requirements.txt` |
| **Minimal Installation** | `pip install -r requirements.txt` |

---

## Dependency Structure

```
requirements.txt (core)
├── requirements-dev.txt (extends with dev tools)
└── requirements-prod.txt (extends with production tools)
```

All files use `-r requirements.txt` to avoid duplication and ensure consistency.

---

## Key Dependencies

### Web & Framework (8 packages)
- fastapi ≥0.104.0
- uvicorn[standard] ≥0.24.0
- python-multipart ≥0.0.6
- pydantic ≥2.0.0

### Data Processing (3 packages)
- pandas ≥2.0.0
- pyarrow ≥13.0.0
- lancedb ≥0.3.0

### Document Processing (1 package)
- docling ≥2.0.0

### ML/AI (4 packages)
- sentence-transformers ≥2.2.0
- transformers ≥4.51.0
- accelerate ≥0.24.0
- bitsandbytes ≥0.42.0

### GPU Support (2 packages)
- torch 2.14.0+cu130
- torchvision 0.29.0+cu130

**Total:** 18 core packages

---

## GPU Configuration

### Default: CUDA 13
Automatically installs PyTorch with CUDA 13.0 support:
```bash
pip install -r requirements.txt
```

### CPU-Only
Edit `requirements.txt`:
1. Change `torch==2.14.0+cu130` → `torch>=2.0.0`
2. Remove `--extra-index-url` line
3. Install: `pip install -r requirements.txt`

### Custom CUDA Version
```bash
pip install torch==2.14.0 torchvision==0.29.0 \
  --index-url https://download.pytorch.org/whl/cu121
```

---

## Installation Verification

After installation, verify everything works:

```bash
# Check Python version
python --version  # Should be 3.9+

# Verify core imports
python -c "
import fastapi
import lancedb
import docling
import sentence_transformers
import transformers
import torch
print('[OK] All core dependencies installed')
"

# Start the app
uvicorn app.main:app --reload
```

---

## Model Downloads

On first run, models are automatically downloaded (~2-3 GB):
- **BGE-M3 Embedding Model:** ~1.3 GB
- **Qwen LLM:** ~2-3 GB (varies with quantization)

This happens on first `/upload` or `/ask` request via Hugging Face's model hub.

---

## Production Deployment Checklist

- [ ] Use `requirements-prod.txt` for deployment
- [ ] Set environment variables in `.env` file
- [ ] Generate secure `ADMIN_API_KEY` for analytics endpoints
- [ ] Use Gunicorn with 4+ workers
- [ ] Place behind reverse proxy (nginx/Apache)
- [ ] Enable SSL/TLS
- [ ] Configure logging and monitoring
- [ ] Review [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md)
- [ ] Review [PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md)

---

## Troubleshooting

### "Module not found" error
```bash
# Verify virtual environment is activated
source .venv/bin/activate  # Linux/Mac
.\.venv\Scripts\Activate.ps1  # Windows

# Reinstall requirements
pip install -r requirements.txt
```

### CUDA/GPU issues
```bash
# Check GPU availability
python -c "import torch; print(torch.cuda.is_available())"

# If False, app will use CPU automatically
```

### Large file downloads during installation
PyTorch with CUDA is large (~2.5 GB). For CI/CD, consider:
- Pre-building Docker image with dependencies
- Using `torch` without CUDA for testing environments

### "pip install --extra-index-url" on Windows
Ensure pip is up to date:
```bash
python -m pip install --upgrade pip
```

---

## For More Information

- **Detailed Setup Guide:** See [REQUIREMENTS_GUIDE.md](REQUIREMENTS_GUIDE.md)
- **Production Deployment:** See [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md)
- **Quick Start:** See [QUICK_TEST_COMMANDS.md](QUICK_TEST_COMMANDS.md)
- **Environment Variables:** See [.env.example](.env.example)
- **Architecture:** See [ARCHITECTURE_DIAGRAMS.md](ARCHITECTURE_DIAGRAMS.md)

---

## Changes Made

✅ Updated `requirements.txt` with comprehensive documentation and versioning  
✅ Created `requirements-dev.txt` for development environment  
✅ Created `requirements-prod.txt` for production deployment  
✅ Created `REQUIREMENTS_GUIDE.md` with detailed setup instructions  
✅ All files follow best practices for Python dependency management  

**Status:** ✅ COMPLETE - Ready for development and production use
