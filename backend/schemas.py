from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class CaseCreate(BaseModel):
    title: str

class CaseResponse(BaseModel):
    id: int
    owner_id: int
    title: str
    created_at: datetime
    class Config:
        from_attributes = True

class FactSchema(BaseModel):
    name: str
    role: str
    claimed_time: Optional[str] = None
    claimed_location: Optional[str] = None
    notes: Optional[str] = None
    corroborated_by_witness: bool = False

class ContradictionSchema(BaseModel):
    person: str
    conflict: str
    severity: str = "HIGH"

class SuspicionScoreSchema(BaseModel):
    name: str
    score: int
    reasons: List[str]

class QuestionRequest(BaseModel):
    question: str

class QAResponse(BaseModel):
    answer: str
