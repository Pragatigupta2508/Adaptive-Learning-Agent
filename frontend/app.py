import os
import sys
from pathlib import Path
import streamlit as st
import pandas as pd

# Load Streamlit Cloud secrets before importing backend modules
try:
    if "MONGODB_URL" in st.secrets:
        os.environ["MONGODB_URL"] = st.secrets["MONGODB_URL"]

    if "DATABASE_NAME" in st.secrets:
        os.environ["DATABASE_NAME"] = st.secrets["DATABASE_NAME"]

except Exception:
    pass
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from backend.app.api import routes as backend_routes
from backend.app.models.schemas import AssessmentSubmission
from backend.app.database.mongodb import check_database_connection
from backend.app.services.knowledge_base import collection, ingest_materials

if collection.count() == 0:
    with st.spinner("Initializing course knowledge base..."):
        count = ingest_materials()
    st.success(f"Knowledge base initialized with {count} chunks.")
st.set_page_config(
    page_title="Adaptive Learning Agent",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- THEME ---------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
  --bg:#070d19; --surface:#101a2b; --surface2:#142238; --line:rgba(164,190,220,.13);
  --muted:#8da2bb; --text:#eff6ff; --cyan:#59e1d5; --blue:#6aaeff;
  --violet:#a78bfa; --green:#61dfac; --gold:#f6c779;
}
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp {
  background:
    radial-gradient(ellipse at 12% 2%, rgba(28,190,190,.13), transparent 30%),
    radial-gradient(ellipse at 90% 10%, rgba(107,95,220,.14), transparent 28%),
    radial-gradient(ellipse at 55% 100%, rgba(31,105,158,.10), transparent 35%),
    var(--bg);
  color:var(--text);
}
[data-testid="stHeader"] { background:rgba(7,13,25,.75); }
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#0b1424,#0a1220);
  border-right:1px solid var(--line);
}
[data-testid="stSidebar"] * { color:#dce8f7; }
.block-container { padding-top:1.7rem; padding-bottom:3rem; max-width:1480px; }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif!important; color:var(--text)!important; letter-spacing:-.035em; }
p,label,.stMarkdown { color:#c7d5e7; }
.eyebrow { color:var(--cyan);font-size:.72rem;font-weight:700;letter-spacing:.19em;text-transform:uppercase; }
.hero {
  position:relative; overflow:hidden;
  background:linear-gradient(112deg,rgba(18,57,76,.98),rgba(24,39,74,.97) 58%,rgba(46,35,82,.94));
  border:1px solid rgba(103,218,224,.23); border-radius:26px;
  padding:32px 34px; margin:4px 0 25px;
  box-shadow:0 22px 70px rgba(0,0,0,.24),inset 0 1px rgba(255,255,255,.06);
}
.hero:after {
  content:"";position:absolute;width:310px;height:310px;right:-80px;top:-160px;
  border-radius:50%;border:1px solid rgba(113,232,226,.18);
  box-shadow:0 0 0 28px rgba(113,232,226,.035),0 0 0 58px rgba(113,232,226,.025);
}
.hero h1 { font-size:2.35rem;margin:8px 0 8px; }
.hero p { color:#bfd1e4;margin:0;max-width:700px;font-size:1rem; }
.hero-chip {
  display:inline-flex;align-items:center;gap:7px;margin-top:19px;padding:7px 12px;
  border-radius:30px;background:rgba(89,225,213,.11);border:1px solid rgba(89,225,213,.18);
  color:#a6f4eb;font-size:.77rem;font-weight:600;
}
.section-title { font-family:'Space Grotesk';font-size:1.22rem;font-weight:700;color:#edf5ff;margin:22px 0 13px; }
.section-subtitle { color:var(--muted);font-size:.86rem;margin-top:-8px;margin-bottom:14px; }
.panel {
  position:relative;overflow:hidden;
  background:linear-gradient(145deg,rgba(20,35,56,.98),rgba(13,25,42,.98));
  border:1px solid var(--line);border-radius:19px;padding:19px 21px;min-height:132px;
  box-shadow:0 12px 30px rgba(0,0,0,.10);
}
.panel:after { content:"";position:absolute;width:100px;height:100px;right:-45px;bottom:-55px;border-radius:50%;background:rgba(89,225,213,.07); }
.panel-label { color:var(--muted);font-size:.73rem;font-weight:700;letter-spacing:.09em; }
.panel-value { color:var(--text);font-family:'Space Grotesk';font-size:2.05rem;font-weight:700;margin-top:10px;line-height:1.1; }
.panel-foot { color:#91a8c0;font-size:.77rem;margin-top:8px; }
.topic-card {
  background:linear-gradient(135deg,#14243a,#101d30);border:1px solid var(--line);
  border-radius:16px;padding:16px 18px;margin-bottom:11px;
  box-shadow:0 8px 22px rgba(0,0,0,.08);
}
.topic-name { font-weight:700;color:#f0f6ff;font-size:1rem; }
.topic-meta { color:#9aadc3;font-size:.81rem;margin-top:7px;line-height:1.5; }
.pill { display:inline-block;border-radius:30px;padding:5px 10px;font-size:.69rem;font-weight:700;margin-right:5px;background:rgba(89,225,213,.12);color:#7ce9df;border:1px solid rgba(89,225,213,.10); }
.pill-warn { background:rgba(246,199,121,.12);color:#f6d18d;border-color:rgba(246,199,121,.12); }
.pill-good { background:rgba(97,223,172,.12);color:#7be9bc;border-color:rgba(97,223,172,.12); }
div.stButton>button,div.stFormSubmitButton>button {
  background:linear-gradient(100deg,#58dfd2,#68aef4 75%,#9b8af2);
  color:#071421;border:0;border-radius:11px;font-weight:700;padding:.64rem 1rem;
  box-shadow:0 8px 22px rgba(62,184,207,.17);transition:all .18s ease;
}
div.stButton>button:hover,div.stFormSubmitButton>button:hover {
  color:#071421;border:0;filter:brightness(1.08);transform:translateY(-1px);
  box-shadow:0 12px 26px rgba(62,184,207,.24);
}
.stTabs [data-baseweb="tab-list"] {
  gap:7px;background:rgba(12,24,40,.88);border:1px solid var(--line);
  padding:7px;border-radius:15px;
}
.stTabs [data-baseweb="tab"] { height:44px;border-radius:10px;color:#9fb2c9;padding:0 18px; }
.stTabs [aria-selected="true"] { background:linear-gradient(100deg,rgba(57,173,181,.2),rgba(108,133,220,.19));color:#8cf0e7!important; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#14243a,#101d30);border:1px solid var(--line);border-radius:16px;padding:15px 17px; }
[data-testid="stMetricLabel"] { color:#9aadc3!important; }
[data-testid="stMetricValue"] { color:#f0f6ff!important; }
div[data-testid="stExpander"] { background:#101e30;border:1px solid var(--line);border-radius:13px; }
hr { border-color:var(--line); }
.stRadio label { color:#dce8f5!important; }
[data-testid="stAlert"] { border-radius:13px; }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

# --------------------------- SESSION STATE ----------------------------
defaults = {
    "student_id": "STU001",
    "student_name": "Student",
    "assignment": None,
    "assignment_id": None,
    "evaluation": None,
    "adaptive_plan": None,
    "last_performance": None,
    "last_learning_plan": None,
    "history": None,
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value



def api_request(method, endpoint, **kwargs):
    try:
        payload = kwargs.get("json", {})

        if method == "POST" and endpoint == "/agents/run":
            submission = AssessmentSubmission(**payload)
            return backend_routes.run_learning_agents(submission)

        if method == "POST" and endpoint == "/assignment/submit":
            request = backend_routes.AssignmentSubmissionRequest(**payload)
            return backend_routes.submit_assignment(request)

        if method == "POST" and endpoint.startswith("/assignment/adapt/"):
            assignment_id = endpoint.rsplit("/", 1)[-1]
            return backend_routes.adapt_after_assignment(assignment_id)

        if method == "POST" and endpoint.startswith("/students/") and endpoint.endswith("/next-assignment"):
            student_id = endpoint.split("/")[2]
            return backend_routes.generate_next_assignment(student_id)

        if method == "GET" and endpoint.startswith("/students/") and endpoint.endswith("/history"):
            student_id = endpoint.split("/")[2]
            return backend_routes.get_student_history(student_id)

        st.error(f"Unsupported backend request: {method} {endpoint}")
        return None

    except Exception as error:
        st.error(f"Backend operation failed: {error}")
        return None



def card(label, value, foot="", accent=""):
    st.markdown(
        f"""<div class="panel">
        <div class="panel-label">{label}</div>
        <div class="panel-value" style="color:{accent or '#edf5ff'}">{value}</div>
        <div class="panel-foot">{foot}</div></div>""",
        unsafe_allow_html=True,
    )


def render_learning_path(path):
    if not path:
        st.info("Your personalized curriculum will appear here after assessment.")
        return
    for item in path:
        topic = item.get("topic", "Topic")
        priority = item.get("priority", "Medium")
        difficulty = item.get("recommended_difficulty", "medium")
        action = item.get("recommended_action", "Continue practicing this topic.")
        material = item.get("study_material", [])
        pill_class = "pill-warn" if priority.lower() == "high" else (
            "pill-good" if priority.lower() == "low" else ""
        )
        st.markdown(
            f"""<div class="topic-card">
            <div class="topic-name">{topic}</div>
            <div style="margin-top:9px">
              <span class="pill {pill_class}">{priority} priority</span>
              <span class="pill">{difficulty.title()} level</span>
            </div>
            <div class="topic-meta">{action}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        if material:
            with st.expander(f"Study material · {topic}"):
                for chunk in material:
                    st.markdown(chunk)


def render_assignment(assignment):
    questions = assignment.get("questions", []) if assignment else []
    if not questions:
        st.info("Complete the diagnostic assessment to unlock your first assignment.")
        return

    st.markdown('<div class="section-title">Your personalized assignment</div>', unsafe_allow_html=True)
    with st.form(f"assignment_{st.session_state.assignment_id}"):
        answers = {}
        for i, question in enumerate(questions, 1):
            st.markdown(f"**{i}. {question.get('question', 'Question')}**")
            st.caption(
                f"{question.get('topic', 'Topic')}  ·  "
                f"{question.get('difficulty', 'medium').title()} difficulty"
            )
            answers[question["question_id"]] = st.radio(
                "Choose one answer",
                question.get("options", []),
                index=None,
                key=f"answer_{st.session_state.assignment_id}_{question['question_id']}",
            )
            st.divider()
        submitted = st.form_submit_button("Submit assignment", use_container_width=True)

    if submitted:
        if any(value is None for value in answers.values()):
            st.warning("Please answer every question before submitting.")
            return
        result = api_request(
            "POST",
            "/assignment/submit",
            json={
                "assignment_id": st.session_state.assignment_id,
                "answers": [
                    {"question_id": qid, "answer": answer}
                    for qid, answer in answers.items()
                ],
            },
        )
        if result:
            st.session_state.evaluation = result.get("evaluation")
            adaptation = api_request(
                "POST", f"/assignment/adapt/{st.session_state.assignment_id}"
            )
            if adaptation:
                st.session_state.adaptive_plan = adaptation.get("adaptive_plan")
                st.success("Assignment evaluated. Your learning path has been adapted.")
                st.rerun()


# ------------------------------- SIDEBAR ------------------------------
with st.sidebar:
    st.markdown('<div class="eyebrow">LEARN · ADAPT · GROW</div>', unsafe_allow_html=True)
    st.markdown("## ✦ LearnPath <span style=\"color:#59e1d5\">AI</span>", unsafe_allow_html=True)
    st.caption("Your personal adaptive learning companion")
    st.divider()
    st.markdown("### Student profile")
    st.session_state.student_id = st.text_input("Student ID", st.session_state.student_id)
    st.session_state.student_name = st.text_input("Your name", st.session_state.student_name)
    st.divider()
    st.markdown("**Current course**")
    st.markdown("🐍 Python Programming")
    st.caption("5 learning topics")
    st.markdown("Variables · Loops · Functions · Lists · OOP")
    st.divider()
    if st.button("↻ Refresh backend status", use_container_width=True):
        st.rerun()
    try:
        
        if check_database_connection():
            st.success("Database connected")
        else:
            st.warning("Database connection failed")
    except Exception as error:
        st.warning(f"Database unavailable: {error}")
        st.caption("Adaptive Learning Agent · ESE MVP")


# ------------------------------- HEADER --------------------------------
st.markdown(
    f"""<div class="hero">
      <div class="eyebrow">YOUR PERSONAL LEARNING SPACE</div>
      <h1>Welcome back, {st.session_state.student_name} ✨</h1>
      <p>Your learning journey, thoughtfully personalized. Discover what you know, focus on what matters, and grow one concept at a time.</p>
      <div class="hero-chip">✦ &nbsp; AI-powered · Personalized · Adaptive</div>
    </div>""",
    unsafe_allow_html=True,
)

tab_dashboard, tab_assessment, tab_practice, tab_progress = st.tabs(
    ["⌂  Dashboard", "◎  Assessment", "▤  Practice", "↗  My progress"]
)

# -------------------------------- DASHBOARD ----------------------------
with tab_dashboard:
    performance = st.session_state.last_performance or {}
    overall = performance.get("overall_score")
    weak_topics = performance.get("weak_topics", [])
    topic_rows = performance.get("topic_performance", [])
    score_text = f"{overall}%" if overall is not None else "—"
    assessment_count = (
        st.session_state.history.get("assessment_count", 0)
        if st.session_state.history else 0
    )

    st.markdown('<div class="section-title">Your learning at a glance</div><div class="section-subtitle">A quick snapshot of your progress and next steps.</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1: card("OVERALL PERFORMANCE", score_text, "Latest diagnostic score", "#55dcd4")
    with c2: card("KNOWLEDGE GAPS", str(len(weak_topics)) if overall is not None else "—", "Topics that need attention", "#f3bd65")
    with c3: card("ASSESSMENTS", str(assessment_count) if st.session_state.history else "—", "Recorded in your history", "#68aaff")
    with c4: card("COURSE TOPICS", "05", "Python fundamentals", "#50d6a3")

    left, right = st.columns([1.55, 1])
    with left:
        st.markdown('<div class="section-title">Topic performance</div>', unsafe_allow_html=True)
        if topic_rows:
            chart_data = pd.DataFrame(
                [{"Topic": item.get("topic", ""), "Score": item.get("score", 0)}
                 for item in topic_rows]
            ).set_index("Topic")
            st.bar_chart(chart_data, y="Score", height=280, color="#39c9c7")
            st.caption("Scores are based on your latest diagnostic assessment.")
        else:
            st.markdown('<div class="panel"><div class="panel-label">YOUR PERFORMANCE CHART</div><div class="panel-value">Ready when you are</div><div class="panel-foot">Complete the assessment to see topic-wise results.</div></div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="section-title">Your learning focus</div>', unsafe_allow_html=True)
        if weak_topics:
            for topic in weak_topics:
                st.markdown(f'<div class="topic-card"><span class="pill pill-warn">Needs focus</span><div class="topic-name" style="margin-top:8px">{topic}</div><div class="topic-meta">Recommended for your next study session</div></div>', unsafe_allow_html=True)
        elif overall is not None:
            st.success("No weak topics detected in the latest assessment.")
        else:
            st.markdown('<div class="panel"><div class="panel-label">PERSONALIZED INSIGHT</div><div class="panel-value">Find your starting point</div><div class="panel-foot">Take the diagnostic assessment to identify strengths and gaps.</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Adaptive curriculum</div>', unsafe_allow_html=True)
    learning_path = (
        st.session_state.adaptive_plan.get("updated_learning_path")
        if st.session_state.adaptive_plan else None
    )
    if not learning_path and st.session_state.last_learning_plan:
        learning_path = st.session_state.last_learning_plan.get("learning_path", [])
    render_learning_path(learning_path)

    if st.session_state.assignment:
        st.info("You have an assignment ready. Open the Practice tab to continue.")
    else:
        st.caption("Your assignment will be generated after the initial assessment.")

# ------------------------------ ASSESSMENT ----------------------------
with tab_assessment:
    st.markdown('<div class="section-title">Find your current level</div>', unsafe_allow_html=True)
    st.write("Answer these five questions. The system will analyze your performance and build a personalized learning path.")
    questions = [
        ("Q1", "Variables", "easy", "Which function checks a variable's data type?", ["type()", "print()", "input()", "len()"], "type()"),
        ("Q2", "Variables", "easy", "Which data type stores whole numbers?", ["str", "int", "list", "bool"], "int"),
        ("Q3", "Loops", "medium", "Which loop iterates over a sequence?", ["for", "if", "def", "class"], "for"),
        ("Q4", "Loops", "medium", "Which loop continues while a condition is true?", ["for", "while", "if", "try"], "while"),
        ("Q5", "Functions", "easy", "Which keyword defines a function?", ["def", "class", "return", "import"], "def"),
    ]
    with st.form("diagnostic_assessment"):
        selected = {}
        for qid, topic, difficulty, question, options, correct in questions:
            st.markdown(f"**{question}**")
            st.caption(f"{topic} · {difficulty.title()} difficulty")
            selected[qid] = st.radio("Select your answer", options, index=None, key=f"initial_{qid}")
            st.divider()
        start = st.form_submit_button("Analyze my performance →", use_container_width=True)

    if start:
        if any(value is None for value in selected.values()):
            st.warning("Please answer all five questions.")
        else:
            payload = {
                "student_id": st.session_state.student_id,
                "student_name": st.session_state.student_name,
                "answers": [
                    {"question_id": qid, "topic": topic, "difficulty": difficulty,
                     "answer": selected[qid], "correct_answer": correct}
                    for qid, topic, difficulty, question, options, correct in questions
                ],
            }
            result = api_request("POST", "/agents/run", json=payload)
            if result:
                st.session_state.assignment = result.get("assignment")
                st.session_state.assignment_id = result.get("assignment_id")
                st.session_state.last_performance = result.get("performance")
                st.session_state.last_learning_plan = result.get("learning_plan")
                st.session_state.evaluation = None
                st.session_state.adaptive_plan = None
                st.success("Your personalized learning path is ready!")
                p = result.get("performance", {})
                a, b = st.columns(2)
                with a: st.metric("Overall score", f"{p.get('overall_score', 0)}%")
                with b: st.metric("Knowledge gaps", len(p.get("weak_topics", [])))
                st.markdown('<div class="section-title">Your adaptive learning path</div>', unsafe_allow_html=True)
                plan = result.get("learning_plan", {}).get("learning_path", [])
                render_learning_path(plan)
                st.info("Your personalized assignment is ready in the Practice tab.")

# -------------------------------- PRACTICE ----------------------------
with tab_practice:
    st.markdown('<div class="section-title">Your learning workspace</div>', unsafe_allow_html=True)
    render_assignment(st.session_state.assignment)

    if st.session_state.evaluation:
        evaluation = st.session_state.evaluation
        st.divider()
        st.markdown('<div class="section-title">Assignment results</div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        with a: st.metric("Your score", f"{evaluation.get('score', 0)}%")
        with b: st.metric("Correct answers", f"{evaluation.get('correct_answers', 0)} / {evaluation.get('total_questions', 0)}")
        for item in evaluation.get("results", []):
            if item.get("is_correct"):
                st.success(f"{item.get('topic')}: Correct — {item.get('explanation', '')}")
            else:
                st.error(f"{item.get('topic')}: Incorrect · Correct answer: {item.get('correct_answer')} · {item.get('explanation', '')}")

    if st.session_state.adaptive_plan:
        st.divider()
        st.markdown('<div class="section-title">Your updated learning path</div>', unsafe_allow_html=True)
        render_learning_path(st.session_state.adaptive_plan.get("updated_learning_path", []))
        if st.button("Generate next personalized assignment →", use_container_width=True):
            result = api_request("POST", f"/students/{st.session_state.student_id}/next-assignment")
            if result:
                st.session_state.assignment = result.get("assignment")
                st.session_state.assignment_id = result.get("assignment_id")
                st.session_state.evaluation = None
                st.session_state.adaptive_plan = None
                st.rerun()

# -------------------------------- PROGRESS -----------------------------
with tab_progress:
    st.markdown('<div class="section-title">Your learning history</div>', unsafe_allow_html=True)
    if st.button("Load my progress", use_container_width=True):
        history = api_request("GET", f"/students/{st.session_state.student_id}/history")
        if history:
            st.session_state.history = history
            st.rerun()

    history = st.session_state.history
    if history:
        st.metric("Recorded assessments", history.get("assessment_count", 0))
        for index, record in enumerate(history.get("assessment_history", []), 1):
            with st.expander(f"Assessment {index}"):
                if record.get("performance"):
                    st.markdown("**Initial assessment**")
                    st.json(record["performance"])
                if record.get("evaluation"):
                    st.markdown("**Assignment evaluation**")
                    st.json(record["evaluation"])
        if history.get("current_progress"):
            st.markdown('<div class="section-title">Current progress</div>', unsafe_allow_html=True)
            st.json(history["current_progress"])
    else:
        st.markdown('<div class="panel"><div class="panel-label">YOUR LEARNING HISTORY</div><div class="panel-value">Your journey starts here</div><div class="panel-foot">Load your progress or complete an assessment to begin building your history.</div></div>', unsafe_allow_html=True)

st.markdown("<hr><div style='text-align:center;color:#71869d;font-size:.78rem'>ADAPTIVE LEARNING AGENT · PERSONALIZED PYTHON LEARNING</div>", unsafe_allow_html=True)
