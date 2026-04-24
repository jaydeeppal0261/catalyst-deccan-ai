"""
Catalyst Talent Agent — Streamlit UI

A polished interface for the AI-powered talent scouting pipeline.
"""

import streamlit as st
import json
import time
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.jd_parser import parse_jd
from agent.candidate_matcher import match_candidates, load_candidates
from agent.engagement_agent import engage_top_candidates
from agent.scoring_engine import compute_final_scores, get_shortlist_as_dicts, generate_shortlist_summary


# ── Page Config ────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Catalyst Talent Agent",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    .stApp {
        font-family: 'Inter', sans-serif;
    }
    
    .main-header {
        text-align: center;
        padding: 1.5rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
    }
    
    .main-header h1 {
        color: white !important;
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0.3rem;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.85);
        font-size: 1.05rem;
    }
    
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.07);
    }
    
    .metric-card h3 {
        font-size: 2rem;
        font-weight: 700;
        color: #4a5568;
        margin: 0;
    }
    
    .metric-card p {
        color: #718096;
        font-size: 0.85rem;
        margin: 0;
    }
    
    .candidate-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        border-left: 4px solid #667eea;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    
    .score-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    
    .score-high { background: #c6f6d5; color: #276749; }
    .score-med  { background: #fefcbf; color: #975a16; }
    .score-low  { background: #fed7d7; color: #9b2c2c; }
    
    div[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    
    div[data-testid="stSidebar"] .stMarkdown {
        color: #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)


# ── Header ─────────────────────────────────────────────────────────────

st.markdown("""
<div class="main-header">
    <h1>🚀 Catalyst Talent Agent</h1>
    <p>AI-Powered Talent Scouting & Engagement — Deccan AI Catalyst Hackathon</p>
</div>
""", unsafe_allow_html=True)


# ── Sidebar ────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    
    match_top_n = st.slider("Candidates to match", 5, 20, 10)
    engage_top_n = st.slider("Candidates to engage", 3, 10, 5)
    
    st.markdown("---")
    st.markdown("### 📊 Candidate Pool")
    candidates_pool = load_candidates()
    st.metric("Total Candidates", len(candidates_pool))
    
    locations = set(c["location"] for c in candidates_pool)
    st.markdown(f"**Cities:** {', '.join(sorted(locations))}")
    
    avg_exp = sum(c["experience_years"] for c in candidates_pool) / len(candidates_pool)
    st.metric("Avg Experience", f"{avg_exp:.1f} years")
    
    st.markdown("---")
    st.markdown("### 🧠 Powered By")
    st.markdown("**LLM:** Groq — Llama 3.3 70B")
    st.markdown("**Stack:** Python · FastAPI · Streamlit")
    
    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; color:#718096; font-size:0.8rem;'>"
        "Built for Deccan AI Catalyst Hackathon 2026"
        "</div>",
        unsafe_allow_html=True,
    )


# ── Sample JDs ─────────────────────────────────────────────────────────

SAMPLE_JDS = {
    "Select a sample...": "",
    "Senior Python Backend Engineer": """We are looking for a Senior Python Backend Engineer to join our team in Bangalore.

Requirements:
- 4-7 years of experience in backend development
- Strong proficiency in Python, Django or FastAPI
- Experience with PostgreSQL, Redis, and Docker
- Familiarity with AWS services (EC2, S3, Lambda)
- Knowledge of CI/CD pipelines

Nice to have:
- Experience with Kafka or RabbitMQ
- Kubernetes experience
- Contributions to open-source projects""",
    
    "ML Engineer — NLP": """Hiring a Machine Learning Engineer specializing in NLP for our Hyderabad office.

Requirements:
- 3-6 years experience in ML/NLP
- Strong Python skills with TensorFlow or PyTorch
- Experience with NLP techniques: text classification, NER, sentiment analysis
- Hands-on with Transformers, Hugging Face, BERT/GPT models
- SQL and data pipeline experience

Preferred:
- Experience deploying ML models to production
- Familiarity with LLMs and prompt engineering
- Published research papers""",
    
    "Full Stack Developer (React + Node)": """Looking for a Full Stack Developer for our Mumbai engineering team.

Requirements:
- 3-5 years of full-stack development experience
- Proficiency in React, TypeScript, and Node.js
- Experience with PostgreSQL or MongoDB
- Familiarity with Docker and cloud platforms (AWS/GCP)
- Strong understanding of REST APIs and GraphQL

Nice to have:
- Next.js experience
- Redis caching
- CI/CD pipeline setup""",
}


# ── Main Content ───────────────────────────────────────────────────────

st.markdown("### 📝 Enter Job Description")

sample = st.selectbox("Or load a sample JD:", list(SAMPLE_JDS.keys()))
jd_text = st.text_area(
    "Job Description",
    value=SAMPLE_JDS.get(sample, ""),
    height=250,
    placeholder="Paste a job description here...",
)

col1, col2 = st.columns([1, 4])
with col1:
    run_pipeline = st.button("🚀 Run Pipeline", type="primary", use_container_width=True)
with col2:
    st.caption("This will parse the JD → match candidates → simulate engagement → produce ranked shortlist")


# ── Pipeline Execution ─────────────────────────────────────────────────

if run_pipeline and jd_text.strip():
    
    # ── Step 1: Parse JD ───────────────────────────────────────────────
    with st.status("🔍 Parsing job description...", expanded=True) as status:
        start = time.time()
        
        st.write("Sending JD to Llama 3.3 70B for extraction...")
        try:
            parsed_jd = parse_jd(jd_text)
        except Exception as e:
            st.error(f"❌ JD Parsing failed: {e}")
            st.info("Make sure your GROQ_API_KEY is set in the .env file.")
            st.stop()
        
        st.write("✅ JD parsed successfully!")
        status.update(label="✅ JD Parsed", state="complete")
    
    # Display parsed JD
    with st.expander("📋 Parsed JD Requirements", expanded=True):
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"**Title:** {parsed_jd.get('title', 'N/A')}")
            st.markdown(f"**Location:** {parsed_jd.get('location', 'N/A')}")
            st.markdown(f"**Experience:** {parsed_jd.get('min_experience_years', '?')} – {parsed_jd.get('max_experience_years', '?')} years")
        with col_b:
            st.markdown("**Required Skills:**")
            req_skills = parsed_jd.get("required_skills", [])
            st.markdown(" ".join([f"`{s}`" for s in req_skills]) if req_skills else "_None extracted_")
            st.markdown("**Preferred Skills:**")
            pref_skills = parsed_jd.get("preferred_skills", [])
            st.markdown(" ".join([f"`{s}`" for s in pref_skills]) if pref_skills else "_None extracted_")
    
    # ── Step 2: Match Candidates ───────────────────────────────────────
    with st.status(f"🎯 Matching against {len(candidates_pool)} candidates...", expanded=True) as status:
        matched = match_candidates(parsed_jd, top_n=match_top_n)
        st.write(f"✅ Found top {len(matched)} matches!")
        status.update(label=f"✅ Matched {len(matched)} Candidates", state="complete")
    
    # ── Step 3: Engage Candidates ──────────────────────────────────────
    with st.status(f"💬 Engaging top {engage_top_n} candidates...", expanded=True) as status:
        st.write("Simulating personalized outreach conversations...")
        try:
            engaged = engage_top_candidates(matched, parsed_jd, top_n=engage_top_n)
        except Exception as e:
            st.error(f"❌ Engagement failed: {e}")
            st.info("This may be a Groq rate limit. Try reducing 'Candidates to engage'.")
            st.stop()
        st.write(f"✅ Engaged {len(engaged)} candidates!")
        status.update(label=f"✅ Engaged {len(engaged)} Candidates", state="complete")
    
    # ── Step 4: Score & Rank ───────────────────────────────────────────
    with st.status("📊 Computing final scores...", expanded=True) as status:
        ranked = compute_final_scores(engaged)
        elapsed = round(time.time() - start, 2)
        st.write(f"✅ Pipeline completed in {elapsed}s")
        status.update(label=f"✅ Ranked in {elapsed}s", state="complete")
    
    # ── Results ────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("## 🏆 Final Shortlist")
    
    # Summary metrics
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            '<div class="metric-card"><h3>50</h3><p>Candidates Screened</p></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="metric-card"><h3>{len(matched)}</h3><p>Candidates Matched</p></div>',
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f'<div class="metric-card"><h3>{len(engaged)}</h3><p>Candidates Engaged</p></div>',
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f'<div class="metric-card"><h3>{elapsed}s</h3><p>Pipeline Time</p></div>',
            unsafe_allow_html=True,
        )
    
    st.markdown("")
    
    # Candidate cards
    for c in ranked:
        score = c["final_score"]
        badge_class = "score-high" if score >= 75 else ("score-med" if score >= 55 else "score-low")
        
        with st.container():
            cols = st.columns([0.5, 3, 1.5, 1.5, 1.5])
            with cols[0]:
                st.markdown(f"### #{c['rank']}")
            with cols[1]:
                st.markdown(f"**{c['name']}**")
                st.caption(f"{c['current_role']} @ {c['current_company']} · {c['location']} · {c['experience_years']} yrs")
            with cols[2]:
                st.metric("Match", f"{c['match_score']:.0f}")
            with cols[3]:
                st.metric("Interest", f"{c.get('interest_score', 'N/A')}")
            with cols[4]:
                st.metric("Final", f"{c['final_score']:.0f}")
        
        rec = c.get("recommendation", "")
        st.markdown(f"> {rec}")
        
        # Expandable details
        with st.expander(f"View details for {c['name']}"):
            tab1, tab2, tab3 = st.tabs(["💬 Conversation", "📊 Scores", "👤 Profile"])
            
            with tab1:
                engagement = c.get("engagement", {})
                conv = engagement.get("conversation", [])
                for msg in conv:
                    role_icon = "🤖" if msg["role"] == "recruiter" else "👤"
                    st.markdown(f"**{role_icon} {msg['role'].title()}:**")
                    st.info(msg["message"]) if msg["role"] == "recruiter" else st.success(msg["message"])
                
                signals = engagement.get("interest_signals", "")
                if signals:
                    st.markdown(f"**📍 Interest Signals:** {signals}")
            
            with tab2:
                bd = c.get("score_breakdown", {})
                score_cols = st.columns(3)
                with score_cols[0]:
                    st.metric("Skill Match", f"{bd.get('skill_score', 0):.0f}/100")
                with score_cols[1]:
                    st.metric("Experience Fit", f"{bd.get('experience_score', 0):.0f}/100")
                with score_cols[2]:
                    st.metric("Location Match", f"{bd.get('location_score', 0):.0f}/100")
            
            with tab3:
                st.markdown(f"**Skills:** {', '.join(c.get('skills', []))}")
                st.markdown(f"**Education:** {c.get('education', 'N/A')}")
                st.markdown(f"**Expected CTC:** {c.get('expected_ctc', 'N/A')}")
                st.markdown(f"**Notice Period:** {c.get('notice_period', 'N/A')}")
                st.markdown(f"**Willing to Relocate:** {'Yes' if c.get('willing_to_relocate') else 'No'}")
                st.markdown(f"**Summary:** {c.get('summary', '')}")
        
        st.markdown("---")
    
    # Download JSON
    shortlist_data = get_shortlist_as_dicts(ranked)
    st.download_button(
        label="📥 Download Shortlist (JSON)",
        data=json.dumps(shortlist_data, indent=2),
        file_name="catalyst_shortlist.json",
        mime="application/json",
    )

elif run_pipeline:
    st.warning("⚠️ Please enter a job description first.")
