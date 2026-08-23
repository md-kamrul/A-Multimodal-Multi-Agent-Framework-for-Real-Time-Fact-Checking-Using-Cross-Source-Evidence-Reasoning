import streamlit as st

def render_verdict_badge(verdict: str, size: str = 'large') -> None:
    """Render a color-coded verdict badge."""
    
    # Map verdict to color
    color_map = {
        "TRUE": "#10B981",          # Emerald green
        "MOSTLY_TRUE": "#34D399",   # Light green
        "PARTIALLY_TRUE": "#F59E0B",# Amber
        "MISLEADING": "#F97316",    # Orange
        "MOSTLY_FALSE": "#EF4444",  # Red
        "FALSE": "#DC2626",         # Dark red
        "UNVERIFIABLE": "#3B82F6",  # Blue
        "NOT_FACT_CHECKABLE": "#6B7280" # Gray
    }
    
    if not verdict:
        verdict = "UNKNOWN"
        
    color = color_map.get(verdict.upper(), "#6B7280")
    formatted_text = verdict.replace("_", " ").upper()
    
    size_map = {
        "small": {"padding": "2px 8px", "font_size": "0.75rem"},
        "medium": {"padding": "4px 12px", "font_size": "0.875rem"},
        "large": {"padding": "8px 24px", "font_size": "1.25rem", "font_weight": "bold"}
    }
    
    style = size_map.get(size, size_map["medium"])
    
    html = f"""
    <div style="
        display: inline-block;
        background-color: {color}20;
        color: {color};
        padding: {style['padding']};
        border-radius: 9999px;
        border: 1px solid {color}50;
        font-size: {style['font_size']};
        font-weight: {style.get('font_weight', '600')};
        letter-spacing: 0.05em;
        text-align: center;
        box-shadow: 0 4px 6px -1px {color}15, 0 2px 4px -1px {color}10;
        transition: all 0.3s ease;
    ">
        {formatted_text}
    </div>
    """
    
    st.markdown(html, unsafe_allow_html=True)
