import streamlit as st
import pandas as pd

def render_evidence_table(evidence_assessments: list, sources: list):
    """Render evidence assessments as a styled table."""
    if not evidence_assessments:
        st.info("No evidence collected.")
        return

    # Map sources by URL for quick lookup
    source_map = {s.get("url", ""): s for s in sources}
    
    table_data = []
    for ev in evidence_assessments:
        url = ev.get("source_url", "")
        source_info = source_map.get(url, {})
        
        relation = ev.get("relation", "UNKNOWN").replace("_", " ")
        
        table_data.append({
            "Publisher": source_info.get("publisher", "Unknown"),
            "Title": ev.get("source_title", "Unknown"),
            "Credibility Tier": source_info.get("source_tier", 5),
            "Relation": relation,
            "Strength": f"{ev.get('strength', 0.0):.2f}",
            "Independent": "Yes" if ev.get("is_independent_source", True) else "No",
            "URL": url
        })
        
    df = pd.DataFrame(table_data)
    
    def highlight_relation(val):
        color = ""
        if val == "SUPPORTS": color = "rgba(16, 185, 129, 0.2)"
        elif val == "PARTIALLY SUPPORTS": color = "rgba(52, 211, 153, 0.2)"
        elif val == "CONTRADICTS": color = "rgba(239, 68, 68, 0.2)"
        elif val == "IRRELEVANT": color = "rgba(107, 114, 128, 0.2)"
        return f"background-color: {color}"
        
    styled_df = df.style.map(highlight_relation, subset=["Relation"])
    
    st.dataframe(
        styled_df,
        column_config={
            "URL": st.column_config.LinkColumn("Source URL")
        },
        use_container_width=True,
        hide_index=True
    )
