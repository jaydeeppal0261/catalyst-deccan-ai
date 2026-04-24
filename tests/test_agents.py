"""
Tests for the Catalyst Talent Agent modules.
Run with: pytest tests/test_agents.py -v
"""

import json
import os
import sys
import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.candidate_matcher import (
    load_candidates,
    match_candidates,
    _skill_score,
    _experience_score,
    _location_score,
)
from agent.scoring_engine import compute_final_scores, generate_shortlist_summary


# ── Candidate Loading ──────────────────────────────────────────────────

class TestCandidateLoading:
    def test_load_candidates_returns_list(self):
        candidates = load_candidates()
        assert isinstance(candidates, list)

    def test_load_candidates_has_50(self):
        candidates = load_candidates()
        assert len(candidates) == 50

    def test_candidate_has_required_fields(self):
        candidates = load_candidates()
        required_fields = {"id", "name", "email", "location", "current_role",
                           "current_company", "experience_years", "skills"}
        for c in candidates:
            assert required_fields.issubset(c.keys()), f"Missing fields in candidate {c.get('id')}"

    def test_all_candidates_have_skills(self):
        candidates = load_candidates()
        for c in candidates:
            assert len(c["skills"]) > 0, f"Candidate {c['name']} has no skills"


# ── Skill Scoring ──────────────────────────────────────────────────────

class TestSkillScoring:
    def test_perfect_match(self):
        score = _skill_score(["python", "django"], ["python", "django"], [])
        assert score == 80.0

    def test_no_match(self):
        score = _skill_score(["java", "spring"], ["python", "django"], [])
        assert score == 0.0

    def test_partial_match(self):
        score = _skill_score(["python", "java"], ["python", "django"], [])
        assert 0 < score < 80

    def test_preferred_skills_bonus(self):
        score_without = _skill_score(["python", "django"], ["python", "django"], [])
        score_with = _skill_score(["python", "django", "kafka"], ["python", "django"], ["kafka"])
        assert score_with > score_without

    def test_empty_jd_skills(self):
        score = _skill_score(["python"], [], [])
        assert score == 50.0  # neutral


# ── Experience Scoring ─────────────────────────────────────────────────

class TestExperienceScoring:
    def test_within_range(self):
        assert _experience_score(5, 3, 7) == 100.0

    def test_at_min_boundary(self):
        assert _experience_score(3, 3, 7) == 100.0

    def test_at_max_boundary(self):
        assert _experience_score(7, 3, 7) == 100.0

    def test_under_experienced(self):
        score = _experience_score(1, 3, 7)
        assert 0 < score < 100

    def test_over_experienced(self):
        score = _experience_score(12, 3, 7)
        assert 0 < score < 100

    def test_way_under_returns_zero(self):
        score = _experience_score(0, 10, 15)
        assert score == 0.0


# ── Location Scoring ──────────────────────────────────────────────────

class TestLocationScoring:
    def test_same_city(self):
        assert _location_score("Bangalore", "Bangalore", False) == 100.0

    def test_remote_jd(self):
        assert _location_score("Mumbai", "Remote", False) == 80.0

    def test_different_city_willing(self):
        assert _location_score("Delhi", "Bangalore", True) == 60.0

    def test_different_city_not_willing(self):
        assert _location_score("Delhi", "Bangalore", False) == 20.0


# ── Candidate Matching ─────────────────────────────────────────────────

class TestCandidateMatching:
    SAMPLE_JD = {
        "title": "Python Backend Developer",
        "required_skills": ["python", "django", "postgresql", "docker"],
        "preferred_skills": ["aws", "redis"],
        "min_experience_years": 3,
        "max_experience_years": 7,
        "location": "Bangalore",
    }

    def test_returns_correct_count(self):
        results = match_candidates(self.SAMPLE_JD, top_n=5)
        assert len(results) == 5

    def test_results_are_sorted_descending(self):
        results = match_candidates(self.SAMPLE_JD, top_n=10)
        scores = [r["match_score"] for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_results_have_match_score(self):
        results = match_candidates(self.SAMPLE_JD, top_n=3)
        for r in results:
            assert "match_score" in r
            assert 0 <= r["match_score"] <= 100

    def test_results_have_score_breakdown(self):
        results = match_candidates(self.SAMPLE_JD, top_n=1)
        bd = results[0]["score_breakdown"]
        assert "skill_score" in bd
        assert "experience_score" in bd
        assert "location_score" in bd


# ── Scoring Engine ─────────────────────────────────────────────────────

class TestScoringEngine:
    def test_compute_final_scores(self):
        candidates = [
            {"name": "A", "match_score": 80, "interest_score": 90,
             "current_role": "Dev", "current_company": "X",
             "experience_years": 5, "location": "BLR", "skills": []},
            {"name": "B", "match_score": 90, "interest_score": 40,
             "current_role": "Dev", "current_company": "Y",
             "experience_years": 3, "location": "DEL", "skills": []},
        ]
        ranked = compute_final_scores(candidates)
        assert ranked[0]["rank"] == 1
        assert ranked[1]["rank"] == 2
        assert all("final_score" in c for c in ranked)
        assert all("recommendation" in c for c in ranked)

    def test_final_score_formula(self):
        candidates = [
            {"name": "Test", "match_score": 80, "interest_score": 60,
             "current_role": "Dev", "current_company": "X",
             "experience_years": 5, "location": "BLR", "skills": []},
        ]
        ranked = compute_final_scores(candidates)
        expected = round(80 * 0.55 + 60 * 0.45, 2)
        assert ranked[0]["final_score"] == expected

    def test_generate_summary(self):
        candidates = [
            {"name": "Test", "match_score": 80, "interest_score": 60,
             "final_score": 71.0, "rank": 1,
             "recommendation": "🟡 Potential Fit",
             "current_role": "Dev", "current_company": "X",
             "experience_years": 5, "location": "BLR"},
        ]
        summary = generate_shortlist_summary(candidates)
        assert "Test" in summary
        assert "SHORTLIST REPORT" in summary
