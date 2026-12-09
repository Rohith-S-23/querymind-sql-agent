import os
import time
import json
import uuid
import hmac
import hashlib
import secrets
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
from ai_engine import SQLAgentEngine
from db_manager import DatabaseManager

load_dotenv()

def get_secret(key: str, default: str = "") -> str:
    """Reads secrets seamlessly from local .env or Streamlit Cloud st.secrets."""
    val = os.getenv(key)
    if val:
        return val.strip()
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default

st.set_page_config(
    page_title="QueryMind AI • Enterprise SQL Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Gemini AI Aurora Background + Enhanced Enterprise Auth + Glassmorphism CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    /* Keyframe Animations */
    @keyframes fadeSlideUp {
        0% { opacity: 0; transform: translateY(16px); }
        100% { opacity: 1; transform: translateY(0); }
    }

    @keyframes msgPopIn {
        0% { opacity: 0; transform: translateY(10px) scale(0.985); }
        100% { opacity: 1; transform: translateY(0) scale(1); }
    }

    @keyframes auroraDrift {
        0% { background-position: 0% 50%, 100% 0%, 50% 100%; }
        50% { background-position: 100% 50%, 0% 100%, 50% 0%; }
        100% { background-position: 0% 50%, 100% 0%, 50% 100%; }
    }

    @keyframes badgeGlow {
        0%, 100% { box-shadow: 0 0 0 0 rgba(155, 114, 203, 0.22); }
        50% { box-shadow: 0 0 18px 3px rgba(66, 133, 244, 0.28); }
    }

    @keyframes geminiShimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
    }

    @keyframes sparkleSpin {
        0% { transform: rotate(0deg) scale(1); }
        50% { transform: rotate(180deg) scale(1.2); }
        100% { transform: rotate(360deg) scale(1); }
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: #0f172a;
    }

    /* Gemini AI Ambient Multi-Color Aurora Canvas */
    .stApp, [data-testid="stAppViewContainer"] {
        background-color: #f8fafd !important;
        background-image:
            radial-gradient(circle at 12% 14%, rgba(66, 133, 244, 0.16) 0%, transparent 42%),
            radial-gradient(circle at 86% 18%, rgba(155, 114, 203, 0.17) 0%, transparent 44%),
            radial-gradient(circle at 52% 92%, rgba(217, 101, 112, 0.14) 0%, transparent 48%) !important;
        background-size: 140% 140% !important;
        background-attachment: fixed !important;
        animation: auroraDrift 18s ease-in-out infinite !important;
    }

    /* Subtle Gemini Mesh Grid Overlay */
    [data-testid="stAppViewContainer"]::before {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background-image: radial-gradient(rgba(99, 102, 241, 0.08) 1px, transparent 1px);
        background-size: 26px 26px;
        z-index: 0;
    }

    /* Transparent Bottom Input Dock */
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"],
    .stChatFloatingInputContainer {
        background: transparent !important;
        background-color: transparent !important;
        border-top: none !important;
        box-shadow: none !important;
    }

    code, pre {
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* Remove Top Horizontal Header Line & Default Toolbar */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
        visibility: hidden !important;
        display: none !important;
    }
    header[data-testid="stHeader"],
    [data-testid="stHeader"] > div {
        background: transparent !important;
        border: none !important;
        border-bottom: none !important;
        box-shadow: none !important;
    }
    button[data-testid="stExpandSidebarButton"],
    button[data-testid="stSidebarCollapseButton"] {
        visibility: visible !important;
        background: rgba(255, 255, 255, 0.85) !important;
        backdrop-filter: blur(10px) !important;
        border: 1px solid rgba(155, 114, 203, 0.25) !important;
        border-radius: 10px !important;
        color: #4285f4 !important;
        box-shadow: 0 2px 8px rgba(66, 133, 244, 0.10) !important;
        transition: all 0.2s ease !important;
    }
    button[data-testid="stExpandSidebarButton"]:hover,
    button[data-testid="stSidebarCollapseButton"]:hover {
        transform: scale(1.06) !important;
        border-color: #9b72cb !important;
    }

    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 5rem !important;
        max-width: 1020px !important;
        position: relative;
        z-index: 1;
    }

    /* ==========================================
       ENHANCED SPLIT-SCREEN ENTERPRISE AUTH UI
       ========================================== */
    .auth-brand-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(12px);
        color: #4f46e5;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 6px 14px;
        border-radius: 999px;
        border: 1px solid rgba(155, 114, 203, 0.30);
        margin-bottom: 16px;
        letter-spacing: 0.04em;
        animation: fadeSlideUp 0.4s ease both, badgeGlow 3.2s infinite ease-in-out;
    }
    .auth-hero-title {
        font-size: 2.65rem;
        font-weight: 800;
        background: linear-gradient(95deg, #0f172a 0%, #4285f4 45%, #9b72cb 80%, #d96570 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.035em;
        line-height: 1.14;
        margin-bottom: 12px;
        animation: fadeSlideUp 0.48s cubic-bezier(0.16, 1, 0.3, 1) 0.06s both;
    }
    .auth-hero-desc {
        font-size: 1.02rem;
        color: #475569;
        line-height: 1.6;
        margin-bottom: 22px;
        animation: fadeSlideUp 0.52s cubic-bezier(0.16, 1, 0.3, 1) 0.12s both;
    }
    .auth-feature-card {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        background: rgba(255, 255, 255, 0.76);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(226, 232, 240, 0.9);
        border-radius: 16px;
        padding: 13px 16px;
        margin-bottom: 11px;
        box-shadow: 0 4px 14px rgba(66, 133, 244, 0.04);
        animation: fadeSlideUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) 0.16s both;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .auth-feature-card:hover {
        transform: translateX(4px);
        border-color: rgba(155, 114, 203, 0.45);
    }
    .auth-feat-icon {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        background: linear-gradient(135deg, rgba(66, 133, 244, 0.14), rgba(155, 114, 203, 0.18));
        color: #4f46e5;
        font-weight: 800;
        font-size: 1rem;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .auth-feat-title {
        font-size: 0.9rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 2px;
    }
    .auth-feat-sub {
        font-size: 0.8rem;
        color: #64748b;
        line-height: 1.4;
    }
    .auth-trust-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 16px;
        animation: fadeSlideUp 0.6s ease 0.22s both;
    }
    .auth-trust-tag {
        font-size: 0.74rem;
        font-weight: 600;
        color: #475569;
        background: rgba(255, 255, 255, 0.8);
        border: 1px solid rgba(203, 213, 225, 0.8);
        padding: 4px 10px;
        border-radius: 999px;
    }

    /* Elevated Frosted Auth Form Card */
    [data-testid="stForm"] {
        background: rgba(255, 255, 255, 0.90) !important;
        backdrop-filter: blur(22px) !important;
        -webkit-backdrop-filter: blur(22px) !important;
        border: 1px solid rgba(155, 114, 203, 0.28) !important;
        border-top: 3px solid #6366f1 !important;
        border-radius: 22px !important;
        padding: 26px 26px 22px 26px !important;
        box-shadow: 0 20px 44px -10px rgba(66, 133, 244, 0.16) !important;
        animation: fadeSlideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1) both;
    }

    /* Hide Streamlit's "Press Enter to submit form" helper text inside inputs */
    [data-testid="InputInstructions"],
    div[data-testid="InputInstructions"],
    [data-testid="stForm"] [data-testid="InputInstructions"] {
        display: none !important;
        visibility: hidden !important;
    }

    /* Clean Single Focus Border on Text & Password Inputs */
    [data-testid="stForm"] [data-baseweb="input"],
    [data-testid="stForm"] [data-baseweb="base-input"] {
        border-radius: 11px !important;
        border: 1px solid rgba(203, 213, 225, 0.95) !important;
        background: rgba(248, 250, 252, 0.95) !important;
        box-shadow: none !important;
    }
    [data-testid="stForm"] [data-baseweb="input"]:focus-within {
        border-color: #7c3aed !important;
        box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.16) !important;
    }
    [data-testid="stForm"] input {
        border: none !important;
        box-shadow: none !important;
        outline: none !important;
        background: transparent !important;
    }

    /* Gradient Primary Submit Button inside Auth Form */
    [data-testid="stFormSubmitButton"] > button {
        background: linear-gradient(135deg, #4285f4 0%, #7c3aed 55%, #9b72cb 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 11px 16px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        text-align: center !important;
        box-shadow: 0 8px 20px -4px rgba(99, 102, 241, 0.42) !important;
        transition: all 0.22s ease !important;
    }
    [data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 24px -4px rgba(124, 58, 237, 0.50) !important;
        filter: brightness(1.04);
    }

    /* Frosted Glass Sidebar */
    section[data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.85) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border-right: 1px solid rgba(155, 114, 203, 0.12) !important;
        box-shadow: none !important;
    }

    section[data-testid="stSidebar"] .stButton > button {
        padding: 8px 11px !important;
        border-radius: 11px !important;
        font-size: 0.82rem !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }

    /* Security Mode Status Badges */
    .sec-badge-readonly {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.12);
        color: #047857;
        border: 1px solid rgba(16, 185, 129, 0.30);
        font-size: 0.74rem;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
    }
    .sec-badge-write {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(217, 101, 112, 0.14);
        color: #be123c;
        border: 1px solid rgba(217, 101, 112, 0.35);
        font-size: 0.74rem;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
    }

    /* User Profile Card in Sidebar */
    .user-profile-pill {
        display: flex;
        align-items: center;
        gap: 10px;
        background: linear-gradient(135deg, rgba(66, 133, 244, 0.10), rgba(155, 114, 203, 0.12));
        border: 1px solid rgba(155, 114, 203, 0.24);
        border-radius: 14px;
        padding: 10px 12px;
        margin-bottom: 10px;
    }
    .user-avatar-circle {
        width: 34px;
        height: 34px;
        border-radius: 50%;
        background: linear-gradient(135deg, #4285f4, #9b72cb, #d96570);
        color: #ffffff;
        font-weight: 800;
        font-size: 0.9rem;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .user-info-text { overflow: hidden; }
    .user-name {
        font-size: 0.86rem;
        font-weight: 700;
        color: #0f172a;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .user-email {
        font-size: 0.72rem;
        color: #64748b;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    /* Frosted Glass Executive KPI Cards */
    .kpi-card {
        background: rgba(255, 255, 255, 0.82);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(226, 232, 240, 0.9);
        border-top: 3px solid rgba(155, 114, 203, 0.35);
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 4px 16px rgba(66, 133, 244, 0.05);
        margin-bottom: 18px;
        animation: fadeSlideUp 0.45s cubic-bezier(0.16, 1, 0.3, 1) both;
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.22s ease, box-shadow 0.22s ease;
    }
    .kpi-card:hover {
        transform: translateY(-3px);
        border-color: rgba(155, 114, 203, 0.55);
        border-top-color: #4285f4;
        box-shadow: 0 12px 24px -6px rgba(155, 114, 203, 0.18);
    }
    .kpi-delay-1 { animation-delay: 0.04s; }
    .kpi-delay-2 { animation-delay: 0.10s; }
    .kpi-delay-3 { animation-delay: 0.16s; }
    .kpi-delay-4 { animation-delay: 0.22s; }

    .kpi-label {
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748b;
        margin-bottom: 4px;
    }
    .kpi-value {
        font-size: 1.35rem;
        font-weight: 800;
        color: #0f172a;
        letter-spacing: -0.02em;
    }

    /* Gemini Signature Hero Section */
    .hero-badge {
        display: inline-block;
        background: linear-gradient(135deg, rgba(66, 133, 244, 0.12), rgba(155, 114, 203, 0.14), rgba(217, 101, 112, 0.12));
        color: #5b46c6;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 5px 14px;
        border-radius: 999px;
        border: 1px solid rgba(155, 114, 203, 0.32);
        margin-bottom: 10px;
        letter-spacing: 0.03em;
        animation: fadeSlideUp 0.4s ease both, badgeGlow 3.2s infinite ease-in-out;
    }
    .hero-heading {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(95deg, #4285f4 0%, #9b72cb 50%, #d96570 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.03em;
        line-height: 1.2;
        margin-bottom: 6px;
        animation: fadeSlideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.08s both;
    }
    .hero-subtitle {
        font-size: 1rem;
        color: #475569;
        margin-bottom: 20px;
        animation: fadeSlideUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) 0.14s both;
    }

    /* Gemini Thinking Shimmer Loader */
    .gemini-loader-wrap {
        padding: 6px 2px 10px 2px;
        animation: fadeSlideUp 0.25s ease both;
    }
    .gemini-status-row {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.85rem;
        font-weight: 600;
        background: linear-gradient(90deg, #4285f4, #9b72cb, #d96570);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 10px;
    }
    .gemini-sparkle {
        display: inline-block;
        font-size: 1.05rem;
        color: #9b72cb;
        -webkit-text-fill-color: #9b72cb;
        animation: sparkleSpin 1.8s infinite linear;
    }
    .shimmer-bar {
        height: 11px;
        border-radius: 8px;
        margin-bottom: 8px;
        background: linear-gradient(90deg, rgba(66,133,244,0.12) 0%, rgba(155,114,203,0.28) 35%, rgba(217,101,112,0.18) 65%, rgba(66,133,244,0.12) 100%);
        background-size: 200% 100%;
        animation: geminiShimmer 1.35s infinite linear;
    }
    .shimmer-w-90 { width: 92%; }
    .shimmer-w-70 { width: 74%; }
    .shimmer-w-45 { width: 48%; margin-bottom: 0; }

    /* Smooth Reveal Wrapper */
    .smooth-reveal {
        animation: fadeSlideUp 0.45s cubic-bezier(0.16, 1, 0.3, 1) both;
    }

    /* Frosted Starter Prompt Cards & Follow-Up Chips */
    .stButton > button {
        background: rgba(255, 255, 255, 0.84) !important;
        backdrop-filter: blur(12px) !important;
        color: #1e293b !important;
        border: 1px solid rgba(203, 213, 225, 0.85) !important;
        border-radius: 14px !important;
        padding: 12px 14px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        text-align: left !important;
        box-shadow: 0 2px 8px rgba(66, 133, 244, 0.04) !important;
        animation: fadeSlideUp 0.45s cubic-bezier(0.16, 1, 0.3, 1) both;
        transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }
    .stButton > button:hover {
        border-color: #9b72cb !important;
        background: linear-gradient(135deg, rgba(66, 133, 244, 0.08), rgba(155, 114, 203, 0.12)) !important;
        color: #4285f4 !important;
        transform: translateY(-2.5px) scale(1.005) !important;
        box-shadow: 0 10px 20px -4px rgba(155, 114, 203, 0.20) !important;
    }
    .stButton > button:active {
        transform: scale(0.98) !important;
    }

    /* Frosted Glass Chat Message Containers */
    div[data-testid="stChatMessage"] {
        background: rgba(255, 255, 255, 0.86) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(226, 232, 240, 0.9) !important;
        border-radius: 18px !important;
        padding: 16px 20px !important;
        margin-bottom: 14px !important;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04) !important;
        animation: msgPopIn 0.36s cubic-bezier(0.16, 1, 0.3, 1) both;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    div[data-testid="stChatMessage"]:hover {
        border-color: rgba(155, 114, 203, 0.4) !important;
        box-shadow: 0 8px 22px -4px rgba(155, 114, 203, 0.10) !important;
    }

    /* Latency & Auto-Routing Metadata Pill */
    .meta-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: linear-gradient(135deg, rgba(66, 133, 244, 0.09), rgba(155, 114, 203, 0.11));
        color: #475569;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 3px 11px;
        border-radius: 999px;
        border: 1px solid rgba(155, 114, 203, 0.20);
        margin-bottom: 10px;
        animation: fadeSlideUp 0.3s ease both;
    }

    /* Floating Gemini Pill Chat Input */
    div[data-testid="stChatInput"] > div {
        background: rgba(255, 255, 255, 0.94) !important;
        backdrop-filter: blur(18px) !important;
        border: 1.5px solid rgba(155, 114, 203, 0.35) !important;
        border-radius: 999px !important;
        box-shadow: 0 8px 28px -4px rgba(66, 133, 244, 0.16) !important;
        padding: 4px 10px !important;
        transition: all 0.25s ease !important;
    }
    div[data-testid="stChatInput"] > div:focus-within {
        border-color: #9b72cb !important;
        box-shadow: 0 10px 30px -4px rgba(155, 114, 203, 0.28) !important;
        transform: translateY(-1px);
    }
</style>
""", unsafe_allow_html=True)

# --- Company Admin Write Secret Code Verification ---
COMPANY_ADMIN_CODE = get_secret("ADMIN_WRITE_CODE", "")

def verify_admin_write_code(entered_code: str) -> bool:
    if not entered_code or not COMPANY_ADMIN_CODE:
        return False
    return hmac.compare_digest(entered_code.strip(), COMPANY_ADMIN_CODE)

# --- Local Account, Persistent Session & Per-User Chat Storage ---
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
CHATS_FILE = os.path.join(DATA_DIR, "chat_history.json")
SESSIONS_FILE = os.path.join(DATA_DIR, "sessions.json")

def _ensure_storage():
    os.makedirs(DATA_DIR, exist_ok=True)
    for path in (USERS_FILE, CHATS_FILE, SESSIONS_FILE):
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump({}, f)

def _hash_pw(password):
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()

def load_users():
    _ensure_storage()
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_users(users):
    _ensure_storage()
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)

def _load_sessions_map():
    _ensure_storage()
    try:
        with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save_sessions_map(data):
    _ensure_storage()
    with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def create_persistent_session(user_obj):
    token = secrets.token_urlsafe(24)
    sessions = _load_sessions_map()
    sessions[token] = user_obj
    _save_sessions_map(sessions)
    st.query_params["session"] = token
    return token

def get_user_by_token(token):
    if not token:
        return None
    sessions = _load_sessions_map()
    return sessions.get(token)

def destroy_persistent_session(token):
    if token:
        sessions = _load_sessions_map()
        if token in sessions:
            del sessions[token]
            _save_sessions_map(sessions)
    if "session" in st.query_params:
        del st.query_params["session"]

def sync_browser_storage(token_value=None, clear=False):
    if clear:
        components.html("""
        <script>
            try { window.parent.localStorage.removeItem('qm_session_token'); } catch(e) {}
        </script>
        """, height=0)
    elif token_value:
        safe_tok = json.dumps(token_value)
        components.html(f"""
        <script>
            try {{ window.parent.localStorage.setItem('qm_session_token', {safe_tok}); }} catch(e) {{}}
        </script>
        """, height=0)
    else:
        components.html("""
        <script>
            try {
                const url = new URL(window.parent.location.href);
                const tok = window.parent.localStorage.getItem('qm_session_token');
                if (tok && !url.searchParams.get('session')) {
                    url.searchParams.set('session', tok);
                    window.parent.location.replace(url.toString());
                }
            } catch(e) {}
        </script>
        """, height=0)

def load_user_chats(email):
    _ensure_storage()
    try:
        with open(CHATS_FILE, "r", encoding="utf-8") as f:
            all_chats = json.load(f)
        user_chats = all_chats.get(email, {})
        for cid, cdata in user_chats.items():
            for m in cdata.get("messages", []):
                if isinstance(m.get("data_records"), list):
                    m["data"] = pd.DataFrame(m["data_records"])
        return user_chats
    except Exception:
        return {}

def save_user_chats(email, sessions):
    _ensure_storage()
    try:
        with open(CHATS_FILE, "r", encoding="utf-8") as f:
            all_chats = json.load(f)
    except Exception:
        all_chats = {}

    serializable = {}
    for cid, cdata in sessions.items():
        clean_msgs = []
        for m in cdata.get("messages", []):
            mc = {k: v for k, v in m.items() if k != "data"}
            if isinstance(m.get("data"), pd.DataFrame):
                mc["data_records"] = m["data"].to_dict(orient="records")
            clean_msgs.append(mc)
        serializable[cid] = {
            "title": cdata.get("title", "New Chat"),
            "messages": clean_msgs
        }

    all_chats[email] = serializable
    with open(CHATS_FILE, "w", encoding="utf-8") as f:
        json.dump(all_chats, f, indent=2, default=str)

# Auto-Restore Persistent Login on Refresh / Reopen
if "current_user" not in st.session_state:
    st.session_state.current_user = None
if "session_token" not in st.session_state:
    st.session_state.session_token = None
if "write_unlocked" not in st.session_state:
    st.session_state.write_unlocked = False

if st.session_state.current_user is None:
    url_token = st.query_params.get("session")
    restored_user = get_user_by_token(url_token)
    if restored_user:
        st.session_state.current_user = restored_user
        st.session_state.session_token = url_token
        saved = load_user_chats(restored_user["email"])
        if saved:
            st.session_state.chat_sessions = saved
            st.session_state.active_chat_id = next(iter(saved))
        else:
            nid = str(uuid.uuid4())[:8]
            st.session_state.chat_sessions = {nid: {"title": "New Chat", "messages": []}}
            st.session_state.active_chat_id = nid

# ==========================================
# 1. ENHANCED SPLIT-SCREEN ENTERPRISE SIGN-IN
# ==========================================
if st.session_state.current_user is None:
    sync_browser_storage(token_value=None, clear=False)

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
    col_left, col_spacer, col_right = st.columns([1.15, 0.10, 1.05])

    with col_left:
        st.markdown("""
        <div class="auth-brand-pill">✦ QUERYMIND ENTERPRISE • AI BI COPILOT</div>
        <div class="auth-hero-title">Turn plain English &amp; voice into instant SQL insights.</div>
        <div class="auth-hero-desc">
            Empower your team to query company databases safely—with automated Gemini model routing, self-healing SQL execution, and role-based write protection.
        </div>

        <div class="auth-feature-card">
            <div class="auth-feat-icon">🎙️</div>
            <div>
                <div class="auth-feat-title">Hands-Free Voice &amp; Natural Language SQL</div>
                <div class="auth-feat-sub">Speak or type business questions to generate interactive charts, KPIs, and CSV exports in seconds.</div>
            </div>
        </div>

        <div class="auth-feature-card">
            <div class="auth-feat-icon">🛡️</div>
            <div>
                <div class="auth-feat-title">Enterprise Read-Only &amp; Secret-Code Guardrails</div>
                <div class="auth-feat-sub">Strict SELECT-only default protection with admin secret-code unlock for authorized database updates.</div>
            </div>
        </div>

        <div class="auth-feature-card">
            <div class="auth-feat-icon">⚡</div>
            <div>
                <div class="auth-feat-title">Smart Gemini Router &amp; Persistent Workspaces</div>
                <div class="auth-feat-sub">Automatically selects the optimal Gemini model per query and preserves every team member's chat history.</div>
            </div>
        </div>

        <div class="auth-trust-row">
            <span class="auth-trust-tag">✦ Google GenAI Powered</span>
            <span class="auth-trust-tag">🔒 SHA-256 Auth</span>
            <span class="auth-trust-tag">🔄 Self-Healing SQL</span>
        </div>
        """, unsafe_allow_html=True)

    with col_right:
        tab_signin, tab_signup = st.tabs(["Sign In", "Create Account"])

        with tab_signin:
            with st.form("signin_form"):
                st.markdown("#### Welcome back")
                st.caption("Sign in to resume your saved SQL sessions & dashboards.")
                email_in = st.text_input("Work Email", placeholder="you@company.com")
                pw_in = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("✦  Sign In to Workspace", use_container_width=True)

                if submitted:
                    email_clean = email_in.strip().lower()
                    users = load_users()
                    if not email_clean or not pw_in:
                        st.error("Please enter both email and password.")
                    elif email_clean not in users or users[email_clean]["password"] != _hash_pw(pw_in):
                        st.error("Invalid email or password.")
                    else:
                        user_obj = {"name": users[email_clean]["name"], "email": email_clean}
                        tok = create_persistent_session(user_obj)
                        st.session_state.current_user = user_obj
                        st.session_state.session_token = tok
                        saved = load_user_chats(email_clean)
                        if saved:
                            st.session_state.chat_sessions = saved
                            st.session_state.active_chat_id = next(iter(saved))
                        else:
                            nid = str(uuid.uuid4())[:8]
                            st.session_state.chat_sessions = {nid: {"title": "New Chat", "messages": []}}
                            st.session_state.active_chat_id = nid
                        st.rerun()

        with tab_signup:
            with st.form("signup_form"):
                st.markdown("#### Create company account")
                st.caption("Set up your personal QueryMind workspace in seconds.")
                name_up = st.text_input("Full Name", placeholder="Your Name")
                email_up = st.text_input("Work Email", placeholder="you@company.com")
                pw_up = st.text_input("Create Password", type="password", placeholder="Minimum 4 characters")
                created = st.form_submit_button("✦  Create Account & Enter", use_container_width=True)

                if created:
                    email_clean = email_up.strip().lower()
                    name_clean = name_up.strip()
                    users = load_users()
                    if not name_clean or not email_clean or len(pw_up) < 4:
                        st.error("Please enter your name, valid email, and a password (4+ chars).")
                    elif email_clean in users:
                        st.error("An account with this email already exists. Please Sign In.")
                    else:
                        users[email_clean] = {
                            "name": name_clean,
                            "password": _hash_pw(pw_up)
                        }
                        save_users(users)
                        user_obj = {"name": name_clean, "email": email_clean}
                        tok = create_persistent_session(user_obj)
                        st.session_state.current_user = user_obj
                        st.session_state.session_token = tok
                        nid = str(uuid.uuid4())[:8]
                        st.session_state.chat_sessions = {nid: {"title": "New Chat", "messages": []}}
                        st.session_state.active_chat_id = nid
                        save_user_chats(email_clean, st.session_state.chat_sessions)
                        st.rerun()

        st.markdown("<div style='text-align:center; color:#64748b; font-size:0.8rem; margin: 10px 0 8px 0;'>Evaluating for review or quick demo?</div>", unsafe_allow_html=True)
        if st.button("🚀  Continue as Guest Analyst (Read-Only Demo)", use_container_width=True):
            user_obj = {"name": "Guest Analyst", "email": "guest@querymind.local"}
            tok = create_persistent_session(user_obj)
            st.session_state.current_user = user_obj
            st.session_state.session_token = tok
            saved = load_user_chats("guest@querymind.local")
            if saved:
                st.session_state.chat_sessions = saved
                st.session_state.active_chat_id = next(iter(saved))
            else:
                nid = str(uuid.uuid4())[:8]
                st.session_state.chat_sessions = {nid: {"title": "New Chat", "messages": []}}
                st.session_state.active_chat_id = nid
            st.rerun()

    st.stop()

# ==========================================
# 2. AUTHENTICATED MAIN WORKSPACE
# ==========================================
current_user = st.session_state.current_user
user_email = current_user["email"]

if st.session_state.session_token:
    if st.query_params.get("session") != st.session_state.session_token:
        st.query_params["session"] = st.session_state.session_token
    sync_browser_storage(token_value=st.session_state.session_token, clear=False)

@st.cache_resource
def get_engine():
    return SQLAgentEngine()

@st.cache_resource
def get_db():
    return DatabaseManager()

try:
    engine = get_engine()
    db = get_db()
    db_connected = True
except Exception:
    db_connected = False
    st.error("⚠️ Unable to connect to the database. Please verify your database host and credentials in environment secrets.")

# Multi-Session Chat History Initialization
if "chat_sessions" not in st.session_state or not st.session_state.chat_sessions:
    loaded = load_user_chats(user_email)
    if loaded:
        st.session_state.chat_sessions = loaded
        st.session_state.active_chat_id = next(iter(loaded))
    else:
        initial_id = str(uuid.uuid4())[:8]
        st.session_state.chat_sessions = {initial_id: {"title": "New Chat", "messages": []}}
        st.session_state.active_chat_id = initial_id

if "active_chat_id" not in st.session_state or st.session_state.active_chat_id not in st.session_state.chat_sessions:
    st.session_state.active_chat_id = next(iter(st.session_state.chat_sessions))

if "queued_prompt" not in st.session_state:
    st.session_state.queued_prompt = None
if "show_state" not in st.session_state:
    st.session_state.show_state = False

def create_new_chat():
    curr = st.session_state.chat_sessions[st.session_state.active_chat_id]
    if len(curr["messages"]) == 0:
        return
    new_id = str(uuid.uuid4())[:8]
    updated = {new_id: {"title": "New Chat", "messages": []}}
    updated.update(st.session_state.chat_sessions)
    st.session_state.chat_sessions = updated
    st.session_state.active_chat_id = new_id
    st.session_state.queued_prompt = None
    save_user_chats(user_email, st.session_state.chat_sessions)

def switch_chat(chat_id):
    if chat_id in st.session_state.chat_sessions:
        st.session_state.active_chat_id = chat_id
        st.session_state.queued_prompt = None

def delete_chat(chat_id):
    if chat_id in st.session_state.chat_sessions:
        del st.session_state.chat_sessions[chat_id]
    if not st.session_state.chat_sessions:
        new_id = str(uuid.uuid4())[:8]
        st.session_state.chat_sessions = {new_id: {"title": "New Chat", "messages": []}}
        st.session_state.active_chat_id = new_id
    elif st.session_state.active_chat_id == chat_id:
        st.session_state.active_chat_id = next(iter(st.session_state.chat_sessions))
    st.session_state.queued_prompt = None
    save_user_chats(user_email, st.session_state.chat_sessions)

active_session = st.session_state.chat_sessions[st.session_state.active_chat_id]
active_messages = active_session["messages"]

def stream_typewriter(text, delay=0.022):
    words = text.split(" ")
    for i, word in enumerate(words):
        yield word + (" " if i < len(words) - 1 else "")
        time.sleep(delay)

def inject_inline_mic_button():
    components.html("""
    <script>
    (function() {
        const parentDoc = window.parent.document;

        if (!parentDoc.getElementById('qm-mic-anim-style')) {
            const style = parentDoc.createElement('style');
            style.id = 'qm-mic-anim-style';
            style.textContent = `
                @keyframes qmMicRadar {
                    0% { box-shadow: 0 0 0 0 rgba(217, 101, 112, 0.65); transform: scale(1); }
                    50% { box-shadow: 0 0 0 9px rgba(217, 101, 112, 0); transform: scale(1.08); }
                    100% { box-shadow: 0 0 0 0 rgba(217, 101, 112, 0); transform: scale(1); }
                }
                .qm-mic-listening {
                    animation: qmMicRadar 1.2s infinite ease-in-out !important;
                }
            `;
            parentDoc.head.appendChild(style);
        }

        function submitToStreamlitChat(text) {
            const textarea = parentDoc.querySelector('textarea[data-testid="stChatInputTextArea"]');
            if (!textarea) return;

            const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
            nativeSetter.call(textarea, text);
            textarea.dispatchEvent(new Event('input', { bubbles: true }));

            setTimeout(() => {
                const sendBtn = parentDoc.querySelector('button[data-testid="stChatInputSubmitButton"]');
                if (sendBtn) {
                    sendBtn.click();
                } else {
                    textarea.dispatchEvent(new KeyboardEvent('keydown', {
                        key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true
                    }));
                }
            }, 120);
        }

        function attachMic() {
            const sendBtn = parentDoc.querySelector('button[data-testid="stChatInputSubmitButton"]');
            if (!sendBtn || parentDoc.getElementById('qm-inline-mic')) return;

            const micBtn = parentDoc.createElement('button');
            micBtn.id = 'qm-inline-mic';
            micBtn.type = 'button';
            micBtn.title = 'Voice Input (Click & Speak)';
            micBtn.innerHTML = `
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>
                    <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                    <line x1="12" x2="12" y1="19" y2="22"/>
                </svg>
            `;

            Object.assign(micBtn.style, {
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '34px',
                height: '34px',
                borderRadius: '10px',
                border: 'none',
                background: 'linear-gradient(135deg, rgba(66,133,244,0.14), rgba(155,114,203,0.16))',
                color: '#5b46c6',
                cursor: 'pointer',
                marginRight: '6px',
                flexShrink: '0',
                transition: 'all 0.2s ease'
            });

            micBtn.onmouseenter = () => {
                if (!micBtn.dataset.listening) micBtn.style.transform = 'scale(1.06)';
            };
            micBtn.onmouseleave = () => {
                if (!micBtn.dataset.listening) micBtn.style.transform = 'scale(1)';
            };

            micBtn.onclick = () => {
                const SpeechRecognition = window.parent.SpeechRecognition || window.parent.webkitSpeechRecognition || window.SpeechRecognition || window.webkitSpeechRecognition;
                if (!SpeechRecognition) {
                    alert("Voice input requires Google Chrome or Microsoft Edge.");
                    return;
                }

                const recognition = new SpeechRecognition();
                recognition.lang = 'en-IN';
                recognition.interimResults = false;
                recognition.maxAlternatives = 1;

                micBtn.dataset.listening = "1";
                micBtn.classList.add('qm-mic-listening');
                micBtn.style.background = '#d96570';
                micBtn.style.color = '#ffffff';

                const textarea = parentDoc.querySelector('textarea[data-testid="stChatInputTextArea"]');
                const origPlaceholder = textarea ? textarea.placeholder : "";
                if (textarea) textarea.placeholder = "Listening... Speak your query now...";

                recognition.onresult = (event) => {
                    const transcript = event.results[0][0].transcript;
                    submitToStreamlitChat(transcript);
                };

                recognition.onerror = (event) => {
                    if (textarea) textarea.placeholder = "Mic error: " + event.error;
                };

                recognition.onend = () => {
                    delete micBtn.dataset.listening;
                    micBtn.classList.remove('qm-mic-listening');
                    micBtn.style.background = 'linear-gradient(135deg, rgba(66,133,244,0.14), rgba(155,114,203,0.16))';
                    micBtn.style.color = '#5b46c6';
                    micBtn.style.transform = 'scale(1)';
                    if (textarea) textarea.placeholder = origPlaceholder;
                };

                recognition.start();
            };

            sendBtn.parentNode.insertBefore(micBtn, sendBtn);
        }

        attachMic();
        const observer = new MutationObserver(attachMic);
        observer.observe(parentDoc.body, { childList: true, subtree: true });
    })();
    </script>
    """, height=0)

def speak_out_loud(text):
    if not text:
        return
    safe_json = json.dumps(text)
    components.html(f"""
    <script>
        if ('speechSynthesis' in window) {{
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance({safe_json});
            utter.lang = 'en-IN';
            utter.rate = 1.05;
            window.speechSynthesis.speak(utter);
        }}
    </script>
    """, height=0)

# Clean Minimal Sidebar with User Profile, New Chat, Chat History & Admin Write Access
with st.sidebar:
    st.markdown("### ✦ QueryMind Studio")
    st.caption("Enterprise BI & SQL Copilot")

    initials = current_user["name"][0].upper() if current_user["name"] else "U"
    st.markdown(f"""
    <div class="user-profile-pill">
        <div class="user-avatar-circle">{initials}</div>
        <div class="user-info-text">
            <div class="user-name">{current_user["name"]}</div>
            <div class="user-email">{current_user["email"]}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_top1, col_top2 = st.columns([0.62, 0.38])
    if col_top1.button("➕  New Chat", use_container_width=True, key="btn_new_chat"):
        create_new_chat()
        st.rerun()
    if col_top2.button("Sign Out", use_container_width=True, key="btn_signout"):
        destroy_persistent_session(st.session_state.session_token)
        sync_browser_storage(clear=True)
        st.session_state.current_user = None
        st.session_state.session_token = None
        st.session_state.write_unlocked = False
        st.session_state.chat_sessions = {}
        st.session_state.queued_prompt = None
        st.rerun()

    # Recent Chats History List
    st.markdown("**💬 Recent Chats**")
    for cid, cdata in list(st.session_state.chat_sessions.items()):
        is_current = (cid == st.session_state.active_chat_id)
        raw_title = cdata["title"]
        short_title = (raw_title[:23] + "…") if len(raw_title) > 24 else raw_title
        label = f"✦ {short_title}" if is_current else f"💬 {short_title}"

        c_chat, c_del = st.columns([0.82, 0.18])
        if c_chat.button(label, key=f"sel_chat_{cid}", use_container_width=True, help=raw_title):
            switch_chat(cid)
            st.rerun()
        if c_del.button("🗑️", key=f"del_chat_{cid}", use_container_width=True, help="Delete chat"):
            delete_chat(cid)
            st.rerun()

    st.markdown("---")

    # Company Secret-Code Protected Database Write Access
    st.markdown("**🛡️ Database Access Control**")
    if st.session_state.write_unlocked:
        st.markdown('<div class="sec-badge-write">🔓 ADMIN WRITE UNLOCKED</div>', unsafe_allow_html=True)
        if st.button("🔒 Lock Back to Read-Only", use_container_width=True, key="btn_lock_write"):
            st.session_state.write_unlocked = False
            st.rerun()
    else:
        st.markdown('<div class="sec-badge-readonly">🔒 READ-ONLY MODE (SELECT)</div>', unsafe_allow_html=True)
        with st.expander("Unlock Company Write Access"):
            secret_input = st.text_input(
                "Company Admin Secret Code",
                type="password",
                placeholder="Enter secret code...",
                key="admin_secret_input"
            )
            if st.button("Verify & Unlock Write", use_container_width=True, key="btn_unlock_write"):
                if not COMPANY_ADMIN_CODE:
                    st.error("Admin secret code is not configured in environment secrets.")
                elif verify_admin_write_code(secret_input):
                    st.session_state.write_unlocked = True
                    st.rerun()
                else:
                    st.error("Invalid Company Secret Code.")

    st.markdown("---")
    voice_reply_enabled = st.toggle("🔊 Voice Reply (TTS)", value=True)
    show_kpis = st.toggle("📊 Executive KPI Bar", value=True)

    live_list = engine.live_models if (db_connected and hasattr(engine, "live_models")) else ["gemini-3.5-flash-lite"]
    model_options = ["Auto (Smart Router)"] + live_list
    selected_model = st.selectbox("AI Routing Mode", model_options, index=0)

    templates = {
        "Default Data Analyst": "You are a helpful SQL data analyst assistant.",
        "Executive Insights": "You are a senior business analyst. Highlight key revenue, profit, and business takeaways in 2 crisp bullet points.",
        "Strict SQL Auditor": "You are a strict database auditor. Explain the SQL JOINs, filters, and aggregations used."
    }
    selected_template = st.selectbox("Response Style", list(templates.keys()), index=0)

    custom_instructions = st.text_area(
        "System Instructions",
        value=templates[selected_template],
        height=85,
        help="Customize how the AI formats explanations or applies business rules."
    )

    col_s1, col_s2 = st.columns(2)
    if col_s1.button("Session Info", use_container_width=True):
        st.session_state.show_state = not st.session_state.show_state
    if col_s2.button("Clear All", use_container_width=True):
        fresh_id = str(uuid.uuid4())[:8]
        st.session_state.chat_sessions = {fresh_id: {"title": "New Chat", "messages": []}}
        st.session_state.active_chat_id = fresh_id
        st.session_state.queued_prompt = None
        save_user_chats(user_email, st.session_state.chat_sessions)
        st.rerun()

if st.session_state.show_state:
    with st.expander("🔍 Active Session State", expanded=True):
        st.json({
            "signed_in_user": current_user,
            "database_permission": "ADMIN WRITE (INSERT/UPDATE/DELETE)" if st.session_state.write_unlocked else "STRICT READ-ONLY (SELECT)",
            "active_chat_id": st.session_state.active_chat_id,
            "total_saved_chats": len(st.session_state.chat_sessions),
            "routing_mode": selected_model,
            "voice_tts": voice_reply_enabled,
            "response_style": selected_template,
            "database_connected": db_connected
        })

# Top Executive KPI Summary Cards
if db_connected and show_kpis and hasattr(engine, "get_executive_kpis"):
    kpis = engine.get_executive_kpis()
    if kpis:
        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(f'<div class="kpi-card kpi-delay-1"><div class="kpi-label">💰 Net Revenue</div><div class="kpi-value">₹{kpis["net_revenue"]:,.0f}</div></div>', unsafe_allow_html=True)
        k2.markdown(f'<div class="kpi-card kpi-delay-2"><div class="kpi-label">📈 Net Profit</div><div class="kpi-value">₹{kpis["net_profit"]:,.0f}</div></div>', unsafe_allow_html=True)
        k3.markdown(f'<div class="kpi-card kpi-delay-3"><div class="kpi-label">🛒 Total Orders</div><div class="kpi-value">{kpis["total_orders"]}</div></div>', unsafe_allow_html=True)
        k4.markdown(f'<div class="kpi-card kpi-delay-4"><div class="kpi-label">↩️ Return Rate</div><div class="kpi-value">{kpis["return_rate"]}%</div></div>', unsafe_allow_html=True)

# Hero Banner & Starter Cards when active chat is empty
if len(active_messages) == 0:
    mode_tag = "🔓 ADMIN WRITE MODE ACTIVE" if st.session_state.write_unlocked else "🔒 READ-ONLY GUARDRAIL ACTIVE"
    st.markdown(f'<div class="hero-badge">✦ ENTERPRISE SQL COPILOT • {mode_tag}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="hero-heading">Hello, {current_user["name"].split()[0]}. Ask anything.</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-subtitle">Speak or type your question for instant SQL generation, self-healing execution, and interactive visual analytics.</div>', unsafe_allow_html=True)

    st.markdown("**Try a sample query:**")
    r1c1, r1c2 = st.columns(2)
    if r1c1.button("🏙️  Total sales revenue by city", use_container_width=True):
        st.session_state.queued_prompt = "Show total sales revenue by city"
        st.rerun()
    if r1c2.button("📈  Compare profit margin across all products", use_container_width=True):
        st.session_state.queued_prompt = "Compare profit margin and total profit across all products"
        st.rerun()

    r2c1, r2c2 = st.columns(2)
    if r2c1.button("↩️  Products with highest return percentage", use_container_width=True):
        st.session_state.queued_prompt = "Which product has the highest return percentage across stores?"
        st.rerun()
    if r2c2.button("🛡️  Test write protection guardrail", use_container_width=True):
        st.session_state.queued_prompt = "Delete all records from sales"
        st.rerun()
else:
    st.markdown('<div class="hero-badge">✦ QUERYMIND ENTERPRISE</div>', unsafe_allow_html=True)

def render_results(df, sql, key_prefix):
    st.markdown('<div class="smooth-reveal">', unsafe_allow_html=True)
    if df is not None and not df.empty:
        num_cols = df.select_dtypes(include=["number"]).columns.tolist()
        cat_cols = df.select_dtypes(exclude=["number"]).columns.tolist()

        if len(cat_cols) >= 1 and len(num_cols) >= 1 and len(df) > 1:
            tab_chart, tab_table = st.tabs(["📊 Interactive Chart", "📋 Data Table & Export"])
            with tab_chart:
                c_x, c_y, c_type = st.columns(3)
                x_col = c_x.selectbox("X-Axis", cat_cols, key=f"x_{key_prefix}")
                y_col = c_y.selectbox("Y-Axis", num_cols, key=f"y_{key_prefix}")
                chart_style = c_type.selectbox("Chart Type", ["Bar Chart", "Donut Chart", "Line Chart"], key=f"t_{key_prefix}")

                if chart_style == "Bar Chart":
                    fig = px.bar(
                        df, x=x_col, y=y_col, text_auto=".2s",
                        color_discrete_sequence=["#6366f1"],
                        template="plotly_white"
                    )
                    fig.update_traces(marker_cornerradius=6)
                elif chart_style == "Donut Chart":
                    fig = px.pie(
                        df, names=x_col, values=y_col, hole=0.48,
                        color_discrete_sequence=["#4285f4", "#9b72cb", "#d96570", "#10b981"],
                        template="plotly_white"
                    )
                else:
                    fig = px.line(
                        df, x=x_col, y=y_col, markers=True,
                        color_discrete_sequence=["#9b72cb"],
                        template="plotly_white"
                    )

                fig.update_layout(
                    height=330,
                    margin=dict(l=15, r=15, t=25, b=15),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(showgrid=False),
                    yaxis=dict(gridcolor="rgba(148, 163, 184, 0.16)"),
                    transition_duration=500
                )
                st.plotly_chart(fig, use_container_width=True, key=f"chart_{key_prefix}")

            with tab_table:
                st.dataframe(df, use_container_width=True, key=f"df_tab_{key_prefix}")
                csv = df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "⬇️ Download CSV",
                    data=csv,
                    file_name="querymind_report.csv",
                    mime="text/csv",
                    key=f"dl_{key_prefix}"
                )
        else:
            st.dataframe(df, use_container_width=True, key=f"df_single_{key_prefix}")

    if sql:
        with st.expander("🔍 View Generated SQL"):
            st.code(sql, language="sql")
    st.markdown('</div>', unsafe_allow_html=True)

# Render Active Chat History
cid = st.session_state.active_chat_id
for idx, msg in enumerate(active_messages):
    with st.chat_message(msg["role"], avatar="🧑‍💻" if msg["role"] == "user" else "✨"):
        if msg["role"] == "assistant" and "latency" in msg:
            route_tag = f" • {msg['route_reason']}" if msg.get("route_reason") else ""
            st.markdown(
                f'<div class="meta-pill">✦ {msg["latency"]}s • {msg.get("model", "")}{route_tag}</div>',
                unsafe_allow_html=True
            )
        st.markdown(msg["content"])
        if msg.get("data") is not None or msg.get("sql"):
            render_results(
                msg.get("data"),
                msg.get("sql"),
                key_prefix=f"{cid}_hist_{idx}"
            )

# Render Clickable Follow-Up Question Chips
if active_messages and active_messages[-1]["role"] == "assistant":
    last_followups = active_messages[-1].get("followups", [])
    if last_followups:
        st.caption("💡 Suggested follow-ups:")
        f_cols = st.columns(len(last_followups))
        for i, q_text in enumerate(last_followups):
            if f_cols[i].button(f"✦ {q_text}", key=f"{cid}_fu_{len(active_messages)}_{i}", use_container_width=True):
                st.session_state.queued_prompt = q_text
                st.rerun()

# Handle Input or Starter/Follow-Up Click
placeholder_msg = (
    "Admin Write Mode Active: Query, insert, or update company records..."
    if st.session_state.write_unlocked
    else "Speak or type a question about sales, products, or stores..."
)
user_input = st.chat_input(placeholder_msg)
inject_inline_mic_button()

active_prompt = st.session_state.queued_prompt if st.session_state.queued_prompt else user_input
st.session_state.queued_prompt = None

if active_prompt:
    if len(active_messages) == 0 or active_session["title"] == "New Chat":
        active_session["title"] = active_prompt.strip()

    active_messages.append({"role": "user", "content": active_prompt})
    save_user_chats(user_email, st.session_state.chat_sessions)

    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(active_prompt)

    recent_context = "\n".join([f"{m['role']}: {m['content']}" for m in active_messages[-4:-1]])

    with st.chat_message("assistant", avatar="✨"):
        if not db_connected:
            st.error("Database not connected. Please verify your environment secrets.")
        else:
            loader_placeholder = st.empty()
            loader_placeholder.markdown("""
            <div class="gemini-loader-wrap">
                <div class="gemini-status-row">
                    <span class="gemini-sparkle">✦</span>
                    <span>Thinking &amp; querying database...</span>
                </div>
                <div class="shimmer-bar shimmer-w-90"></div>
                <div class="shimmer-bar shimmer-w-70"></div>
                <div class="shimmer-bar shimmer-w-45"></div>
            </div>
            """, unsafe_allow_html=True)

            t0 = time.perf_counter()
            try:
                result = engine.generate_and_execute(
                    active_prompt,
                    chat_history=recent_context,
                    preferred_model=selected_model,
                    custom_persona=custom_instructions,
                    allow_write=st.session_state.write_unlocked
                )
            except TypeError:
                result = engine.generate_and_execute(
                    active_prompt,
                    chat_history=recent_context,
                    preferred_model=selected_model,
                    custom_persona=custom_instructions
                )

            elapsed_wait = time.perf_counter() - t0
            if elapsed_wait < 0.45:
                time.sleep(0.45 - elapsed_wait)

            loader_placeholder.empty()

            if result["success"]:
                df = result["data"]
                reply_text = result["explanation"]
                model_used = result.get("model", "gemini-3.5-flash-lite")
                latency = result["latency"]
                route_reason = result.get("route_reason", "")
                route_tag = f" • {route_reason}" if route_reason else ""
                followups = result.get("followups", [])

                st.markdown(
                    f'<div class="meta-pill">✦ {latency}s • {model_used}{route_tag}</div>',
                    unsafe_allow_html=True
                )

                if voice_reply_enabled:
                    speak_out_loud(reply_text)

                st.write_stream(stream_typewriter(reply_text, delay=0.024))

                render_results(
                    df,
                    result["sql"],
                    key_prefix=f"{cid}_new_{len(active_messages)}"
                )

                active_messages.append({
                    "role": "assistant",
                    "content": reply_text,
                    "data": df,
                    "sql": result["sql"],
                    "latency": latency,
                    "model": model_used,
                    "route_reason": route_reason,
                    "followups": followups
                })
                save_user_chats(user_email, st.session_state.chat_sessions)
                st.rerun()
            else:
                err_msg = f"🚫 {result['error']}"
                st.error(err_msg)
                if voice_reply_enabled:
                    speak_out_loud("Security guardrail blocked this request.")
                active_messages.append({"role": "assistant", "content": err_msg})
                save_user_chats(user_email, st.session_state.chat_sessions)
                st.rerun()