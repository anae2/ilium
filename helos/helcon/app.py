"""
helcon — Helos Console (Streamlit Dashboard)

Web UI for managing Helos agents, research queue, vault, and system operations.
"""

import streamlit as st
import httpx
import json
from datetime import datetime

# ─── Config ───
HELAPI_URL = st.secrets.get("HELAPI_URL", "http://helapi:8100")

# ─── Page Config ───
st.set_page_config(
    page_title="Helos Console",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───
st.markdown("""
<style>
    .main-header {
        font-size: 2.5em;
        font-weight: bold;
        color: #7C3AED;
        margin-bottom: 0.5em;
    }
    .health-thriving { color: #10B981; font-weight: bold; }
    .health-healthy { color: #3B82F6; font-weight: bold; }
    .health-degraded { color: #F59E0B; font-weight: bold; }
    .health-failing { color: #EF4444; font-weight: bold; }
    .score-high { color: #10B981; }
    .score-medium { color: #F59E0B; }
    .score-low { color: #EF4444; }
    .stButton>button { width: 100%; }
</style>
""", unsafe_allow_html=True)


def api_get(path: str, params: dict = None) -> dict:
    """Make a GET request to the Helos API."""
    try:
        r = httpx.get(f"{HELAPI_URL}{path}", params=params, timeout=30)
        return r.json()
    except Exception as e:
        return {"error": str(e)}


def api_post(path: str, data: dict = None) -> dict:
    """Make a POST request to the Helos API."""
    try:
        r = httpx.post(f"{HELAPI_URL}{path}", json=data, timeout=300)
        return r.json()
    except Exception as e:
        return {"error": str(e)}


# ─── Sidebar ───
with st.sidebar:
    st.markdown('<div class="main-header">⚡ Helos Console</div>', unsafe_allow_html=True)
    st.markdown("*Hermes-Linked Esoteric Operating System*")
    st.markdown("---")

    page = st.radio(
        "Navigate",
        ["🟢 System", "🏗️ Architecture", "📚 Research", "🔬 Knowledge", "⚙️ Settings"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    health = api_get("/health")
    if health.get("status") == "ok":
        st.success(f"API Connected")
    else:
        st.error(f"API Error: {health.get('error', 'unknown')}")

# ─── System Page ───
if "System" in page:
    st.title("System Overview")

    col1, col2, col3 = st.columns(3)

    status = api_get("/system/status")

    with col1:
        st.subheader("Status")
        if "error" not in status:
            st.json(status.get("components", {}), expanded=False)

    with col2:
        st.subheader("Architecture")
        survey = api_get("/system/survey")
        if "error" not in survey:
            overall = survey.get("overall_status", "?").lower()
            css_class = f"health-{overall}"
            st.markdown(f'<p class="{css_class}">Overall: {overall.upper()}</p>', unsafe_allow_html=True)

            for comp_name, comp_data in survey.get("components", {}).items():
                comp_status = comp_data.get("status", "?")
                icon = "✅" if comp_status in ("healthy", "thriving") else "⚠️"
                extra = ""
                if "entries" in comp_data:
                    extra = f" ({comp_data['entries']} entries)"
                elif "notes" in comp_data:
                    extra = f" ({comp_data['notes']} notes)"
                st.write(f"{icon} **{comp_name}**: {comp_status}{extra}")

    with col3:
        st.subheader("Quick Actions")
        if st.button("🔄 Architecture Review", type="primary"):
            with st.spinner("Running architecture review..."):
                review = api_get("/system/review")
                st.json(review, expanded=True)

        if st.button("📊 Full System Survey"):
            with st.spinner("Surveying system..."):
                survey = api_get("/system/survey")
                st.json(survey, expanded=True)

        if st.button("💾 Save Context"):
            try:
                import subprocess
                result = subprocess.run(
                    ["python", "-m", "helos", "ctx", "save"],
                    capture_output=True, text=True, timeout=30,
                    cwd="/helos"
                )
                st.success("Context saved!")
            except Exception as e:
                st.error(f"Failed: {e}")

# ─── Architecture Page ───
elif "Architecture" in page:
    st.title("🏗️ Architecture")

    arch = api_get("/architecture/components")

    if "error" in arch:
        st.error(f"Failed to load architecture: {arch['error']}")
    else:
        review = arch.get("review", {})

        # Scores
        cols = st.columns(4)
        scores = {
            "Coherence": review.get("coherence_score", 0),
            "Reliability": review.get("reliability_score", 0),
            "Responsiveness": review.get("responsiveness_score", 0),
            "Components": review.get("components_total", 0),
        }

        for i, (name, value) in enumerate(scores.items()):
            with cols[i]:
                if isinstance(value, float):
                    pct = f"{value:.0%}"
                    st.metric(name, pct)
                else:
                    st.metric(name, str(value))

        # Overall health
        health = review.get("overall_health", "?")
        st.markdown(f"**Overall Health:** `{health.upper()}`")

        # Grand Design alignment
        alignment = review.get("grand_design_alignment", "")
        if alignment:
            with st.expander("Grand Design Alignment", expanded=False):
                st.write(alignment)

        # Violations
        violations = review.get("violations", [])
        if violations:
            st.subheader(f"⚠️ Violations ({len(violations)})")
            for v in violations:
                st.warning(f"**{v.get('component', '?')}**: {v.get('violation', '?')}")

        # Opportunities
        opportunities = review.get("opportunities", [])
        if opportunities:
            st.subheader(f"💡 Opportunities ({len(opportunities)})")
            for op in opportunities[:10]:
                st.info(op)

        # Components table
        st.subheader("Registered Components")
        components = arch.get("components", [])
        if components:
            import pandas as pd
            df = pd.DataFrame(components)
            st.dataframe(df, use_container_width=True, hide_index=True)

# ─── Research Page ───
elif "Research" in page:
    st.title("📚 Research Queue")

    # Research form
    with st.expander("🔬 Start New Research", expanded=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            topic = st.text_input("Research Topic", placeholder="e.g., AI agent memory systems 2026")
        with col2:
            depth = st.selectbox("Depth", ["quick", "deep", "comprehensive"], index=1)

        if st.button("🚀 Start Research", type="primary", disabled=not topic):
            with st.spinner(f"Researching: {topic}..."):
                result = api_post("/research", {"topic": topic, "depth": depth})
                if result.get("status") == "started":
                    st.success(f"Research started! Topic ID: {result.get('topic_id')}")
                else:
                    st.error(f"Failed: {result.get('error', 'unknown error')}")

    # Autonomous cycle
    st.markdown("---")
    col1, col2 = st.columns([3, 1])
    with col1:
        max_topics = st.slider("Max topics per cycle", 1, 5, 3)
    with col2:
        if st.button("🔄 Run Autonomous Cycle", type="primary"):
            with st.spinner("Running autonomous research cycle..."):
                result = api_post("/research/cycle", {"max_topics": max_topics})
                st.json(result, expanded=True)

    # Queue status
    st.markdown("---")
    st.subheader("Queue Status")
    queue_data = api_get("/research/queue")

    if "error" not in queue_data:
        q = queue_data.get("queue", {})
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Topics", q.get("total_topics", 0))
        with col2:
            st.metric("Pending", q.get("by_status", {}).get("queued", 0))
        with col3:
            st.metric("Completed", q.get("by_status", {}).get("completed", 0))

        # Maturity distribution
        maturity = queue_data.get("maturity_distribution", {})
        if maturity:
            st.subheader("Knowledge Maturity")
            for level, count in maturity.items():
                st.progress(min(count / 10, 1.0), text=f"{level}: {count}")

        # Gaps
        gaps = queue_data.get("gaps", {})
        if gaps.get("total", 0) > 0:
            st.subheader(f"Knowledge Gaps ({gaps['total']})")
            if gaps.get("critical", 0) > 0:
                st.error(f"🔴 {gaps['critical']} critical gaps")
            if gaps.get("high", 0) > 0:
                st.warning(f"🟡 {gaps['high']} high-priority gaps")

# ─── Knowledge Page ───
elif "Knowledge" in page:
    st.title("🔬 Knowledge Vault")

    # List notes
    notes_data = api_get("/vault/notes", {"limit": 50})
    notes = notes_data.get("notes", [])

    st.subheader(f"Research Notes ({notes_data.get('total', 0)})")

    if notes:
        for note in notes:
            with st.expander(f"📄 {note['name']} ({note.get('size', 0)} bytes)"):
                col1, col2 = st.columns([4, 1])
                with col2:
                    st.write(f"Modified: {note.get('modified', '?')[:10]}")
                    if note.get("tags"):
                        st.write(f"Tags: {', '.join(note['tags'][:5])}")

                with col1:
                    # Fetch note content
                    note_content = api_get(f"/vault/note/{note['path']}")
                    if note_content.get("content"):
                        st.markdown(note_content["content"][:2000])
                        if len(note_content["content"]) > 2000:
                            st.caption(f"... ({len(note_content['content'])} total chars)")
    else:
        st.info("No research notes found. Start research from the Research tab.")

# ─── Settings Page ───
elif "Settings" in page:
    st.title("⚙️ Settings")

    st.subheader("API Configuration")
    st.text_input("Helos API URL", value=HELAPI_URL, disabled=True)

    st.subheader("System Paths")
    paths = {
        "Helos Home": "/helos",
        "Obsidian Vault": "/vault",
        "Context File": "/helos/helos_context.json",
    }
    for name, path in paths.items():
        exists = "✅" if __import__('pathlib').Path(path).exists() else "❌"
        st.write(f"{exists} **{name}**: `{path}`")

    st.subheader("Cron Jobs")
    st.markdown("""
    | Job | Schedule | Description |
    |-----|----------|-------------|
    | Vishwakarma Cycle | Every 1h | Architecture analysis & design |
    | Thoth Expansion | Every 3h | Autonomous knowledge research |
    """)

    st.subheader("Connected Services")
    services = {
        "ChromaDB": "http://chroma:8200",
        "Hermes Gateway": "http://hermes:8353",
        "OpenRouter API": "Configured" if __import__('os').environ.get("OPENROUTER_API_KEY") else "NOT SET",
    }
    for name, status in services.items():
        icon = "✅" if "NOT" not in str(status) else "⚠️"
        st.write(f"{icon} **{name}**: {status}")
