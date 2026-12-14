import html
import os
import sys
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="LearnPath · Adaptive Learning",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load Streamlit Cloud secrets before importing backend modules.
try:
    for secret_name in ("MONGODB_URL", "DATABASE_NAME", "LLM_API_KEY", "LLM_MODEL", "LLM_BASE_URL",
                        "ADMIN_USERNAME", "ADMIN_PASSWORD"):
        if secret_name in st.secrets:
            os.environ[secret_name] = str(st.secrets[secret_name])
except Exception:
    # No secrets file locally; the backend falls back to .env / environment.
    pass

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

APP_VERSION = "1.1"


# =============================================================== STYLES ====

STYLES = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap');

:root {
  --paper:#F6F5F1; --surface:#FFFFFF; --sunken:#EFEDE7;
  --ink:#15171C; --ink-2:#3F444D; --muted:#737985; --line:#E3E0D8; --line-2:#D6D2C8;
  --accent:#1E5B4F; --accent-ink:#164439; --accent-soft:#E4EEEA;
  --amber:#A15C07; --amber-soft:#FBF0DC; --red:#B42318; --red-soft:#FDECEA;
  --blue:#2F4F7F; --blue-soft:#E8EEF6;
  --radius:12px;
}

/* Inter for UI text. Icon spans are deliberately excluded so Material icons keep their font. */
html, body, .stApp, .stApp div, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button {
  font-family:'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp { background:var(--paper); color:var(--ink); }

/* ---- Remove default Streamlit chrome --------------------------------- */
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], [data-testid="stStatusWidget"],
[class*="viewerBadge"], [data-testid="manage-app-button"] { display:none !important; }
header[data-testid="stHeader"] { background:transparent; height:2.5rem; }

[data-testid="stMainBlockContainer"], .block-container {
  max-width:1180px; padding-top:3rem; padding-bottom:4rem;
}

/* ---- Typography ------------------------------------------------------- */
h1, h2, h3, h4 { color:var(--ink) !important; letter-spacing:-.01em; }
h1, h2, .serif { font-family:'Source Serif 4', Georgia, serif !important; font-weight:600 !important; }
p, li, label, .stMarkdown { color:var(--ink-2); }
.eyebrow { font-size:.72rem; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
.page-title { font-family:'Source Serif 4', Georgia, serif !important; font-size:2.1rem; font-weight:600; color:var(--ink); line-height:1.15; margin:.35rem 0 .4rem; }
.page-lede { color:var(--ink-2); font-size:1rem; max-width:680px; margin:0; }
.section-title { font-size:1.02rem; font-weight:600; color:var(--ink); margin:1.9rem 0 .25rem; }
.section-note { color:var(--muted); font-size:.86rem; margin:0 0 .9rem; }
.muted { color:var(--muted); }
.mono { font-family:'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace !important; }

/* ---- Sidebar ---------------------------------------------------------- */
[data-testid="stSidebar"] { background:var(--surface); border-right:1px solid var(--line); min-width:250px !important; max-width:250px !important; }
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top:1.4rem; }
.wordmark { display:flex; align-items:center; gap:.55rem; font-weight:700; font-size:1.05rem; color:var(--ink); letter-spacing:-.01em; }
.wordmark .mark { width:26px; height:26px; border-radius:7px; background:var(--accent); display:inline-flex; align-items:center; justify-content:center; color:#fff; font-size:.8rem; }
.wordmark-sub { color:var(--muted); font-size:.78rem; margin:.3rem 0 0; }
.side-label { font-size:.7rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); margin:1.3rem 0 .45rem; }
.profile { display:flex; gap:.7rem; align-items:center; }
.avatar { width:36px; height:36px; border-radius:50%; background:var(--accent-soft); color:var(--accent-ink); font-weight:700; display:flex; align-items:center; justify-content:center; font-size:.85rem; }
.profile-name { font-weight:600; color:var(--ink); font-size:.92rem; line-height:1.2; }
.profile-id { color:var(--muted); font-size:.78rem; }
.side-course { border:1px solid var(--line); border-radius:10px; padding:.7rem .8rem; background:var(--paper); }
.side-course .code { font-size:.7rem; color:var(--muted); font-weight:600; letter-spacing:.06em; }
.side-course .title { font-weight:600; color:var(--ink); font-size:.9rem; margin-top:.15rem; }
.side-foot { margin-top:2.2rem; padding-top:.9rem; border-top:1px solid var(--line); color:var(--muted); font-size:.74rem; line-height:1.6; }
.side-foot b { color:var(--ink-2); font-weight:600; }
.status-dot { display:inline-block; width:7px; height:7px; border-radius:50%; margin-right:.4rem; vertical-align:middle; }

/* ---- Buttons ---------------------------------------------------------- */
.stButton > button, .stFormSubmitButton > button {
  border-radius:9px; font-weight:600; font-size:.9rem; padding:.55rem 1rem; min-height:2.6rem;
  border:1px solid var(--line-2); background:var(--surface); color:var(--ink); box-shadow:none; transition:background .15s, border-color .15s;
}
.stButton > button:hover, .stFormSubmitButton > button:hover { border-color:var(--ink-2); color:var(--ink); background:var(--surface); }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background:var(--accent); border-color:var(--accent); color:#fff;
}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background:var(--accent-ink); border-color:var(--accent-ink); color:#fff;
}
.stButton > button p, .stFormSubmitButton > button p { color:inherit; }

/* ---- Inputs ----------------------------------------------------------- */
[data-baseweb="input"], [data-baseweb="base-input"] { border-radius:9px !important; background:var(--surface) !important; }
[data-testid="stTextInput"] label p { font-weight:500; color:var(--ink-2); font-size:.86rem; }

