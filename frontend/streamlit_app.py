import sys
from pathlib import Path

# Add project root to sys.path so 'frontend' and 'backend' modules can be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import time
import httpx
import base64
import os
import json
from datetime import datetime

from frontend.components.verdict_badge import render_verdict_badge
from frontend.components.evidence_table import render_evidence_table
from frontend.components.progress_tracker import render_progress
from frontend.components.claim_card import render_claim_card

# --- Page Config ---
st.set_page_config(
    page_title="Real-Time Multimodal News Fact Checker",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS ---
def inject_custom_css():
    st.markdown("""
    <style>
        /* Import font */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        
        /* Base styling */
        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }
        
        /* Main background gradient */
        .stApp {
            background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
            color: #f8fafc;
        }
        
        /* Glassmorphism cards */
        .glass-card {
            background: rgba(30, 41, 59, 0.7);
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            margin-bottom: 1rem;
        }
        
        /* Header styling */
        h1, h2, h3, h4, h5, h6 {
            color: #f1f5f9 !important;
            font-weight: 600 !important;
        }
        
        /* Tabs styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 24px;
            background-color: transparent;
        }
        .stTabs [data-baseweb="tab"] {
            height: 50px;
            white-space: pre-wrap;
            background-color: transparent;
            border-radius: 4px 4px 0px 0px;
            gap: 1px;
            padding-top: 10px;
            padding-bottom: 10px;
        }
        .stTabs [aria-selected="true"] {
            background-color: rgba(255, 255, 255, 0.05);
            border-bottom: 2px solid #3b82f6;
            color: #3b82f6;
        }
        
        /* Button styling */
        .stButton>button {
            background-color: #3b82f6;
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.5rem 1rem;
            font-weight: 500;
            transition: all 0.2s ease;
        }
        .stButton>button:hover {
            background-color: #2563eb;
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
        }
        
        /* Sidebar styling */
        [data-testid="stSidebar"] {
            background-color: #0f172a;
            border-right: 1px solid rgba(255, 255, 255, 0.05);
        }
    </style>
    """, unsafe_allow_html=True)

inject_custom_css()

# --- Session State ---
if 'fact_check_id' not in st.session_state:
    st.session_state.fact_check_id = None
if 'result' not in st.session_state:
    st.session_state.result = None
if 'is_processing' not in st.session_state:
    st.session_state.is_processing = False
if 'language' not in st.session_state:
    st.session_state.language = 'English'
if 'backend_url' not in st.session_state:
    st.session_state.backend_url = 'http://localhost:8000'

# --- API Functions ---
def submit_text(text: str, lang: str):
    try:
        response = httpx.post(
            f"{st.session_state.backend_url}/api/fact-check/text",
            json={"text": text, "language": "bn" if lang == "বাংলা" else "en"},
            timeout=10.0
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def submit_url(url: str, lang: str):
    try:
        response = httpx.post(
            f"{st.session_state.backend_url}/api/fact-check/url",
            json={"url": url, "language": "bn" if lang == "বাংলা" else "en"},
            timeout=10.0
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def submit_image(image_file, text_context: str, lang: str):
    try:
        files = {"image": (image_file.name, image_file, image_file.type)}
        data = {"text_context": text_context, "language": "bn" if lang == "বাংলা" else "en"}
        response = httpx.post(
            f"{st.session_state.backend_url}/api/fact-check/image",
            files=files,
            data=data,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return None

def check_status(fc_id: str):
    try:
        response = httpx.get(f"{st.session_state.backend_url}/api/fact-check/{fc_id}", timeout=5.0)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"status": "error", "error_message": str(e)}

def get_result(fc_id: str):
    try:
        response = httpx.get(f"{st.session_state.backend_url}/api/fact-check/{fc_id}", timeout=5.0)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return None
        
def get_history():
    try:
        response = httpx.get(f"{st.session_state.backend_url}/api/fact-checks", timeout=5.0)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return []

# --- Header Section ---
st.markdown("<h1 style='text-align: center; margin-bottom: 0;'>Real-Time Multimodal News Fact Checker</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #94a3b8; font-size: 1.2rem; margin-top: 0;'>Multi-Agent AI System for Evidence-Grounded Verification</p>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# --- Sidebar ---
with st.sidebar:
    st.title("Settings")
    st.session_state.language = st.selectbox("Language", ["English", "বাংলা"])
    st.session_state.backend_url = st.text_input("Backend URL", value=st.session_state.backend_url)
    
    st.markdown("---")
    st.subheader("Recent Checks")
    history = get_history()
    if history:
        for item in history[:5]: # Show top 5
            fc_id = item.get("fact_check_id")
            verdict = item.get("overall_verdict", "UNKNOWN")
            with st.container():
                st.markdown(f"**{fc_id[:8]}**")
                render_verdict_badge(verdict, size="small")
                if st.button("View", key=f"view_{fc_id}"):
                    st.session_state.fact_check_id = fc_id
                    st.session_state.result = get_result(fc_id)
                    st.session_state.is_processing = False
                    st.rerun()
                st.markdown("---")
    else:
        st.info("No recent checks found.")

# --- Main Logic ---

# 1. Input Section
if not st.session_state.is_processing and not st.session_state.result:
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["📝 Text Input", "🖼️ Image Upload", "🔗 URL"])
    
    with tab1:
        text_input = st.text_area("Enter claim or article text to fact-check:", height=150)
        if st.button("✓ Fact Check Text"):
            if text_input:
                res = submit_text(text_input, st.session_state.language)
                if res and "fact_check_id" in res:
                    st.session_state.fact_check_id = res["fact_check_id"]
                    st.session_state.is_processing = True
                    st.rerun()
            else:
                st.warning("Please enter some text.")
                
    with tab2:
        image_file = st.file_uploader("Upload an image (jpg, png, webp)", type=["jpg", "jpeg", "png", "webp"])
        image_context = st.text_area("Optional context for the image:")
        if st.button("✓ Fact Check Image"):
            if image_file:
                res = submit_image(image_file, image_context, st.session_state.language)
                if res and "fact_check_id" in res:
                    st.session_state.fact_check_id = res["fact_check_id"]
                    st.session_state.is_processing = True
                    st.rerun()
            else:
                st.warning("Please upload an image.")
                
    with tab3:
        url_input = st.text_input("Enter article or post URL:")
        if st.button("✓ Fact Check URL"):
            if url_input:
                res = submit_url(url_input, st.session_state.language)
                if res and "fact_check_id" in res:
                    st.session_state.fact_check_id = res["fact_check_id"]
                    st.session_state.is_processing = True
                    st.rerun()
            else:
                st.warning("Please enter a URL.")
    st.markdown("</div>", unsafe_allow_html=True)

# 2. Progress Section
elif st.session_state.is_processing:
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader(f"Analyzing Fact Check: {st.session_state.fact_check_id[:8]}...")
    
    status_data = check_status(st.session_state.fact_check_id)
    status = status_data.get("status", "error")
    
    if status == "error":
        st.error(f"Error processing fact check: {status_data.get('error_message', 'Unknown error')}")
        if st.button("Start Over"):
            st.session_state.is_processing = False
            st.session_state.fact_check_id = None
            st.rerun()
    elif status == "completed":
        st.session_state.is_processing = False
        st.session_state.result = get_result(st.session_state.fact_check_id)
        st.rerun()
    else:
        agents = ["Input Analysis", "Claim Extraction", "Web Research", "Evidence Verification", "Contradiction Detection", "Temporal Analysis", "Judge", "Report Generation"]
        current_agent = status_data.get("current_agent", "Input Analysis")
        progress = status_data.get("progress_percent", 0.0)
        
        render_progress(current_agent, progress, agents)
        
        # Poll every 2 seconds
        time.sleep(2)
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# 3. Results Section
elif st.session_state.result:
    res = st.session_state.result
    report = res.get("report", {})
    
    if not report:
        st.error("No report data found.")
        if st.button("Start Over"):
            st.session_state.result = None
            st.session_state.fact_check_id = None
            st.rerun()
        st.stop()
        
    # Top buttons
    col1, col2, col3, col4 = st.columns([1,1,1,1])
    with col1:
        if st.button("← New Fact Check"):
            st.session_state.result = None
            st.session_state.fact_check_id = None
            st.rerun()
    with col2:
        st.download_button("📥 JSON", json.dumps(report, indent=2), file_name=f"report_{st.session_state.fact_check_id}.json")
    with col4:
        if st.button("🗑️ Delete"):
            try:
                httpx.delete(f"{st.session_state.backend_url}/api/fact-check/{st.session_state.fact_check_id}")
                st.session_state.result = None
                st.session_state.fact_check_id = None
                st.rerun()
            except:
                st.error("Failed to delete.")

    # Overall Verdict Card
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown("### Overall Verdict")
        render_verdict_badge(report.get("overall_verdict", "UNKNOWN"), size="large")
        st.markdown("<br>", unsafe_allow_html=True)
        
        conf = report.get("overall_confidence", 0.0)
        st.metric("Confidence Score", f"{conf * 100:.1f}%")
        st.progress(conf)
        
    with c2:
        st.markdown("### Summary")
        st.write(report.get("summary", "No summary provided."))
        
        scores = report.get("overall_score", {})
        if scores:
            st.markdown("#### Fact-Check Scores")
            s_cols = st.columns(4)
            s_cols[0].metric("Evidence", f"{scores.get('evidence_strength', 0)*100:.0f}%")
            s_cols[1].metric("Source Cred", f"{scores.get('source_credibility', 0)*100:.0f}%")
            s_cols[2].metric("Consistency", f"{scores.get('cross_source_consistency', 0)*100:.0f}%")
            s_cols[3].metric("Temporal", f"{scores.get('temporal_consistency', 0)*100:.0f}%")
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Detailed Tabs
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    tabs = st.tabs(["Claims", "Evidence", "Contradictions", "Sources", "Temporal", "Agent Trace"])
    
    with tabs[0]:
        st.subheader("Extracted Claims")
        claim_verdicts = report.get("claim_verdicts", [])
        if not claim_verdicts:
            st.info("No distinct claims extracted.")
        for cv in claim_verdicts:
            render_claim_card(cv)
            
    with tabs[1]:
        st.subheader("Evidence Analysis")
        render_evidence_table(report.get("evidence_assessments", []), report.get("sources", []))
        
    with tabs[2]:
        st.subheader("Detected Contradictions")
        contradictions = report.get("contradictions", [])
        if not contradictions:
            st.success("No contradictions detected among sources.")
        else:
            for c in contradictions:
                with st.expander(f"Conflict: {c.get('conflict_type', 'General')}"):
                    st.markdown(f"**Source A:** {c.get('source_a_title')} ({c.get('source_a_url')})")
                    st.markdown(f"**Source B:** {c.get('source_b_title')} ({c.get('source_b_url')})")
                    st.markdown("**Conflict:**")
                    st.write(c.get('conflict'))
                    st.markdown("**Resolution:**")
                    st.write(c.get('resolution'))
                    
    with tabs[3]:
        st.subheader("Sources Retrieved")
        sources = report.get("sources", [])
        for i, src in enumerate(sources):
            st.markdown(f"{i+1}. **[{src.get('title')}]({src.get('url')})**")
            st.markdown(f"*{src.get('publisher')}* | Tier {src.get('source_tier')} | Credibility: {src.get('credibility_score', 0):.2f}")
            
    with tabs[4]:
        st.subheader("Temporal Analysis")
        temporal = report.get("temporal_analyses", [])
        for t in temporal:
            st.markdown(f"**Claim ID:** {t.get('claim_id')}")
            st.markdown(f"**Status:** {t.get('temporal_status')}")
            st.write(t.get('reason'))
            st.markdown("---")
            
    with tabs[5]:
        st.subheader("Pipeline Execution Trace")
        trace = report.get("agent_trace", [])
        if trace:
            st.dataframe(trace, use_container_width=True)
            
    st.markdown("</div>", unsafe_allow_html=True)
