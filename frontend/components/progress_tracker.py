import streamlit as st

def render_progress(current_agent: str, progress_percent: float, agent_names: list):
    """Render pipeline progress with agent status indicators."""
    
    val = float(progress_percent)
    if val > 1.0:
        val = val / 100.0
    val = max(0.0, min(1.0, val))
    st.progress(val)
    
    cols = st.columns(len(agent_names))
    
    # Determine the index of the current agent
    current_idx = -1
    for i, agent in enumerate(agent_names):
        if agent == current_agent:
            current_idx = i
            break
            
    # If not found but progress is 100, set to all complete
    if current_idx == -1 and progress_percent >= 100:
        current_idx = len(agent_names)
        
    for i, agent in enumerate(agent_names):
        with cols[i]:
            if i < current_idx:
                # Done
                st.markdown(f"**<span style='color:#10B981;'>✓ {agent}</span>**", unsafe_allow_html=True)
            elif i == current_idx:
                # Running
                st.markdown(f"**<span style='color:#3B82F6;'>⟳ {agent}</span>**", unsafe_allow_html=True)
            else:
                # Pending
                st.markdown(f"<span style='color:#6B7280;'>○ {agent}</span>", unsafe_allow_html=True)
