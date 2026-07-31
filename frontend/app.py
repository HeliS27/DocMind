import streamlit as st
import requests
import json

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="DocMind — Case File Investigation AI", layout="wide")

if "token" not in st.session_state:
    st.session_state["token"] = None
if "current_case_id" not in st.session_state:
    st.session_state["current_case_id"] = None


def get_headers():
    return {"Authorization": f"Bearer {st.session_state['token']}"}


st.title("🔍 DocMind: Intelligent Case File Investigation System")
st.caption("Hybrid AI Expert System — LLM Perception + Forward Chaining + Non-Monotonic Reasoning")

# ===== AUTH UI =====
if not st.session_state["token"]:
    st.markdown("### 🔐 Authentication")
    auth_mode = st.radio("Choose Action", ["Login", "Sign Up"], horizontal=True)
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Submit", use_container_width=True):
        endpoint = "/auth/login" if auth_mode == "Login" else "/auth/signup"
        try:
            res = requests.post(f"{API_BASE}{endpoint}", json={"username": username, "password": password})
            if res.status_code == 200 and auth_mode == "Login":
                st.session_state["token"] = res.json()["access_token"]
                st.success("✅ Login Successful!")
                st.rerun()
            elif res.status_code == 201 and auth_mode == "Sign Up":
                st.success("✅ Account created! Please log in.")
            else:
                st.error(f"❌ {res.json().get('detail', 'Authentication failed')}")
        except requests.ConnectionError:
            st.error("❌ Cannot connect to backend. Ensure the FastAPI server is running on port 8000.")
    st.stop()

# ===== SIDEBAR: LOGOUT & CASE MANAGEMENT =====
st.sidebar.markdown("### 👤 Session Active")
if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state["token"] = None
    st.session_state["current_case_id"] = None
    st.rerun()

st.sidebar.divider()
st.sidebar.header("📁 Case Management")

try:
    cases_res = requests.get(f"{API_BASE}/cases", headers=get_headers())
    cases = cases_res.json() if cases_res.status_code == 200 else []
except requests.ConnectionError:
    cases = []
    st.sidebar.error("Backend connection lost.")

case_titles = {c["id"]: c["title"] for c in cases}
if cases:
    selected_case_id = st.sidebar.selectbox(
        "Select Active Case",
        options=list(case_titles.keys()),
        format_func=lambda x: case_titles[x]
    )
    st.session_state["current_case_id"] = selected_case_id
else:
    st.session_state["current_case_id"] = None

new_case_title = st.sidebar.text_input("New Case Title")
if st.sidebar.button("➕ Create Case", use_container_width=True):
    if new_case_title:
        res = requests.post(f"{API_BASE}/cases", json={"title": new_case_title}, headers=get_headers())
        if res.status_code == 201:
            st.sidebar.success("✅ Case Created!")
            st.rerun()

if not st.session_state["current_case_id"]:
    st.info("📂 Please create or select a case from the sidebar to begin investigation.")
    st.stop()

case_id = st.session_state["current_case_id"]
st.header(f"🗂️ Investigation: {case_titles.get(case_id, 'Unknown Case')}")

# ===== DOCUMENT UPLOAD & PIPELINE =====
col1, col2, col3 = st.columns(3)
with col1:
    st.subheader("📄 Upload Evidence")
    uploaded_file = st.file_uploader("Upload (.txt, .png, .pdf)", type=["txt", "png", "pdf", "jpg"])
    if uploaded_file and st.button("⬆️ Upload Document"):
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        res = requests.post(f"{API_BASE}/cases/{case_id}/documents", files=files, headers=get_headers())
        if res.status_code == 200:
            st.success(f"✅ Uploaded: {uploaded_file.name}")

with col2:
    st.subheader("🧠 Step 1: Perception")
    if st.button("Extract Facts (LLM + OCR)", use_container_width=True):
        with st.spinner("Extracting structured facts via LLM..."):
            res = requests.post(f"{API_BASE}/cases/{case_id}/extract", headers=get_headers())
            if res.status_code == 200:
                st.success(f"✅ Facts Extracted: {res.json()['facts_extracted']}")
            else:
                st.error(f"❌ Extraction failed: {res.text}")

with col3:
    st.subheader("⚙️ Step 2: Reasoning")
    if st.button("Analyze (Rules + Scoring)", use_container_width=True):
        with st.spinner("Running iterative forward chaining..."):
            res = requests.post(f"{API_BASE}/cases/{case_id}/analyze", headers=get_headers())
            if res.status_code == 200:
                data = res.json()
                st.success(f"✅ Analysis Complete! {data.get('inference_iterations', '?')} inference iterations.")
                if data.get("derived_facts"):
                    with st.expander("🔗 Derived Inference Facts"):
                        for d in data["derived_facts"]:
                            st.code(d)
            else:
                st.error(f"❌ Analysis failed: {res.text}")

# ===== RESULTS DISPLAY =====
st.divider()
results_res = requests.get(f"{API_BASE}/cases/{case_id}/results", headers=get_headers())
if results_res.status_code == 200:
    results = results_res.json()

    t1, t2, t3, t4 = st.tabs([
        "📊 Extracted Facts",
        "⚠️ Contradictions",
        "🎯 Suspicion Ranking",
        "💬 Grounded Q&A"
    ])

    with t1:
        st.subheader("Knowledge Base: Extracted Facts (FOL Predicates)")
        if results["facts"]:
            st.table(results["facts"])
        else:
            st.info("No facts extracted yet. Upload documents and run extraction.")

    with t2:
        st.subheader("Detected Contradictions (Forward Chaining)")
        if results["contradictions"]:
            for c in results["contradictions"]:
                severity_icon = "🔴" if c["severity"] == "CRITICAL" else "🟡"
                st.warning(f"{severity_icon} **{c['person']}**: {c['conflict']} [{c['severity']}]")
        else:
            st.info("No contradictions detected yet. Run analysis after extraction.")

    with t3:
        st.subheader("Non-Monotonic Suspicion Ranking")
        if results["scores"]:
            for s in results["scores"]:
                score_color = "🔴" if s["score"] >= 5 else "🟡" if s["score"] >= 3 else "🟢"
                st.markdown(f"### {score_color} {s['name']} — Suspicion Score: `{s['score']}`")
                for r in s["reasons"]:
                    st.markdown(f"  - {r}")
                st.divider()
        else:
            st.info("No scores computed yet. Run analysis.")

    with t4:
        st.subheader("Investigative Natural Language Q&A")
        question = st.text_input("Ask a question about the case:")
        if question and st.button("🔍 Ask DocMind"):
            with st.spinner("Reasoning over case context..."):
                res = requests.post(
                    f"{API_BASE}/cases/{case_id}/ask",
                    json={"question": question},
                    headers=get_headers()
                )
                if res.status_code == 200:
                    st.markdown(f"**Answer:** {res.json()['answer']}")
                else:
                    st.error(f"❌ Q&A failed: {res.text}")