/* ---- Tabs ------------------------------------------------------------- */
.stTabs [data-baseweb="tab-list"] { gap:1.6rem; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { height:2.8rem; padding:0; background:transparent; color:var(--muted); font-weight:500; }
.stTabs [data-baseweb="tab"] p { font-size:.93rem; }
.stTabs [aria-selected="true"] { color:var(--ink) !important; }
.stTabs [data-baseweb="tab-highlight"] { background:var(--accent); height:2px; }
.stTabs [data-baseweb="tab-border"] { display:none; }
.stTabs [data-baseweb="tab-panel"] { padding-top:1.2rem; }

/* ---- Cards ------------------------------------------------------------ */
[data-testid="stForm"] hr { margin:.9rem 0 !important; }
[data-testid="stForm"] { border:1px solid var(--line); border-radius:var(--radius); background:var(--surface); padding:1.4rem 1.5rem; }
[data-testid="stVerticalBlockBorderWrapper"], .stVerticalBlock[class*="st-key-card"] { border-radius:var(--radius); }
[class*="st-key-card"] { background:var(--surface); border:1px solid var(--line) !important; border-radius:var(--radius); padding:1.25rem 1.3rem 1.1rem; }
[data-testid="stExpander"] details { border:1px solid var(--line); border-radius:10px; background:var(--surface); }
[data-testid="stExpander"] summary p { font-size:.86rem; font-weight:500; color:var(--ink-2); }
[data-testid="stAlert"] { border-radius:10px; }
hr { border-color:var(--line) !important; }

.tile { background:var(--surface); border:1px solid var(--line); border-radius:var(--radius); padding:1rem 1.1rem; height:100%; }
.tile-label { font-size:.74rem; color:var(--muted); font-weight:500; }
.tile-value { font-size:1.75rem; font-weight:600; color:var(--ink); margin-top:.3rem; letter-spacing:-.02em; font-variant-numeric:tabular-nums; }
.tile-foot { font-size:.78rem; color:var(--muted); margin-top:.15rem; }

.pill { display:inline-block; font-size:.7rem; font-weight:600; padding:.18rem .55rem; border-radius:999px; background:var(--sunken); color:var(--ink-2); margin-right:.3rem; letter-spacing:.01em; }
.pill-high { background:var(--amber-soft); color:var(--amber); }
.pill-medium { background:var(--blue-soft); color:var(--blue); }
.pill-low, .pill-good { background:var(--accent-soft); color:var(--accent-ink); }
.pill-bad { background:var(--red-soft); color:var(--red); }

.course-code { font-size:.72rem; font-weight:600; letter-spacing:.08em; color:var(--muted); }
.course-title { font-family:'Source Serif 4', Georgia, serif !important; word-break:normal; overflow-wrap:normal; hyphens:none; font-size:1.25rem; font-weight:600; color:var(--ink); margin:.25rem 0 .35rem; line-height:1.25; }
.course-tagline { color:var(--ink-2); font-size:.9rem; margin:0 0 .8rem; min-height:3em; }
.course-title { min-height:2.5em; }
.course-meta { color:var(--muted); font-size:.8rem; margin-bottom:.6rem; }
.topic-chips { display:flex; flex-wrap:wrap; align-content:flex-start; gap:.3rem; margin-bottom:.9rem; min-height:3.6rem; }
.topic-chips span { font-size:.72rem; border:1px solid var(--line); border-radius:6px; padding:.12rem .45rem; color:var(--ink-2); background:var(--paper); }
.course-status { display:flex; gap:.6rem; white-space:nowrap; justify-content:space-between; align-items:center; border-top:1px solid var(--line); padding-top:.75rem; margin-bottom:.7rem; font-size:.8rem; color:var(--muted); }
.course-status b { color:var(--ink); font-weight:600; }

.path-item { display:grid; grid-template-columns:2.2rem 1fr auto; gap:.9rem; align-items:start; background:var(--surface); border:1px solid var(--line); border-radius:var(--radius); padding:1rem 1.1rem; margin-bottom:.55rem; }
.path-index { width:2rem; height:2rem; border-radius:50%; border:1px solid var(--line-2); display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:600; color:var(--ink-2); }
.path-topic { font-weight:600; color:var(--ink); font-size:.97rem; }
.path-action { color:var(--ink-2); font-size:.86rem; margin-top:.25rem; }
.path-objective { margin-top:.55rem; padding:.5rem .7rem; border-left:3px solid var(--accent); background:var(--accent-soft); border-radius:0 8px 8px 0; color:var(--ink); font-size:.85rem; line-height:1.45; }
.path-objective .obj-label { display:block; font-size:.68rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase; color:var(--accent-ink); margin-bottom:.15rem; }
.path-objective.missing { border-left-color:var(--amber); background:var(--amber-soft); color:var(--ink-2); }
.path-objective.missing .obj-label { color:var(--amber); }
.path-score { font-variant-numeric:tabular-nums; font-weight:600; color:var(--ink); font-size:.95rem; text-align:right; }
.path-score small { display:block; color:var(--muted); font-weight:500; font-size:.7rem; }

.mastery-row { display:grid; grid-template-columns:minmax(120px, 190px) 1fr 3.2rem; align-items:center; gap:.9rem; padding:.5rem 0; border-bottom:1px solid var(--line); }
.mastery-row:last-child { border-bottom:0; }
.mastery-name { font-size:.88rem; color:var(--ink); font-weight:500; }
.mastery-track { height:8px; background:var(--sunken); border-radius:99px; overflow:hidden; }
.mastery-fill { height:100%; border-radius:99px; }
.mastery-val { font-size:.85rem; font-weight:600; text-align:right; font-variant-numeric:tabular-nums; color:var(--ink); }

.pipeline { display:grid; grid-template-columns:repeat(6, 1fr); gap:.5rem; }
.agent { border:1px solid var(--line); background:var(--surface); border-radius:10px; padding:.7rem .75rem; }
.agent .step { font-size:.66rem; letter-spacing:.08em; font-weight:600; color:var(--muted); text-transform:uppercase; }
.agent .name { font-size:.84rem; font-weight:600; color:var(--ink); margin:.2rem 0 .15rem; }
.agent .desc { font-size:.74rem; color:var(--muted); line-height:1.4; }
.agent.done { border-color:#BFD5CE; background:#F5FAF8; }
.agent.done .step { color:var(--accent); }
.agent.waiting { opacity:.6; }

.question { margin:.2rem 0 .1rem; font-weight:600; color:var(--ink); font-size:.97rem; }
.question-meta { color:var(--muted); font-size:.76rem; margin-bottom:.2rem; }
.qnum { color:var(--muted); font-weight:500; margin-right:.35rem; font-variant-numeric:tabular-nums; }

.review { border:1px solid var(--line); border-left:3px solid var(--accent); background:var(--surface); border-radius:10px; padding:.8rem 1rem; margin-bottom:.5rem; }
.review.wrong { border-left-color:var(--red); }
.review .q { font-weight:600; color:var(--ink); font-size:.9rem; }
.review .a { font-size:.83rem; color:var(--ink-2); margin-top:.3rem; }
.review .e { font-size:.8rem; color:var(--muted); margin-top:.25rem; }

.career-banner { background:var(--accent); color:#fff; border-radius:var(--radius); padding:1.1rem 1.3rem; }
.career-banner .eyebrow { color:#BFD8D0; }
.career-banner .cb-title { font-family:'Source Serif 4', Georgia, serif; font-size:1.35rem; font-weight:600; margin:.15rem 0 .2rem; }
.career-banner .cb-steps { font-size:.84rem; color:#DCEAE5; }
.status-banner { border-radius:var(--radius); padding:1rem 1.2rem; border:1px solid var(--line); }
.status-banner.behind { background:var(--amber-soft); border-color:#EBCB95; }
.status-banner.on_track, .status-banner.ahead { background:var(--accent-soft); border-color:#BFD8D0; }
.status-banner .sb-title { font-weight:600; font-size:1.02rem; color:var(--ink); }
.status-banner .sb-body { color:var(--ink-2); font-size:.87rem; margin-top:.2rem; }
.gap-row { display:grid; grid-template-columns:1fr auto; gap:.6rem; align-items:center; background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:.6rem .85rem; margin-bottom:.4rem; font-size:.87rem; }
.gap-row small { color:var(--muted); display:block; font-size:.75rem; }
.callout { border:1px solid var(--line); background:var(--surface); border-radius:var(--radius); padding:1.1rem 1.2rem; }
.callout-title { font-weight:600; color:var(--ink); font-size:.95rem; }
.callout-body { color:var(--ink-2); font-size:.87rem; margin-top:.25rem; }

/* ---- Sign-in screen --------------------------------------------------- */
.brand-panel { background:var(--accent); border-radius:16px; padding:2.4rem 2.3rem; color:#E9F2EF; min-height:560px; display:flex; flex-direction:column; }
.brand-panel .wordmark { color:#fff; }
.brand-panel .wordmark .mark { background:#fff; color:var(--accent); }
.brand-panel h1 { color:#fff !important; font-size:2.2rem; line-height:1.15; margin:2.6rem 0 .9rem; }
.brand-panel p { color:#CFE0DA; font-size:.98rem; max-width:440px; }
.brand-list { margin:1.6rem 0 0 !important; padding:0 !important; list-style:none; }
.brand-list li { margin:0 !important; }
.brand-list li { color:#E9F2EF; font-size:.9rem; padding:.55rem 0; border-top:1px solid rgba(255,255,255,.14); display:flex; gap:.8rem; }
.brand-list li span { color:#9CC2B6; font-variant-numeric:tabular-nums; font-size:.8rem; padding-top:.1rem; }
.brand-foot { margin-top:auto; padding-top:2rem; color:#9CC2B6; font-size:.78rem; }
.auth-head { margin:.4rem 0 1.2rem; }
.auth-head .page-title { font-size:1.7rem; }
.legal { color:var(--muted); font-size:.75rem; margin-top:1.4rem; text-align:center; }

.app-foot { margin-top:3.5rem; padding-top:1rem; border-top:1px solid var(--line); display:flex; justify-content:space-between; color:var(--muted); font-size:.75rem; }

@media (max-width: 900px) {
  .pipeline { grid-template-columns:repeat(2, 1fr); }
  .brand-panel { min-height:auto; }
}
</style>
"""

st.markdown(STYLES, unsafe_allow_html=True)


def render_html(markup):
    """Render trusted HTML. Lines are dedented so Markdown never treats them as code."""
    st.markdown("\n".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def esc(value):
    return html.escape(str(value if value is not None else ""))


def md_escape(text):
    """Escape characters that Streamlit widget labels would treat as Markdown."""
    text = str(text)
    # Includes - = . and quotes so "-->", "=>" and quotes are not turned into typographic symbols.
    for char in "\\`*_{}[]<>()#+!|$~-=.'\"":
        text = text.replace(char, "\\" + char)
    return text


# ============================================================ BACKEND =====

try:
    from fastapi import HTTPException
    from pydantic import ValidationError
    from pymongo.errors import PyMongoError

    from backend.app.api import routes as api
    from backend.app.core.config import CAREER_PATHS, COURSE_CATALOG, settings
    from backend.app.database.mongodb import check_database_connection, ensure_indexes
    from backend.app.models.schemas import (
        AssessmentSubmission,
        AssignmentSubmissionRequest,
        LoginRequest,
        RegisterRequest,
    )
    from backend.app.services.knowledge_base import ensure_knowledge_base
except Exception as startup_error:
    render_html(f"""
    <div class="eyebrow">Configuration needed</div>
    <div class="page-title">LearnPath could not start</div>
    <p class="page-lede">The backend failed to load. Check that <span class="mono">MONGODB_URL</span>
    is set in <span class="mono">.env</span> or Streamlit secrets and that dependencies are installed.</p>
    """)
    st.code(type(startup_error).__name__)  # type only: the message could contain connection details
    st.stop()


@st.cache_resource(show_spinner="Preparing course knowledge base…")
def initialise_backend():
    """Returns the chunk count, or None when the knowledge base could not load.

    A failure is cached for this server process so every page does not retry
    a slow download; plans then use rules and objectives show as unavailable.
    """
    ensure_indexes()
    try:
        chunks, _ = ensure_knowledge_base()
        return chunks
    except Exception:
        return None


KNOWLEDGE_BASE_READY = initialise_backend() is not None


def call(function, *args, **kwargs):
    """Run a backend operation and show a friendly message instead of a traceback."""
    try:
        return function(*args, **kwargs)
    except HTTPException as error:
        st.error(error.detail)
    except ValidationError as error:
        first = error.errors()[0]
        field = ".".join(str(part) for part in first.get("loc", []))
        st.error(f"{field.replace('_', ' ').capitalize()}: {first.get('msg', 'invalid value')}")
    except PyMongoError:
        st.error("We couldn't reach the database. Please try again in a moment.")
    except Exception as error:
        st.error(f"Something went wrong: {error}")
    return None


# ======================================================== SESSION STATE ===

DEFAULTS = {
    "user": None,          # {"student_id", "name", ...}
    "course_id": None,
    "stage": "auth",       # auth -> catalog -> diagnostic -> workspace
    "course_state": None,  # cached result of get_course_state
    "flash": None,
    "admin": False,        # True after an admin signs in
}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def flash(message, icon=":material/check_circle:"):
    st.session_state.flash = (message, icon)


def go(stage):
    st.session_state.stage = stage
    st.rerun()


def sign_out():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


def load_course_state():
    user = st.session_state.user
    state = call(api.get_course_state, user["student_id"], st.session_state.course_id)
    st.session_state.course_state = state
    return state


def open_course(course_id):
    st.session_state.course_id = course_id
    state = load_course_state()
    if state is None:
        return
    go("diagnostic" if state.get("is_new") else "workspace")


if st.session_state.flash:
    message, icon = st.session_state.flash
    st.toast(message, icon=icon)
    st.session_state.flash = None


# ============================================================ HELPERS =====

def initials(name):
    parts = [part for part in str(name).split() if part]
    return "".join(part[0] for part in parts[:2]).upper() or "S"


def score_color(score):
    if score is None:
        return "var(--line-2)"
    if score < settings.WEAK_SCORE_THRESHOLD:
        return "#C9861A"
    if score < settings.STRONG_SCORE_THRESHOLD:
        return "#5B7BAA"
    return "#2E7D6B"


def fmt_score(score):
    if score is None:
        return "—"
    return f"{score:.0f}%"


def tile(label, value, foot=""):
    render_html(f"""
    <div class="tile"><div class="tile-label">{esc(label)}</div>
    <div class="tile-value">{esc(value)}</div><div class="tile-foot">{esc(foot)}</div></div>
    """)


def wordmark(sub=True):
    render_html(f"""
    <div class="wordmark"><span class="mark">◆</span>LearnPath</div>
    {'<div class="wordmark-sub">Adaptive learning studio</div>' if sub else ''}
    """)


def app_footer():
    render_html(f"""
    <div class="app-foot"><span>LearnPath · Adaptive Learning Agent</span>
    <span>Version {APP_VERSION} · {datetime.now().year}</span></div>
    """)


def current_plan(state):
    adaptive = (state or {}).get("adaptive_plan") or {}
    if adaptive.get("updated_learning_path"):
        return adaptive
    return (state or {}).get("learning_plan") or {}


def render_coach_note(state):
    plan = current_plan(state)
    summary = plan.get("coach_summary")
    if not summary:
        return
    model = plan.get("llm_model") or "LLM"
    render_html(f"""<div class="callout" style="margin-bottom:1rem"><div class="callout-title">Coach's note</div>
    <div class="callout-body">{esc(summary)}</div>
    <div class="callout-body" style="margin-top:.45rem;font-size:.76rem;opacity:.75">Written by the LLM coach ({esc(model)}) from your scores and the course notes.</div></div>""")


def current_path(state):
    adaptive = (state or {}).get("adaptive_plan") or {}
    if adaptive.get("updated_learning_path"):
        return adaptive["updated_learning_path"]
    return ((state or {}).get("learning_plan") or {}).get("learning_path", [])


def render_sidebar():
    user = st.session_state.user
    course = COURSE_CATALOG.get(st.session_state.course_id or "")

    with st.sidebar:
        wordmark()

        render_html('<div class="side-label">Signed in as</div>')
        render_html(f"""
        <div class="profile"><div class="avatar">{esc(initials(user['name']))}</div>
        <div><div class="profile-name">{esc(user['name'])}</div>
        <div class="profile-id mono">{esc(user['student_id'])}</div></div></div>
        """)

        if course and st.session_state.stage in ("workspace", "diagnostic"):
            render_html('<div class="side-label">Current course</div>')
            render_html(f"""
            <div class="side-course"><div class="code">{esc(course['code'])}</div>
            <div class="title">{esc(course['title'])}</div></div>
            """)

        render_html('<div class="side-label">Navigate</div>')
        if st.button("All courses", width="stretch", key="nav_catalog",
                     type="primary" if st.session_state.stage == "catalog" else "secondary"):
            st.session_state.course_id = None
            st.session_state.course_state = None
            go("catalog")
        if st.button("ML Scientist path", width="stretch", key="nav_career",
                     type="primary" if st.session_state.stage == "career" else "secondary"):
            st.session_state.course_id = None
            st.session_state.course_state = None
            go("career")
        if st.button("Sign out", width="stretch", key="nav_signout"):
            sign_out()

        connected = check_database_connection()
        dot = "#2E7D6B" if connected else "#B42318"
        label = "All systems operational" if connected else "Database unavailable"
        render_html(f"""
        <div class="side-foot"><span class="status-dot" style="background:{dot}"></span>{label}<br>
        <b>LearnPath</b> · Adaptive Learning Agent<br>Version {APP_VERSION}</div>
        """)


# ============================================================== AUTH ======

def render_auth():
    # The sign-in screen is a focused, single-purpose page: no sidebar.
    render_html("""<style>
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display:none !important; }
    [data-testid="stMainBlockContainer"], .block-container { max-width:1080px; padding-top:3rem; }
    </style>""")

    course_items = "".join(
        f"<li><span>0{i}</span>{esc(course['title'])}</li>"
        for i, course in enumerate(COURSE_CATALOG.values(), 1)
    )

    left, gap, right = st.columns([1.1, 0.08, 0.9])

    with left:
        render_html(f"""
        <div class="brand-panel">
          <div class="wordmark"><span class="mark">◆</span>LearnPath</div>
          <h1>Learning that adjusts to what you already know.</h1>
          <p>A short placement check sets your starting point. Specialised agents then plan your
          path, retrieve course material, set practice and adapt after every attempt.</p>
          <ul class="brand-list">{course_items}</ul>
          <div class="brand-foot">Six courses · ML Scientist career path · Adaptive practice</div>
        </div>
        """)

    with right:
        render_html("""
        <div class="auth-head"><div class="eyebrow">Student portal</div>
        <div class="page-title">Sign in to continue</div>
        <p class="page-lede">Use your student ID and password. New here? Create an account in seconds.</p></div>
        """)

        sign_in_tab, register_tab, admin_tab = st.tabs(["Sign in", "Create account", "Admin"])

        with sign_in_tab:
            with st.form("sign_in", border=False):
                student_id = st.text_input("Student ID", placeholder="e.g. STU001")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

            if submitted:
                if not student_id.strip() or not password:
                    st.error("Enter your student ID and password.")
                else:
                    result = call(lambda: api.login_student(LoginRequest(student_id=student_id, password=password)))
                    if result:
                        st.session_state.user = result["student"]
                        flash(f"Welcome back, {result['student']['name']}")
                        go("catalog")

        with register_tab:
            with st.form("register", border=False):
                new_id = st.text_input("Student ID", placeholder="Choose an ID, e.g. STU204", key="reg_id")
                name = st.text_input("Full name", key="reg_name")
                new_password = st.text_input("Password", type="password", help="At least 6 characters.", key="reg_pw")
                confirm = st.text_input("Confirm password", type="password", key="reg_pw2")
                created = st.form_submit_button("Create account", type="primary", width="stretch")

            if created:
                if new_password != confirm:
                    st.error("Passwords do not match.")
                elif len(new_password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    result = call(lambda: api.register_student(RegisterRequest(
                        student_id=new_id.strip(), name=name.strip(), password=new_password)))
                    if result:
                        st.session_state.user = result["student"]
                        flash("Account created. Choose your first course.")
                        go("catalog")

        with admin_tab:
            if not settings.ADMIN_PASSWORD:
                st.info("Admin sign-in is turned off. Set ADMIN_PASSWORD in .env or Streamlit secrets to enable it.")
            else:
                with st.form("admin_sign_in", border=False):
                    admin_user = st.text_input("Admin username", key="adm_user")
                    admin_password = st.text_input("Admin password", type="password", key="adm_pw")
                    admin_submitted = st.form_submit_button("Open admin panel", type="primary", width="stretch")
                if admin_submitted:
                    if api.verify_admin(admin_user, admin_password):
                        st.session_state.admin = True
                        flash("Signed in as admin", ":material/admin_panel_settings:")
                        go("admin")
                    else:
                        st.error("Incorrect admin username or password.")

        render_html('<div class="legal">Your progress is saved to your student ID and restored whenever you sign in.</div>')


# =========================================================== CATALOG ======

def render_catalog():
    user = st.session_state.user
    overview = call(api.get_course_overview, user["student_id"]) or {"courses": {}}
    statuses = overview["courses"]
    started = sum(1 for item in statuses.values() if item.get("status") == "in_progress")

    first_name = esc(user["name"].split()[0]) if user["name"].split() else "there"
    lede = (
        "Pick up where you left off, or start something new. Each course begins with a short placement check."
        if started else
        "Choose a course to begin. A five-question placement check will set your starting level."
    )
    render_html(f"""
    <div class="eyebrow">Course catalog</div>
    <div class="page-title">{'Welcome back' if started else 'Welcome'}, {first_name}</div>
    <p class="page-lede">{lede}</p>
    """)
    st.write("")

    for path in CAREER_PATHS.values():
        steps = " → ".join(COURSE_CATALOG[week["course_id"]]["title"] for week in path["weeks"])
        banner, action = st.columns([4, 1], vertical_alignment="center")
        with banner:
            render_html(f"""<div class="career-banner"><div class="eyebrow">Career path · {len(path['weeks'])} weeks</div>
            <div class="cb-title">{esc(path['title'])}</div><div class="cb-steps">{esc(steps)}</div></div>""")
        with action:
            if st.button("Open career path", key=f"career_{path['id']}", type="primary", width="stretch"):
                go("career")
    st.write("")

    courses = list(COURSE_CATALOG.values())
    for row_start in range(0, len(courses), 3):
        columns = st.columns(3, gap="medium")
        for column, course in zip(columns, courses[row_start:row_start + 3]):
            info = statuses.get(course["id"], {"status": "new"})
            in_progress = info.get("status") == "in_progress"
            chips = "".join(f"<span>{esc(topic)}</span>" for topic in course["topics"])

            if in_progress:
                status_html = (
                    f'<span class="pill pill-low">In progress</span>'
                    f'<span>Latest score <b>{fmt_score(info.get("latest_score"))}</b></span>'
                )
            else:
                status_html = '<span class="pill">New</span><span>Starts with a 5-question check</span>'

            with column:
                with st.container(key=f"card_{course['id']}"):
                    render_html(f"""
                    <div class="course-code">{esc(course['code'])} · {esc(course['level'])}</div>
                    <div class="course-title">{esc(course['title'])}</div>
                    <p class="course-tagline">{esc(course['tagline'])}</p>
                    <div class="course-meta">{esc(course['duration'])} · {len(course['topics'])} topics</div>
                    <div class="topic-chips">{chips}</div>
                    <div class="course-status">{status_html}</div>
                    """)
                    if st.button(
                        "Continue course" if in_progress else "Start course",
                        key=f"open_{course['id']}",
                        type="primary" if in_progress else "secondary",
                        width="stretch",
                    ):
                        open_course(course["id"])
        st.write("")


# ======================================================== DIAGNOSTIC ======

AGENTS = [
    ("Performance analyzer", "Scores each topic and finds gaps"),
    ("Knowledge retrieval", "Pulls matching course material"),
    ("Curriculum planner", "Orders topics by priority"),
    ("Assignment generator", "Sets practice at the right level"),
    ("Evaluation agent", "Grades your submitted work"),
    ("Adaptive engine", "Re-plans from your results"),
]


def render_diagnostic():
    user = st.session_state.user
    course_id = st.session_state.course_id
    course = COURSE_CATALOG[course_id]
    diagnostic = call(api.get_diagnostic, course_id)
    if not diagnostic:
        return

    questions = diagnostic["questions"]
    returning = not (st.session_state.course_state or {}).get("is_new", True)

    render_html(f"""
    <div class="eyebrow">{esc(course['code'])} · Placement check</div>
    <div class="page-title">{'Retake your placement check' if returning else 'Before you begin'}</div>
    <p class="page-lede">Answer {len(questions)} short questions, one per topic in <b>{esc(course['title'])}</b>.
    There is no pass mark: your answers tell the agents where to start you, which topics to prioritise
    and how difficult your first practice set should be.</p>
    """)
    st.write("")

    with st.form("diagnostic"):
        selections = {}
        for number, question in enumerate(questions, 1):
            render_html(f"""
            <div class="question-meta">{esc(question['topic'])}</div>
            <div class="question"><span class="qnum">{number:02d}</span>{esc(question['question'])}</div>
            """)
            selections[question["question_id"]] = st.radio(
                f"Answer for question {number}",
                question["options"],
                index=None,
                format_func=md_escape,
                key=f"diag_{course_id}_{question['question_id']}",
                label_visibility="collapsed",
            )
            if number < len(questions):
                st.divider()
        submitted = st.form_submit_button("Submit and build my plan", type="primary", width="stretch")

    if returning and st.button("Cancel and return to course", key="cancel_diag"):
        go("workspace")

    if not submitted:
        return

    unanswered = [n for n, q in enumerate(questions, 1) if selections[q["question_id"]] is None]
    if unanswered:
        st.warning(f"Please answer every question. Missing: {', '.join(str(n) for n in unanswered)}.")
        return

    payload = call(
        AssessmentSubmission,
        student_id=user["student_id"],
        student_name=user["name"],
        course_id=course_id,
        answers=[
            {
                "question_id": q["question_id"],
                "topic": q["topic"],
                "difficulty": q["difficulty"],
                "answer": selections[q["question_id"]],
                "correct_answer": "",  # graded server-side against the answer key
            }
            for q in questions
        ],
    )
    if payload is None:
        return

    with st.status("Running the learning agents…", expanded=True) as status:
        for name, description in AGENTS[:4]:
            st.write(f"**{name}** — {description}")
        result = call(api.run_learning_agents, payload)
        if not result:
            status.update(label="The agents could not finish", state="error")
            return
        status.update(label="Your learning plan is ready", state="complete")

    load_course_state()
    flash(f"Placement score {fmt_score(result['performance']['overall_score'])}. Your plan is ready.")
    go("workspace")


# ========================================================= WORKSPACE ======

def render_pipeline(state):
    placement_done = bool(state.get("performance"))
    evaluated = bool(state.get("evaluation") or state.get("adaptive_plan"))
    cards = []
    for index, (name, description) in enumerate(AGENTS, 1):
        done = placement_done if index <= 4 else evaluated
        css = "done" if done else "waiting"
        step = f"Step {index} · {'Done' if done else 'Waiting'}"
        cards.append(
            f'<div class="agent {css}"><div class="step">{step}</div>'
            f'<div class="name">{esc(name)}</div><div class="desc">{esc(description)}</div></div>'
        )
    render_html(f'<div class="pipeline">{"".join(cards)}</div>')


def render_mastery(rows):
    if not rows:
        st.caption("Topic scores appear after your placement check.")
        return
    items = []
    for row in rows:
        score = row.get("score", 0) or 0
        items.append(
            f'<div class="mastery-row"><div class="mastery-name">{esc(row.get("topic"))}</div>'
            f'<div class="mastery-track"><div class="mastery-fill" style="width:{max(score, 2):.0f}%;'
            f'background:{score_color(score)}"></div></div>'
            f'<div class="mastery-val">{fmt_score(score)}</div></div>'
        )
    render_html(f'<div class="tile">{"".join(items)}</div>')


OBJECTIVE_SOURCE_LABELS = {"llm": "LLM coach, checked against the notes", "course_notes": "from the course notes"}


def objective_markup(item):
    """Learning objective block. Plans saved before objectives existed show nothing."""
    source = item.get("objective_source")
    objective = item.get("learning_objective")
    if objective and source in OBJECTIVE_SOURCE_LABELS:
        return (f'<div class="path-objective"><span class="obj-label">Learning objective · '
                f'{esc(OBJECTIVE_SOURCE_LABELS[source])}</span>{esc(objective)}</div>')
    if source == "unavailable":
        return ('<div class="path-objective missing"><span class="obj-label">Objective unavailable</span>'
                'Not enough course material for this topic to state an objective.</div>')
    return ""


def render_learning_path(path, show_material=True):
    if not path:
        st.info("Your personalised learning path will appear here after the placement check.")
        return

    if not KNOWLEDGE_BASE_READY:
        st.warning("Course notes could not be loaded right now, so this plan uses rule-based advice "
                   "and some learning objectives may be unavailable.", icon=":material/info:")

    for index, item in enumerate(path, 1):
        priority = item.get("priority", "Medium")
        difficulty = item.get("recommended_difficulty", "medium")
        render_html(f"""
        <div class="path-item">
          <div class="path-index">{index}</div>
          <div>
            <div class="path-topic">{esc(item.get('topic'))}</div>
            <div style="margin-top:.4rem">
              <span class="pill pill-{esc(priority.lower())}">{esc(priority)} priority</span>
              <span class="pill">{esc(difficulty.title())} practice</span>
            </div>
            <div class="path-action">{esc(item.get('recommended_action', ''))}</div>
            {objective_markup(item)}
          </div>
          <div class="path-score">{fmt_score(item.get('score'))}<small>last score</small></div>
        </div>
        """)
        material = item.get("study_material") or []
        if show_material and material:
            with st.expander(f"Study notes · {item.get('topic')}"):
                for chunk in material:
                    st.text(chunk)


def render_overview(state, course):
    performance = state.get("performance") or {}
    evaluation = state.get("evaluation") or {}
    path = current_path(state)
    focus = [item["topic"] for item in path if item.get("priority") == "High"]
    history = call(api.get_student_history, st.session_state.user["student_id"], course["id"]) or {}
    completed = sum(1 for r in history.get("assessment_history", []) if r.get("type") == "assignment" or r.get("evaluation"))

    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        tile("Placement score", fmt_score(performance.get("overall_score")), "From your placement check")
    with c2:
        tile("Latest assignment", fmt_score(evaluation.get("score")) if evaluation else "—",
             f"{evaluation.get('correct_answers', 0)} of {evaluation.get('total_questions', 0)} correct" if evaluation else "Not submitted yet")
    with c3:
        tile("Focus topics", str(len(focus)), ", ".join(focus[:2]) + ("…" if len(focus) > 2 else "") if focus else "No high-priority gaps")
    with c4:
        tile("Assignments completed", str(completed), "Across this course")

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        render_html('<div class="section-title">Topic mastery</div><p class="section-note">Latest score for each topic, from your most recent assessment.</p>')
        rows = evaluation.get("topic_feedback") or performance.get("topic_performance") or []
        render_mastery(rows)
    with right:
        render_html('<div class="section-title">Next step</div><p class="section-note">What the agents recommend now.</p>')
        render_coach_note(state)
        if state.get("assignment"):
            count = len(state["assignment"].get("questions", []))
            render_html(f"""<div class="callout"><div class="callout-title">Your practice set is ready</div>
            <div class="callout-body">{count} questions matched to your current level. Open the <b>Practice</b> tab to begin.</div></div>""")
        elif state.get("adaptive_plan"):
            render_html("""<div class="callout"><div class="callout-title">Your path has been adapted</div>
            <div class="callout-body">Review the updated priorities, then generate your next practice set from the <b>Practice</b> tab.</div></div>""")
        else:
            render_html("""<div class="callout"><div class="callout-title">Review your learning path</div>
            <div class="callout-body">Study the notes for your high-priority topics first.</div></div>""")

    render_html('<div class="section-title">Agent workflow</div><p class="section-note">Each stage of your plan is handled by a dedicated agent.</p>')
    render_pipeline(state)


def render_practice(state, course):
    assignment = state.get("assignment")
    user = st.session_state.user

    if assignment and assignment.get("questions"):
        questions = assignment["questions"]
        assignment_id = state["assignment_id"]
        render_html(f"""
        <div class="section-title" style="margin-top:.3rem">Practice set</div>
        <p class="section-note">{len(questions)} questions selected by the assignment generator for your current level.
        Submit when you are done; the evaluation agent grades it and the adaptive engine updates your path.</p>
        """)
        with st.form(f"assignment_{assignment_id}"):
            answers = {}
            for number, question in enumerate(questions, 1):
                render_html(f"""
                <div class="question-meta">{esc(question.get('topic'))} · {esc(question.get('difficulty', 'medium').title())}</div>
                <div class="question"><span class="qnum">{number:02d}</span>{esc(question.get('question'))}</div>
                """)
                answers[question["question_id"]] = st.radio(
                    f"Answer for question {number}",
                    question.get("options", []),
                    index=None,
                    format_func=md_escape,
                    key=f"answer_{assignment_id}_{question['question_id']}",
                    label_visibility="collapsed",
                )
                if number < len(questions):
                    st.divider()
            submitted = st.form_submit_button("Submit practice set", type="primary", width="stretch")

        if submitted:
            if any(value is None for value in answers.values()):
                st.warning("Please answer every question before submitting.")
                return
            request = call(
                AssignmentSubmissionRequest,
                assignment_id=assignment_id,
                answers=[{"question_id": qid, "answer": answer} for qid, answer in answers.items()],
            )
            if request is None:
                return
            with st.spinner("Evaluating and adapting your path…"):
                result = call(api.submit_assignment, request)
                if not result:
                    return
                if not call(api.adapt_after_assignment, assignment_id):
                    return
            load_course_state()
            flash(f"Scored {fmt_score(result['evaluation']['score'])}. Your path has been updated.")
            st.rerun()
        return

    evaluation = state.get("evaluation")
    if not evaluation:
        st.info("Complete the placement check to unlock your first practice set.")
        return

    render_html('<div class="section-title" style="margin-top:.3rem">Latest results</div>')
    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        tile("Score", fmt_score(evaluation.get("score")))
    with c2:
        tile("Correct answers", f"{evaluation.get('correct_answers', 0)} / {evaluation.get('total_questions', 0)}")
    with c3:
        weakest = min(evaluation.get("topic_feedback", []), key=lambda r: r.get("score", 0), default=None)
        tile("Needs most work", weakest["topic"] if weakest and weakest.get("score", 0) < 100 else "None", "Lowest-scoring topic")

    render_html('<div class="section-title">Answer review</div>')
    for item in evaluation.get("results", []):
        correct = item.get("is_correct")
        verdict = '<span class="pill pill-good">Correct</span>' if correct else '<span class="pill pill-bad">Incorrect</span>'
        answer_line = (
            f"Your answer: <b>{esc(item.get('submitted_answer'))}</b>"
            if correct else
            f"Your answer: {esc(item.get('submitted_answer'))} · Correct answer: <b>{esc(item.get('correct_answer'))}</b>"
        )
        render_html(f"""
        <div class="review {'' if correct else 'wrong'}">
          <div class="q">{verdict} {esc(item.get('question') or item.get('topic'))}</div>
          <div class="a">{answer_line}</div>
          <div class="e">{esc(item.get('explanation', ''))}</div>
        </div>
        """)

    st.write("")
    if st.button("Generate my next practice set", type="primary", width="stretch", key="next_assignment"):
        with st.spinner("Generating questions from your adapted path…"):
            result = call(api.generate_next_assignment, user["student_id"], course["id"])
        if result:
            load_course_state()
            flash("A new practice set is ready.")
            st.rerun()


def render_progress(course):
    user = st.session_state.user
    history = call(api.get_student_history, user["student_id"], course["id"])
    if not history:
        return

    records = list(reversed(history.get("assessment_history", [])))  # oldest first
    rows = []
    for number, record in enumerate(records, 1):
        if record.get("evaluation"):
            kind, score = "Practice set", record["evaluation"].get("score")
        else:
            kind, score = "Placement check", (record.get("performance") or {}).get("overall_score")
        submitted = record.get("submitted_at")
        rows.append({
            "Attempt": number,
            "Date": submitted.strftime("%d %b %Y, %H:%M UTC") if hasattr(submitted, "strftime") else "",
            "Activity": kind,
            "Score": score or 0,
        })

    if not rows:
        st.info("Your attempts will be listed here.")
        return

    frame = pd.DataFrame(rows)
    render_html('<div class="section-title" style="margin-top:.3rem">Score trend</div><p class="section-note">Every placement check and practice set in this course.</p>')
    chart = (
        alt.Chart(frame)
        .mark_line(point=alt.OverlayMarkDef(size=60, filled=True, color="#1E5B4F"), color="#1E5B4F", strokeWidth=2)
        .encode(
            x=alt.X("Attempt:O", title="Attempt", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Score:Q", title="Score (%)", scale=alt.Scale(domain=[0, 100])),
            tooltip=["Attempt", "Activity", "Date", alt.Tooltip("Score:Q", format=".0f")],
        )
        .properties(height=240)
        .configure_axis(grid=True, gridColor="#ECEAE4", domainColor="#D6D2C8", labelColor="#737985", titleColor="#737985")
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, width="stretch")

    render_html('<div class="section-title">Attempt history</div>')
    st.dataframe(
        frame.iloc[::-1],
        hide_index=True,
        width="stretch",
        column_config={
            "Attempt": st.column_config.NumberColumn(width="small"),
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f%%"),
        },
    )

    render_html('<div class="section-title">Reset your starting point</div><p class="section-note">Retaking the placement check rebuilds your learning path from scratch. Your history is kept.</p>')
    if st.button("Retake placement check", key="retake"):
        go("diagnostic")


def render_workspace():
    course = COURSE_CATALOG[st.session_state.course_id]
    state = st.session_state.course_state or load_course_state()
    if not state:
        return
    if state.get("is_new"):
        go("diagnostic")

    render_html(f"""
    <div class="eyebrow">{esc(course['code'])} · {esc(course['level'])} · {esc(course['duration'])}</div>
    <div class="page-title">{esc(course['title'])}</div>
    <p class="page-lede">{esc(course['description'])}</p>
    """)
    st.write("")

    overview, path_tab, practice, progress = st.tabs(["Overview", "Learning path", "Practice", "Progress"])
    with overview:
        render_overview(state, course)
    with path_tab:
        render_html('<div class="section-title" style="margin-top:.3rem">Your learning path</div><p class="section-note">Ordered by priority. Notes are retrieved from the course knowledge base for each topic.</p>')
        render_coach_note(state)
        render_learning_path(current_path(state))
    with practice:
        render_practice(state, course)
    with progress:
        render_progress(course)


# ============================================================ CAREER ======

STATUS_LABELS = {"mastered": "Mastered", "in_progress": "In progress", "not_started": "Not started"}


def render_career():
    user = st.session_state.user
    report = call(api.get_career_report, user["student_id"])
    if report is None:
        return

    if not report.get("enrolled"):
        path = CAREER_PATHS["ml_scientist"]
        render_html(f"""<div class="eyebrow">Career path</div><div class="page-title">Become an {esc(path['title'])}</div>
        <p class="page-lede">{esc(path['tagline'])} Each week covers one course: five study days (one topic a day),
        a weekly assessment on day 6 and a review day. The analyzer tracks every day how far ahead or behind you are.</p>""")
        rows = "".join(
            f'<div class="gap-row"><div><b>Week {w["week"]} · {esc(COURSE_CATALOG[w["course_id"]]["title"])}</b>'
            f'<small>{esc(w["focus"])} · 5 topics, weekly assessment on day 6</small></div></div>'
            for w in path["weeks"])
        render_html(rows)
        st.write("")
        if st.button("Start the ML Scientist path", type="primary"):
            if call(api.enroll_career_path, user["student_id"], path["id"]):
                flash("You joined the ML Scientist path. Week 1 starts today.")
                st.rerun()
        return

    render_html(f"""<div class="eyebrow">Career path · Week {report['week']} of {report['total_weeks']} · Day {report['day']} of {report['total_days']}</div>
    <div class="page-title">{esc(report['title'])}</div>
    <p class="page-lede">Your target is {report['target_score']:.0f}% in every topic. Mastered topics count towards the path.</p>""")

    # ---- how far behind
    if report["status"] == "behind":
        title = f"You are {report['days_behind']} study day{'s' if report['days_behind'] != 1 else ''} behind schedule"
        body = f"{len(report['lacking'])} topic(s) due by today are not mastered yet. Close the gaps below first."
    elif report["status"] == "ahead":
        title = f"You are ahead of schedule by {report['topics_ahead']} topic(s)"
        body = "Every topic due so far is mastered. Keep going."
    else:
        title = "You are on track"
        body = "Every topic due so far is mastered."
    render_html(f'<div class="status-banner {report["status"]}"><div class="sb-title">{esc(title)}</div><div class="sb-body">{esc(body)}</div></div>')
    st.write("")

    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        tile("Path progress", f"{report['progress_pct']:.0f}%", f"{report['mastered']} of {report['total_topics']} topics mastered")
    with c2:
        tile("Expected by today", f"{report['expected_pct']:.0f}%", "Topics due on the schedule")
    with c3:
        tile("Days behind", str(report["days_behind"]), "Due topics not yet mastered")
    with c4:
        week = report["weekly"][report["week"] - 1]
        tile("This week", f"{week['mastered']}/{week['total']}", f"{week['course']}")

    # ---- daily analysis
    today = report["today"]
    task = today["task"]
    render_html('<div class="section-title">Today</div>')
    with st.container(border=True):
        left, right = st.columns([2, 1], vertical_alignment="center")
        with left:
            detail = ""
            if task["kind"] == "study":
                detail = (f"{esc(task['course'])} · {STATUS_LABELS[task['status']]}"
                          + (f" · last score {fmt_score(task['score'])}" if task["score"] is not None else ""))
            elif task["kind"] == "assessment":
                detail = "Done" if task["status"] == "done" else "Take a placement check or practice set in this course today."
            practised = ", ".join(today["topics_practised"]) or "nothing yet"
            render_html(f"""<div class="callout-title">{esc(task['title'])}</div>
            <div class="callout-body">{detail}</div>
            <div class="callout-body" style="margin-top:.4rem">Activity today: <b>{today['attempts']}</b> attempt(s)
            {f"· best score <b>{fmt_score(today['best_score'])}</b>" if today['best_score'] is not None else ""} · topics practised: {esc(practised)}</div>""")
        with right:
            if task.get("course_id"):
                label = "Take weekly assessment" if task["kind"] == "assessment" else "Open course"
                if st.button(label, type="primary", width="stretch", key="career_today"):
                    open_course(task["course_id"])

    # ---- weekly analysis
    render_html('<div class="section-title">Weekly analysis</div><p class="section-note">Topics mastered per week against the target of 5, with the weekly assessment.</p>')
    weeks = pd.DataFrame([{
        "Week": f"W{w['week']} · {w['course']}",
        "Mastered": w["mastered"],
        "Status": w["status"].title(),
    } for w in report["weekly"]])
    chart = (
        alt.Chart(weeks).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3)
        .encode(
            y=alt.Y("Week:N", title=None, sort=None, axis=alt.Axis(labelLimit=260, labelOverlap=False)),
            x=alt.X("Mastered:Q", title="Topics mastered", scale=alt.Scale(domain=[0, 5]), axis=alt.Axis(tickMinStep=1)),
            color=alt.Color("Status:N", title=None, scale=alt.Scale(
                domain=["Completed", "Current", "Upcoming"], range=["#1E5B4F", "#C9861A", "#C9D6D1"])),
            tooltip=["Week", "Status", "Mastered"],
        )
        .properties(height=240)
        .configure_axis(grid=True, gridColor="#ECEAE4", domainColor="#D6D2C8", labelColor="#737985", titleColor="#737985")
        .configure_legend(orient="top", labelColor="#3F444D")
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, width="stretch")
    st.dataframe(pd.DataFrame([{
        "Week": w["week"],
        "Course": w["course"],
        "Status": w["status"].title(),
        "Mastered": f"{w['mastered']}/{w['total']}",
        "Average topic score": w["average_score"] or 0,
        "Weekly assessment": (fmt_score(w["assessment_score"]) if w["assessment_taken"]
                              else "Not taken" if w["status"] != "upcoming" else "—"),
    } for w in report["weekly"]]), hide_index=True, width="stretch", column_config={
        "Average topic score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f%%"),
    })

    # ---- what is lacking
    render_html('<div class="section-title">What is lacking</div><p class="section-note">Topics due by today that are below the target, oldest first.</p>')
    if not report["lacking"]:
        st.success("Nothing is lacking: every topic due so far is mastered.", icon=":material/check_circle:")
    for gap in report["lacking"]:
        score = "not attempted" if gap["score"] is None else f"{gap['score']:.0f}% · {gap['gap']:.0f} points short"
        render_html(f"""<div class="gap-row"><div><b>{esc(gap['topic'])}</b><small>Week {gap['week']} · {esc(gap['course'])} · due {gap['due'].strftime('%d %b')}</small></div>
        <div style="color:var(--amber);font-weight:600">{esc(score)}</div></div>""")


# ============================================================= ADMIN ======

ACCENT = "#1E5B4F"
ACCENT_LIGHT = "#9BC3B6"


def styled(chart, height=230):
    return (
        chart.properties(height=height)
        .configure_axis(grid=True, gridColor="#ECEAE4", domainColor="#D6D2C8", labelColor="#737985",
                        titleColor="#737985", labelFont="Inter", titleFont="Inter")
        .configure_legend(labelColor="#3F444D", titleColor="#737985", orient="top", labelFont="Inter", titleFont="Inter")
        .configure_view(strokeWidth=0)
    )


def on_llm_toggle():
    mode = "llm" if st.session_state.llm_switch else "rules"
    if not call(api.admin_set_llm_mode, mode):
        # Not saved (database unreachable): put the switch back so it shows the real mode.
        st.session_state.llm_switch = not st.session_state.llm_switch
        return
    flash("LLM coach turned on" if mode == "llm" else "Switched to rule-based advice only",
          ":material/smart_toy:" if mode == "llm" else ":material/rule:")


def render_admin():
    render_html("""<style>
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display:none !important; }
    </style>""")

    head, action = st.columns([5, 1], vertical_alignment="bottom")
    with head:
        render_html("""<div class="eyebrow">Admin console</div><div class="page-title">LearnPath at a glance</div>
        <p class="page-lede">Live figures from MongoDB. Hover any chart for details.</p>""")
    with action:
        refresh_col, out_col = st.columns(2)
        if refresh_col.button("", icon=":material/refresh:", help="Refresh figures", width="stretch"):
            st.rerun()
        if out_col.button("", icon=":material/logout:", help="Sign out of the admin panel", width="stretch"):
            sign_out()

    data = call(api.admin_overview)
    if not data:
        return

    totals, llm = data["totals"], data["llm"]
    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        tile("Students", str(totals["students"]), "Registered accounts")
    with c2:
        tile("Placement checks", str(totals["placement_checks"]), "Across all courses")
    with c3:
        tile("Practice sets", str(totals["practice_sets"]), "Submitted and graded")
    with c4:
        tile("Average score", fmt_score(totals["average_score"]), "All attempts")

    # ---- LLM switch --------------------------------------------------------
    st.write("")
    with st.container(border=True):
        left, right = st.columns([1.4, 1], gap="large", vertical_alignment="center")
        with left:
            render_html('<div class="section-title" style="margin:0">Advice engine</div>')
            st.toggle(
                "LLM coach  ·  falls back to rules automatically",
                value=llm["mode"] == "llm",
                key="llm_switch",
                on_change=on_llm_toggle,
                help="On: Gemini writes the study advice, with rule-based advice as the fallback. Off: rule-based advice only, no LLM requests.",
            )
            if llm["mode"] == "llm" and llm["key_configured"]:
                status = f"Active: <b>LLM + rules</b> using <span class='mono'>{esc(llm['model'])}</span>."
            elif llm["mode"] == "llm":
                status = "No <span class='mono'>LLM_API_KEY</span> is set, so the app is using <b>rules only</b>."
            else:
                status = "Active: <b>rules only</b>. No LLM requests are sent."
            render_html(f'<p class="section-note" style="margin:.2rem 0 .5rem">{status}</p>')
        with right:
            used, cap = llm["requests_today"], max(1, int(llm["daily_cap"]))
            render_html(f'<div class="tile-label">LLM requests today</div><div class="tile-value" style="font-size:1.6rem">{used} <span style="font-size:.95rem;color:var(--muted)">/ {cap}</span></div>')
            st.progress(min(1.0, used / cap))

    # ---- charts --------------------------------------------------------------
    hover = alt.selection_point(on="pointerover", clear="pointerout", fields=["kind"])
    left, right = st.columns(2, gap="large")
    with left:
        render_html('<div class="section-title">Activity, last 14 days</div>')
        activity = pd.DataFrame(data["activity"])
        activity["date"] = pd.to_datetime(activity["date"])
        chart = (
            alt.Chart(activity).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X("yearmonthdate(date):O", title=None, axis=alt.Axis(format="%d %b", labelAngle=0, labelOverlap=True)),
                y=alt.Y("sum(count):Q", title="Attempts", axis=alt.Axis(tickMinStep=1)),
                color=alt.Color("kind:N", title=None, scale=alt.Scale(range=[ACCENT, ACCENT_LIGHT])),
                opacity=alt.condition(hover, alt.value(1), alt.value(0.35)),
                tooltip=[alt.Tooltip("yearmonthdate(date):T", title="Date", format="%d %b %Y"),
                         alt.Tooltip("kind:N", title="Activity"), alt.Tooltip("sum(count):Q", title="Attempts")],
            )
            .add_params(hover)
        )
        st.altair_chart(styled(chart), width="stretch")
    with right:
        render_html('<div class="section-title">Average score by course</div>')
        courses = pd.DataFrame(data["courses"]).fillna({"average": 0})
        course_hover = alt.selection_point(on="pointerover", clear="pointerout", fields=["course"])
        chart = (
            alt.Chart(courses).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3)
            .encode(
                y=alt.Y("course:N", title=None, sort="-x", axis=alt.Axis(labelLimit=260)),
                x=alt.X("average:Q", title="Average score (%)", scale=alt.Scale(domain=[0, 100])),
                color=alt.condition(course_hover, alt.value(ACCENT), alt.value(ACCENT_LIGHT)),
                tooltip=[alt.Tooltip("course:N", title="Course"), alt.Tooltip("average:Q", title="Average %", format=".0f"),
                         alt.Tooltip("attempts:Q", title="Attempts")],
            )
            .add_params(course_hover)
        )
        st.altair_chart(styled(chart), width="stretch")

    left, right = st.columns(2, gap="large")
    with left:
        render_html('<div class="section-title">LLM requests per day</div>')
        usage = pd.DataFrame(data["llm_usage"])
        usage["date"] = pd.to_datetime(usage["date"])
        chart = (
            alt.Chart(usage).mark_area(line={"color": ACCENT}, color=alt.Gradient(
                gradient="linear", x1=1, x2=1, y1=1, y2=0,
                stops=[alt.GradientStop(color="#FFFFFF", offset=0), alt.GradientStop(color=ACCENT_LIGHT, offset=1)]),
                point=alt.OverlayMarkDef(color=ACCENT, size=40))
            .encode(
                x=alt.X("date:T", title=None, axis=alt.Axis(format="%d %b", labelAngle=0)),
                y=alt.Y("requests:Q", title="Requests", axis=alt.Axis(tickMinStep=1)),
                tooltip=[alt.Tooltip("date:T", title="Date", format="%d %b %Y"), alt.Tooltip("requests:Q", title="Requests")],
            )
        )
        st.altair_chart(styled(chart), width="stretch")
    with right:
        render_html('<div class="section-title">Who wrote the study plans</div>')
        sources = pd.DataFrame(data["plan_sources"])
        if sources["plans"].sum() == 0:
            st.info("No study plans yet.")
        else:
            src_hover = alt.selection_point(on="pointerover", clear="pointerout", fields=["source"])
            chart = (
                alt.Chart(sources).mark_arc(innerRadius=62, cornerRadius=4, padAngle=0.02)
                .encode(
                    theta=alt.Theta("plans:Q"),
                    color=alt.Color("source:N", title=None, scale=alt.Scale(domain=["LLM coach", "Rule-based"], range=[ACCENT, ACCENT_LIGHT])),
                    opacity=alt.condition(src_hover, alt.value(1), alt.value(0.45)),
                    tooltip=[alt.Tooltip("source:N", title="Written by"), alt.Tooltip("plans:Q", title="Plans")],
                )
                .add_params(src_hover)
            )
            st.altair_chart(styled(chart), width="stretch")

    # ---- recent activity -----------------------------------------------------
    render_html('<div class="section-title">Recent attempts</div>')
    recent = data["recent"]
    if not recent:
        st.info("No attempts yet.")
        return
    frame = pd.DataFrame([{
        "When": item["when"].strftime("%d %b, %H:%M UTC") if item["when"] else "",
        "Student": f"{item['student']} ({item['student_id']})",
        "Course": item["course"],
        "Activity": item["activity"],
        "Score": item["score"] or 0,
    } for item in recent])
    st.dataframe(frame, hide_index=True, width="stretch", column_config={
        "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f%%"),
    })


# ============================================================ ROUTER ======

if st.session_state.admin:
    st.session_state.stage = "admin"
elif not st.session_state.user:
    st.session_state.stage = "auth"

stage = st.session_state.stage

if stage == "admin":
    render_admin()
    app_footer()
elif stage == "auth":
    render_auth()
else:
    if stage in ("diagnostic", "workspace") and not st.session_state.course_id:
        stage = st.session_state.stage = "catalog"
    render_sidebar()
    if stage == "catalog":
        render_catalog()
    elif stage == "career":
        render_career()
    elif stage == "diagnostic":
        render_diagnostic()
    else:
        render_workspace()
    app_footer()
