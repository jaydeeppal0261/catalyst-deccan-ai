"""
JD Parser — Uses Groq LLM to extract structured requirements from a job description.
"""

import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

SYSTEM_PROMPT = """You are an expert HR recruiter AI. Given a job description, extract the following fields as JSON:

{
  "title": "Job title",
  "required_skills": ["list", "of", "required", "skills"],
  "preferred_skills": ["list", "of", "nice-to-have", "skills"],
  "min_experience_years": <integer>,
  "max_experience_years": <integer>,
  "location": "preferred location or 'Remote'",
  "role_summary": "1-2 sentence summary of the role"
}

Rules:
- Extract ONLY technical and domain skills (e.g., Python, React, Machine Learning), not soft skills.
- If experience range is not specified, infer reasonable defaults from the seniority level.
- If location is not mentioned, set it to "Remote".
- Return ONLY valid JSON, no markdown fences, no extra text.
"""


def parse_jd(jd_text: str) -> dict:
    """
    Parse a job description string into structured requirements using Groq LLM.
    
    Args:
        jd_text: Raw job description text.
        
    Returns:
        dict with keys: title, required_skills, preferred_skills,
        min_experience_years, max_experience_years, location, role_summary.
    """
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Parse the following job description:\n\n{jd_text}"},
        ],
        temperature=0.1,
        max_tokens=1024,
    )
    
    raw = response.choices[0].message.content.strip()
    
    # Handle potential markdown fences in response
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]  # remove first line
        raw = raw.rsplit("```", 1)[0]  # remove last fence
    
    parsed = json.loads(raw)
    
    # Normalize fields
    parsed.setdefault("title", "Unknown Role")
    parsed.setdefault("required_skills", [])
    parsed.setdefault("preferred_skills", [])
    parsed.setdefault("min_experience_years", 0)
    parsed.setdefault("max_experience_years", 15)
    parsed.setdefault("location", "Remote")
    parsed.setdefault("role_summary", "")
    
    # Lowercase all skills for consistent matching
    parsed["required_skills"] = [s.lower().strip() for s in parsed["required_skills"]]
    parsed["preferred_skills"] = [s.lower().strip() for s in parsed["preferred_skills"]]
    
    return parsed


if __name__ == "__main__":
    sample_jd = """
    We are looking for a Senior Python Backend Engineer to join our team in Bangalore.
    
    Requirements:
    - 4-7 years of experience in backend development
    - Strong proficiency in Python, Django or FastAPI
    - Experience with PostgreSQL, Redis, and Docker
    - Familiarity with AWS services (EC2, S3, Lambda)
    - Knowledge of CI/CD pipelines
    
    Nice to have:
    - Experience with Kafka or RabbitMQ
    - Kubernetes experience
    - Contributions to open-source projects
    """
    result = parse_jd(sample_jd)
    print(json.dumps(result, indent=2))
