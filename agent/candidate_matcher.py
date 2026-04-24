"""
Candidate Matcher — Scores and ranks candidates against parsed JD requirements.

Matching dimensions:
  1. Skill Match (60%)  — overlap between candidate skills and required/preferred skills
  2. Experience Fit (25%) — how well candidate experience aligns with JD range
  3. Location Match (15%) — bonus for same-city candidates
"""

import json
import os
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "synthetic_candidates.json"


def load_candidates(path: str | None = None) -> list[dict]:
    """Load candidate pool from JSON file."""
    p = Path(path) if path else DATA_PATH
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def _skill_score(candidate_skills: list[str], required: list[str], preferred: list[str]) -> float:
    """
    Compute skill match score (0–100).
    - Each required skill match = equal share of 80 points
    - Each preferred skill match = equal share of 20 points
    """
    c_skills = {s.lower().strip() for s in candidate_skills}
    
    if not required and not preferred:
        return 50.0  # neutral if JD has no skills listed
    
    req_score = 0.0
    if required:
        matches = sum(1 for s in required if s in c_skills)
        req_score = (matches / len(required)) * 80
    
    pref_score = 0.0
    if preferred:
        matches = sum(1 for s in preferred if s in c_skills)
        pref_score = (matches / len(preferred)) * 20
    
    return min(req_score + pref_score, 100.0)


def _experience_score(candidate_exp: int, min_exp: int, max_exp: int) -> float:
    """
    Compute experience fit score (0–100).
    - Perfect fit (within range) = 100
    - Slight over/under = partial score with linear decay
    """
    if min_exp <= candidate_exp <= max_exp:
        return 100.0
    
    if candidate_exp < min_exp:
        gap = min_exp - candidate_exp
        return max(0.0, 100.0 - gap * 20)
    
    # Over-experienced
    gap = candidate_exp - max_exp
    return max(0.0, 100.0 - gap * 10)


def _location_score(candidate_loc: str, jd_loc: str, willing_to_relocate: bool) -> float:
    """
    Compute location match score (0–100).
    - Same city = 100
    - Different city but willing to relocate = 60
    - Remote JD = 80 for everyone
    - Different city, won't relocate = 20
    """
    if jd_loc.lower() == "remote":
        return 80.0
    
    if candidate_loc.lower() == jd_loc.lower():
        return 100.0
    
    if willing_to_relocate:
        return 60.0
    
    return 20.0


def match_candidates(parsed_jd: dict, top_n: int = 10, candidates: list[dict] | None = None) -> list[dict]:
    """
    Match and rank candidates against a parsed JD.
    
    Args:
        parsed_jd: Output from jd_parser.parse_jd()
        top_n: Number of top candidates to return
        candidates: Optional candidate list (defaults to loading from file)
        
    Returns:
        List of candidate dicts augmented with 'match_score' and score breakdown,
        sorted by match_score descending.
    """
    if candidates is None:
        candidates = load_candidates()
    
    required = parsed_jd.get("required_skills", [])
    preferred = parsed_jd.get("preferred_skills", [])
    min_exp = parsed_jd.get("min_experience_years", 0)
    max_exp = parsed_jd.get("max_experience_years", 15)
    location = parsed_jd.get("location", "Remote")
    
    scored = []
    for c in candidates:
        skill = _skill_score(c["skills"], required, preferred)
        exp = _experience_score(c["experience_years"], min_exp, max_exp)
        loc = _location_score(c["location"], location, c.get("willing_to_relocate", False))
        
        # Weighted combination
        match_score = round(skill * 0.60 + exp * 0.25 + loc * 0.15, 2)
        
        scored.append({
            **c,
            "match_score": match_score,
            "score_breakdown": {
                "skill_score": round(skill, 2),
                "experience_score": round(exp, 2),
                "location_score": round(loc, 2),
            },
        })
    
    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return scored[:top_n]


if __name__ == "__main__":
    sample_jd = {
        "title": "Senior Python Backend Engineer",
        "required_skills": ["python", "django", "postgresql", "docker", "aws"],
        "preferred_skills": ["kafka", "kubernetes"],
        "min_experience_years": 4,
        "max_experience_years": 7,
        "location": "Bangalore",
    }
    results = match_candidates(sample_jd, top_n=5)
    for r in results:
        print(f"{r['name']} — {r['match_score']} ({r['current_role']} @ {r['current_company']})")
        print(f"  Skills: {r['score_breakdown']['skill_score']}, Exp: {r['score_breakdown']['experience_score']}, Loc: {r['score_breakdown']['location_score']}")
