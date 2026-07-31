"""
Formal First-Order Logic (FOL) Predicate Knowledge Representation.
Satisfies Unit 4: Knowledge Representation & Logical Agents.

Predicates represent domain assertions:
  ClaimedLocation(Person, Location, Time)
  HasMotive(Person, MotiveDescription)
  Corroborated(Person, WitnessName)
  HasAccess(Person, AccessType)
  Unreliable(Person)           -- derived by inference
  HighRisk(Person)             -- derived by inference
  Uncorroborated(Person)       -- derived by inference
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Predicate:
    """A single FOL predicate representing a domain assertion."""
    predicate_type: str        # e.g. "ClaimedLocation", "HasMotive", "Unreliable"
    subject: str               # The primary entity (person name)
    arguments: Dict[str, Any]  # Additional typed arguments
    source: str = "extracted"  # "extracted" = from LLM, "derived" = from inference engine
    
    def __eq__(self, other):
        if not isinstance(other, Predicate):
            return False
        return (self.predicate_type == other.predicate_type and
                self.subject == other.subject and
                self.arguments == other.arguments)
    
    def __hash__(self):
        return hash((self.predicate_type, self.subject, str(sorted(self.arguments.items()))))
    
    def __repr__(self):
        args = ", ".join(f'{k}="{v}"' for k, v in self.arguments.items())
        return f'{self.predicate_type}("{self.subject}", {args})'


class KnowledgeBase:
    """
    A queryable collection of FOL predicates.
    Supports adding new predicates, querying by type/subject, 
    and checking for existence of specific predicate patterns.
    """
    def __init__(self):
        self.predicates: List[Predicate] = []
        self._predicate_set: set = set()  # for O(1) duplicate checking
    
    def add(self, predicate: Predicate) -> bool:
        """Add a predicate. Returns True if it was new (not a duplicate)."""
        if predicate in self._predicate_set:
            return False
        self.predicates.append(predicate)
        self._predicate_set.add(predicate)
        return True
    
    def query(self, predicate_type: str, subject: Optional[str] = None) -> List[Predicate]:
        """Query predicates by type and optionally by subject."""
        results = [p for p in self.predicates if p.predicate_type == predicate_type]
        if subject:
            results = [p for p in results if p.subject.lower() == subject.lower()]
        return results
    
    def exists(self, predicate_type: str, subject: str) -> bool:
        """Check if a predicate of given type exists for a subject."""
        return any(
            p.predicate_type == predicate_type and p.subject.lower() == subject.lower()
            for p in self.predicates
        )
    
    def get_derived(self) -> List[Predicate]:
        """Return only predicates that were derived by inference (not extracted)."""
        return [p for p in self.predicates if p.source == "derived"]
    
    def get_all_subjects(self) -> List[str]:
        """Return unique list of all subjects in the knowledge base."""
        seen = set()
        result = []
        for p in self.predicates:
            if p.subject not in seen:
                seen.add(p.subject)
                result.append(p.subject)
        return result
    
    def size(self) -> int:
        return len(self.predicates)


def facts_to_predicates(facts: List[Dict[str, Any]]) -> KnowledgeBase:
    """
    Convert raw extracted fact dicts into formal FOL predicates 
    and populate a KnowledgeBase.
    """
    kb = KnowledgeBase()
    
    for f in facts:
        person = f.get("name", "Unknown")
        role = f.get("role", "Witness")
        
        # Predicate: Role assignment
        kb.add(Predicate("Role", person, {"role": role}, source="extracted"))
        
        # Predicate: Claimed location at time
        if f.get("claimed_time") and f.get("claimed_location"):
            kb.add(Predicate("ClaimedLocation", person, {
                "location": f["claimed_location"],
                "time": f["claimed_time"]
            }, source="extracted"))
        
        # Predicate: Has motive
        notes = (f.get("notes") or "").lower()
        motive_keywords = ["motive", "debt", "argument", "grudge", "revenge", "financial", "stole"]
        if any(kw in notes for kw in motive_keywords):
            kb.add(Predicate("HasMotive", person, {"description": f.get("notes", "")}, source="extracted"))
        
        # Predicate: Has access
        access_keywords = ["key", "access", "keycard", "badge", "entry", "password"]
        if any(kw in notes for kw in access_keywords):
            kb.add(Predicate("HasAccess", person, {"description": f.get("notes", "")}, source="extracted"))
        
        # Predicate: Corroborated
        if f.get("corroborated_by_witness") is True:
            kb.add(Predicate("Corroborated", person, {}, source="extracted"))
    
    return kb
