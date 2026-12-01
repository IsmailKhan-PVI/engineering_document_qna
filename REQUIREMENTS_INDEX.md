# Requirements Files Index

**Last Updated:** November 20, 2026  
**Total Files:** 7 | **Total Size:** 35.5 KB | **Status:** ✅ Complete

---

## Quick Navigation

| File | Type | Purpose | Read Time |
|------|------|---------|-----------|
| [requirements.txt](#requirementstxt) | Config | Core dependencies | 2 min |
| [requirements-dev.txt](#requirements-devtxt) | Config | Development tools | 2 min |
| [requirements-prod.txt](#requirements-prodtxt) | Config | Production setup | 2 min |
| [INSTALLATION.md](#installationmd) | Guide | Quick setup (5 min) | 5 min |
| [REQUIREMENTS_GUIDE.md](#requirements_guidemd) | Guide | Detailed setup | 10 min |
| [REQUIREMENTS_SUMMARY.md](#requirements_summarymd) | Reference | Overview & matrix | 8 min |
| [verify_dependencies.py](#verify_dependenciespy) | Utility | Auto-verification | — |

---

## Detailed Descriptions

### requirements.txt
**Purpose:** Core dependencies for running the RAG application

**Contains:**
- 18 essential packages
- FastAPI, Docling, LanceDB, Transformers, PyTorch with CUDA 13
- Full inline documentation

**When to use:**
```bash
pip install -r requirements.txt
```

**Use cases:**
- Local development
- Docker containers
- Minimal installation
- Any standalone deployment

**Includes:**
- Web framework (FastAPI, Uvicorn, Pydantic)
- Document processing (Docling)
- Vector database (LanceDB)
- ML/AI (Sentence Transformers, Transformers, Qwen)
- GPU support (PyTorch with CUDA 13.0)

📖 **Read first if:** You just want to run the application

---

### requirements-dev.txt
**Purpose:** Complete development environment for coding and testing

**Extends:** `requirements.txt` (includes all core + dev tools)

**Adds:**
- Testing: pytest, pytest-asyncio, pytest-cov
- Code quality: black, ruff, mypy, pylint
- Interactive: ipython, jupyter
- Documentation: mkdocs, mkdocs-material

**When to use:**
```bash
pip install -r requirements-dev.txt
```

**Use cases:**
- Local development
- Running tests
- Code formatting/linting
- Contributing to project
- Jupyter notebooks

📖 **Read first if:** You're developing or testing

---

### requirements-prod.txt
**Purpose:** Production deployment with server and monitoring

**Extends:** `requirements.txt` (includes all core + production tools)

**Adds:**
- Server: Gunicorn, uvloop
- Monitoring: prometheus-client, python-json-logger
- Security: cryptography
- Optional: redis, aiofiles

**When to use:**
```bash
pip install -r requirements-prod.txt
```

**Use cases:**
- Production deployment
- Docker containers
- Gunicorn setup
- Behind reverse proxy
- Monitoring/metrics

📖 **Read first if:** You're deploying to production

---

### INSTALLATION.md
**Purpose:** Fast setup guide for all scenarios

**Length:** 7.6 KB | **Read Time:** 5-10 minutes

**Covers:**
- Quick start (5 minutes)
- Step-by-step setup
- Virtual environment creation (Windows, Mac, Linux)
- GPU/CUDA configuration
- Docker deployment
- Common commands
- Performance tips
- Troubleshooting

**When to read:** Starting fresh with the project

📖 **Best for:** "Just get me started" – comprehensive but concise

---

### REQUIREMENTS_GUIDE.md
**Purpose:** Comprehensive requirements management guide

**Length:** 6.6 KB | **Read Time:** 10-15 minutes

**Covers:**
- Quick start for each scenario
- Detailed environment setup (local, production, Docker)
- Dependency matrix table
- GPU/CUDA configuration options
- Windows/Linux/Mac specific instructions
- Troubleshooting section
- Version pinning strategy
- Performance recommendations

**When to read:** Need detailed setup instructions or troubleshooting

📖 **Best for:** "I need to understand everything"

---

### REQUIREMENTS_SUMMARY.md
**Purpose:** Overview and reference document

**Length:** 6.5 KB | **Read Time:** 8-12 minutes

**Covers:**
- Project overview
- File descriptions
- Quick reference table
- Dependency structure diagram
- Installation verification steps
- Production checklist
- Model download information

**When to read:** Need an overview or quick reference

📖 **Best for:** "What's available and how do I use it?"

---

### verify_dependencies.py
**Purpose:** Automated installation verification script

**Lines of Code:** 250+

**Checks:**
- Python version (3.9+)
- All core imports
- CUDA/GPU availability
- LanceDB connectivity
- FastAPI functionality
- Application config
- Optional dev packages

**When to use:**
```bash
python verify_dependencies.py
```

**Use after:** Installation to verify everything works

📖 **Best for:** Verification – "Did my install work?"

---

## Setup Flowchart

```
START
  │
  ├─→ Read INSTALLATION.md (quick overview)
  │
  ├─→ Choose your scenario:
  │
  ├─ Local Development
  │  ├→ pip install -r requirements-dev.txt
  │  ├→ python verify_dependencies.py
  │  └→ uvicorn app.main:app --reload
  │
  ├─ Production Deployment
  │  ├→ pip install -r requirements-prod.txt
  │  ├→ python verify_dependencies.py
  │  └→ gunicorn app.main:app --workers 4
  │
  ├─ Docker Container
  │  ├→ pip install -r requirements.txt
  │  ├→ docker build -t rag-app .
  │  └→ docker run -p 8000:8000 rag-app
  │
  └─ Minimal Installation
     ├→ pip install -r requirements.txt
     ├→ python verify_dependencies.py
     └→ uvicorn app.main:app

TROUBLESHOOTING
  ├─ General issues? → INSTALLATION.md → Troubleshooting section
  ├─ Detailed setup? → REQUIREMENTS_GUIDE.md
  ├─ Quick reference? → REQUIREMENTS_SUMMARY.md
  └─ Verify install? → python verify_dependencies.py
```

---

## Common Questions

**Q: Which file should I install?**
- Development: `requirements-dev.txt`
- Production: `requirements-prod.txt`
- Minimal: `requirements.txt`

**Q: I'm new, where do I start?**
1. Read [INSTALLATION.md](#installationmd)
2. Run `pip install -r requirements-dev.txt`
3. Run `python verify_dependencies.py`
4. Start with `uvicorn app.main:app --reload`

**Q: How do I verify my installation?**
```bash
python verify_dependencies.py
```

**Q: I need GPU support, what do I do?**
- Default `requirements.txt` includes CUDA 13.0
- Run `python verify_dependencies.py` to check GPU availability
- See [REQUIREMENTS_GUIDE.md](#requirements_guidemd) for GPU setup

**Q: How do I deploy to production?**
1. Read [INSTALLATION.md](#installationmd) → Production Deployment
2. Install: `pip install -r requirements-prod.txt`
3. Set up environment variables
4. Use Gunicorn: `gunicorn app.main:app --workers 4`

**Q: Should I use Docker?**
- Yes, if deploying to servers
- Docker example in [INSTALLATION.md](#installationmd)
- Kubernetes-ready setup in [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md)

**Q: What if I get import errors?**
1. Check virtual environment is activated
2. Run `python verify_dependencies.py`
3. See [REQUIREMENTS_GUIDE.md](#requirements_guidemd) → Troubleshooting

---

## File Relationships

```
requirements.txt (CORE)
│
├── requirements-dev.txt
│   └─ Extends for development
│
└── requirements-prod.txt
    └─ Extends for production
```

All files use modular design:
- Share same core dependencies
- Add specialized tools without duplication
- Easy to maintain and update

---

## Total Deliverables

| Category | Count | Total Size |
|----------|-------|-----------|
| Configuration Files | 3 | 7.5 KB |
| Documentation | 3 | 20.6 KB |
| Utilities | 1 | 7.4 KB |
| **Total** | **7** | **35.5 KB** |

---

## Status

✅ **Complete** – All files created and documented

**Ready for:**
- ✅ Local development
- ✅ Testing and CI/CD
- ✅ Production deployment
- ✅ Docker containerization
- ✅ GPU/CUDA support
- ✅ Cross-platform (Windows/Linux/Mac)

---

## Next Steps

1. **Choose your scenario** (dev/prod/minimal)
2. **Read the appropriate guide:**
   - Quick setup → [INSTALLATION.md](#installationmd)
   - Detailed setup → [REQUIREMENTS_GUIDE.md](#requirements_guidemd)
   - Overview → [REQUIREMENTS_SUMMARY.md](#requirements_summarymd)
3. **Install dependencies:** `pip install -r requirements-*.txt`
4. **Verify installation:** `python verify_dependencies.py`
5. **Start the app:** `uvicorn app.main:app --reload`

---

## Related Documentation

- [.env.example](.env.example) – Configuration template
- [PRODUCTION_DEPLOYMENT.md](PRODUCTION_DEPLOYMENT.md) – Deployment guide
- [PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md) – Pre-deployment checklist
- [QUICK_TEST_COMMANDS.md](QUICK_TEST_COMMANDS.md) – Testing commands
- [ARCHITECTURE_DIAGRAMS.md](ARCHITECTURE_DIAGRAMS.md) – System architecture

---

**Last Updated:** November 20, 2026  
**Total Documentation:** 7 files, 35.5 KB  
**Status:** ✅ Production Ready
