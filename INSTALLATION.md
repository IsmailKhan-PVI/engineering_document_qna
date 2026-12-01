# Installation Guide

Quick setup instructions for the Engineering RAG FastAPI project.

## Prerequisites

- **Python:** 3.11 (matching the source Conda environment)
- **pip:** Latest version (run `python -m pip install --upgrade pip`)
- **Environment:** Conda or Python `venv`
- **GPU (Optional):** NVIDIA GPU and a driver compatible with CUDA 13

The pinned direct dependencies match the Windows `ragOnFastApi` Conda
environment. Pip resolves transitive dependencies separately. The included
PyTorch wheels target CUDA 13; CPU-only and other platforms may need different
PyTorch wheels.

## Quick Start (5 minutes)

### 1. Clone or Navigate to Project

```bash
cd engineering_rag_fastapi
```

### 2. Create Virtual Environment

**Linux/Mac:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

### 3. Install Dependencies

For **local development:**
```bash
pip install -r requirements-dev.txt
```

For **production deployment:**
```bash
pip install -r requirements-prod.txt
```

For **minimal setup (core only):**
```bash
pip install -r requirements.txt
```

### 4. Verify Installation

```bash
python verify_dependencies.py
```

This will check all dependencies and GPU status.

### 5. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings
```

### 6. Run the Application

```bash
uvicorn app.main:app --reload
```

Application will be available at:
- **UI:** http://localhost:8000
- **Swagger Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

---

## Installation by Scenario

### Local Development

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .\.venv\Scripts\Activate.ps1 on Windows

# Install development tools
pip install -r requirements-dev.txt

# Verify
python verify_dependencies.py

# Run with auto-reload
uvicorn app.main:app --reload
```

### Production Deployment

```bash
# Create virtual environment in production directory
python -m venv /opt/rag-app/.venv
source /opt/rag-app/.venv/bin/activate

# Install production dependencies
pip install -r requirements-prod.txt

# Generate admin API key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Configure .env
export ADMIN_ENDPOINTS_ENABLED=true
export ADMIN_API_KEY="<generated-key>"

# Run with Gunicorn
gunicorn app.main:app --workers 4 --bind 0.0.0.0:8000
```

### Docker Deployment

```bash
# Build image
docker build -t rag-app:latest .

# Run container
docker run -p 8000:8000 \
  -e ADMIN_ENDPOINTS_ENABLED=true \
  -e ADMIN_API_KEY="your-secret-key" \
  rag-app:latest
```

See [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md) for detailed Docker setup.

---

## GPU/CUDA Setup

### Automatic CUDA 13 (Default)

The default `requirements.txt` automatically installs PyTorch with CUDA 13.0:

```bash
pip install -r requirements.txt
```

Verify GPU is available:
```bash
python -c "import torch; print('GPU:', torch.cuda.is_available())"
```

### CPU-Only Installation

To use CPU instead of GPU:

1. **Edit requirements.txt:**
   - Change: `torch==2.14.0+cu130` → `torch>=2.0.0`
   - Remove: `--extra-index-url https://download.pytorch.org/whl/cu130`

2. **Install:**
   ```bash
   pip install -r requirements.txt
   ```

The app will automatically use CPU if GPU isn't available.

### Custom CUDA Version

For CUDA 12.1:
```bash
pip install torch==2.14.0 torchvision==0.29.0 \
  --index-url https://download.pytorch.org/whl/cu121
```

---

## Dependency Files Explained

| File | Use Case | Size |
|------|----------|------|
| `requirements.txt` | Core dependencies only | 3.8 KB |
| `requirements-dev.txt` | Development with testing/linting | 2.0 KB |
| `requirements-prod.txt` | Production with server/monitoring | 1.8 KB |

All include the same core packages; dev/prod add specialized tools.

---

## Verification Steps

### 1. Check Python Version
```bash
python --version
# Should show 3.9+
```

### 2. Verify Installation
```bash
python verify_dependencies.py
```

This comprehensive check will:
- ✅ Verify Python version
- ✅ Check all core dependencies
- ✅ Test CUDA/GPU availability
- ✅ Verify LanceDB works
- ✅ Test FastAPI setup
- ✅ Check app config loads

### 3. Test Import
```bash
python -c "
from app.main import app
from app.rag import RAGStore
from app.embeddings import embed_query
print('[OK] All imports successful')
"
```

### 4. Quick API Test
```bash
# Start the app in one terminal
uvicorn app.main:app --reload

# In another terminal, test health endpoint
curl http://localhost:8000/health
# Should return: {"status":"ok"}
```

---

## Troubleshooting

### "No module named 'fastapi'"

1. Check virtual environment is activated:
   ```bash
   which python  # or where python on Windows
   # Should show path inside .venv directory
   ```

2. Reinstall requirements:
   ```bash
   pip install -r requirements.txt
   ```

### "CUDA out of memory"

Reduce quantization in `.env`:
```bash
QWEN_QUANTIZATION=4bit
```

### "Module not found" on Windows

Ensure you're using Python from the virtual environment:
```powershell
# Check which Python
where python  # Should show .venv\Scripts\python.exe

# If not, activate it
.\.venv\Scripts\Activate.ps1
```

### Large initial download

On first run, models are downloaded (~2-3 GB):
- BGE-M3 embedding model (~1.3 GB)
- Qwen LLM (~2 GB)

This is automatic and happens on first API request. Can take 5-10 minutes.

### NVIDIA GPU drivers not found

```bash
# Check GPU availability
python -c "import torch; print(torch.cuda.is_available())"

# Should print True if GPU is available
# If False, app will use CPU (slower but functional)
```

Install CUDA 13 drivers from: https://developer.nvidia.com/cuda-downloads

---

## Common Commands

```bash
# Activate virtual environment
source .venv/bin/activate  # Linux/Mac
.\.venv\Scripts\Activate.ps1  # Windows PowerShell

# Install/update dependencies
pip install -r requirements.txt

# Check installed packages
pip list

# Verify installation
python verify_dependencies.py

# Start development server (with auto-reload)
uvicorn app.main:app --reload

# Start production server (Gunicorn)
gunicorn app.main:app --workers 4 --bind 0.0.0.0:8000

# Generate admin API key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Test API health
curl http://localhost:8000/health

# View API documentation
# Open browser to http://localhost:8000/docs
```

---

## Performance Tips

1. **Use CUDA GPU** if available - 10-20x faster than CPU
2. **Increase workers** in production: `--workers 8` for 8-core CPU
3. **Enable Gunicorn** for production: `uvicorn` is for development
4. **Use 4-bit quantization** if VRAM < 10 GB
5. **Place behind nginx** reverse proxy for caching and compression

---

## Next Steps

1. ✅ Install dependencies
2. ✅ Verify installation with `python verify_dependencies.py`
3. 📖 Read [REQUIREMENTS_GUIDE.md](REQUIREMENTS_GUIDE.md) for detailed info
4. 🚀 Start the app: `uvicorn app.main:app --reload`
5. 📚 View API docs: http://localhost:8000/docs
6. 🔐 For production: See [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md)

---

## Support Resources

- **Requirements Details:** [REQUIREMENTS_GUIDE.md](REQUIREMENTS_GUIDE.md)
- **Requirements Overview:** [REQUIREMENTS_SUMMARY.md](REQUIREMENTS_SUMMARY.md)
- **Production Deployment:** [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md)
- **Quick Test Commands:** [QUICK_TEST_COMMANDS.md](QUICK_TEST_COMMANDS.md)
- **Architecture:** [ARCHITECTURE_DIAGRAMS.md](ARCHITECTURE_DIAGRAMS.md)
