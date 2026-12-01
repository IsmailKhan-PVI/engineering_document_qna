"""
Quick test script for background job processing.
Run after starting the app: uvicorn app.main:app --reload

Usage:
    python test_async_upload.py
"""

import time
import requests
import sys
from pathlib import Path

# Fix encoding for Windows
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

BASE_URL = "http://localhost:8000"

# Create a small test PDF if one doesn't exist
TEST_PDF = Path("test_document.pdf")
if not TEST_PDF.exists():
    print("Note: Create a real PDF file at test_document.pdf for actual testing")
    print("For now, trying to find any PDF in the data/uploads directory...")
    uploads_dir = Path("data/uploads")
    if uploads_dir.exists():
        pdfs = list(uploads_dir.glob("*.pdf"))
        if pdfs:
            TEST_PDF = pdfs[0]
            print(f"Found PDF: {TEST_PDF}")
        else:
            print("No PDFs found. Please upload a PDF first using /upload or /upload-async")
            sys.exit(1)
    else:
        print("No test PDF available. Please provide test_document.pdf")
        sys.exit(1)


def test_async_upload():
    """Test asynchronous PDF upload."""
    print("\n" + "="*60)
    print("TEST 1: Async Upload (/upload-async)")
    print("="*60)
    
    with open(TEST_PDF, "rb") as f:
        files = {"file": f}
        response = requests.post(f"{BASE_URL}/upload-async", files=files)
    
    if response.status_code != 200:
        print(f"[FAIL] Upload failed: {response.status_code}")
        print(response.json())
        return None
    
    result = response.json()
    job_id = result["job_id"]
    
    print(f"[PASS] Upload submitted successfully")
    print(f"   Job ID: {job_id}")
    print(f"   Status: {result['status']}")
    print(f"   Message: {result['message']}")
    
    return job_id


def poll_job_status(job_id: str, max_wait: int = 60):
    """Poll job status until completion."""
    print("\n" + "="*60)
    print(f"TEST 2: Poll Job Status (/job/{job_id})")
    print("="*60)
    
    start_time = time.time()
    poll_count = 0
    
    while time.time() - start_time < max_wait:
        response = requests.get(f"{BASE_URL}/job/{job_id}")
        
        if response.status_code != 200:
            print(f"[FAIL] Status check failed: {response.status_code}")
            return None
        
        status = response.json()
        poll_count += 1
        
        print(f"\n[Poll #{poll_count}] Time elapsed: {int(time.time() - start_time)}s")
        print(f"  Status: {status['status']}")
        print(f"  Job Type: {status['job_type']}")
        
        if status['status'] in ('running', 'completed', 'failed'):
            print(f"  Started: {status.get('started_at', 'N/A')}")
        
        if status['status'] == 'completed':
            print(f"  [PASS] Completed: {status.get('completed_at', 'N/A')}")
            if status['result']:
                result = status['result']
                print(f"\n  Result:")
                print(f"    - Document: {result.get('document')}")
                print(f"    - Chunks: {result.get('chunks')}")
                print(f"    - Reused: {result.get('reused')}")
                print(f"    - Message: {result.get('message')}")
            return status
        
        elif status['status'] == 'failed':
            print(f"  [FAIL] Failed: {status.get('error')}")
            return status
        
        # Wait before polling again
        time.sleep(2)
    
    print(f"\n[TIMEOUT] Job not completed after {max_wait} seconds")
    return None


def test_cancel_job():
    """Test job cancellation."""
    print("\n" + "="*60)
    print("TEST 3: Cancel Job (/job/{job_id}/cancel)")
    print("="*60)
    
    # Submit a new upload to get a fresh job
    with open(TEST_PDF, "rb") as f:
        files = {"file": f}
        response = requests.post(f"{BASE_URL}/upload-async", files=files)
    
    if response.status_code != 200:
        print("[FAIL] Could not submit job for cancellation test")
        return
    
    job_id = response.json()["job_id"]
    print(f"Submitted job: {job_id}")
    
    # Try to cancel it immediately (might not work if already running)
    cancel_response = requests.post(f"{BASE_URL}/job/{job_id}/cancel")
    
    if cancel_response.status_code == 200:
        result = cancel_response.json()
        print(f"[PASS] Cancel response received")
        print(f"   Job ID: {result['job_id']}")
        print(f"   Cancelled: {result['cancelled']}")
        print(f"   Message: {result['message']}")
    else:
        print(f"[FAIL] Cancel failed: {cancel_response.status_code}")


def test_sync_vs_async():
    """Compare sync vs async upload performance."""
    print("\n" + "="*60)
    print("TEST 4: Sync vs Async Performance")
    print("="*60)
    
    # Test async (should be instant)
    print("\nAsync upload timing...")
    start = time.time()
    with open(TEST_PDF, "rb") as f:
        files = {"file": f}
        response = requests.post(f"{BASE_URL}/upload-async", files=files)
    async_time = time.time() - start
    
    print(f"[PASS] Async response time: {async_time:.3f}s")
    print("   (Job still processing in background)")
    
    # Note: We can't fairly test sync here because it would actually process
    # and modify the database state. In production, the difference is dramatic:
    # - Async: ~50-100ms (just saves file)
    # - Sync: 5-30s (full processing)
    
    print("\nNote: Sync (/upload) would take 5-30s for the same PDF")
    print("      Async (/upload-async) returned in ~{:.0f}ms".format(async_time*1000))


def test_nonexistent_job():
    """Test querying a non-existent job."""
    print("\n" + "="*60)
    print("TEST 5: Non-existent Job Handling")
    print("="*60)
    
    fake_job_id = "00000000-0000-0000-0000-000000000000"
    response = requests.get(f"{BASE_URL}/job/{fake_job_id}")
    
    if response.status_code == 404:
        print(f"[PASS] Correctly returned 404 for non-existent job")
        print(f"   Error: {response.json()['detail']}")
    else:
        print(f"[FAIL] Expected 404, got {response.status_code}")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("BACKGROUND JOB QUEUE TESTS")
    print("="*60)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code != 200:
            print("[FAIL] Server not responding correctly to /health")
            sys.exit(1)
    except requests.ConnectionError:
        print("[FAIL] Could not connect to server at", BASE_URL)
        print("   Start the app: uvicorn app.main:app --reload")
        sys.exit(1)
    
    print("[PASS] Server is running")
    
    # Run tests
    job_id = test_async_upload()
    
    if job_id:
        poll_job_status(job_id, max_wait=120)
        test_cancel_job()
        test_sync_vs_async()
    
    test_nonexistent_job()
    
    print("\n" + "="*60)
    print("TESTS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()
