"""
Iterative Forward-Chaining Production Rules Engine.
Satisfies Unit 4 & Unit 5 (Forward Chaining Logic).

Rules fire in a loop until FIXPOINT — no new facts or contradictions can be derived.
Derived facts (e.g., Unreliable, HighRisk) feed back as inputs for subsequent iterations.
"""
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from backend.knowledge_base import KnowledgeBase, Predicate, facts_to_predicates

logger = logging.getLogger("DocMind-Rules")

MAX_ITERATIONS = 10  # Safety cap to prevent infinite loops

# Phrases indicating a person asserted they were ABSENT from the scene after a given time.
DEPARTURE_PHRASES = [
    "left the premises", "left the site", "left the building", "left at",
    "departed", "clocked out", "went home", "had already left",
    "was not present", "no longer on site", "signed out", "checked out",
]

_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?", re.IGNORECASE)
_DATE_RE = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:,?\s*(\d{4}))?",
    re.IGNORECASE,
)


def _normalize_time(raw: Optional[str]) -> Tuple[Optional[str], Optional[int]]:
    """
    Parse a free-form time string into a comparable (date_key, minutes_since_midnight) pair.

    The LLM emits times in many surface forms — "10:00 PM", "10 PM",
    "March 14, 2026, 9:12 PM" — so comparing the raw strings byte-for-byte would miss
    nearly every real contradiction. Returns (None, None) when no time can be parsed.
    """
    if not raw:
        return (None, None)
    text = raw.strip()

    date_key = None
    dm = _DATE_RE.search(text)
    if dm:
        date_key = f"{dm.group(1).lower()}-{int(dm.group(2))}-{dm.group(3) or ''}"

    # Search for a token that actually looks like a clock time, skipping the date's day number.
    for m in _TIME_RE.finditer(text):
        hour_s, minute_s, meridiem = m.group(1), m.group(2), m.group(3)
        if minute_s is None and meridiem is None:
            continue  # a bare number (e.g. the day of month) is not a time
        hour = int(hour_s)
        minute = int(minute_s) if minute_s else 0
        if hour > 23 or minute > 59:
            continue
        if meridiem:
            mer = meridiem.lower().replace(".", "")
            if mer == "pm" and hour != 12:
                hour += 12
            elif mer == "am" and hour == 12:
                hour = 0
        return (date_key, hour * 60 + minute)

    return (date_key, None)


def _time_bounds(raw: Optional[str]) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    """
    Parse a time string that may express a RANGE into (date_key, earliest, latest).

    Documents routinely give spans rather than instants — a duty roster records
    "18:00 - 08:30 PM" (came on shift 18:00, signed out 8:30 PM). Reading only the first
    time would treat the START of a shift as the moment someone left, which turns every
    subsequent record into a false contradiction. For a single time both bounds are equal.
    """
    if not raw:
        return (None, None, None)
    text = raw.strip()

    date_key = None
    dm = _DATE_RE.search(text)
    if dm:
        date_key = f"{dm.group(1).lower()}-{int(dm.group(2))}-{dm.group(3) or ''}"

    minutes = []
    for m in _TIME_RE.finditer(text):
        hour_s, minute_s, meridiem = m.group(1), m.group(2), m.group(3)
        if minute_s is None and meridiem is None:
            continue
        hour = int(hour_s)
        minute = int(minute_s) if minute_s else 0
        if hour > 23 or minute > 59:
            continue
        if meridiem:
            mer = meridiem.lower().replace(".", "")
            if mer == "pm" and hour != 12:
                hour += 12
            elif mer == "am" and hour == 12:
                hour = 0
        minutes.append(hour * 60 + minute)

    if not minutes:
        return (date_key, None, None)
    return (date_key, minutes[0], minutes[-1])


def _same_moment(t1: Optional[str], t2: Optional[str]) -> bool:
    """True when two free-form time strings denote the same clock time on the same date."""
    d1, m1 = _normalize_time(t1)
    d2, m2 = _normalize_time(t2)
    if m1 is None or m2 is None:
        # Fall back to literal comparison when neither side could be parsed.
        return bool(t1 and t2 and t1.strip().lower() == t2.strip().lower())
    if d1 and d2 and d1 != d2:
        return False
    return m1 == m2


