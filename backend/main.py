from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.db import init_db
from backend.routes.auth_routes import router as auth_router
from backend.routes.case_routes import router as case_router

app = FastAPI(title="DocMind API", version="3.1", description="Intelligent Case File Investigation Reasoning System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()

app.include_router(auth_router)
app.include_router(case_router)

@app.get("/")
def root():
    return {"message": "DocMind Reasoning System API v3.1 is running."}
