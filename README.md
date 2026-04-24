# 🚀 Catalyst Talent Agent

**AI-Powered Talent Scouting & Engagement Agent**

> Built for the **Deccan AI Catalyst Hackathon 2026**

---

## 🎯 What It Does

Catalyst Talent Agent is an end-to-end AI agent that automates the early stages of technical recruiting:

1. **📝 JD Parsing** — Takes a raw job description and uses LLM to extract structured requirements (skills, experience, location)
2. **🎯 Candidate Discovery** — Matches candidates from a pool of 50 synthetic Indian tech professionals using weighted multi-dimensional scoring
3. **💬 Engagement Simulation** — Crafts personalized outreach messages and simulates candidate responses to gauge interest
4. **📊 Ranked Shortlist** — Produces a final ranked shortlist scored on **Match Score (55%)** + **Interest Score (45%)**

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Job Description                        │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│  JD Parser (Groq LLM)                                    │
│  → Extracts: skills, experience, location, role           │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│  Candidate Matcher                                        │
│  → Skill Match (60%) + Experience Fit (25%) + Location (15%)│
│  → Screens 50 candidates → Top N                          │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│  Engagement Agent (Groq LLM)                              │
│  → Personalized outreach → Simulated response → Interest  │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│  Scoring Engine                                           │
│  → Final Score = Match (55%) + Interest (45%)              │
│  → Ranked shortlist with recommendations                   │
└──────────────────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **LLM** | Groq API — Llama 3.3 70B Versatile (Free Tier) |
| **Backend** | Python 3.11 · FastAPI |
| **Frontend** | Streamlit |
| **Testing** | pytest |
| **Containerization** | Docker · Docker Compose |

---

## 📁 Project Structure

```
catalyst-talent-agent/
├── agent/
│   ├── __init__.py
│   ├── jd_parser.py            # LLM-powered JD extraction
│   ├── candidate_matcher.py    # Multi-dimensional candidate scoring
│   ├── engagement_agent.py     # Conversational outreach simulation
│   └── scoring_engine.py       # Final ranking & recommendations
├── data/
│   └── synthetic_candidates.json   # 50 realistic Indian tech candidates
├── api/
│   ├── __init__.py
│   └── routes.py               # FastAPI REST endpoints
├── ui/
│   └── app.py                  # Streamlit dashboard
├── tests/
│   └── test_agents.py          # Unit tests
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- A free [Groq API key](https://console.groq.com)

### 1. Clone & Install

```bash
cd catalyst-talent-agent
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### 3. Run the Streamlit UI

```bash
streamlit run ui/app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

### 4. Run the FastAPI Backend (Optional)

```bash
uvicorn api.routes:app --reload
```

API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

---

## 🐳 Docker

```bash
# Build and run both services
docker-compose up --build

# UI → http://localhost:8501
# API → http://localhost:8000
```

---

## 🧪 Tests

```bash
pytest tests/test_agents.py -v
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/candidates` | List all 50 candidates |
| `POST` | `/api/parse-jd` | Parse a job description |
| `POST` | `/api/match` | Match candidates against parsed JD |
| `POST` | `/api/pipeline` | Run full end-to-end pipeline |

### Example: Full Pipeline

```bash
curl -X POST http://localhost:8000/api/pipeline \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "Looking for a Senior Python Developer in Bangalore with 4-7 years experience in Django, PostgreSQL, Docker, and AWS.",
    "match_top_n": 10,
    "engage_top_n": 5
  }'
```

---

## 📊 Scoring Methodology

### Match Score (0–100)
| Dimension | Weight | How It Works |
|-----------|--------|-------------|
| Skill Match | 60% | Required skills = 80pts, Preferred = 20pts |
| Experience Fit | 25% | 100 if in range, linear decay outside |
| Location Match | 15% | Same city=100, Relocate=60, Remote=80 |

### Interest Score (0–100)
- Generated via LLM-simulated conversation
- Considers: career progression, tech alignment, location preference, compensation

### Final Score
```
Final Score = (Match Score × 0.55) + (Interest Score × 0.45)
```

---

## 🙏 Acknowledgments

- **Deccan AI** for organizing the Catalyst Hackathon
- **Groq** for providing free-tier LLM inference
- **Meta** for the Llama 3.3 model

---

<p align="center">
  Built with ❤️ for the Deccan AI Catalyst Hackathon 2026
</p>
