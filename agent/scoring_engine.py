"""
Scoring Engine — Combines Match Score + Interest Score into a final ranked shortlist.

Final Score = (match_score × 0.55) + (interest_score × 0.45)

This weighting ensures technical fit matters most, but genuine candidate
interest heavily influences final ranking — mirroring real recruiting outcomes.
"""


def compute_final_scores(engaged_candidates: list[dict]) -> list[dict]:
    """
    Compute final composite score and produce the ranked shortlist.
    
    Args:
        engaged_candidates: List of candidates with match_score and interest_score.
        
    Returns:
        Sorted list with final_score, rank, and recommendation fields added.
    """
    for c in engaged_candidates:
        match = c.get("match_score", 0)
        interest = c.get("interest_score", 50)
        c["final_score"] = round(match * 0.55 + interest * 0.45, 2)
    
    # Sort descending by final score
    engaged_candidates.sort(key=lambda x: x["final_score"], reverse=True)
    
    # Assign ranks and recommendation tiers
    for i, c in enumerate(engaged_candidates, 1):
        c["rank"] = i
        c["recommendation"] = _tier(c["final_score"])
    
    return engaged_candidates


def _tier(score: float) -> str:
    """Map final score to a recommendation tier."""
    if score >= 75:
        return "🟢 Strong Hire — Proceed to Interview"
    elif score >= 55:
        return "🟡 Potential Fit — Worth Exploring"
    elif score >= 35:
        return "🟠 Weak Match — Consider if Pool is Limited"
    else:
        return "🔴 Not Recommended"


def generate_shortlist_summary(ranked: list[dict]) -> str:
    """
    Generate a human-readable summary of the ranked shortlist.
    
    Args:
        ranked: Output from compute_final_scores().
        
    Returns:
        Formatted string summary.
    """
    lines = ["=" * 70]
    lines.append("  CATALYST TALENT AGENT — SHORTLIST REPORT")
    lines.append("=" * 70)
    lines.append("")
    
    for c in ranked:
        lines.append(f"  #{c['rank']}  {c['name']}")
        lines.append(f"      Role: {c['current_role']} @ {c['current_company']}")
        lines.append(f"      Exp:  {c['experience_years']} yrs | Location: {c['location']}")
        lines.append(f"      Match Score:    {c['match_score']:.1f} / 100")
        lines.append(f"      Interest Score: {c.get('interest_score', 'N/A')}")
        lines.append(f"      Final Score:    {c['final_score']:.1f} / 100")
        lines.append(f"      ➜ {c['recommendation']}")
        lines.append("")
    
    lines.append("=" * 70)
    return "\n".join(lines)


def get_shortlist_as_dicts(ranked: list[dict]) -> list[dict]:
    """
    Return a clean list of dicts suitable for JSON/API output.
    """
    return [
        {
            "rank": c["rank"],
            "name": c["name"],
            "current_role": c["current_role"],
            "current_company": c["current_company"],
            "experience_years": c["experience_years"],
            "location": c["location"],
            "skills": c["skills"],
            "match_score": c["match_score"],
            "interest_score": c.get("interest_score", None),
            "final_score": c["final_score"],
            "recommendation": c["recommendation"],
            "score_breakdown": c.get("score_breakdown", {}),
            "engagement": c.get("engagement", {}),
        }
        for c in ranked
    ]
