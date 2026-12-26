# Adaptive RAG Evaluation Framework (Modules 0 and 1)

## Setup (Windows)
1. Install Python 3.12 and PostgreSQL (native installer, not Docker, to save RAM).
2. In pgAdmin's Query Tool run these one at a time:

       CREATE USER rag WITH PASSWORD 'YOUR_PASSWORD';
       CREATE DATABASE ragdb OWNER rag;

3. In PowerShell:

       cd backend
       py -3.12 -m venv .venv
       .venv\Scripts\python -m pip install -r requirements.txt
       copy .env.example .env      # then put your password in .env
       .venv\Scripts\python -m pytest
       .venv\Scripts\python -m uvicorn app.main:app --reload

4. Open http://127.0.0.1:8000/docs to upload a file and preview its chunks.

Tables are created on startup. Tests use SQLite unless TEST_DATABASE_URL is set;
never point it at your real database, because tests drop its tables.
