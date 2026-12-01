# Requirements Files Guide

This project uses multiple requirements files for different scenarios. Choose the right one for your use case.

## Quick Start

### For Local Development
```bash
pip install -r requirements-dev.txt
```
This includes everything: core dependencies, testing tools, linting, formatting, and development utilities.

### For Production Deployment
```bash
pip install -r requirements-prod.txt
```
This includes core dependencies plus production server (Gunicorn), monitoring, and security tools.

### For Core Dependencies Only
```bash
pip install -r requirements.txt
```
This is the minimal set needed to run the application.

---

## Requirements Files Overview

### `requirements.txt` (Core)
**Purpose:** Minimal dependencies to run the RAG application

**Includes:**
- FastAPI & Uvicorn (web framework)
- Docling (PDF processing)
- LanceDB (vector database)
- Sentence Transformers (embeddings & reranking)
- Transformers & Qwen (LLM)
- PyTorch with CUDA 13 support
- PyArrow & Pandas (data processing)

**Use when:**
- Running locally with `uvicorn app.main:app --reload`
- Creating custom Docker images
- Minimal installation needed

---

### `requirements-dev.txt` (Development)
**Purpose:** Complete development environment with testing, linting, and documentation tools

**Includes everything in `requirements.txt` plus:**
- pytest (testing framework)
- pytest-asyncio (async testing)
- pytest-cov (code coverage)
- black (code formatter)
- ruff (fast linter)
- mypy (type checker)
- pylint (code analysis)
- python-dotenv (environment management)
- ipython, jupyter (interactive tools)
- mkdocs (documentation)

**Use when:**
- Local development
- Running tests
- Code formatting & linting
- Contributing to the project
- Creating/updating documentation

---

### `requirements-prod.txt` (Production)
**Purpose:** Production-ready deployment with server, monitoring, and security

**Includes everything in `requirements.txt` plus:**
- gunicorn (production WSGI server)
- uvloop (fast event loop)
- python-json-logger (structured logging)
- prometheus-client (metrics/monitoring)
- python-dotenv (secure configuration)
- cryptography (security utilities)
- redis (optional caching)
- aiofiles (async file I/O)

**Use when:**
- Deploying to production
- Using Docker containers
- Setting up monitoring/metrics
- Using Gunicorn as the app server
- Behind a reverse proxy (nginx, Apache)

---

## Environment-Specific Setup

### Local Development
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .\.venv\Scripts\Activate.ps1

# Install development dependencies
pip install -r requirements-dev.txt

# Run with auto-reload
uvicorn app.main:app --reload
```

### Production Deployment
```bash
# Create production virtual environment
python -m venv /opt/rag-app/.venv
source /opt/rag-app/.venv/bin/activate

# Install production dependencies
pip install -r requirements-prod.txt

# Run with Gunicorn
gunicorn app.main:app --workers 4 --bind 0.0.0.0:8000
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["gunicorn", "app.main:app", "--bind", "0.0.0.0:8000"]
```

---

## GPU/CUDA Setup

### CUDA 13 (Included by default)
The `requirements.txt` automatically installs PyTorch with CUDA 13.0 support:
```bash
pip install -r requirements.txt
```

### CPU-Only Installation
To use CPU instead of GPU:
1. Edit `requirements.txt`
2. Change `torch==2.14.0+cu130` to `torch>=2.0.0`
3. Remove the `--extra-index-url` line
4. Install: `pip install -r requirements.txt`

### Custom CUDA Version
To use a different CUDA version (e.g., CUDA 12.1):
```bash
pip install torch==2.14.0 torchvision==0.29.0 --index-url https://download.pytorch.org/whl/cu121
```

---

## Dependency Details

### Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| **fastapi** | >=0.104.0 | Web framework |
| **uvicorn** | >=0.24.0 | ASGI server |
| **pydantic** | >=2.0.0 | Data validation |
| **docling** | >=2.0.0 | PDF processing |
| **lancedb** | >=0.3.0 | Vector database |
| **sentence-transformers** | >=2.2.0 | Embeddings (BGE-M3) & Reranker |
| **transformers** | >=4.51.0 | Qwen LLM |
| **torch** | 2.14.0+cu130 | PyTorch with CUDA 13 |

### Optional Dependencies

**Production:**
- `gunicorn>=21.2.0` - Production server instead of Uvicorn
- `python-json-logger>=2.0.0` - Structured JSON logging
- `prometheus-client>=0.19.0` - Metrics for monitoring

**Development:**
- `pytest>=7.4.0` - Unit testing
- `black>=23.12.0` - Code formatting
- `ruff>=0.1.8` - Linting
- `mypy>=1.7.0` - Type checking

---

## Troubleshooting

### "No CUDA device found"
Your system either doesn't have NVIDIA GPU or CUDA drivers aren't installed. The application will run on CPU automatically.

### "CUDA out of memory"
Adjust quantization in `app/config.py`:
```python
QWEN_QUANTIZATION = "4bit"  # Reduce memory usage
```

### "Torch+CUDA installation failed on Windows"
Ensure you have:
1. Visual C++ Build Tools installed
2. NVIDIA GPU drivers updated
3. Run pip in an admin terminal

### "Module not found" errors
Ensure you've activated the virtual environment and installed the correct requirements:
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### Download model files
On first run, Hugging Face models are downloaded (~2-3 GB):
- BGE-M3 embedding model (~1.3 GB)
- Qwen LLM (~2-3 GB depending on quantization)

This happens automatically via `sentence_transformers` and `transformers`.

---

## Version Pinning Strategy

- **Core packages:** Specific versions (e.g., `torch==2.14.0+cu130`) for reproducibility
- **Secondary packages:** Minimum versions (e.g., `fastapi>=0.104.0`) for security updates
- **Development packages:** Flexible versions for compatibility with newest features

To freeze exact versions after installation:
```bash
pip freeze > requirements-locked.txt
```

---

## For More Information

- **Installation Issues:** See [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md)
- **Architecture Details:** See [ARCHITECTURE_DIAGRAMS.md](ARCHITECTURE_DIAGRAMS.md)
- **Configuration Options:** See [app/config.py](app/config.py)
- **Quick Start:** See [QUICK_TEST_COMMANDS.md](QUICK_TEST_COMMANDS.md)
