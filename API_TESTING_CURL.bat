@echo off
REM CURL TESTING GUIDE FOR CRUD_EXAMPLES.py - Windows Batch Version
REM Test all API endpoints with curl commands

REM ============================================================================
REM 1. SETUP - Start the API Server
REM ============================================================================
REM In a PowerShell terminal, run:
REM uvicorn CRUD_EXAMPLES:app --reload
REM 
REM Server will be running at: http://localhost:8000
REM API Docs available at: http://localhost:8000/docs
REM ============================================================================

setlocal enabledelayedexpansion

set "BASE_URL=http://localhost:8000"
set "HEADER=Content-Type: application/json"

echo.
echo ============================================================================
echo                 CURL TESTING FOR CRUD API
echo ============================================================================
echo.
echo API Base URL: %BASE_URL%
echo.
echo Press Enter to continue with health check...
pause

REM ============================================================================
REM HEALTH CHECK
REM ============================================================================

echo.
echo === Testing API Health ===
curl -X GET %BASE_URL%/api/stats
pause

REM ============================================================================
REM 1. CREATE OPERATIONS
REM ============================================================================

echo.
echo === CREATE: Add Single Chunk ===
curl -X POST %BASE_URL%/api/chunks ^
  -H "%HEADER%" ^
  -d "{ \"id\": \"doc1.pdf:0\", \"document\": \"doc1.pdf\", \"page\": 1, \"headings\": [\"Introduction\"], \"text\": \"This is the introduction to machine learning.\", \"vector\": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0] }"
pause

echo.
echo === CREATE: Add Bulk Chunks ===
curl -X POST %BASE_URL%/api/bulk-chunks ^
  -H "%HEADER%" ^
  -d "[ { \"id\": \"doc1.pdf:1\", \"document\": \"doc1.pdf\", \"page\": 2, \"headings\": [\"Background\"], \"text\": \"Background about neural networks.\", \"vector\": [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05] }, { \"id\": \"doc1.pdf:2\", \"document\": \"doc1.pdf\", \"page\": 3, \"headings\": [\"Methods\"], \"text\": \"Methods section of the paper.\", \"vector\": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1] } ]"
pause

REM ============================================================================
REM 2. READ OPERATIONS
REM ============================================================================

echo.
echo === READ: Get Statistics ===
curl -X GET %BASE_URL%/api/stats
pause

echo.
echo === READ: Get Specific Chunk ===
curl -X GET %BASE_URL%/api/chunks/doc1.pdf:0
pause

echo.
echo === READ: Get All Chunks for Document ===
curl -X GET "%BASE_URL%/api/documents/doc1.pdf?limit=10"
pause

echo.
echo === READ: Vector Search ===
curl -X POST %BASE_URL%/api/search ^
  -H "%HEADER%" ^
  -d "{ \"query_vector\": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], \"top_k\": 5 }"
pause

REM ============================================================================
REM 3. UPDATE OPERATIONS
REM ============================================================================

echo.
echo === UPDATE: Update Single Chunk ===
curl -X PUT %BASE_URL%/api/chunks/doc1.pdf:0 ^
  -H "%HEADER%" ^
  -d "{ \"id\": \"doc1.pdf:0\", \"document\": \"doc1.pdf\", \"page\": 1, \"headings\": [\"Introduction\", \"Updated\"], \"text\": \"UPDATED: New introduction text.\", \"vector\": [0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92, 1.02] }"
pause

REM ============================================================================
REM 4. DELETE OPERATIONS
REM ============================================================================

echo.
echo === DELETE: Delete Single Chunk ===
curl -X DELETE %BASE_URL%/api/chunks/doc1.pdf:1
pause

echo.
echo === DELETE: Clear Database ===
curl -X DELETE %BASE_URL%/api/all
pause

echo.
echo === Final Stats ===
curl -X GET %BASE_URL%/api/stats

pause