def _claims_departure(notes: Optional[str]) -> bool:
    """True when a person's statement asserts they had left the scene."""
    text = (notes or "").lower()
    return any(phrase in text for phrase in DEPARTURE_PHRASES)


# Wording that denotes "not at the scene" rather than naming an actual place.
# NOTE: only phrases that denote absence from the scene. A named place a person could
# genuinely be at — "Home", "Office" — must NOT appear here, or Rule 1b would read an
# ordinary location as a departure claim.
ABSENCE_TERMS = [
    "off-site", "offsite", "off site", "off the premises", "away from",
    "elsewhere", "not on site", "not present", "not at the", "outside the",
    "left the", "unknown", "n/a",
]

_PLACE_NOISE = re.compile(r"[^a-z0-9 ]+")
_PLACE_STOPWORDS = {"the", "a", "an", "at", "in", "of", "near", "unit", "no"}


def _normalize_place(raw: Optional[str]) -> str:
    """Lowercase a location and strip punctuation so wording differences don't matter."""
    return _PLACE_NOISE.sub(" ", (raw or "").lower()).strip()


def _is_absence(raw: Optional[str]) -> bool:
    """
    True when a 'location' actually expresses absence from the scene rather than a place.

    Claims like "Off-site" and "Away from Warehouse Unit 12" describe the same state in
    different words. Treating them as two rival locations would manufacture a contradiction
    where none exists — absence claims are Rule 1b's business, not Rule 1's.
    """
    text = _normalize_place(raw)
    return any(term.replace("-", " ") in text for term in ABSENCE_TERMS)


def _same_place(l1: Optional[str], l2: Optional[str]) -> bool:
    """
    True when two location strings plausibly denote the same place.

    The LLM paraphrases locations freely — "Warehouse Unit 12" and
    "Warehouse Unit 12, front bay" are the same site at different granularity. Requiring
    exact string equality would flag every such pair as a contradiction.
    """
    a, b = _normalize_place(l1), _normalize_place(l2)
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True

    ta = {w for w in a.split() if w not in _PLACE_STOPWORDS}
    tb = {w for w in b.split() if w not in _PLACE_STOPWORDS}
    if not ta or not tb:
        return False
    # One location nested inside the other (e.g. a dock within a warehouse).
    if ta <= tb or tb <= ta:
        return True
    overlap = len(ta & tb) / len(ta | tb)
    return overlap >= 0.6


