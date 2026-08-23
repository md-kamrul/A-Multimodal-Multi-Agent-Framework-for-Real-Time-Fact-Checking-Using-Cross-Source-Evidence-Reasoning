import streamlit as st
from frontend.components.verdict_badge import render_verdict_badge

def render_claim_card(claim_verdict: dict):
    """Render a single claim with its verdict, evidence, and reasoning."""
    claim_text = claim_verdict.get("claim_text", "")
    verdict = claim_verdict.get("verdict", "UNKNOWN")
    confidence = claim_verdict.get("confidence", 0.0)
    reasoning = claim_verdict.get("reasoning_summary", "")
    supporting = claim_verdict.get("supporting_evidence", [])
    contradicting = claim_verdict.get("contradicting_evidence", [])
    
    with st.expander(f"Claim: {claim_text[:80]}..."):
        col1, col2 = st.columns([1, 2])
        
        with col1:
            render_verdict_badge(verdict, size="medium")
            st.metric("Confidence", f"{confidence * 100:.1f}%")
            
        with col2:
            st.markdown("**Reasoning**")
            st.write(reasoning)
            
        st.markdown("---")
        col3, col4 = st.columns(2)
        with col3:
            st.markdown("##### 🟢 Supporting Evidence")
            if supporting:
                for ev in supporting:
                    st.markdown(f"- {ev}")
            else:
                st.info("No supporting evidence found.")
                
        with col4:
            st.markdown("##### 🔴 Contradicting Evidence")
            if contradicting:
                for ev in contradicting:
                    st.markdown(f"- {ev}")
            else:
                st.info("No contradicting evidence found.")
