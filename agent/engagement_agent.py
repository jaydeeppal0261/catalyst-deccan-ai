"""
Engagement Agent — Simulates conversational outreach with candidates using Groq LLM.

The agent:
  1. Crafts a personalized outreach message for each candidate
  2. Simulates the candidate's response based on their profile
  3. Assesses interest level from the simulated conversation
  4. Returns an interest_score (0–100) and conversation transcript
"""

import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


RECRUITER_PROMPT = """You are an expert tech recruiter crafting a personalized outreach message.

Given the candidate profile and job details below, write a short, warm, professional outreach message (3-4 sentences max).
Be specific about why this candidate is a great fit. Mention their current role/company and relevant skills.

Candidate: {candidate_summary}
Current Role: {current_role} at {current_company}
Key Skills: {skills}

Job Title: {job_title}
Job Summary: {role_summary}
Location: {location}

Write ONLY the outreach message, nothing else."""


CANDIDATE_RESPONSE_PROMPT = """You are simulating a real tech professional's response to a recruiter message.

Your profile:
- Name: {name}
- Current Role: {current_role} at {current_company}
- Experience: {experience_years} years
- Location: {location}
- Expected CTC: {expected_ctc}
- Notice Period: {notice_period}
- Willing to Relocate: {willing_to_relocate}

The recruiter sent you this message about a {job_title} role ({job_location}):
\"\"\"{outreach_message}\"\"\"

Respond naturally as this professional would. Consider:
- If the role is a step up or lateral move
- Location preferences vs job location
- If the tech stack aligns with your interests
- Be realistic — not everyone is interested

Write ONLY the candidate's reply (2-4 sentences), nothing else."""


INTEREST_ASSESSMENT_PROMPT = """Analyze this recruiter-candidate conversation and assess the candidate's interest level.

Recruiter: {outreach}
Candidate: {response}

Rate the candidate's interest on a scale of 0-100 and explain briefly.

Return ONLY valid JSON:
{{"interest_score": <0-100>, "interest_signals": "<brief explanation of positive/negative signals>"}}
"""


def engage_candidate(candidate: dict, parsed_jd: dict) -> dict:
    """
    Simulate a full engagement cycle with a single candidate.
    
    Args:
        candidate: Candidate dict from the matcher.
        parsed_jd: Parsed JD dict.
        
    Returns:
        dict with: outreach_message, candidate_response, interest_score,
        interest_signals, conversation transcript.
    """
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    
    # Step 1: Generate personalized outreach
    outreach_msg = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{
            "role": "user",
            "content": RECRUITER_PROMPT.format(
                candidate_summary=candidate.get("summary", ""),
                current_role=candidate["current_role"],
                current_company=candidate["current_company"],
                skills=", ".join(candidate["skills"][:6]),
                job_title=parsed_jd.get("title", ""),
                role_summary=parsed_jd.get("role_summary", ""),
                location=parsed_jd.get("location", "Remote"),
            ),
        }],
        temperature=0.7,
        max_tokens=300,
    ).choices[0].message.content.strip()
    
    # Step 2: Simulate candidate response
    candidate_resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{
            "role": "user",
            "content": CANDIDATE_RESPONSE_PROMPT.format(
                name=candidate["name"],
                current_role=candidate["current_role"],
                current_company=candidate["current_company"],
                experience_years=candidate["experience_years"],
                location=candidate["location"],
                expected_ctc=candidate.get("expected_ctc", "Not specified"),
                notice_period=candidate.get("notice_period", "Not specified"),
                willing_to_relocate=candidate.get("willing_to_relocate", False),
                job_title=parsed_jd.get("title", ""),
                job_location=parsed_jd.get("location", "Remote"),
                outreach_message=outreach_msg,
            ),
        }],
        temperature=0.8,
        max_tokens=300,
    ).choices[0].message.content.strip()
    
    # Step 3: Assess interest level
    assessment_raw = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{
            "role": "user",
            "content": INTEREST_ASSESSMENT_PROMPT.format(
                outreach=outreach_msg,
                response=candidate_resp,
            ),
        }],
        temperature=0.1,
        max_tokens=200,
    ).choices[0].message.content.strip()
    
    # Parse assessment
    if assessment_raw.startswith("```"):
        assessment_raw = assessment_raw.split("\n", 1)[1].rsplit("```", 1)[0]
    
    try:
        assessment = json.loads(assessment_raw)
    except json.JSONDecodeError:
        assessment = {"interest_score": 50, "interest_signals": "Could not parse assessment"}
    
    return {
        "outreach_message": outreach_msg,
        "candidate_response": candidate_resp,
        "interest_score": assessment.get("interest_score", 50),
        "interest_signals": assessment.get("interest_signals", ""),
        "conversation": [
            {"role": "recruiter", "message": outreach_msg},
            {"role": "candidate", "message": candidate_resp},
        ],
    }


def engage_top_candidates(candidates: list[dict], parsed_jd: dict, top_n: int = 5) -> list[dict]:
    """
    Engage with the top N candidates from the matched list.
    
    Args:
        candidates: Ranked candidate list from candidate_matcher.
        parsed_jd: Parsed JD dict.
        top_n: Number of candidates to engage.
        
    Returns:
        List of candidates augmented with engagement results.
    """
    engaged = []
    for candidate in candidates[:top_n]:
        engagement = engage_candidate(candidate, parsed_jd)
        engaged.append({
            **candidate,
            "engagement": engagement,
            "interest_score": engagement["interest_score"],
        })
    return engaged