def find_contradictions(facts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Run iterative forward chaining over extracted facts.
    
    Returns:
        dict with keys:
        - "contradictions": list of contradiction dicts
        - "derived_facts": list of derived predicate descriptions
        - "iterations": number of inference iterations until fixpoint
        - "kb": the final KnowledgeBase object (for scoring)
    """
    kb = facts_to_predicates(facts)
    contradictions = []
    contradiction_set = set()  # dedup contradictions
    iteration = 0

    changed = True
    while changed and iteration < MAX_ITERATIONS:
        changed = False
        iteration += 1
        logger.info(f"Forward chaining iteration {iteration}, KB size: {kb.size()}")

        # ------ RULE 1: Time-Location Contradiction ------
        # IF ClaimedLocation(P, L1, T) AND ClaimedLocation(P, L2, T) AND L1 != L2
        # THEN Contradiction(P, "time-location conflict")
        all_locations = kb.query("ClaimedLocation")
        persons_locs = {}
        for pred in all_locations:
            person = pred.subject
            if person not in persons_locs:
                persons_locs[person] = []
            persons_locs[person].append(pred)

        for person, loc_preds in persons_locs.items():
            for i in range(len(loc_preds)):
                for j in range(i + 1, len(loc_preds)):
                    t1 = loc_preds[i].arguments.get("time", "")
                    t2 = loc_preds[j].arguments.get("time", "")
                    raw_l1 = loc_preds[i].arguments.get("location", "")
                    raw_l2 = loc_preds[j].arguments.get("location", "")
                    l1, l2 = raw_l1.lower(), raw_l2.lower()

                    # An absence claim is not a rival location; Rule 1b handles those.
                    if _is_absence(raw_l1) or _is_absence(raw_l2):
                        continue
                    # Paraphrases and sub-locations of the same site are not conflicts.
                    if _same_place(raw_l1, raw_l2):
                        continue

                    if _same_moment(t1, t2):
                        conflict_key = (person, t1.lower(), l1, l2)
                        if conflict_key not in contradiction_set:
                            contradiction_set.add(conflict_key)
                            contradictions.append({
                                "person": person,
                                "conflict": f"Conflicting location claims at time '{loc_preds[i].arguments['time']}': "
                                            f"stated at both '{loc_preds[i].arguments['location']}' and '{loc_preds[j].arguments['location']}'.",
                                "severity": "CRITICAL"
                            })
                            changed = True

        # ------ RULE 1b: Alibi vs. Evidence Time Conflict ------
        # IF Person claims to have DEPARTED at time T1
        # AND Person is placed at the scene at time T2, where T2 > T1 on the same date
        # THEN Contradiction(Person, "alibi contradicted by later on-scene evidence")
        #
        # This catches the common investigative pattern where a stated departure time is
        # refuted by an access log or sighting — a conflict Rule 1 cannot see, because the
        # two records carry DIFFERENT times rather than the same one.
        # Step 1: find each person's departure anchor — the EARLIEST moment they claim to
        # have left. A person may have several rows carrying the same departure sentence in
        # their notes; without collapsing them, a badge event at 9:12 PM would be treated as
        # a fresh "departure" and then contradicted by the very next event at 9:14 PM.
        # For a range ("18:00 - 08:30 PM") the departure is the END of the span, not the start.
        departure_anchor: Dict[str, Any] = {}
        for f in facts:
            if not (_claims_departure(f.get("notes"))
                    or _is_absence(f.get("claimed_location"))):
                continue
            person = f.get("name")
            if not person:
                continue
            d_dep, m_first, m_dep = _time_bounds(f.get("claimed_time"))
            if m_dep is None:
                continue
            # An overnight span ("6:00 PM - 6:00 AM") ends on the following day. Without a
            # second date we cannot order it against same-day evidence, so skip it rather
            # than anchor on a 6 AM value that would make the whole evening look suspicious.
            if m_first is not None and m_dep < m_first:
                continue
            prev = departure_anchor.get(person)
            if prev is None or m_dep < prev["minutes"]:
                departure_anchor[person] = {"minutes": m_dep, "date": d_dep, "fact": f}

        # Step 2: look for evidence placing that person on the scene after the anchor.
        # Report only the single latest such sighting per person — several badge swipes in
        # one evening are one refuted alibi, not five separate contradictions.
        for person, anchor in departure_anchor.items():
            m_dep, d_dep = anchor["minutes"], anchor["date"]
            latest = None
            for f_seen in facts:
                if f_seen is anchor["fact"] or f_seen.get("name") != person:
                    continue
                # The later record must place them somewhere, not confirm their absence.
                if _is_absence(f_seen.get("claimed_location")):
                    continue
                # Use the START of a presence span: the most conservative reading, so a
                # long shift window cannot manufacture a conflict on its tail end.
                d_seen, m_seen, _ = _time_bounds(f_seen.get("claimed_time"))
                if m_seen is None or m_seen <= m_dep:
                    continue
                if d_dep and d_seen and d_dep != d_seen:
                    continue
                if latest is None or m_seen > latest[0]:
                    latest = (m_seen, f_seen)

            if latest is None:
                continue
            f_seen = latest[1]
            conflict_key1b = ("departure", person, m_dep, latest[0])
            if conflict_key1b in contradiction_set:
                continue
            contradiction_set.add(conflict_key1b)
            contradictions.append({
                "person": person,
                "conflict": (
                    f"Stated departure at '{anchor['fact'].get('claimed_time')}' is contradicted by "
                    f"evidence placing {person} at '{f_seen.get('claimed_location')}' at "
                    f"'{f_seen.get('claimed_time')}' — after the claimed departure."
                ),
                "severity": "CRITICAL"
            })
            changed = True
            # DERIVED FACT: the alibi itself is refuted.
            if kb.add(Predicate("RefutedAlibi", person,
                      {"reason": f"Placed on scene at {f_seen.get('claimed_time')} "
                                 f"after claiming departure at {anchor['fact'].get('claimed_time')}"},
                      source="derived")):
                logger.info(f"DERIVED: RefutedAlibi({person})")

        # ------ RULE 2: Witness Cross-Contradiction → Derived Unreliable ------
        # IF two different persons both have ClaimedLocation for a THIRD person at same time but different locations
        # THEN Unreliable(both witnesses)
        for f1 in facts:
            for f2 in facts:
                if f1.get("name") != f2.get("name") and f1.get("role") != f2.get("role"):
                    t1 = (f1.get("claimed_time") or "").lower()
                    t2 = (f2.get("claimed_time") or "").lower()
                    if t1 and t2 and t1 == t2:
                        n1_in_f2 = f1.get("name", "").lower() in (f2.get("notes") or "").lower()
                        if n1_in_f2:
                            loc1 = (f1.get("claimed_location") or "").lower()
                            if loc1 and loc1 not in (f2.get("notes") or "").lower():
                                conflict_key2 = ("cross", f1.get("name"), f2.get("name"))
                                if conflict_key2 not in contradiction_set:
                                    contradiction_set.add(conflict_key2)
                                    contradictions.append({
                                        "person": f1.get("name"),
                                        "conflict": f"Witness {f2.get('name')}'s statement conflicts with "
                                                    f"{f1.get('name')}'s claimed location at {f1.get('claimed_time')}.",
                                        "severity": "HIGH"
                                    })
                                    # DERIVED FACT: Flag conflicting witness as potentially unreliable
                                    if kb.add(Predicate("Unreliable", f2.get("name"), 
                                              {"reason": f"Contradicts {f1.get('name')}'s statement"}, source="derived")):
                                        changed = True
                                        logger.info(f"DERIVED: Unreliable({f2.get('name')})")

        # ------ RULE 3: Uncorroborated Alibi → Derived Uncorroborated ------
        # IF Role(P, "Suspect") AND NOT Corroborated(P)
        # THEN Uncorroborated(P)
        for pred in kb.query("Role"):
            if pred.arguments.get("role", "").lower() == "suspect":
                person = pred.subject
                if not kb.exists("Corroborated", person) and not kb.exists("Uncorroborated", person):
                    if kb.add(Predicate("Uncorroborated", person, {}, source="derived")):
                        changed = True
                        logger.info(f"DERIVED: Uncorroborated({person})")

        # ------ RULE 4: Motive + Access → Derived HighRisk ------
        # IF HasMotive(P, _) AND HasAccess(P, _)
        # THEN HighRisk(P)
        for pred in kb.query("HasMotive"):
            person = pred.subject
            if kb.exists("HasAccess", person) and not kb.exists("HighRisk", person):
                if kb.add(Predicate("HighRisk", person, 
                          {"reason": "Has both motive and direct access"}, source="derived")):
                    changed = True
                    logger.info(f"DERIVED: HighRisk({person})")

        # ------ RULE 5: Unreliable Corroboration Discount ------
        # IF Corroborated(P) AND the corroborating witness is Unreliable
        # THEN DiscountedCorroboration(P)
        for pred in kb.query("Corroborated"):
            person = pred.subject
            # Check if any witness who mentioned corroboration is now unreliable
            for f in facts:
                if f.get("name") != person and f.get("corroborated_by_witness") is False:
                    if f.get("name") and kb.exists("Unreliable", f.get("name")):
                        if not kb.exists("DiscountedCorroboration", person):
                            if kb.add(Predicate("DiscountedCorroboration", person,
                                      {"reason": f"Corroborating witness {f.get('name')} flagged as unreliable"},
                                      source="derived")):
                                changed = True
                                logger.info(f"DERIVED: DiscountedCorroboration({person})")

    logger.info(f"Forward chaining completed in {iteration} iterations. "
                f"KB final size: {kb.size()}, Contradictions: {len(contradictions)}, "
                f"Derived facts: {len(kb.get_derived())}")

    derived_descriptions = [repr(p) for p in kb.get_derived()]

    return {
        "contradictions": contradictions,
        "derived_facts": derived_descriptions,
        "iterations": iteration,
        "kb": kb
    }
