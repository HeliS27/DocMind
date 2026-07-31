from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.db import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    cases = relationship("Case", back_populates="owner")

class Case(Base):
    __tablename__ = "cases"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    owner = relationship("User", back_populates="cases")
    documents = relationship("Document", back_populates="case", cascade="all, delete-orphan")
    facts = relationship("Fact", back_populates="case", cascade="all, delete-orphan")
    contradictions = relationship("Contradiction", back_populates="case", cascade="all, delete-orphan")
    suspicion_scores = relationship("SuspicionScore", back_populates="case", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    filename = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)
    source_type = Column(String, nullable=False)  # "txt" or "ocr"
    case = relationship("Case", back_populates="documents")

class Fact(Base):
    __tablename__ = "facts"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    claimed_time = Column(String, nullable=True)
    claimed_location = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    corroborated_by_witness = Column(Boolean, default=False)
    case = relationship("Case", back_populates="facts")

class Contradiction(Base):
    __tablename__ = "contradictions"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    person = Column(String, nullable=False)
    conflict = Column(Text, nullable=False)
    severity = Column(String, default="HIGH")
    case = relationship("Case", back_populates="contradictions")

class SuspicionScore(Base):
    __tablename__ = "suspicion_scores"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    name = Column(String, nullable=False)
    score = Column(Integer, default=0)
    reasons = Column(Text, nullable=False)  # JSON-encoded list of reason strings
    case = relationship("Case", back_populates="suspicion_scores")
