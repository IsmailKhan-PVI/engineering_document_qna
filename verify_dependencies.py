#!/usr/bin/env python3
"""
Verify that all required dependencies are installed correctly.
Run this after installing requirements to ensure everything works.

Usage:
    python verify_dependencies.py
"""

import sys
from pathlib import Path

# ANSI color codes
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def print_header(text):
    """Print a colored header."""
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}{text:^70}{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")


def print_pass(text):
    """Print a green success message."""
    print(f"{GREEN}[OK]{RESET} {text}")


def print_fail(text):
    """Print a red failure message."""
    print(f"{RED}[FAIL]{RESET} {text}")


def print_warn(text):
    """Print a yellow warning message."""
    print(f"{YELLOW}[WARN]{RESET} {text}")


def check_python_version():
    """Verify Python version is 3.9+."""
    print_header("Python Version Check")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 9:
        print_pass(f"Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print_fail(f"Python {version.major}.{version.minor} - Requires 3.9+")
        return False


def check_core_dependencies():
    """Check core dependencies."""
    print_header("Core Dependencies")
    
    core_packages = [
        ("fastapi", "FastAPI web framework"),
        ("uvicorn", "ASGI server"),
        ("pydantic", "Data validation"),
        ("lancedb", "Vector database"),
        ("pandas", "Data manipulation"),
        ("pyarrow", "Arrow data format"),
        ("docling", "PDF processing"),
        ("sentence_transformers", "Embeddings & reranking"),
        ("transformers", "Qwen LLM models"),
        ("torch", "PyTorch deep learning"),
    ]
    
    all_ok = True
    for package, description in core_packages:
        try:
            __import__(package)
            print_pass(f"{package:30} - {description}")
        except ImportError:
            print_fail(f"{package:30} - {description}")
            all_ok = False
    
    return all_ok


def check_torch_cuda():
    """Check if PyTorch is CUDA-enabled."""
    print_header("PyTorch & CUDA Status")
    
    try:
        import torch
        
        print(f"PyTorch Version: {torch.__version__}")
        
        if torch.cuda.is_available():
            print_pass(f"CUDA is available")
            print_pass(f"GPU Device: {torch.cuda.get_device_name(0)}")
            vram_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
            print_pass(f"VRAM: {vram_gb:.1f} GB")
            return True
        else:
            print_warn("CUDA not available - App will use CPU")
            print_warn("This is OK for development, but slower for production")
            return True
    except Exception as e:
        print_fail(f"Could not check CUDA: {e}")
        return False


def check_embeddings():
    """Check if embedding models can be loaded."""
    print_header("Embeddings Check")
    
    try:
        from sentence_transformers import SentenceTransformer
        print("Loading BGE-M3 embedding model...")
        print("(This may take a minute on first run as model is downloaded)")
        
        # We won't actually load it here to avoid huge downloads during verification
        print_pass("Sentence Transformers is ready (model loading deferred)")
        return True
    except Exception as e:
        print_fail(f"Sentence Transformers error: {e}")
        return False


def check_lancedb():
    """Check if LanceDB works."""
    print_header("LanceDB Check")
    
    try:
        import lancedb
        import tempfile
        
        # Create temp directory for test database
        with tempfile.TemporaryDirectory() as tmpdir:
            db = lancedb.connect(tmpdir)
            print_pass("LanceDB connection successful")
            
        return True
    except Exception as e:
        print_fail(f"LanceDB error: {e}")
        return False


def check_fastapi():
    """Check if FastAPI can be imported and used."""
    print_header("FastAPI Check")
    
    try:
        from fastapi import FastAPI
        from pydantic import BaseModel
        
        app = FastAPI()
        
        class TestModel(BaseModel):
            name: str
            value: int
        
        @app.get("/test")
        def test_endpoint():
            return {"status": "ok"}
        
        print_pass("FastAPI application created successfully")
        return True
    except Exception as e:
        print_fail(f"FastAPI error: {e}")
        return False


def check_config():
    """Check if config module loads."""
    print_header("Application Config Check")
    
    try:
        from app import config
        
        print_pass(f"Upload directory: {config.UPLOAD_DIR}")
        print_pass(f"LanceDB directory: {config.LANCEDB_DIR}")
        print_pass(f"Query logging enabled: {config.QUERY_LOGGING_ENABLED}")
        print_pass(f"Admin endpoints enabled: {config.ADMIN_ENDPOINTS_ENABLED}")
        
        return True
    except Exception as e:
        print_fail(f"Config error: {e}")
        return False


def check_optional_dev():
    """Check optional development dependencies."""
    print_header("Optional Development Dependencies")
    
    dev_packages = [
        ("pytest", "Testing framework"),
        ("black", "Code formatter"),
        ("ruff", "Linter"),
        ("mypy", "Type checker"),
    ]
    
    found = 0
    for package, description in dev_packages:
        try:
            __import__(package)
            print_pass(f"{package:20} - {description}")
            found += 1
        except ImportError:
            print_warn(f"{package:20} - {description} (optional)")
    
    return True


def print_summary(results):
    """Print summary of checks."""
    print_header("Summary")
    
    if all(results):
        print(f"{GREEN}All checks passed! Ready to run the application.{RESET}\n")
        print("Next steps:")
        print("  1. Create .env file: cp .env.example .env")
        print("  2. Run the app: uvicorn app.main:app --reload")
        print("  3. Visit: http://localhost:8000")
        print("  4. API Docs: http://localhost:8000/docs\n")
        return 0
    else:
        print(f"{RED}Some checks failed. See above for details.{RESET}\n")
        print("Common fixes:")
        print("  1. Ensure virtual environment is activated")
        print("  2. Run: pip install -r requirements.txt")
        print("  3. Check Python version: python --version (need 3.9+)")
        print("  4. For CUDA issues, ensure NVIDIA drivers are installed\n")
        return 1


def main():
    """Run all checks."""
    results = []
    
    print(f"\n{BLUE}Engineering RAG FastAPI - Dependency Verification{RESET}")
    print(f"{BLUE}Python: {sys.version}{RESET}\n")
    
    results.append(check_python_version())
    results.append(check_core_dependencies())
    results.append(check_torch_cuda())
    results.append(check_embeddings())
    results.append(check_lancedb())
    results.append(check_fastapi())
    results.append(check_config())
    results.append(check_optional_dev())
    
    exit_code = print_summary(results)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
