# DocMind: Case File Investigation Reasoning System

DocMind is an intelligent document reasoning system for case file investigation. It acts as a hybrid AI expert system, combining LLM perception (via Gemini or Ollama) with forward chaining and non-monotonic reasoning.

## Prerequisites

- Python 3.10 or higher
- Gemini API Key (or local Ollama instance)

## Installation

1. **Clone or download the repository.**
2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```
3. **Activate the virtual environment:**
   - On Windows:
     ```bash
     .\venv\Scripts\Activate.ps1
     ```
   - On Linux/Mac:
     ```bash
     source venv/bin/activate
     ```
4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
5. **Configure environment variables:**
   - The system uses a `.env` file for configuration.
   - Edit the `.env` file in the root directory and ensure your `GEMINI_API_KEY` is set.
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   OLLAMA_MODEL=llama3.2:3b
   JWT_SECRET=your_jwt_secret
   DATABASE_URL=sqlite:///./docmind.db
   ```

## Running the Application

DocMind consists of a FastAPI backend and a Streamlit frontend. You need to run both in separate terminal windows. Make sure your virtual environment is active in both terminals.

### 1. Start the Backend Server

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
*(Optionally add `--reload` for development).*

### 2. Start the Frontend UI

In a new terminal, activate the virtual environment and run:

```bash
streamlit run frontend/app.py
```

This will open the DocMind UI in your default web browser (usually at `http://localhost:8501`).

## Usage Guide

1. **Sign Up / Log In**: Create a new account or log in from the sidebar.
2. **Create a Case**: Enter a title and create a new active case.
3. **Upload Evidence**: Upload documents (`.txt`, `.pdf`, `.png`, `.jpg`) associated with the case. (Sample data is available in the `data/` folder).
4. **Extract Facts (Perception)**: Run the LLM/OCR pipeline to extract structured facts from the documents.
5. **Analyze (Reasoning)**: Run the forward chaining and non-monotonic scoring engine to find contradictions and rank suspects.
6. **Review Results**: Use the tabs to explore extracted facts, identified contradictions, suspect suspicion scores, and query the case using natural language Q&A.

## Running Tests

To run the full test suite (unit and API integration tests):

```bash
pytest tests/ -v
```
