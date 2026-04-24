"""
FastAPI routes for the Catalyst Talent Agent API.

Endpoints:
  POST /api/parse-jd         — Parse a job description
  POST /api/match            — Match candidates against a parsed JD
  POST /api/engage           — Engage top candidates with outreach simulation
  POST /api/pipeline         — Run the full pipeline end-to-end
  GET  /api/candidates       — List all synthetic candidates
  GET  /api/health           — Health check
"""

import os
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent.jd_parser import parse_jd
from agent.candidate_matcher import match_candidates, load_candidates
from agent.engagement_agent import engage_top_candidates
from agent.scoring_engine import compute_final_scores, get_shortlist_as_dicts

app = FastAPI(
    title="Catalyst Talent Agent API",
    description="AI-Powered Talent Scouting & Engagement Agent",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response Models ──────────────────────────────────────────

class JDInput(BaseModel):
    job_description: str = Field(..., min_length=20, description="Raw job description text")

class MatchRequest(BaseModel):
    parsed_jd: dict = Field(..., description="Output from /api/parse-jd")
    top_n: int = Field(10, ge=1, le=50, description="Number of candidates to return")

class PipelineRequest(BaseModel):
    job_description: str = Field(..., min_length=20)
    match_top_n: int = Field(10, ge=1, le=50)
    engage_top_n: int = Field(5, ge=1, le=20)


# ── Endpoints ──────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Catalyst Talent Agent",
        "groq_model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    }


@app.get("/api/candidates")
def list_candidates():
    """Return the full synthetic candidate pool."""
    return {"candidates": load_candidates(), "total": len(load_candidates())}


@app.post("/api/parse-jd")
def api_parse_jd(req: JDInput):
    """Parse a job description into structured requirements."""
    try:
        parsed = parse_jd(req.job_description)
        return {"parsed_jd": parsed}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"JD parsing failed: {str(e)}")


@app.post("/api/match")
def api_match(req: MatchRequest):
    """Match candidates against parsed JD requirements."""
    try:
        matched = match_candidates(req.parsed_jd, top_n=req.top_n)
        return {"matched_candidates": matched, "total_matched": len(matched)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Matching failed: {str(e)}")


@app.post("/api/pipeline")
def api_pipeline(req: PipelineRequest):
    """Run the full talent scouting pipeline end-to-end."""
    try:
        start = time.time()
        
        # Step 1: Parse JD
        parsed_jd = parse_jd(req.job_description)
        
        # Step 2: Match candidates
        matched = match_candidates(parsed_jd, top_n=req.match_top_n)
        
        # Step 3: Engage top candidates
        engaged = engage_top_candidates(matched, parsed_jd, top_n=req.engage_top_n)
        
        # Step 4: Score and rank
        ranked = compute_final_scores(engaged)
        shortlist = get_shortlist_as_dicts(ranked)
        
        elapsed = round(time.time() - start, 2)
        
        return {
            "parsed_jd": parsed_jd,
            "shortlist": shortlist,
            "pipeline_time_seconds": elapsed,
            "candidates_screened": len(load_candidates()),
            "candidates_matched": len(matched),
            "candidates_engaged": len(engaged),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("API_PORT", 8000)))
