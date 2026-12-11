import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import urllib.parse
import json
import gc
import html
import io
import re
import hashlib
from datetime import datetime, timezone, timedelta

# --- IST TIMEZONE HELPER ---
IST = timezone(timedelta(hours=5, minutes=30))

def ist_now(fmt="%Y-%m-%d %H:%M"):
    return datetime.now(IST).strftime(fmt)

# --- FULL PAGE WIDE CONFIG ---
st.set_page_config(
    page_title="JMMMSY Payment Status Portal | चतरा",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- HIGH-TECH, COLOURFUL & CLEAN GOVERNMENT PORTAL CSS ---
st.markdown("""
<style>
#MainMenu { visibility: hidden !important; }
footer { visibility: hidden !important; }
header[data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"] { display: none !important; }
[data-testid="stDecoration"] { display: none !important; }

@keyframes gradientBG {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
@keyframes pulseDot {
    0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(74, 222, 128, 0.8); }
    70% { transform: scale(1.1); box-shadow: 0 0 0 10px rgba(74, 222, 128, 0); }
    100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(74, 222, 128, 0); }
}
@keyframes floatIcon {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-5px); }
}
@keyframes sadSway {
    0%, 100% { transform: rotate(-6deg) scale(1); }
    50% { transform: rotate(6deg) scale(1.08); }
}
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}

.stApp {
    background: radial-gradient(circle at top left, #DCFCE7 0%, #F0FDF4 35%, #EFF6FF 70%, #FFFFFF 100%);
}
.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1220px !important;
}

.hero-banner {
    background: linear-gradient(-45deg, #064E3B, #059669, #0D9488, #0284C7);
    background-size: 300% 300%;
    animation: gradientBG 10s ease infinite;
    padding: 24px 24px;
    border-radius: 22px;
    color: white;
    text-align: center;
    box-shadow: 0 14px 34px rgba(5, 150, 105, 0.28);
    margin-bottom: 16px;
    border: 1px solid rgba(255,255,255,0.25);
}
.live-pill {
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(255, 255, 255, 0.18); backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.35);
    padding: 5px 15px; border-radius: 30px; font-size: 0.82rem; font-weight: 700;
    letter-spacing: 0.5px; margin-bottom: 8px;
}
.live-dot {
    width: 9px; height: 9px; background-color: #4ADE80; border-radius: 50%;
    display: inline-block; animation: pulseDot 1.8s infinite;
}
.hero-banner h1 { color: #FFFFFF !important; font-size: 1.9rem; margin: 4px 0 6px 0; font-weight: 900; text-shadow: 0 2px 10px rgba(0,0,0,0.18); }
.hero-banner p { color: #E0F2FE !important; font-size: 1rem; margin: 0; font-weight: 500; }

.login-header-card {
    background: rgba(255, 255, 255, 0.94); border: 1.5px solid #A7F3D0; border-radius: 20px;
    padding: 22px 24px 14px 24px; text-align: center;
    box-shadow: 0 12px 30px rgba(6, 95, 70, 0.12); margin-bottom: 12px;
}
.login-badge { display: inline-block; background: #DCFCE7; color: #065F46; padding: 5px 14px; border-radius: 20px; font-weight: 800; font-size: 0.82rem; margin-bottom: 6px; }
.login-title { font-size: 1.45rem; font-weight: 900; color: #0F172A; margin: 4px 0; }
.login-sub { font-size: 0.9rem; color: #475569; font-weight: 600; margin: 0; }

.user-bar {
    background: rgba(255, 255, 255, 0.92); border: 1px solid #A7F3D0; border-left: 5px solid #059669;
    border-radius: 14px; padding: 10px 16px; display: flex; align-items: center; flex-wrap: wrap;
    gap: 10px; box-shadow: 0 4px 12px rgba(5, 150, 105, 0.08); margin-bottom: 14px;
}
.role-chip-admin { background: linear-gradient(90deg, #B91C1C, #DC2626); color: #FFFFFF; padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 800; }
.role-chip-dist { background: linear-gradient(90deg, #047857, #0284C7); color: #FFFFFF; padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 800; }
.role-chip-blk { background: linear-gradient(90deg, #7C3AED, #2563EB); color: #FFFFFF; padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 800; }
.user-bar-text { font-size: 0.9rem; color: #0F172A; font-weight: 700; }

.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 18px; }
.kpi-card {
    background: rgba(255, 255, 255, 0.9); backdrop-filter: blur(10px); border-radius: 16px;
    padding: 14px 18px; display: flex; align-items: center; gap: 14px;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06); border: 1px solid #D1FAE5;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.kpi-card:hover { transform: translateY(-3px); box-shadow: 0 10px 24px rgba(5, 150, 105, 0.14); }
.kpi-icon { font-size: 1.7rem; width: 48px; height: 48px; display: flex; align-items: center; justify-content: center; border-radius: 12px; animation: floatIcon 3s ease-in-out infinite; }
.kpi-icon-green { background: #DCFCE7; }
.kpi-icon-blue { background: #DBEAFE; }
.kpi-icon-purple { background: #F3E8FF; }
.kpi-label { font-size: 0.78rem; color: #64748B; font-weight: 700; text-transform: uppercase; }
.kpi-val { font-size: 1.25rem; color: #0F172A; font-weight: 900; }

.stTabs [data-baseweb="tab-list"] { gap: 10px; background: rgba(209, 250, 229, 0.85); padding: 8px; border-radius: 14px; border: 1px solid #A7F3D0; flex-wrap: wrap; }
.stTabs [data-baseweb="tab"] { border-radius: 10px !important; font-weight: 800 !important; color: #065F46 !important; padding: 10px 20px !important; height: auto !important; white-space: nowrap !important; overflow: visible !important; min-width: max-content !important; }
.stTabs [data-baseweb="tab"] p { font-size: 0.96rem !important; font-weight: 800 !important; margin: 0 !important; }
.stTabs [aria-selected="true"] { background: linear-gradient(90deg, #059669, #0D9488) !important; color: #FFFFFF !important; box-shadow: 0 4px 12px rgba(5, 150, 105, 0.3) !important; }
.stTabs [aria-selected="true"] p { color: #FFFFFF !important; }
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

[data-testid="stFormSubmitButton"] button,
.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #059669, #10B981, #0D9488) !important;
    color: #FFFFFF !important; border: none !important; border-radius: 12px !important;
    font-weight: 800 !important; font-size: 1.02rem !important; padding: 0.7rem 1.4rem !important;
    box-shadow: 0 6px 18px rgba(16, 185, 129, 0.38) !important; transition: all 0.2s ease !important;
}
[data-testid="stFormSubmitButton"] button:hover,
.stButton > button[kind="primary"]:hover { transform: translateY(-2px); box-shadow: 0 10px 24px rgba(16, 185, 129, 0.5) !important; }

.history-strip { background: #FFFFFF; border: 1px solid #A7F3D0; border-radius: 14px; padding: 12px 18px; margin-bottom: 16px; display: flex; align-items: center; flex-wrap: wrap; gap: 10px; box-shadow: 0 4px 12px rgba(5, 150, 105, 0.08); }
.history-title { font-size: 0.88rem; font-weight: 800; color: #065F46; margin-right: 6px; }
.hist-pill-ok { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; padding: 5px 12px; border-radius: 20px; font-weight: 800; font-size: 0.84rem; }
.hist-pill-warn { background: #FEF3C7; color: #92400E; border: 1px solid #FCD34D; padding: 5px 12px; border-radius: 20px; font-weight: 800; font-size: 0.84rem; }
.hist-pill-err { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; padding: 5px 12px; border-radius: 20px; font-weight: 800; font-size: 0.84rem; }

.notfound-card { background: linear-gradient(135deg, #FFFBEB 0%, #FEF2F2 100%); border: 1.5px solid #FCD34D; border-radius: 18px; padding: 22px 24px; margin-top: 10px; margin-bottom: 12px; box-shadow: 0 8px 20px rgba(217, 119, 6, 0.1); }
.notfound-title { font-size: 1.15rem; font-weight: 900; color: #92400E; margin-bottom: 10px; }
.notfound-list { margin: 0; padding-left: 20px; color: #475569; font-size: 0.94rem; font-weight: 600; line-height: 1.75; }

.metric-box { background: #FFFFFF; border-left: 5px solid #10B981; padding: 14px 18px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.06); margin-bottom: 14px; }

.popup-success-box { background: linear-gradient(135deg, #ECFDF5 0%, #D1FAE5 100%); border: 2px solid #10B981; border-radius: 18px; padding: 22px 20px; text-align: center; box-shadow: 0 10px 28px rgba(16, 185, 129, 0.22); }
.popup-balloon-row { font-size: 2.3rem; letter-spacing: 6px; animation: floatIcon 2s ease-in-out infinite; margin-bottom: 6px; }
.popup-sad-box { background: linear-gradient(135deg, #FEF2F2 0%, #FEE2E2 100%); border: 2px solid #EF4444; border-radius: 18px; padding: 22px 20px; text-align: center; box-shadow: 0 10px 28px rgba(239, 68, 68, 0.2); }
.popup-warn-box { background: linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 100%); border: 2px solid #F59E0B; border-radius: 18px; padding: 22px 20px; text-align: center; box-shadow: 0 10px 28px rgba(245, 158, 11, 0.2); }
.popup-sad-emoji { font-size: 3.6rem; display: inline-block; animation: sadSway 2.2s ease-in-out infinite; margin-bottom: 6px; }
.popup-title-succ { font-size: 1.45rem; font-weight: 900; color: #065F46; margin: 4px 0; }
.popup-title-err { font-size: 1.4rem; font-weight: 900; color: #991B1B; margin: 4px 0; }
.popup-title-warn { font-size: 1.4rem; font-weight: 900; color: #92400E; margin: 4px 0; }
.popup-name { font-size: 1.25rem; font-weight: 800; color: #0F172A; margin: 8px 0; }
.popup-chip { display: inline-block; background: #FFFFFF; padding: 6px 14px; border-radius: 20px; font-weight: 800; font-size: 0.92rem; color: #0F172A; margin: 4px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); }

.result-card { background: rgba(255, 255, 255, 0.96); border-radius: 20px; overflow: hidden; box-shadow: 0 14px 35px rgba(6, 95, 70, 0.14); border: 1px solid #A7F3D0; margin-bottom: 16px; animation: fadeInUp 0.4s ease-out; }
.card-header-success { background: linear-gradient(90deg, #047857, #10B981, #0D9488); color: white; padding: 15px 22px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
.card-header-warn { background: linear-gradient(90deg, #B45309, #F59E0B); color: white; padding: 15px 22px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
.card-header-error { background: linear-gradient(90deg, #B91C1C, #EF4444); color: white; padding: 15px 22px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
.status-pill { background: rgba(255,255,255,0.22); backdrop-filter: blur(6px); border: 1px solid rgba(255,255,255,0.6); padding: 6px 16px; border-radius: 25px; font-weight: 800; font-size: 0.92rem; }
.ben-strip { background: linear-gradient(90deg, #ECFDF5, #EFF6FF, #FAF5FF); padding: 18px 22px; border-bottom: 1px dashed #CBD5E1; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
.ben-name-title { font-size: 0.8rem; color: #059669; font-weight: 800; text-transform: uppercase; letter-spacing: 0.6px; }
.ben-name-val { font-size: 1.5rem; color: #0F172A; font-weight: 900; margin-top: 2px; }

.amount-badge-success { background: linear-gradient(135deg, #059669, #0D9488); color: #FFFFFF; padding: 10px 22px; border-radius: 14px; font-size: 1.35rem; font-weight: 900; box-shadow: 0 6px 14px rgba(5, 150, 105, 0.3); }
.amount-badge-warn { background: linear-gradient(135deg, #D97706, #F59E0B); color: #FFFFFF; padding: 10px 22px; border-radius: 14px; font-size: 1.35rem; font-weight: 900; box-shadow: 0 6px 14px rgba(217, 119, 6, 0.3); }
.amount-badge-error { background: linear-gradient(135deg, #DC2626, #EF4444); color: #FFFFFF; padding: 10px 22px; border-radius: 14px; font-size: 1.35rem; font-weight: 900; box-shadow: 0 6px 14px rgba(220, 38, 38, 0.3); }

.info-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; padding: 20px 22px; }
.info-item-green { background: #F0FDF4; border: 1px solid #BBF7D0; border-left: 5px solid #16A34A; border-radius: 12px; padding: 12px 15px; }
.info-item-blue { background: #EFF6FF; border: 1px solid #BFDBFE; border-left: 5px solid #2563EB; border-radius: 12px; padding: 12px 15px; }
.info-item-purple { background: #FAF5FF; border: 1px solid #E9D5FF; border-left: 5px solid #9333EA; border-radius: 12px; padding: 12px 15px; }
.info-item-amber { background: #FFFBEB; border: 1px solid #FDE68A; border-left: 5px solid #D97706; border-radius: 12px; padding: 12px 15px; }
.info-label { font-size: 0.78rem; color: #475569; font-weight: 700; margin-bottom: 4px; }
.info-value { font-size: 1.02rem; color: #0F172A; font-weight: 800; word-break: break-word; }

.solution-box { margin: 0 22px 20px 22px; padding: 14px 18px; border-radius: 14px; background: #ECFDF5; border: 1px solid #6EE7B7; color: #065F46; font-size: 0.96rem; font-weight: 700; }
.solution-box-warn { margin: 0 22px 20px 22px; padding: 14px 18px; border-radius: 14px; background: #FFFBEB; border: 1px solid #FCD34D; color: #92400E; font-size: 0.96rem; font-weight: 700; }
.solution-box-error { margin: 0 22px 20px 22px; padding: 14px 18px; border-radius: 14px; background: #FEF2F2; border: 1px solid #FCA5A5; color: #991B1B; font-size: 0.96rem; font-weight: 700; }
.footer-bar { text-align: center; margin-top: 32px; padding: 14px; border-top: 1px dashed #CBD5E1; color: #64748B; font-size: 0.85rem; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# --- CREDENTIALS & WHATSAPP ESCALATION NUMBER ---
AUTH_SALT = st.secrets.get("AUTH_SALT", "jmmmsy_chatra_secure_2026")
SUPER_ADMIN_ID = str(st.secrets.get("SUPER_ADMIN_ID", "Admin")).strip()
SUPER_ADMIN_PWD = str(st.secrets.get("SUPER_ADMIN_PASSWORD", "Admin@3089"))
DISTRICT_LOGIN_MOBILE = re.sub(r"\D", "", str(st.secrets.get("DISTRICT_MOBILE", "8521413089")))
DISTRICT_LOGIN_PWD = str(st.secrets.get("DISTRICT_PASSWORD", "Rahul@1995"))
DISTRICT_WHATSAPP_NO = f"91{DISTRICT_LOGIN_MOBILE}" if len(DISTRICT_LOGIN_MOBILE) == 10 else "918521413089"

CHATRA_DEFAULT_BLOCKS = [
    "CHATRA", "HUNTERGANJ", "PRATAPPUR", "SIMARIA", "TANDWA",
    "ITKHORI", "MAYURHAND", "GIDHAUR", "PATHALGADA",
    "LAWALONG", "KUNDA", "KANHA CHATTI", "CHATRA ULB"
]

def hash_password(raw_pwd):
    return hashlib.sha256(f"{AUTH_SALT}:{str(raw_pwd).strip()}".encode("utf-8")).hexdigest()

def normalize_login_id(val):
    raw = str(val or "").strip()
    digits = re.sub(r"\D", "", raw)
    if digits and len(digits) == len(raw.replace("+", "").replace("-", "").replace(" ", "")):
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        return digits
    return raw

def build_district_wa_url(message_text):
    return f"https://wa.me/{DISTRICT_WHATSAPP_NO}?text={urllib.parse.quote(message_text, safe='')}"

# --- SUPABASE DATABASE CONNECTION ---
def get_conn():
    if "DATABASE_URL" not in st.secrets:
        st.error("❌ Streamlit Secrets mein `DATABASE_URL` set nahi hai!")
        st.stop()
    return psycopg2.connect(st.secrets["DATABASE_URL"])

@st.cache_resource
def init_db_once():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS beneficiaries (
            id BIGSERIAL PRIMARY KEY,
            payment_month TEXT,
            sheet_status TEXT,
            source_file TEXT,
            search_aadhaar TEXT,
            search_account TEXT,
            search_scheme TEXT,
            search_ration TEXT,
            search_name TEXT,
            search_block TEXT,
            details JSONB
        );
    """)
    cur.execute("ALTER TABLE beneficiaries ADD COLUMN IF NOT EXISTS search_name TEXT;")
    cur.execute("ALTER TABLE beneficiaries ADD COLUMN IF NOT EXISTS search_block TEXT;")

    cur.execute("CREATE INDEX IF NOT EXISTS idx_aadhaar_p ON beneficiaries(search_aadhaar) WHERE search_aadhaar <> '';")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_account_p ON beneficiaries(search_account) WHERE search_account <> '';")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_scheme_p ON beneficiaries(search_scheme) WHERE search_scheme <> '';")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ration_p ON beneficiaries(search_ration) WHERE search_ration <> '';")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_month ON beneficiaries(payment_month);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_block_lower_p ON beneficiaries(LOWER(search_block)) WHERE search_block IS NOT NULL AND search_block <> '';")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS upload_logs (
            id SERIAL PRIMARY KEY,
            payment_month TEXT,
            file_name TEXT,
            category TEXT,
            total_records INTEGER,
            uploaded_at TEXT
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS portal_users (
            id SERIAL PRIMARY KEY,
            mobile_number TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            assigned_block TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TEXT
        );
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_portal_mobile ON portal_users(mobile_number);")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS login_logs (
            id BIGSERIAL PRIMARY KEY,
            mobile_number TEXT NOT NULL,
            full_name TEXT,
            role TEXT,
            assigned_block TEXT,
            login_status TEXT NOT NULL,
            logged_at TEXT NOT NULL
        );
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_login_logs_blk ON login_logs(assigned_block);")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS search_logs (
            id BIGSERIAL PRIMARY KEY,
            mobile_number TEXT NOT NULL,
            full_name TEXT,
            role TEXT,
            assigned_block TEXT,
            search_type TEXT NOT NULL,
            search_query TEXT,
            results_count INTEGER DEFAULT 0,
            search_date TEXT NOT NULL,
            searched_at TEXT NOT NULL
        );
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_search_logs_date ON search_logs(search_date);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_search_logs_blk ON search_logs(assigned_block);")

    cur.execute("DELETE FROM portal_users WHERE mobile_number = '9999999999';")

    # 1. Seed Super Admin (Admin / Admin@3089) — Full Access
    cur.execute("""
        INSERT INTO portal_users (mobile_number, full_name, role, assigned_block, password_hash, is_active, created_at)
        VALUES (%s, %s, 'ADMIN', 'ALL', %s, TRUE, %s)
        ON CONFLICT (mobile_number) DO UPDATE
        SET role = 'ADMIN', assigned_block = 'ALL', is_active = TRUE;
    """, (
        SUPER_ADMIN_ID,
        "सुपर एडमिन (चतरा)",
        hash_password(SUPER_ADMIN_PWD),
        ist_now("%Y-%m-%d %H:%M")
    ))

    # 2. Seed / Convert 8521413089 / Rahul@1995 — District Check-Only Login
    if len(DISTRICT_LOGIN_MOBILE) == 10:
        cur.execute("""
            INSERT INTO portal_users (mobile_number, full_name, role, assigned_block, password_hash, is_active, created_at)
            VALUES (%s, %s, 'DISTRICT', 'ALL', %s, TRUE, %s)
            ON CONFLICT (mobile_number) DO UPDATE
            SET role = 'DISTRICT', assigned_block = 'ALL', full_name = 'जिला लॉगिन (चतरा)';
        """, (
            DISTRICT_LOGIN_MOBILE,
            "जिला लॉगिन (चतरा)",
            hash_password(DISTRICT_LOGIN_PWD),
            ist_now("%Y-%m-%d %H:%M")
        ))

    conn.commit()
    cur.close()
    conn.close()
    return True

try:
    init_db_once()
except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

# --- AUDIT & LOGGING HELPERS ---
def mask_sensitive(val, show_full=False):
    if not val or show_full:
        return val
    s = str(val).strip()
    if len(s) <= 4:
        return s
    return ("X" * (len(s) - 4)) + s[-4:]

def mask_query_for_log(raw_query):
    s = str(raw_query or "").strip()
    digits_only = re.sub(r"\D", "", s)
    if digits_only and len(digits_only) >= 8 and len(digits_only) == len(s):
        return mask_sensitive(s, False)
    return s[:60]

def record_login_event(login_id, full_name, role, assigned_block, status_label):
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO login_logs (mobile_number, full_name, role, assigned_block, login_status, logged_at)
            VALUES (%s, %s, %s, %s, %s, %s);
        """, (
            login_id,
            full_name or "अज्ञात यूजर",
            role or "-",
            assigned_block or "-",
            status_label,
            ist_now("%d-%m-%Y %I:%M:%S %p")
        ))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass

def record_search_event(user_dict, search_type, query_text, results_count):
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO search_logs
            (mobile_number, full_name, role, assigned_block, search_type, search_query, results_count, search_date, searched_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
        """, (
            user_dict["mobile"],
            user_dict["name"],
            user_dict["role"],
            user_dict["block"],
            search_type,
            mask_query_for_log(query_text),
            int(results_count or 0),
            ist_now("%d-%m-%Y"),
            ist_now("%d-%m-%Y %I:%M:%S %p")
        ))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass

def get_user_meta_by_login(login_id):
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT full_name, role, assigned_block FROM portal_users WHERE LOWER(mobile_number) = LOWER(%s) LIMIT 1;",
            (login_id,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        return row if row else ("अज्ञात यूजर", "-", "-")
    except Exception:
        return ("अज्ञात यूजर", "-", "-")

def authenticate_user(login_input, password_input):
    lid = normalize_login_id(login_input)
    if not lid or not password_input:
        return None
    pwd_hash = hash_password(password_input)
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, mobile_number, full_name, role, assigned_block, is_active
        FROM portal_users
        WHERE LOWER(mobile_number) = LOWER(%s) AND password_hash = %s
        LIMIT 1;
    """, (lid, pwd_hash))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    uid, u_mob, u_name, u_role, u_block, u_active = row
    if not u_active:
        return {"blocked": True, "mobile": u_mob, "name": u_name, "role": u_role, "block": u_block}
    return {"id": uid, "mobile": u_mob, "name": u_name, "role": u_role, "block": u_block}

def append_block_filter(query, params, block_name):
    if block_name and str(block_name).upper() != "ALL":
        query += """
            AND (
                (search_block IS NOT NULL AND search_block <> '' AND LOWER(search_block) LIKE %s)
                OR ((search_block IS NULL OR search_block = '') AND details::text ILIKE %s)
            )
        """
        blk_pat = f"%{block_name.strip().lower()}%"
        params.extend([blk_pat, blk_pat])
    return query, params

# --- DATA & STORAGE-SAVING HELPERS ---
def clean_col_name(col):
    return str(col).strip().lower().replace(" ", "").replace("_", "").replace("/", "").replace("-", "")

def clean_date_str(val):
    if not val:
        return val
    s = str(val).strip()
    if s.endswith(" 00:00:00") or s.endswith("T00:00:00"):
        return s[:-9].strip()
    return s

def find_matching_col(columns, keywords, exclude=None):
    exclude = exclude or []
    for kw in keywords:
        kw_clean = clean_col_name(kw)
        for col in columns:
            c_low = clean_col_name(col)
            if kw_clean in c_low and not any(clean_col_name(ex) in c_low for ex in exclude):
                return col
    return None

def get_val_by_keywords(details_dict, keywords, exclude=None):
    col = find_matching_col(list(details_dict.keys()), keywords, exclude)
    if col and str(details_dict[col]).strip() not in ("", "nan", "None", "-"):
        return str(details_dict[col]).strip(), col
    return None, None

ESSENTIAL_COL_TOKENS = (
    "name", "favoring", "father", "husband", "guardian",
    "aadhaar", "aadhar", "uid", "account", "accno", "acno", "bank", "ifsc",
    "scheme", "ration", "regno", "application", "cpsms", "benid", "beneficiaryid",
    "amount", "amt", "credit", "payment", "txn", "date",
    "block", "panchayat", "ulb", "ward", "village",
    "reason", "remark", "error", "fail", "status", "mobile", "phone"
)
DROP_COL_TOKENS = (
    "statename", "districtname", "statecode", "districtcode", "agency",
    "batch", "serial", "slno", "srno", "sno", "country", "file"
)

def select_essential_columns(all_columns, force_keep_cols):
    keep = []
    force_set = {c for c in force_keep_cols if c}
    for col in all_columns:
        if col in force_set:
            keep.append(col)
            continue
        c_clean = clean_col_name(col)
        if any(d in c_clean for d in DROP_COL_TOKENS):
            continue
        if any(tok in c_clean for tok in ESSENTIAL_COL_TOKENS):
            keep.append(col)
    return keep if keep else list(all_columns)

def is_error_or_non_success_label(text):
    t = str(text).lower().strip()
    bad_tokens = (
        "fail", "failed", "discontinue", "discountine", "reject", "rejected",
        "dbt", "mismatch", "error", "invalid", "hold", "pending", "stop", "unpaid"
    )
    return any(tok in t for tok in bad_tokens)

def detect_status(file_name, sheet_name, selected_cat):
    s_low = str(sheet_name).strip().lower()
    if selected_cat != "Auto (File/Sheet ke naam se)":
        if selected_cat == "Success" and is_error_or_non_success_label(s_low):
            return f"{sheet_name.strip()} (Non-Success Sheet)"
        return selected_cat

    if is_error_or_non_success_label(s_low):
        if "discontinue" in s_low or "discountine" in s_low or "reject" in s_low:
            return f"Discontinued ({sheet_name.strip()})"
        elif "dbt" in s_low or "npci" in s_low or "aadhaar" in s_low or "mismatch" in s_low:
            return f"DBT / Mismatch ({sheet_name.strip()})"
        elif "fail" in s_low:
            return f"Failed ({sheet_name.strip()})"
        else:
            return sheet_name.strip()

    if "success" in s_low or "sucess" in s_low or "paid" in s_low:
        return "Success"

    f_low = str(file_name).strip().lower()
    if s_low.startswith("sheet") and ("success" in f_low or "sucess" in f_low or "paid" in f_low):
        return "Success"

    return sheet_name.strip()

def is_from_success_sheet(sheet_status, clean_details):
    s = str(sheet_status).lower().strip()
    if is_error_or_non_success_label(s) or "non-success" in s:
        return False
    if s in ("success", "sucess", "paid") or s.startswith("success"):
        credit_s, _ = get_val_by_keywords(clean_details, ["creditstatus", "paymentstatus", "txnstatus"])
        if credit_s and any(w in credit_s.lower() for w in ("fail", "reject", "error", "unpaid")):
            return False
        return True
    return False

def filter_success_priority(rows, is_number_search):
    parsed = []
    success_keys = set()

    for row in rows:
        month, sheet_status, src_file, s_aad, s_acc, s_sch, details_dict = row
        clean_details = {
            k: str(v).strip() for k, v in (details_dict or {}).items()
            if v is not None and str(v).strip() not in ("", "nan", "None")
        }
        is_succ = is_from_success_sheet(sheet_status, clean_details)

        if is_number_search:
            group_key = (str(month).strip().lower(), "SINGLE_USER")
        else:
            ben_id = (s_aad or s_acc or s_sch or "").strip().lower()
            if not ben_id:
                b_name, _ = get_val_by_keywords(
                    clean_details,
                    ["fullnameinenglish2", "fullnameinenglish", "favoringasperbank1", "applicantname", "beneficiaryname", "name"],
                    exclude=["bank", "branch", "father", "husband", "block", "panchayat", "village", "district", "state", "scheme"]
                )
                ben_id = (b_name or "unknown").strip().lower()
            group_key = (str(month).strip().lower(), ben_id)

        if is_succ:
            success_keys.add(group_key)

        parsed.append((month, sheet_status, src_file, clean_details, is_succ, group_key))

    filtered = []
    for item in parsed:
        month, sheet_status, src_file, clean_details, is_succ, group_key = item
        if not is_succ and group_key in success_keys:
            continue
        filtered.append((month, sheet_status, src_file, clean_details, is_succ))

    return filtered

def get_solution_text(is_success_sheet, sheet_status, credit_status="", reason="", paid_acc=""):
    if is_success_sheet:
        acc_note = f" (खाता संख्या: {paid_acc})" if paid_acc else ""
        return f"भुगतान सफल रहा है{acc_note}। किसी कार्रवाई की आवश्यकता नहीं है।"

    extra_credit = ""
    if credit_status:
        extra_credit = f" [शीट Status: {credit_status}"
        if paid_acc:
            extra_credit += f", खाता: {paid_acc}"
        extra_credit += "]"

    s = str(sheet_status).lower()
    if "discontinue" in s or "discountine" in s or "reject" in s:
        return f"यह रिकॉर्ड '{sheet_status}' शीट में है (Success शीट में नहीं)। कारण: {reason if reason else 'विवरण देखें'}। समाधान: वैध दस्तावेज लेकर प्रखंड/अंचल कार्यालय में संपर्क करें।{extra_credit}"
    elif "dbt" in s or "aadhaar" in s or "npci" in s or "mismatch" in s:
        return f"यह रिकॉर्ड '{sheet_status}' शीट में है (Success शीट में नहीं)। समाधान: आधार, बैंक पासबुक व NPCI/DBT सीडिंग का मिलान करवाएं तथा प्रखंड कार्यालय में जांच करवाएं।{extra_credit}"
    elif "fail" in s:
        return f"यह रिकॉर्ड '{sheet_status}' शीट में है (Success शीट में नहीं)। कारण: {reason if reason else 'भुगतान विफल'}। समाधान: बैंक खाता (e-KYC/Active स्थिति), आधार सीडिंग और प्रखंड कार्यालय में जांच करवाएं।{extra_credit}"
    else:
        return f"यह रिकॉर्ड '{sheet_status}' शीट में दर्ज है (Success शीट में नहीं)। समाधान: कृपया प्रखंड/अंचल कार्यालय में अपने विवरण और भुगतान स्थिति की जांच करवाएं।{extra_credit}"

def to_excel_bytes(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="JMMMSY_Report")
    return output.getvalue()

@st.dialog("📢 JMMMSY भुगतान स्थिति परिणाम", width="large")
def show_status_popup(popup_data):
    is_succ = popup_data["is_success"]
    ben_name = html.escape(popup_data["ben_name"] or "लाभार्थी")
    month = html.escape(str(popup_data["month"]))
    amount = html.escape(popup_data["amount"] or "₹2,500")
    status_lbl = html.escape(popup_data["status_label"])
    paid_acc = html.escape(popup_data.get("paid_acc") or "")
    bank_name = html.escape(popup_data.get("bank_name") or "")
    pay_date = html.escape(popup_data.get("pay_date") or "")
    solution = html.escape(popup_data["solution"])

    if is_succ:
        acc_chip = f'<span class="popup-chip">🏦 खाता: {paid_acc}</span>' if paid_acc else ""
        bank_chip = f'<span class="popup-chip">🏛️ {bank_name}</span>' if bank_name else ""
        date_chip = f'<span class="popup-chip">📆 तिथि: {pay_date}</span>' if pay_date else ""
        st.markdown(
            f'<div class="popup-success-box">'
            f'<div class="popup-balloon-row">🎈🎊🎉🎈🥳🎈</div>'
            f'<div class="popup-title-succ">✅ बधाई हो! भुगतान सफल रहा</div>'
            f'<div class="popup-name">👤 {ben_name}</div>'
            f'<div><span class="popup-chip">📅 माह: {month}</span><span class="popup-chip">💰 राशि: {amount}</span>{acc_chip}{bank_chip}{date_chip}</div>'
            f'<p style="margin-top:14px;color:#065F46;font-weight:700;font-size:0.95rem;">{solution}</p>'
            f'<p style="margin-top:10px;color:#047857;font-size:0.82rem;">ऊपर <b>✕</b> दबाकर नीचे पूरा कार्ड देखें, Status JPG डाउनलोड करें या रसीद प्रिंट करें।</p>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        s_low = status_lbl.lower()
        is_warn = any(w in s_low for w in ("dbt", "aadhaar", "mismatch", "pending"))
        box_cls = "popup-warn-box" if is_warn else "popup-sad-box"
        title_cls = "popup-title-warn" if is_warn else "popup-title-err"
        sad_face = "😟" if is_warn else "😔"
        st.markdown(
            f'<div class="{box_cls}">'
            f'<div class="popup-sad-emoji">{sad_face}</div>'
            f'<div class="{title_cls}">{status_lbl}</div>'
            f'<div class="popup-name">👤 {ben_name}</div>'
            f'<div><span class="popup-chip">📅 माह: {month}</span><span class="popup-chip">📂 सूची: {status_lbl}</span></div>'
            f'<p style="margin-top:14px;color:#7F1D1D;font-weight:700;font-size:0.95rem;">{solution}</p>'
            f'<p style="margin-top:10px;color:#64748B;font-size:0.82rem;">ऊपर <b>✕</b> दबाकर नीचे से Status JPG डाउनलोड करें और सुधार हेतु 8521413089 पर WhatsApp करें।</p>'
            f'</div>',
            unsafe_allow_html=True
        )

@st.cache_data(ttl=120)
def get_portal_stats(block_scope="ALL"):
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT payment_month FROM upload_logs ORDER BY payment_month DESC;")
        months_list = [r[0] for r in cur.fetchall() if r[0]]

        if block_scope == "ALL":
            cur.execute("SELECT COALESCE(SUM(total_records), 0) FROM upload_logs;")
            tot_rec = cur.fetchone()[0]
        else:
            q = "SELECT COUNT(*) FROM beneficiaries WHERE 1=1"
            p = []
            q, p = append_block_filter(q, p, block_scope)
            cur.execute(q, tuple(p))
            tot_rec = cur.fetchone()[0]

        cur.close()
        conn.close()
        return int(tot_rec or 0), len(months_list), months_list
    except Exception:
        return 0, 0, []

@st.cache_data(ttl=300)
def get_known_blocks():
    blocks = list(CHATRA_DEFAULT_BLOCKS)
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT DISTINCT UPPER(TRIM(search_block))
            FROM beneficiaries
            WHERE search_block IS NOT NULL AND TRIM(search_block) <> ''
            ORDER BY 1;
        """)
        db_blocks = [r[0] for r in cur.fetchall() if r[0]]
        cur.close()
        conn.close()
        for b in db_blocks:
            if b not in blocks:
                blocks.append(b)
    except Exception:
        pass
    return sorted(blocks)

def get_db_size_mb():
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT pg_database_size(current_database());")
        size_bytes = cur.fetchone()[0]
        cur.close()
        conn.close()
        return round(size_bytes / (1024 * 1024), 2)
    except Exception:
        return 0.0

def render_print_button(month, status, ben_name, amount, fields_list, solution_text):
    all_rows = [("लाभार्थी का नाम", ben_name), ("भुगतान राशि", amount)] + fields_list
    rows_html = "".join(
        f'<tr><td style="padding:8px 12px;border:1px solid #cbd5e1;font-weight:bold;background:#f0fdf4;width:40%;">{html.escape(lbl)}</td>'
        f'<td style="padding:8px 12px;border:1px solid #cbd5e1;font-weight:600;">{html.escape(val)}</td></tr>'
        for lbl, val in all_rows if val
    )
    receipt_html = (
        f'<html><head><title>JMMMSY पावती रसीद</title>'
        f'<style>body{{font-family:Arial,sans-serif;padding:24px;color:#0f172a;}}'
        f'.box{{border:2px solid #059669;border-radius:12px;padding:22px;max-width:720px;margin:auto;}}'
        f'h2{{text-align:center;color:#065f46;margin:0 0 6px 0;}}'
        f'p.sub{{text-align:center;color:#475569;margin:0 0 16px 0;font-size:14px;font-weight:bold;}}'
        f'table{{width:100%;border-collapse:collapse;margin-top:10px;font-size:14px;}}'
        f'.sol{{margin-top:16px;padding:12px;background:#ecfdf5;border:1px solid #10b981;border-radius:8px;font-size:13px;}}</style>'
        f'</head><body><div class="box">'
        f'<h2>झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h2>'
        f'<p class="sub">भुगतान स्थिति पावती रसीद | माह: {html.escape(str(month))} | स्थिति: {html.escape(str(status))}</p>'
        f'<table>{rows_html}</table>'
        f'<div class="sol"><b>समाधान / टिप्पणी:</b> {html.escape(solution_text)}</div>'
        f'<p style="text-align:right;font-size:11px;color:gray;margin-top:16px;">प्रिंट तिथि: {ist_now("%d-%m-%Y %I:%M %p")}</p>'
        f'</div></body></html>'
    )
    safe_json = json.dumps(receipt_html)
    components.html(f"""
<button onclick="printReceipt()" style="width:100%;background:linear-gradient(90deg,#FFFFFF,#F0FDF4);color:#065F46;border:2px solid #059669;border-radius:10px;padding:9px 14px;font-weight:800;font-size:14px;cursor:pointer;font-family:sans-serif;box-shadow:0 3px 8px rgba(5,150,105,0.12);">🖨️ पावती रसीद प्रिंट करें</button>
<script>
function printReceipt() {{
    var htmlContent = {safe_json};
    var w = window.open("", "_blank", "width=800,height=650");
    w.document.write(htmlContent);
    w.document.close();
    w.focus();
    setTimeout(function() {{ w.print(); }}, 300);
}}
</script>
""", height=48)

def render_jpg_download_button(month, status, is_success, ben_name, amount, fields_list, solution_text):
    """Generates a clean Status Card JPG directly in browser via HTML5 Canvas (zero Python deps)."""
    payload = {
        "month": str(month),
        "status": str(status),
        "is_success": bool(is_success),
        "ben_name": str(ben_name or "N/A"),
        "amount": str(amount or "₹2,500"),
        "fields": [[str(k), str(v)] for k, v in fields_list[:10] if v],
        "solution": str(solution_text or ""),
        "time": ist_now("%d-%m-%Y %I:%M %p")
    }
    safe_data = json.dumps(payload, ensure_ascii=False)
    components.html(f"""
<button onclick="downloadStatusJPG()" style="width:100%;background:linear-gradient(90deg,#EFF6FF,#DBEAFE);color:#1E40AF;border:2px solid #2563EB;border-radius:10px;padding:9px 14px;font-weight:800;font-size:14px;cursor:pointer;font-family:sans-serif;box-shadow:0 3px 8px rgba(37,99,235,0.15);">📸 Status JPG डाउनलोड करें (WhatsApp हेतु)</button>
<script>
function wrapLines(ctx, text, maxWidth) {{
    var words = text.split(' ');
    var lines = [];
    var cur = '';
    for (var i = 0; i < words.length; i++) {{
        var test = cur ? cur + ' ' + words[i] : words[i];
        if (ctx.measureText(test).width > maxWidth && cur) {{
            lines.push(cur);
            cur = words[i];
        }} else {{
            cur = test;
        }}
    }}
    if (cur) lines.push(cur);
    return lines;
}}
function downloadStatusJPG() {{
    var d = {safe_data};
    var canvas = document.createElement('canvas');
    var W = 900;
    var rowCount = d.fields.length;
    var H = 370 + (rowCount * 38) + 120;
    canvas.width = W;
    canvas.height = H;
    var ctx = canvas.getContext('2d');

    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, W, H);

    // Header
    ctx.fillStyle = d.is_success ? '#059669' : '#DC2626';
    ctx.fillRect(0, 0, W, 115);

    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 26px Arial, sans-serif';
    ctx.fillText('JMMMSY Payment Status Card (चतरा)', 32, 46);
    ctx.font = 'bold 19px Arial, sans-serif';
    ctx.fillText('माह: ' + d.month + '   |   स्थिति: ' + d.status, 32, 86);

    // Beneficiary strip
    ctx.fillStyle = '#F0FDF4';
    ctx.fillRect(24, 132, W - 48, 76);
    ctx.strokeStyle = '#86EFAC';
    ctx.lineWidth = 2;
    ctx.strokeRect(24, 132, W - 48, 76);

    ctx.fillStyle = '#065F46';
    ctx.font = 'bold 15px Arial, sans-serif';
    ctx.fillText('लाभार्थी का नाम:', 42, 160);
    ctx.fillStyle = '#0F172A';
    ctx.font = 'bold 25px Arial, sans-serif';
    ctx.fillText(d.ben_name, 42, 194);

    ctx.fillStyle = d.is_success ? '#047857' : '#B91C1C';
    ctx.font = 'bold 28px Arial, sans-serif';
    ctx.fillText(d.amount, W - 180, 182);

    // Fields table
    var y = 232;
    for (var i = 0; i < d.fields.length; i++) {{
        ctx.fillStyle = (i % 2 === 0) ? '#F8FAFC' : '#FFFFFF';
        ctx.fillRect(24, y, W - 48, 36);
        ctx.strokeStyle = '#E2E8F0';
        ctx.lineWidth = 1;
        ctx.strokeRect(24, y, W - 48, 36);

        ctx.fillStyle = '#475569';
        ctx.font = 'bold 16px Arial, sans-serif';
        ctx.fillText(d.fields[i][0], 38, y + 24);

        ctx.fillStyle = '#0F172A';
        ctx.font = 'bold 16px Arial, sans-serif';
        ctx.fillText(d.fields[i][1].slice(0, 52), 340, y + 24);
        y += 38;
    }}

    // Solution box
    y += 14;
    ctx.fillStyle = d.is_success ? '#ECFDF5' : '#FEF2F2';
    ctx.fillRect(24, y, W - 48, 92);
    ctx.strokeStyle = d.is_success ? '#10B981' : '#EF4444';
    ctx.lineWidth = 2;
    ctx.strokeRect(24, y, W - 48, 92);

    ctx.fillStyle = d.is_success ? '#065F46' : '#991B1B';
    ctx.font = 'bold 15px Arial, sans-serif';
    var lines = wrapLines(ctx, 'समाधान / टिप्पणी: ' + d.solution, W - 80);
    for (var j = 0; j < Math.min(lines.length, 3); j++) {{
        ctx.fillText(lines[j], 38, y + 28 + (j * 24));
    }}

    // Footer
    ctx.fillStyle = '#64748B';
    ctx.font = '13px Arial, sans-serif';
    ctx.fillText('जिला सामाजिक सुरक्षा कोषांग, चतरा  |  समय: ' + d.time, 28, H - 18);

    var link = document.createElement('a');
    var cleanName = d.ben_name.replace(/[^a-zA-Z0-9]/g, '_').slice(0, 24) || 'Status';
    link.download = 'JMMMSY_' + cleanName + '.jpg';
    link.href = canvas.toDataURL('image/jpeg', 0.92);
    link.click();
}}
</script>
""", height=48)

# --- ANIMATED HERO HEADER ---
st.markdown(
    '<div class="hero-banner">'
    '<div class="live-pill"><span class="live-dot"></span> SECURE CLOUD PORTAL • जिला सामाजिक सुरक्षा कोषांग, चतरा</div>'
    '<h1>🌿 झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h1>'
    '<p>🔐 जिला एवं प्रखंड स्तरीय सुरक्षित भुगतान स्थिति खोज पोर्टल</p>'
    '</div>',
    unsafe_allow_html=True
)

# ==========================================================
# LOGIN GATE (ADMIN / DISTRICT / BLOCK LOGIN)
# ==========================================================
if "auth_user" not in st.session_state or st.session_state["auth_user"] is None:
    _, mid_col, _ = st.columns([1, 1.5, 1])
    with mid_col:
        st.markdown(
            '<div class="login-header-card">'
            '<div class="login-badge">🔐 अधिकृत लॉगिन (Admin / District / Block)</div>'
            '<div class="login-title">लॉगिन आईडी / मोबाइल नंबर दर्ज करें</div>'
            '<p class="login-sub">जिला एवं सभी प्रखंडों के अधिकृत ऑपरेटर अपने पंजीकृत 10 अंकों के मोबाइल नंबर (या Admin ID) से लॉगिन करें।</p>'
            '</div>',
            unsafe_allow_html=True
        )
        with st.form("login_form", clear_on_submit=False):
            login_id_input = st.text_input("📱 मोबाइल नंबर / लॉगिन आईडी:", max_chars=30, placeholder="10 अंकों का मोबाइल नंबर या Admin दर्ज करें...")
            login_pwd = st.text_input("🔑 पासवर्ड (Password):", type="password", placeholder="अपना पासवर्ड दर्ज करें...")
            login_btn = st.form_submit_button("🔓 पोर्टल में लॉगिन करें", type="primary", width="stretch")

        if login_btn:
            cleaned_lid = normalize_login_id(login_id_input)
            if not cleaned_lid:
                st.error("⚠️ कृपया मोबाइल नंबर या लॉगिन आईडी दर्ज करें।")
            elif not login_pwd:
                st.error("⚠️ कृपया पासवर्ड दर्ज करें।")
            else:
                user_obj = authenticate_user(cleaned_lid, login_pwd)
                if user_obj is None:
                    u_name, u_role, u_blk = get_user_meta_by_login(cleaned_lid)
                    record_login_event(cleaned_lid, u_name, u_role, u_blk, "Failed")
                    st.error("❌ गलत लॉगिन आईडी या पासवर्ड! कृपया जिला कार्यालय से संपर्क करें।")
                elif user_obj.get("blocked"):
                    record_login_event(user_obj["mobile"], user_obj["name"], user_obj["role"], user_obj["block"], "Deactivated")
                    st.error("🚫 यह आईडी निष्क्रिय (Deactivated) की गई है। एडमिन से संपर्क करें।")
                else:
                    record_login_event(user_obj["mobile"], user_obj["name"], user_obj["role"], user_obj["block"], "Success")
                    st.session_state["auth_user"] = user_obj
                    st.session_state.pop("last_search_state", None)
                    st.rerun()

    st.markdown(
        '<div class="footer-bar">🔒 केवल अधिकृत जिला एवं प्रखंड कर्मियों के लिए • जिला सामाजिक सुरक्षा कोषांग, चतरा</div>',
        unsafe_allow_html=True
    )
    st.stop()

# ==========================================================
# AUTHENTICATED PORTAL AREA
# ==========================================================
user = st.session_state["auth_user"]
USER_ROLE = user["role"]
IS_SUPER_ADMIN = (USER_ROLE == "ADMIN")
IS_ALL_BLOCKS = USER_ROLE in ("ADMIN", "DISTRICT")
USER_BLOCK = "ALL" if IS_ALL_BLOCKS else user["block"]

u_col1, u_col_wa, u_col2, u_col3 = st.columns([2.8, 1.35, 0.95, 0.8])
with u_col1:
    if IS_SUPER_ADMIN:
        role_badge = '<span class="role-chip-admin">🛡️ SUPER ADMIN (Full Access)</span>'
    elif USER_ROLE == "DISTRICT":
        role_badge = '<span class="role-chip-dist">🏛️ DISTRICT LOGIN (सभी प्रखंड — Check Only)</span>'
    else:
        role_badge = f'<span class="role-chip-blk">🏘️ BLOCK: {html.escape(USER_BLOCK)}</span>'
    st.markdown(
        f'<div class="user-bar">{role_badge}<span class="user-bar-text">👤 {html.escape(user["name"])}  |  🆔 {html.escape(user["mobile"])}</span></div>',
        unsafe_allow_html=True
    )
with u_col_wa:
    with st.popover("🛠️ सुधार / समस्या भेजें", use_container_width=True):
        st.markdown("##### WhatsApp (8521413089) पर समस्या / सुधार भेजें")
        g_ben = st.text_input("लाभार्थी का नाम:", key="g_wa_ben", placeholder="लाभार्थी का नाम लिखें...")
        g_id = st.text_input("खाता / स्कीम / राशन आईडी:", key="g_wa_id", placeholder="आईडी या खाता संख्या...")
        g_type = st.selectbox(
            "समस्या का प्रकार:",
            [
                "भुगतान विफल (Payment Failed)",
                "DBT / आधार / नाम मिलान (Mismatch)",
                "निरस्त (Discontinued) सुधार",
                "रिकॉर्ड नहीं मिल रहा (Not Found)",
                "बैंक खाता / IFSC सुधार",
                "अन्य तकनीकी समस्या"
            ],
            key="g_wa_type"
        )
        g_note = st.text_area("सुधार हेतु विवरण लिखें:", key="g_wa_note", height=85, placeholder="यहाँ अपनी समस्या या सुधार का विवरण लिखें...")
        g_msg = (
            f"*JMMMSY सुधार / समस्या अनुरोध*\n"
            f"प्रखंड: {USER_BLOCK}\n"
            f"ऑपरेटर: {user['name']} ({user['mobile']})\n"
            f"समस्या प्रकार: {g_type}\n"
            f"लाभार्थी: {g_ben.strip() or 'N/A'}\n"
            f"आईडी / खाता: {g_id.strip() or 'N/A'}\n"
            f"सुधार विवरण: {g_note.strip() or 'कृपया जांच कर सुधार करें।'}\n"
            f"समय: {ist_now('%d-%m-%Y %I:%M %p')}"
        )
        st.link_button("📲 WhatsApp (8521413089) पर भेजें", build_district_wa_url(g_msg), type="primary", width="stretch")
        st.caption("नोट: डाउनलोड किया गया Status JPG आप खुले WhatsApp चैट में अटैच कर सकते हैं।")
with u_col2:
    with st.popover("🔑 पासवर्ड", use_container_width=True):
        with st.form("self_pwd_form", clear_on_submit=True):
            old_p = st.text_input("पुराना पासवर्ड:", type="password")
            new_p = st.text_input("नया पासवर्ड (6+ अक्षर):", type="password")
            conf_p = st.text_input("दोबारा दर्ज करें:", type="password")
            if st.form_submit_button("✅ अपडेट करें", type="primary", width="stretch"):
                if len(new_p) < 6:
                    st.error("नया पासवर्ड कम से कम 6 अक्षर का होना चाहिए।")
                elif new_p != conf_p:
                    st.error("दोनों नए पासवर्ड मेल नहीं खा रहे।")
                else:
                    chk = authenticate_user(user["mobile"], old_p)
                    if not chk or chk.get("blocked"):
                        st.error("पुराना पासवर्ड गलत है।")
                    else:
                        conn = get_conn()
                        cur = conn.cursor()
                        cur.execute("UPDATE portal_users SET password_hash = %s WHERE id = %s;", (hash_password(new_p), user["id"]))
                        conn.commit()
                        cur.close()
                        conn.close()
                        st.success("✅ पासवर्ड बदल गया!")
with u_col3:
    if st.button("🚪 लॉगआउट", width="stretch"):
        st.session_state["auth_user"] = None
        st.session_state.pop("last_search_state", None)
        st.rerun()

# --- LIVE KPI DASHBOARD STRIP ---
tot_records, tot_months, avail_months = get_portal_stats(USER_BLOCK)
scope_label = "कुल जिला रिकॉर्ड" if IS_ALL_BLOCKS else f"{USER_BLOCK} प्रखंड रिकॉर्ड"
access_label = "Super Admin ⚡" if IS_SUPER_ADMIN else ("District Check-Only" if USER_ROLE == "DISTRICT" else html.escape(USER_BLOCK))
st.markdown(
    f'<div class="kpi-grid">'
    f'<div class="kpi-card"><div class="kpi-icon kpi-icon-green">📊</div><div><div class="kpi-label">{html.escape(scope_label)}</div><div class="kpi-val">{tot_records:,}</div></div></div>'
    f'<div class="kpi-card"><div class="kpi-icon kpi-icon-blue">📅</div><div><div class="kpi-label">उपलब्ध भुगतान माह</div><div class="kpi-val">{tot_months} माह</div></div></div>'
    f'<div class="kpi-card"><div class="kpi-icon kpi-icon-purple">🔐</div><div><div class="kpi-label">एक्सेस स्तर</div><div class="kpi-val">{access_label}</div></div></div>'
    f'</div>',
    unsafe_allow_html=True
)

# --- ROLE-BASED TABS ---
if IS_SUPER_ADMIN:
    tab1, tab2, tab_users, tab_admin = st.tabs([
        "🔍 भुगतान स्थिति खोजें",
        "📑 बल्क जांच (Bulk Search)",
        "👥 यूजर, लॉगिन व सर्च लॉग",
        "📤 एडमिन पैनल एवं रिपोर्ट"
    ])
    tab_report = None
elif USER_ROLE == "DISTRICT":
    tab1, tab2, tab_report = st.tabs([
        "🔍 भुगतान स्थिति खोजें",
        "📑 बल्क जांच (Bulk Search)",
        "📊 जिला सारांश रिपोर्ट"
    ])
    tab_users = None
    tab_admin = None
else:
    tab1, tab2, tab_report = st.tabs([
        "🔍 भुगतान स्थिति खोजें",
        "📑 बल्क जांच (Bulk Search)",
        f"📊 {USER_BLOCK} प्रखंड रिपोर्ट"
    ])
    tab_users = None
    tab_admin = None

# ==========================================
# TAB 1: SINGLE BENEFICIARY SEARCH
# ==========================================
with tab1:
    c_mode, c_mask = st.columns([2.4, 1])
    search_mode = c_mode.radio(
        "🎯 खोज का तरीका चुनें:",
        ["🔢 नंबर से खोजें (आधार / खाता / स्कीम / राशन)", "👤 नाम से खोजें (Name Search)"],
        horizontal=True
    )
    show_full_numbers = c_mask.toggle("🔓 पूरा नंबर दिखाएं (Unmask)", value=False)
    month_options = ["सभी माह (All Months)"] + avail_months

    with st.form("search_form", clear_on_submit=False):
        if search_mode.startswith("🔢"):
            c_in, c_mo = st.columns([2.5, 1])
            search_val = c_in.text_input("आधार / बैंक खाता / राशन कार्ड / स्कीम आईडी दर्ज करें:", placeholder="नंबर दर्ज करें और Enter दबाएं...").strip()
            selected_month = c_mo.selectbox("माह (Month):", month_options)
            name_query, block_query = "", ""
        else:
            c_n, c_b, c_mo = st.columns([1.5, 1, 1])
            name_query = c_n.text_input("लाभार्थी का नाम (Applicant Name):", placeholder="उदाहरण: Saira Khatoon").strip()
            if IS_ALL_BLOCKS:
                block_query = c_b.text_input("प्रखंड (Block - वैकल्पिक):", placeholder="उदाहरण: PRATAPPUR").strip()
            else:
                block_query = c_b.text_input("प्रखंड (लॉक्ड):", value=USER_BLOCK, disabled=True).strip()
            selected_month = c_mo.selectbox("माह (Month):", month_options)
            search_val = ""

        submitted = st.form_submit_button("🚀 स्थिति खोजें (Search Status)", type="primary", width="stretch")

    if submitted:
        raw_rows = []
        is_num_search = search_mode.startswith("🔢")
        valid_query = False
        query_label = ""
        search_type_lbl = "Number Search" if is_num_search else "Name Search"

        if is_num_search:
            cleaned_val = search_val.replace(" ", "").replace("-", "")
            if not cleaned_val:
                st.warning("⚠️ कृपया खोजने के लिए कोई नंबर दर्ज करें।")
            else:
                valid_query = True
                query_label = cleaned_val
                with st.spinner("⚡ क्लाउड डेटाबेस में खोज जारी है..."):
                    try:
                        conn = get_conn()
                        cur = conn.cursor()
                        query = """
                            SELECT payment_month, sheet_status, source_file,
                                   search_aadhaar, search_account, search_scheme, details
                            FROM beneficiaries
                            WHERE (
                                search_aadhaar = %s
                                OR search_account = %s
                                OR search_scheme = %s
                                OR search_ration = %s
                            )
                        """
                        params = [cleaned_val, cleaned_val, cleaned_val, cleaned_val]
                        query, params = append_block_filter(query, params, USER_BLOCK)
                        if selected_month != "सभी माह (All Months)":
                            query += " AND payment_month = %s"
                            params.append(selected_month)
                        query += " ORDER BY id DESC LIMIT 50"

                        cur.execute(query, tuple(params))
                        raw_rows = cur.fetchall()
                        cur.close()
                        conn.close()
                    except Exception as e:
                        st.error(f"त्रुटि: {e}")
        else:
            if len(name_query) < 3:
                st.warning("⚠️ कृपया नाम के कम से कम 3 अक्षर दर्ज करें।")
            else:
                valid_query = True
                query_label = f"{name_query} ({block_query or USER_BLOCK})"
                with st.spinner("⚡ नाम के आधार पर खोज जारी है..."):
                    try:
                        conn = get_conn()
                        cur = conn.cursor()
                        query = """
                            SELECT payment_month, sheet_status, source_file,
                                   search_aadhaar, search_account, search_scheme, details
                            FROM beneficiaries
                            WHERE (
                                (search_name IS NOT NULL AND search_name ILIKE %s)
                                OR (search_name IS NULL AND details::text ILIKE %s)
                            )
                        """
                        params = [f"%{name_query}%", f"%{name_query}%"]
                        effective_blk = block_query if IS_ALL_BLOCKS else USER_BLOCK
                        query, params = append_block_filter(query, params, effective_blk)
                        if selected_month != "सभी माह (All Months)":
                            query += " AND payment_month = %s"
                            params.append(selected_month)
                        query += " ORDER BY id DESC LIMIT 25"

                        cur.execute(query, tuple(params))
                        raw_rows = cur.fetchall()
                        cur.close()
                        conn.close()
                    except Exception as e:
                        st.error(f"त्रुटि: {e}")

        if valid_query:
            filtered_rows = filter_success_priority(raw_rows, is_num_search)
            record_search_event(user, search_type_lbl, query_label, len(filtered_rows))
            st.session_state["last_search_state"] = {
                "rows": filtered_rows,
                "is_num_search": is_num_search,
                "query_label": query_label,
                "month": selected_month,
                "trigger_effects": True
            }

    search_state = st.session_state.get("last_search_state")
    if search_state is not None:
        filtered_rows = search_state["rows"]
        is_num_search = search_state["is_num_search"]
        q_label = search_state["query_label"]
        should_trigger = search_state.get("trigger_effects", False)

        if filtered_rows:
            any_success = any(item[4] for item in filtered_rows)
            if any_success:
                if should_trigger:
                    st.balloons()
                st.success(f"🎉 बधाई हो! कुल {len(filtered_rows)} रिकॉर्ड मिले:")
            else:
                st.error(f"😔 कुल {len(filtered_rows)} रिकॉर्ड मिले (Success सूची में दर्ज नहीं):")

            if is_num_search:
                month_pills = ""
                seen_months = set()
                for m_str, sh_st, _, _, is_ok in filtered_rows:
                    if m_str in seen_months:
                        continue
                    seen_months.add(m_str)
                    if is_ok:
                        month_pills += f'<span class="hist-pill-ok">📅 {html.escape(str(m_str))} ✅ Success</span>'
                    elif any(w in str(sh_st).lower() for w in ("dbt", "aadhaar", "mismatch", "pending")):
                        month_pills += f'<span class="hist-pill-warn">📅 {html.escape(str(m_str))} ⚠️ {html.escape(str(sh_st))}</span>'
                    else:
                        month_pills += f'<span class="hist-pill-err">📅 {html.escape(str(m_str))} ❌ {html.escape(str(sh_st))}</span>'
                st.markdown(f'<div class="history-strip"><span class="history-title">🗓️ मासिक भुगतान इतिहास:</span>{month_pills}</div>', unsafe_allow_html=True)

            first_popup_payload = None

            for idx, (month, sheet_status, src_file, clean_details, success_sheet_flag) in enumerate(filtered_rows):
                credit_status_val, _ = get_val_by_keywords(
                    clean_details,
                    ["creditstatus", "paymentstatus", "txnstatus", "transactionstatus"],
                    exclude=["sheet", "aadhaar", "kyc", "ekyc", "dbt", "ration"]
                )
                ben_name, name_col = get_val_by_keywords(
                    clean_details,
                    ["fullnameinenglish2", "fullnameinenglish", "favoringasperbank1", "favoringasperbank", "applicantname", "beneficiaryname", "benname", "fullname", "favoring", "name"],
                    exclude=["bank", "branch", "father", "husband", "block", "panchayat", "village", "district", "state", "scheme", "file", "sheet", "city", "country"]
                )
                amount_val, amt_col = get_val_by_keywords(clean_details, ["creditamount", "amount", "amt", "rs"])
                if amount_val and not amount_val.startswith("₹"):
                    amount_val = f"₹{amount_val}"

                used_cols = set()
                if name_col:
                    used_cols.add(name_col)
                if amt_col:
                    used_cols.add(amt_col)

                reg_acc_label = "भुगतान प्राप्त खाता (Paid A/C)" if success_sheet_flag else "पंजीकृत खाता संख्या"

                priority_map = [
                    ("पिता / पति का नाम", ["father", "husband", "guardian"], [], "info-item-green", False),
                    ("आधार संख्या", ["aadhaar", "aadhar", "uid"], [], "info-item-green", True),
                    ("स्कीम / राशन आईडी", ["scheme", "ration", "regno", "application", "cpsms"], ["transaction"], "info-item-green", False),
                    ("भुगतान तिथि (Payment Date)", ["credittedon", "creditedon", "paymentdate", "txndate", "transactiondate", "date"], ["birth", "dob", "upload", "update"], "info-item-green", False),
                    ("भुगतान प्राप्त खाता (Paid A/C)", ["paidtoaccount", "creditedaccount", "paidaccount"], [], "info-item-blue", True),
                    (reg_acc_label, ["account", "accno", "acno", "bankac"], ["paid", "credited"], "info-item-blue", True),
                    ("बैंक का नाम", ["banknameasperbankinn", "banknameasperbank", "bankname", "bank", "branch"], ["ifsc", "account", "acno", "favoring"], "info-item-blue", False),
                    ("आईएफएससी कोड (IFSC)", ["ifsc"], [], "info-item-blue", False),
                    ("प्रखंड (Block)", ["block"], [], "info-item-purple", False),
                    ("पंचायत (Panchayat)", ["panchayat", "ulb", "ward"], [], "info-item-purple", False),
                    ("गाँव (Village)", ["village"], [], "info-item-purple", False),
                    ("शीट भुगतान कॉलम (Credit_Status)", ["creditstatus", "paymentstatus"], [], "info-item-amber", False),
                    ("कारण / टिप्पणी", ["reason", "remark", "error", "fail"], [], "info-item-amber", False),
                ]

                card_fields = [("शीट / श्रेणी", str(sheet_status))]
                grid_items_html = (
                    f'<div class="info-item-purple"><div class="info-label">📂 शीट / श्रेणी</div>'
                    f'<div class="info-value">{html.escape(str(sheet_status))}</div></div>'
                )
                paid_acc_display, bank_name_val, pay_date_val, scheme_id_val, blk_val = "", "", "", "", ""

                for label, kws, excl, css_cls, is_sensitive in priority_map:
                    val, matched_col = get_val_by_keywords(clean_details, kws, excl)
                    if val and matched_col not in used_cols:
                        if "तिथि" in label:
                            val = clean_date_str(val)
                            pay_date_val = val
                        display_val = mask_sensitive(val, show_full_numbers) if is_sensitive else val
                        if "भुगतान प्राप्त खाता" in label and not paid_acc_display:
                            paid_acc_display = display_val
                        if label == "बैंक का नाम" and not bank_name_val:
                            bank_name_val = display_val
                        if label == "स्कीम / राशन आईडी" and not scheme_id_val:
                            scheme_id_val = display_val
                        if label == "प्रखंड (Block)" and not blk_val:
                            blk_val = display_val
                        card_fields.append((label, display_val))
                        used_cols.add(matched_col)
                        grid_items_html += (
                            f'<div class="{css_cls}"><div class="info-label">{html.escape(label)}</div>'
                            f'<div class="info-value">{html.escape(display_val)}</div></div>'
                        )

                if success_sheet_flag:
                    display_status = "Success"
                    header_cls, sol_cls, amt_cls, status_icon = "card-header-success", "solution-box", "amount-badge-success", "✅🎈"
                else:
                    display_status = str(sheet_status)
                    s_low = str(sheet_status).lower()
                    if "dbt" in s_low or "aadhaar" in s_low or "mismatch" in s_low or "pending" in s_low:
                        header_cls, sol_cls, amt_cls, status_icon = "card-header-warn", "solution-box-warn", "amount-badge-warn", "😟"
                    else:
                        header_cls, sol_cls, amt_cls, status_icon = "card-header-error", "solution-box-error", "amount-badge-error", "😔"

                reason_val, _ = get_val_by_keywords(clean_details, ["reason", "remark", "error", "fail"])
                solution_text = get_solution_text(success_sheet_flag, sheet_status, credit_status_val or "", reason_val or "", paid_acc_display)

                if idx == 0:
                    first_popup_payload = {
                        "is_success": success_sheet_flag,
                        "ben_name": ben_name,
                        "month": month,
                        "amount": amount_val or "₹2,500",
                        "status_label": display_status,
                        "paid_acc": paid_acc_display,
                        "bank_name": bank_name_val,
                        "pay_date": pay_date_val,
                        "solution": solution_text
                    }

                card_html = (
                    f'<div class="result-card">'
                    f'<div class="{header_cls}"><div style="font-size:1.15rem; font-weight:800;">📅 माह: {html.escape(str(month))}</div>'
                    f'<div class="status-pill">{status_icon} {html.escape(str(display_status))}</div></div>'
                    f'<div class="ben-strip"><div><div class="ben-name-title">👤 लाभार्थी का नाम</div>'
                    f'<div class="ben-name-val">{html.escape(ben_name or "विवरण नीचे देखें")}</div></div>'
                    f'<div class="{amt_cls}">{html.escape(amount_val or "₹2,500")}</div></div>'
                    f'<div class="info-grid">{grid_items_html}</div>'
                    f'<div class="{sol_cls}">💡 <b>समाधान व अगला कदम:</b> {html.escape(solution_text)}</div></div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

                # --- 3 ACTION BUTTONS: STATUS JPG + WHATSAPP 8521413089 + PRINT ---
                b_col1, b_col2, b_col3 = st.columns(3)
                with b_col1:
                    render_jpg_download_button(month, display_status, success_sheet_flag, ben_name or "N/A", amount_val or "₹2,500", card_fields, solution_text)
                with b_col2:
                    wa_admin_msg = (
                        f"*JMMMSY भुगतान समस्या / जांच अनुरोध ({month})*\n"
                        f"प्रखंड: {blk_val or USER_BLOCK}\n"
                        f"ऑपरेटर: {user['name']} ({user['mobile']})\n"
                        f"लाभार्थी: {ben_name or 'N/A'}\n"
                        f"स्कीम/आईडी: {scheme_id_val or mask_query_for_log(q_label)}\n"
                        f"खाता: {paid_acc_display or 'N/A'}\n"
                        f"स्थिति: {display_status}\n"
                        f"टिप्पणी: {reason_val or solution_text}\n"
                        f"कृपया इस मामले की जांच कर समाधान करने की कृपा करें।"
                    )
                    st.link_button("📲 WhatsApp भेजें (8521413089)", build_district_wa_url(wa_admin_msg), width="stretch")
                with b_col3:
                    render_print_button(month, display_status, ben_name or "N/A", amount_val or "₹2,500", card_fields, solution_text)

                with st.expander("✍️ समस्या / सुधार लिखकर Status JPG के साथ WhatsApp (8521413089) पर भेजें"):
                    st.caption("1️⃣ ऊपर से **📸 Status JPG डाउनलोड करें** → 2️⃣ नीचे अपनी समस्या लिखें → 3️⃣ **WhatsApp (8521413089)** खोलकर डाउनलोड किया JPG अटैच कर दें।")
                    custom_note = st.text_area(
                        "सुधार हेतु संदेश लिखें:",
                        key=f"card_fix_note_{idx}",
                        height=80,
                        placeholder="उदाहरण: इस लाभार्थी का बैंक e-KYC और आधार सीडिंग पूरा हो गया है, कृपया भुगतान हेतु सुधार करें..."
                    )
                    wa_custom_msg = (
                        f"*JMMMSY सुधार अनुरोध ({month})*\n"
                        f"प्रखंड: {blk_val or USER_BLOCK}\n"
                        f"ऑपरेटर: {user['name']} ({user['mobile']})\n"
                        f"लाभार्थी: {ben_name or 'N/A'}\n"
                        f"स्कीम/आईडी: {scheme_id_val or mask_query_for_log(q_label)}\n"
                        f"खाता: {paid_acc_display or 'N/A'}\n"
                        f"वर्तमान स्थिति: {display_status}\n"
                        f"*ऑपरेटर का सुधार संदेश:*\n{custom_note.strip() or 'कृपया इस लाभार्थी के विवरण की जांच कर सुधार करें।'}"
                    )
                    st.link_button("📲 लिखा हुआ संदेश 8521413089 पर WhatsApp करें", build_district_wa_url(wa_custom_msg), type="primary", width="stretch")

                extra_details = {}
                for k, v in clean_details.items():
                    if k not in used_cols:
                        k_low = clean_col_name(k)
                        val_clean = clean_date_str(v)
                        if not show_full_numbers and any(s_kw in k_low for s_kw in ("aadhaar", "aadhar", "uid", "account", "acno", "accno")):
                            val_clean = mask_sensitive(val_clean, False)
                        extra_details[k] = val_clean
                extra_details["डेटा स्रोत फाइल"] = src_file
                extra_details["शीट / श्रेणी"] = sheet_status
                with st.expander("📋 अन्य सभी विवरण देखें (All Details)"):
                    st.dataframe(pd.DataFrame(list(extra_details.items()), columns=["विवरण (Field)", "मान (Value)"]), width="stretch", hide_index=True)

            if should_trigger:
                st.session_state["last_search_state"]["trigger_effects"] = False
                if first_popup_payload:
                    show_status_popup(first_popup_payload)
        else:
            if should_trigger:
                st.session_state["last_search_state"]["trigger_effects"] = False
            blk_hint = "" if IS_ALL_BLOCKS else f"<li><b>प्रखंड सीमा:</b> आपकी आईडी केवल <b>{html.escape(USER_BLOCK)}</b> प्रखंड के रिकॉर्ड देखने के लिए अधिकृत है।</li>"
            st.markdown(
                '<div class="notfound-card">'
                '<div class="notfound-title">😔 कोई रिकॉर्ड नहीं मिला — कृपया इन बातों की जांच करें:</div>'
                '<ul class="notfound-list">'
                '<li><b>नंबर की जांच करें:</b> आधार संख्या, बैंक खाता संख्या या स्कीम आईडी बिना किसी स्पेस के सही से दर्ज करें।</li>'
                '<li><b>दूसरे नंबर से प्रयास करें:</b> यदि एक नंबर से रिकॉर्ड न मिले, तो <b>बैंक खाता संख्या</b> या <b>स्कीम आईडी</b> डालकर खोजें।</li>'
                '<li><b>नाम से खोजें:</b> ऊपर <b>👤 नाम से खोजें</b> विकल्प चुनकर लाभार्थी के नाम से जांच करें।</li>'
                f'{blk_hint}</ul></div>',
                unsafe_allow_html=True
            )
            nf_note = st.text_input("✍️ रिकॉर्ड न मिलने पर 8521413089 को संदेश लिखें:", key="nf_wa_note", placeholder="लाभार्थी का नाम और समस्या लिखें...")
            nf_msg = (
                f"*JMMMSY रिकॉर्ड Not Found शिकायत*\n"
                f"प्रखंड: {USER_BLOCK}\n"
                f"ऑपरेटर: {user['name']} ({user['mobile']})\n"
                f"खोजा गया विवरण: {mask_query_for_log(q_label)}\n"
                f"माह: {search_state['month']}\n"
                f"संदेश: {nf_note.strip() or 'पोर्टल पर रिकॉर्ड नहीं मिल रहा है, कृपया जांच करें।'}"
            )
            st.link_button("📲 Not Found की सूचना 8521413089 पर WhatsApp करें", build_district_wa_url(nf_msg), width="stretch")

# ==========================================
# TAB 2: BULK STATUS CHECK
# ==========================================
with tab2:
    st.subheader("📑 एक साथ कई लाभार्थियों की स्थिति जांचें (Bulk Check)")
    if not IS_ALL_BLOCKS:
        st.info(f"🔒 यह बल्क जांच केवल **{USER_BLOCK}** प्रखंड के रिकॉर्ड्स पर लागू होगी।")

    b_c1, b_c2 = st.columns([2, 1])
    bulk_text = b_c1.text_area("नंबर यहाँ पेस्ट करें (हर लाइन में एक नंबर, अधिकतम 200):", height=140, placeholder="उदाहरण:\nBJHCH00000001\nBJHCH00000002")
    bulk_file = b_c2.file_uploader("या Excel/CSV फाइल अपलोड करें:", type=["xlsx", "csv"])
    bulk_month = b_c2.selectbox("माह चुनें (Bulk Filter):", ["सभी माह (All Months)"] + avail_months, key="bulk_mo")
    bulk_unmask = b_c2.toggle("🔓 रिपोर्ट में पूरा नंबर दिखाएं", value=False, key="bulk_unmask")

    if st.button("⚡ बल्क जांच शुरू करें (Check All)", type="primary", width="stretch"):
        raw_tokens = []
        if bulk_text.strip():
            raw_tokens.extend(re.split(r"[\n,;]+", bulk_text.strip()))
        if bulk_file is not None:
            try:
                bdf = pd.read_csv(bulk_file, dtype=str) if bulk_file.name.lower().endswith(".csv") else pd.read_excel(bulk_file, dtype=str)
                if not bdf.empty:
                    raw_tokens.extend(bdf.iloc[:, 0].dropna().astype(str).tolist())
            except Exception as e:
                st.error(f"फाइल पढ़ने में त्रुटि: {e}")

        search_ids, seen_ids = [], set()
        for t in raw_tokens:
            c = str(t).strip().replace(" ", "").replace("-", "")
            if c and c not in seen_ids:
                seen_ids.add(c)
                search_ids.append(c)

        if not search_ids:
            st.warning("⚠️ कृपया जांच के लिए कम से कम एक नंबर दर्ज करें या फाइल अपलोड करें।")
        else:
            if len(search_ids) > 200:
                st.info("ℹ️ एक बार में पहले 200 नंबर की जांच की जा रही है।")
                search_ids = search_ids[:200]

            with st.spinner(f"⚡ {len(search_ids)} नंबरों की जांच की जा रही है..."):
                try:
                    conn = get_conn()
                    cur = conn.cursor()
                    b_query = """
                        SELECT payment_month, sheet_status, source_file,
                               search_aadhaar, search_account, search_scheme, search_ration, details
                        FROM beneficiaries
                        WHERE (
                            search_aadhaar = ANY(%s)
                            OR search_account = ANY(%s)
                            OR search_scheme = ANY(%s)
                            OR search_ration = ANY(%s)
                        )
                    """
                    b_params = [search_ids, search_ids, search_ids, search_ids]
                    b_query, b_params = append_block_filter(b_query, b_params, USER_BLOCK)
                    if bulk_month != "सभी माह (All Months)":
                        b_query += " AND payment_month = %s"
                        b_params.append(bulk_month)
                    cur.execute(b_query, tuple(b_params))
                    matched_rows = cur.fetchall()
                    cur.close()
                    conn.close()

                    by_id = {sid: [] for sid in search_ids}
                    for r in matched_rows:
                        m_mo, m_st, m_file, r_aad, r_acc, r_sch, r_rat, r_det = r
                        for key_val in (r_aad, r_acc, r_sch, r_rat):
                            if key_val in by_id:
                                by_id[key_val].append((m_mo, m_st, m_file, r_aad, r_acc, r_sch, r_det))

                    report_rows = []
                    cnt_succ, cnt_err, cnt_nf = 0, 0, 0

                    for sid in search_ids:
                        recs = filter_success_priority(by_id[sid], True)
                        disp_sid = mask_sensitive(sid, bulk_unmask) if len(sid) >= 10 else sid
                        if not recs:
                            cnt_nf += 1
                            report_rows.append({
                                "खोज नंबर": disp_sid, "माह": bulk_month, "लाभार्थी का नाम": "-",
                                "स्थिति (Status)": "Not Found", "राशि": "-", "खाता संख्या": "-",
                                "प्रखंड (Block)": "-", "कारण / टिप्पणी": "कोई रिकॉर्ड नहीं मिला"
                            })
                        else:
                            for m_mo, m_st, m_file, c_det, is_ok in recs:
                                if is_ok:
                                    cnt_succ += 1
                                else:
                                    cnt_err += 1
                                b_name, _ = get_val_by_keywords(
                                    c_det,
                                    ["fullnameinenglish2", "fullnameinenglish", "favoringasperbank1", "applicantname", "beneficiaryname", "name"],
                                    exclude=["bank", "branch", "father", "husband", "block", "panchayat", "village", "district", "state", "scheme"]
                                )
                                b_amt, _ = get_val_by_keywords(c_det, ["creditamount", "amount", "amt"])
                                b_acc, _ = get_val_by_keywords(c_det, ["paidtoaccount", "creditedaccount", "account", "accno", "acno"])
                                b_blk, _ = get_val_by_keywords(c_det, ["block"])
                                b_rsn, _ = get_val_by_keywords(c_det, ["reason", "remark", "error", "fail"])

                                report_rows.append({
                                    "खोज नंबर": disp_sid, "माह": m_mo, "लाभार्थी का नाम": b_name or "-",
                                    "स्थिति (Status)": "Success" if is_ok else m_st,
                                    "राशि": f"₹{b_amt}" if b_amt and not b_amt.startswith("₹") else (b_amt or "₹2,500"),
                                    "खाता संख्या": mask_sensitive(b_acc, bulk_unmask) if b_acc else "-",
                                    "प्रखंड (Block)": b_blk or "-",
                                    "कारण / टिप्पणी": "भुगतान सफल" if is_ok else (b_rsn or m_st)
                                })

                    record_search_event(user, "Bulk Search", f"{len(search_ids)} IDs ({bulk_month})", cnt_succ + cnt_err)
                    res_df = pd.DataFrame(report_rows)
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("कुल जांच", len(search_ids))
                    m2.metric("✅ Success", cnt_succ)
                    m3.metric("⚠️ Error / Mismatch", cnt_err)
                    m4.metric("🔍 Not Found", cnt_nf)

                    st.dataframe(res_df, width="stretch", hide_index=True)
                    st.download_button(
                        label="📥 बल्क जांच रिपोर्ट Excel (.xlsx) डाउनलोड करें",
                        data=to_excel_bytes(res_df),
                        file_name=f"JMMMSY_Bulk_{USER_BLOCK}_{ist_now('%Y%m%d_%H%M')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                except Exception as e:
                    st.error(f"बल्क जांच में त्रुटि: {e}")

# ==========================================
# SUMMARY REPORT TAB (FOR DISTRICT & BLOCK CHECK-ONLY LOGINS)
# ==========================================
if tab_report is not None:
    with tab_report:
        rep_title = "📊 जिला (सभी प्रखंड) — भुगतान सारांश रिपोर्ट" if USER_ROLE == "DISTRICT" else f"📊 {USER_BLOCK} प्रखंड — भुगतान सारांश रिपोर्ट"
        st.subheader(rep_title)
        rep_month = st.selectbox("माह चुनें:", ["सभी माह (All Months)"] + avail_months, key="blk_rep_mo")
        if st.button("📈 सारांश रिपोर्ट लोड करें", type="primary", width="stretch"):
            with st.spinner("रिपोर्ट तैयार हो रही है..."):
                try:
                    conn = get_conn()
                    q = "SELECT payment_month AS माह, sheet_status AS श्रेणी, COUNT(*) AS कुल_रिकॉर्ड FROM beneficiaries WHERE 1=1"
                    p = []
                    q, p = append_block_filter(q, p, USER_BLOCK)
                    if rep_month != "सभी माह (All Months)":
                        q += " AND payment_month = %s"
                        p.append(rep_month)
                    q += " GROUP BY payment_month, sheet_status ORDER BY कुल_रिकॉर्ड DESC;"
                    rep_df = pd.read_sql_query(q, conn, params=tuple(p) if p else None)
                    conn.close()

                    if not rep_df.empty:
                        st.bar_chart(rep_df.set_index("श्रेणी")["कुल_रिकॉर्ड"])
                        st.dataframe(rep_df, width="stretch", hide_index=True)
                        st.download_button(
                            label="📥 रिपोर्ट Excel (.xlsx) डाउनलोड करें",
                            data=to_excel_bytes(rep_df),
                            file_name=f"JMMMSY_{USER_BLOCK}_Report.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            width="stretch"
                        )
                    else:
                        st.info("इस श्रेणी के लिए कोई सारांश डेटा उपलब्ध नहीं है।")
                except Exception as e:
                    st.error(f"रिपोर्ट त्रुटि: {e}")

# ==========================================
# SUPER ADMIN ONLY: USERS + SEARCH ACTIVITY + LOGIN HISTORY
# ==========================================
if tab_users is not None:
    with tab_users:
        st.subheader("👥 जिला एवं प्रखंड लॉगिन प्रबंधन")
        known_blocks = get_known_blocks()

        with st.expander("➕ नया ब्लॉक / जिला / एडमिन लॉगिन बनाएं", expanded=False):
            with st.form("add_user_form", clear_on_submit=True):
                u1, u2, u3 = st.columns(3)
                new_mob = u1.text_input("📱 मोबाइल नंबर / लॉगिन आईडी:", max_chars=30, placeholder="10 अंकों का नंबर")
                new_name = u2.text_input("👤 अधिकारी / ऑपरेटर का नाम:", placeholder="उदाहरण: प्रखंड ऑपरेटर इटखोरी")
                new_role = u3.selectbox("🛡️ भूमिका (Role):", ["BLOCK", "DISTRICT", "ADMIN"])

                u4, u5, u6 = st.columns(3)
                sel_blk = u4.selectbox("🏘️ प्रखंड चुनें (Block Role के लिए):", known_blocks + ["अन्य (नीचे लिखें)"])
                custom_blk = u5.text_input("✏️ कस्टम प्रखंड नाम (यदि 'अन्य' चुना हो):", placeholder="Excel जैसा नाम लिखें")
                new_pwd = u6.text_input("🔑 शुरुआती पासवर्ड:", type="password", placeholder="कम से कम 6 अक्षर")

                if st.form_submit_button("✅ नया लॉगिन सेव करें", type="primary", width="stretch"):
                    clean_m = normalize_login_id(new_mob)
                    assigned_blk = "ALL" if new_role in ("DISTRICT", "ADMIN") else (custom_blk.strip().upper() if sel_blk == "अन्य (नीचे लिखें)" else sel_blk)
                    if not clean_m:
                        st.error("⚠️ कृपया सही मोबाइल नंबर या लॉगिन आईडी दर्ज करें।")
                    elif not new_name.strip():
                        st.error("⚠️ कृपया अधिकारी/ऑपरेटर का नाम दर्ज करें।")
                    elif new_role == "BLOCK" and not assigned_blk:
                        st.error("⚠️ कृपया प्रखंड (Block) चुनें या लिखें।")
                    elif len(new_pwd) < 6:
                        st.error("⚠️ पासवर्ड कम से कम 6 अक्षर का होना चाहिए।")
                    else:
                        try:
                            conn = get_conn()
                            cur = conn.cursor()
                            cur.execute("""
                                INSERT INTO portal_users (mobile_number, full_name, role, assigned_block, password_hash, is_active, created_at)
                                VALUES (%s, %s, %s, %s, %s, TRUE, %s);
                            """, (clean_m, new_name.strip(), new_role, assigned_blk, hash_password(new_pwd), ist_now("%Y-%m-%d %H:%M")))
                            conn.commit()
                            cur.close()
                            conn.close()
                            st.success(f"🎉 लॉगिन **{clean_m}** ({new_role} - {assigned_blk}) बन गया है!")
                            st.rerun()
                        except psycopg2.errors.UniqueViolation:
                            st.error("❌ यह मोबाइल नंबर / आईडी पहले से पंजीकृत है!")
                        except Exception as e:
                            st.error(f"त्रुटि: {e}")

        st.markdown("#### 📋 पंजीकृत लॉगिन सूची")
        try:
            conn = get_conn()
            users_df = pd.read_sql_query("""
                SELECT mobile_number AS लॉगिन_आईडी, full_name AS नाम, role AS भूमिका,
                       assigned_block AS प्रखंड,
                       CASE WHEN is_active THEN '🟢 Active' ELSE '🔴 Inactive' END AS स्थिति,
                       created_at AS बनाया_गया
                FROM portal_users ORDER BY role ASC, assigned_block ASC;
            """, conn)
            conn.close()
            st.dataframe(users_df, width="stretch", hide_index=True)

            if not users_df.empty:
                with st.expander("🔧 यूजर मैनेज करें (Password Reset / Active-Inactive / Delete)", expanded=False):
                    mob_options = [f"{r['लॉगिन_आईडी']} — {r['नाम']} ({r['भूमिका']} / {r['प्रखंड']})" for _, r in users_df.iterrows()]
                    chosen_mob = st.selectbox("यूजर चुनें:", mob_options).split(" — ")[0].strip()

                    m_c1, m_c2, m_c3 = st.columns([1.6, 1, 1])
                    with m_c1:
                        reset_pwd_val = st.text_input("नया पासवर्ड (Reset के लिए):", type="password", key="rst_p")
                        if st.button("🔑 पासवर्ड रीसेट करें", width="stretch"):
                            if len(reset_pwd_val) < 6:
                                st.error("पासवर्ड कम से कम 6 अक्षर का होना चाहिए।")
                            else:
                                conn = get_conn()
                                cur = conn.cursor()
                                cur.execute("UPDATE portal_users SET password_hash = %s WHERE mobile_number = %s;", (hash_password(reset_pwd_val), chosen_mob))
                                conn.commit()
                                cur.close()
                                conn.close()
                                st.success(f"✅ {chosen_mob} का पासवर्ड बदल दिया गया है।")
                    with m_c2:
                        st.write(""); st.write("")
                        if st.button("🔄 Active / Inactive बदलें", width="stretch"):
                            if chosen_mob.lower() == user["mobile"].lower():
                                st.warning("आप अपनी खुद की लॉगिन आईडी बंद नहीं कर सकते।")
                            else:
                                conn = get_conn()
                                cur = conn.cursor()
                                cur.execute("UPDATE portal_users SET is_active = NOT is_active WHERE mobile_number = %s;", (chosen_mob,))
                                conn.commit()
                                cur.close()
                                conn.close()
                                st.rerun()
                    with m_c3:
                        st.write(""); st.write("")
                        if st.button("🗑️ लॉगिन डिलीट करें", width="stretch"):
                            if chosen_mob.lower() == user["mobile"].lower():
                                st.warning("आप अपनी खुद की लॉगिन आईडी डिलीट नहीं कर सकते।")
                            else:
                                conn = get_conn()
                                cur = conn.cursor()
                                cur.execute("DELETE FROM portal_users WHERE mobile_number = %s;", (chosen_mob,))
                                conn.commit()
                                cur.close()
                                conn.close()
                                st.rerun()
        except Exception as e:
            st.error(f"यूजर सूची त्रुटि: {e}")

        # --- BLOCK-WISE SEARCH ACTIVITY LOG ---
        st.divider()
        st.subheader("🔍 ब्लॉक-वाइज सर्च एक्टिविटी लॉग (आज और कुल सर्च)")
        try:
            today_ist = ist_now("%d-%m-%Y")
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("SELECT DISTINCT search_date FROM search_logs ORDER BY search_date DESC LIMIT 30;")
            avail_dates = [r[0] for r in cur.fetchall() if r[0]]
            cur.execute("SELECT DISTINCT assigned_block FROM search_logs ORDER BY 1;")
            s_log_blocks = [r[0] for r in cur.fetchall() if r[0]]
            cur.close()

            sf1, sf2 = st.columns(2)
            sel_s_date = sf1.selectbox("📅 तारीख चुनें:", [f"आज ({today_ist})", "सभी दिन (All Dates)"] + [d for d in avail_dates if d != today_ist], key="s_date_f")
            sel_s_blk = sf2.selectbox("🏘️ प्रखंड चुनें:", ["सभी प्रखंड (All)"] + s_log_blocks, key="s_blk_f")

            blk_sum_df = pd.read_sql_query("""
                SELECT assigned_block AS प्रखंड,
                       COUNT(*) FILTER (WHERE search_date = %s) AS आज_के_सर्च,
                       COUNT(*) AS कुल_सर्च,
                       COUNT(*) FILTER (WHERE results_count > 0) AS रिकॉर्ड_मिले,
                       MAX(searched_at) AS आखिरी_सर्च
                FROM search_logs GROUP BY assigned_block
                ORDER BY आज_के_सर्च DESC, कुल_सर्च DESC;
            """, conn, params=(today_ist,))

            if not blk_sum_df.empty:
                sm1, sm2, sm3 = st.columns(3)
                sm1.metric("⚡ आज कुल सर्च", int(blk_sum_df["आज_के_सर्च"].sum()))
                sm2.metric("📊 कुल सर्च (All Time)", int(blk_sum_df["कुल_सर्च"].sum()))
                sm3.metric("🏘️ आज एक्टिव प्रखंड", int((blk_sum_df["आज_के_सर्च"] > 0).sum()))
                st.bar_chart(blk_sum_df.set_index("प्रखंड")[["आज_के_सर्च", "कुल_सर्च"]])
                st.dataframe(blk_sum_df, width="stretch", hide_index=True)

                det_q = """
                    SELECT searched_at AS समय_IST, mobile_number AS लॉगिन_आईडी, full_name AS नाम,
                           assigned_block AS प्रखंड, search_type AS खोज_प्रकार,
                           search_query AS खोज_विवरण, results_count AS मिले_रिकॉर्ड
                    FROM search_logs WHERE 1=1
                """
                det_p = []
                if sel_s_date.startswith("आज ("):
                    det_q += " AND search_date = %s"; det_p.append(today_ist)
                elif sel_s_date != "सभी दिन (All Dates)":
                    det_q += " AND search_date = %s"; det_p.append(sel_s_date)
                if sel_s_blk != "सभी प्रखंड (All)":
                    det_q += " AND assigned_block = %s"; det_p.append(sel_s_blk)
                det_q += " ORDER BY id DESC LIMIT 300;"
                det_s_df = pd.read_sql_query(det_q, conn, params=tuple(det_p) if det_p else None)

                with st.expander("📋 विस्तृत सर्च लॉग देखें", expanded=False):
                    st.dataframe(det_s_df, width="stretch", hide_index=True)

                sc1, sc2 = st.columns([2, 1])
                with sc1:
                    st.download_button(
                        label="📥 ब्लॉक-वाइज सर्च रिपोर्ट Excel (.xlsx) डाउनलोड करें",
                        data=to_excel_bytes(det_s_df if not det_s_df.empty else blk_sum_df),
                        file_name=f"JMMMSY_Search_Activity_{ist_now('%Y%m%d_%H%M')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                with sc2:
                    if st.button("🗑️ सर्च लॉग साफ़ करें", width="stretch"):
                        c_del = conn.cursor()
                        c_del.execute("DELETE FROM search_logs;")
                        conn.commit()
                        c_del.close()
                        conn.close()
                        st.rerun()
            else:
                st.info("अभी तक किसी प्रखंड द्वारा कोई सर्च नहीं किया गया है।")
            conn.close()
        except Exception as e:
            st.error(f"सर्च एक्टिविटी त्रुटि: {e}")

        # --- LOGIN HISTORY ---
        st.divider()
        st.subheader("📜 लॉगिन हिस्ट्री (किसने कब लॉगिन किया)")
        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("SELECT DISTINCT assigned_block FROM login_logs ORDER BY 1;")
            log_blocks = [r[0] for r in cur.fetchall() if r[0]]
            cur.close()

            lf1, lf2, lf3 = st.columns([1.2, 1.2, 1])
            f_block = lf1.selectbox("🏘️ प्रखंड फ़िल्टर:", ["सभी प्रखंड (All)"] + log_blocks, key="log_blk_f")
            f_status = lf2.selectbox("📌 स्थिति फ़िल्टर:", ["सभी (All)", "Success", "Failed", "Deactivated"], key="log_st_f")
            f_limit = lf3.selectbox("🔢 रिकॉर्ड संख्या:", [50, 100, 300, 500], index=1, key="log_lim_f")

            log_q = "SELECT logged_at AS समय_IST, mobile_number AS लॉगिन_आईडी, full_name AS नाम, role AS भूमिका, assigned_block AS प्रखंड, login_status AS स्थिति FROM login_logs WHERE 1=1"
            log_params = []
            if f_block != "सभी प्रखंड (All)":
                log_q += " AND assigned_block = %s"; log_params.append(f_block)
            if f_status != "सभी (All)":
                log_q += " AND login_status ILIKE %s"; log_params.append(f"%{f_status}%")
            log_q += " ORDER BY id DESC LIMIT %s;"; log_params.append(int(f_limit))

            logs_hist_df = pd.read_sql_query(log_q, conn, params=tuple(log_params))
            conn.close()

            if not logs_hist_df.empty:
                st.dataframe(logs_hist_df, width="stretch", hide_index=True)
                dl_c1, dl_c2 = st.columns([2, 1])
                with dl_c1:
                    st.download_button(
                        label="📥 लॉगिन हिस्ट्री Excel (.xlsx) डाउनलोड करें",
                        data=to_excel_bytes(logs_hist_df),
                        file_name=f"JMMMSY_Login_History_{ist_now('%Y%m%d_%H%M')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                with dl_c2:
                    if st.button("🗑️ लॉगिन हिस्ट्री साफ़ करें", width="stretch"):
                        conn = get_conn()
                        cur = conn.cursor()
                        cur.execute("DELETE FROM login_logs;")
                        conn.commit()
                        cur.close()
                        conn.close()
                        st.rerun()
            else:
                st.info("अभी तक कोई लॉगिन हिस्ट्री दर्ज नहीं हुई है।")
        except Exception as e:
            st.error(f"लॉगिन हिस्ट्री त्रुटि: {e}")

# ==========================================
# SUPER ADMIN ONLY: UPLOAD, FILE-WISE DELETE & ANALYTICS
# ==========================================
if tab_admin is not None:
    with tab_admin:
        db_size = get_db_size_mb()
        st.markdown(
            f'<div class="metric-box">'
            f'<b>☁️ Supabase क्लाउड स्टोरेज:</b> {db_size} MB / 500 MB (Free Tier)  |  '
            f'<b>💾 स्मार्ट स्टोरेज मोड:</b> चालू ✅'
            f'</div>',
            unsafe_allow_html=True
        )
        if db_size > 380:
            st.warning(f"⚠️ स्टोरेज {db_size} MB तक पहुंच गया है। नया माह अपलोड करने से पहले किसी पुरानी/डुप्लीकेट फाइल का डेटा नीचे से डिलीट करें।")

        with st.expander("📊 जिला एवं ब्लॉक-वाइज सारांश डैशबोर्ड (Excel Export)", expanded=False):
            dash_month = st.selectbox("रिपोर्ट का माह चुनें:", ["सभी माह (All Months)"] + avail_months, key="dash_mo")
            if st.button("📈 लाइव जिला रिपोर्ट लोड करें", width="stretch"):
                with st.spinner("डेटाबेस से सारांश तैयार किया जा रहा है..."):
                    try:
                        conn = get_conn()
                        where_sql = "" if dash_month == "सभी माह (All Months)" else "WHERE payment_month = %s"
                        q_params_sheet = () if dash_month == "सभी माह (All Months)" else (dash_month,)

                        sheet_df = pd.read_sql_query(
                            f"SELECT payment_month AS माह, sheet_status AS श्रेणी, COUNT(*) AS कुल_रिकॉर्ड FROM beneficiaries {where_sql} GROUP BY payment_month, sheet_status ORDER BY कुल_रिकॉर्ड DESC;",
                            conn,
                            params=q_params_sheet if q_params_sheet else None
                        )

                        blk_params = ["success%", "paid", "success%", "paid"]
                        if dash_month != "सभी माह (All Months)":
                            blk_params.append(dash_month)

                        block_df = pd.read_sql_query(
                            f"""
                            SELECT
                                COALESCE(NULLIF(TRIM(search_block), ''), 'अज्ञात / अन्य') AS प्रखंड,
                                COUNT(*) FILTER (WHERE LOWER(sheet_status) LIKE %s OR LOWER(sheet_status) = %s) AS Success,
                                COUNT(*) FILTER (WHERE NOT (LOWER(sheet_status) LIKE %s OR LOWER(sheet_status) = %s)) AS Error_Ya_Mismatch,
                                COUNT(*) AS कुल
                            FROM beneficiaries
                            {where_sql}
                            GROUP BY 1 ORDER BY कुल DESC;
                            """,
                            conn,
                            params=tuple(blk_params)
                        )
                        conn.close()

                        st.markdown("#### 📂 शीट / श्रेणी अनुसार सारांश")
                        st.dataframe(sheet_df, width="stretch", hide_index=True)

                        if not block_df.empty:
                            st.markdown("#### 🏘️ प्रखंड (Block) अनुसार भुगतान सारांश")
                            st.bar_chart(block_df.set_index("प्रखंड")[["Success", "Error_Ya_Mismatch"]])
                            st.dataframe(block_df, width="stretch", hide_index=True)
                            st.download_button(
                                label="📥 प्रखंड-वाइज Excel रिपोर्ट डाउनलोड करें (.xlsx)",
                                data=to_excel_bytes(block_df),
                                file_name=f"JMMMSY_Block_Summary_{dash_month.replace(' ', '_')}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                width="stretch"
                            )
                    except Exception as e:
                        st.error(f"रिपोर्ट त्रुटि: {e}")

        st.divider()
        st.subheader("📤 मासिक Excel डेटा अपलोड करें (Storage-Saving Mode)")

        col1, col2 = st.columns(2)
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        sel_month = col1.selectbox("माह चुनें (Month)", months, index=datetime.now(IST).month - 1)
        sel_year = col2.selectbox("वर्ष चुनें (Year)", [2024, 2025, 2026, 2027, 2028, 2029, 2030], index=2)
        payment_month_str = f"{sel_month} {sel_year}"

        col3, col4 = st.columns(2)
        file_category = col3.selectbox("फाइल की श्रेणी (Status Category)", ["Auto (File/Sheet ke naam se)", "Success", "Discontinued", "Failed", "DBT / Aadhaar Mismatch"])
        upload_mode = col4.radio("अपलोड मोड:", ["इस माह में जोड़ें (Append)", "इस माह का पुराना डेटा बदलें (Replace)"], index=0)

        save_space_mode = st.checkbox("💾 स्मार्ट स्टोरेज सेविंग मोड (सिर्फ जरूरी ~15 कॉलम सेव करें — 60% कम स्पेस, अनुशंसित)", value=True)
        uploaded_files = st.file_uploader(f"{payment_month_str} की Excel फाइल अपलोड करें (.xlsx)", type=["xlsx"], accept_multiple_files=True)

        if uploaded_files and st.button("🚀 क्लाउड पर सेव करें", type="primary", width="stretch"):
            conn = get_conn()
            cur = conn.cursor()

            if upload_mode == "इस माह का पुराना डेटा बदलें (Replace)":
                cur.execute("DELETE FROM beneficiaries WHERE payment_month = %s", (payment_month_str,))
                cur.execute("DELETE FROM upload_logs WHERE payment_month = %s", (payment_month_str,))
                conn.commit()

            total_saved_all = 0
            progress_bar = st.progress(0)

            for f_idx, uploaded_file in enumerate(uploaded_files):
                with st.spinner(f"Supabase पर अपलोड हो रहा है: {uploaded_file.name} ..."):
                    try:
                        try:
                            all_sheets = pd.read_excel(uploaded_file, sheet_name=None, dtype=str, engine="calamine")
                        except Exception:
                            all_sheets = pd.read_excel(uploaded_file, sheet_name=None, dtype=str, engine="openpyxl")

                        file_rows = 0
                        for sheet_name, df in all_sheets.items():
                            if df.empty:
                                continue

                            df = df.dropna(how="all").copy()
                            df.columns = [str(c).strip() for c in df.columns]
                            df = df.loc[:, ~df.columns.duplicated()]

                            status_label = detect_status(uploaded_file.name, sheet_name, file_category)
                            cols = list(df.columns)
                            aadhaar_col = find_matching_col(cols, ["aadhaar", "aadhar", "uid"])
                            acc_col = find_matching_col(cols, ["account", "accno", "acno", "bankac"])
                            scheme_col = find_matching_col(cols, ["scheme", "beneficiaryid", "benid", "regno", "application"])
                            ration_col = find_matching_col(cols, ["ration", "rcno", "rc"])
                            name_col = find_matching_col(
                                cols,
                                ["fullnameinenglish2", "fullnameinenglish", "favoringasperbank1", "applicantname", "beneficiaryname", "benname", "name"],
                                exclude=["bank", "branch", "father", "husband", "block", "panchayat", "village", "district", "state", "scheme"]
                            )
                            block_col = find_matching_col(cols, ["blockname", "block"])

                            if save_space_mode:
                                keep_cols = select_essential_columns(cols, [aadhaar_col, acc_col, scheme_col, ration_col, name_col, block_col])
                                df = df[keep_cols]

                            batch_size = 5000
                            records = df.to_dict(orient="records")
                            for i in range(0, len(records), batch_size):
                                chunk = records[i:i + batch_size]
                                values = []
                                for rec in chunk:
                                    clean_rec = {
                                        k: clean_date_str(str(v).strip())
                                        for k, v in rec.items()
                                        if pd.notna(v) and str(v).strip() not in ("", "nan", "None", "-")
                                    }
                                    s_aad = clean_rec.get(aadhaar_col, "") if aadhaar_col else ""
                                    s_acc = clean_rec.get(acc_col, "") if acc_col else ""
                                    s_sch = clean_rec.get(scheme_col, "") if scheme_col else ""
                                    s_rat = clean_rec.get(ration_col, "") if ration_col else ""
                                    s_nam = clean_rec.get(name_col, "") if name_col else ""
                                    s_blk = clean_rec.get(block_col, "") if block_col else ""
                                    values.append((
                                        payment_month_str, status_label, uploaded_file.name,
                                        s_aad, s_acc, s_sch, s_rat, s_nam, s_blk,
                                        json.dumps(clean_rec, ensure_ascii=False, separators=(",", ":"))
                                    ))

                                execute_values(
                                    cur,
                                    """
                                    INSERT INTO beneficiaries
                                    (payment_month, sheet_status, source_file, search_aadhaar, search_account, search_scheme, search_ration, search_name, search_block, details)
                                    VALUES %s
                                    """,
                                    values
                                )
                                conn.commit()

                            file_rows += len(records)
                            total_saved_all += len(records)
                            del df, records
                            gc.collect()

                        cur.execute("""
                            INSERT INTO upload_logs (payment_month, file_name, category, total_records, uploaded_at)
                            VALUES (%s, %s, %s, %s, %s)
                        """, (payment_month_str, uploaded_file.name, file_category, file_rows, ist_now("%Y-%m-%d %H:%M")))
                        conn.commit()

                    except Exception as e:
                        conn.rollback()
                        st.error(f"{uploaded_file.name} में त्रुटि: {e}")

                progress_bar.progress((f_idx + 1) / len(uploaded_files))

            cur.close()
            conn.close()
            get_portal_stats.clear()
            get_known_blocks.clear()
            if total_saved_all > 0:
                st.success(f"🎉 {payment_month_str} के कुल {total_saved_all:,} रिकॉर्ड स्मार्ट स्टोरेज मोड में सेव हो गए!")

        st.divider()
        st.subheader("📁 अपलोड की गई फाइलों का रिकॉर्ड एवं फाइल-वाइज डिलीट")
        try:
            conn = get_conn()
            logs_df = pd.read_sql_query(
                "SELECT id, payment_month AS माह, file_name AS फाइल, category AS श्रेणी, total_records AS रिकॉर्ड, uploaded_at AS समय FROM upload_logs ORDER BY id DESC",
                conn
            )
            conn.close()

            if not logs_df.empty:
                st.dataframe(logs_df.drop(columns=["id"]), width="stretch", hide_index=True)

                # --- FILE-WISE DELETE ---
                with st.expander("🗑️ किसी एक Excel फाइल का डेटा अलग से डिलीट करें (File-wise Delete)", expanded=True):
                    unique_files_df = logs_df.drop_duplicates(subset=["माह", "फाइल"])
                    file_options = [
                        f"{r['माह']}  ||  {r['फाइल']}  ({int(r['रिकॉर्ड']):,} रिकॉर्ड)"
                        for _, r in unique_files_df.iterrows()
                    ]
                    sel_file_opt = st.selectbox("डिलीट करने के लिए Excel फाइल चुनें:", file_options, key="del_file_sel")
                    chosen_mo = sel_file_opt.split("  ||  ")[0].strip()
                    chosen_fn = sel_file_opt.split("  ||  ")[1].rsplit("  (", 1)[0].strip()

                    if st.button(f"🗑️ सिर्फ '{chosen_fn}' ({chosen_mo}) का डेटा डिलीट करें", type="primary", width="stretch"):
                        with st.spinner(f"'{chosen_fn}' के रिकॉर्ड हटाए जा रहे हैं..."):
                            conn = get_conn()
                            cur = conn.cursor()
                            cur.execute(
                                "DELETE FROM beneficiaries WHERE payment_month = %s AND source_file = %s;",
                                (chosen_mo, chosen_fn)
                            )
                            del_cnt = cur.rowcount
                            cur.execute(
                                "DELETE FROM upload_logs WHERE payment_month = %s AND file_name = %s;",
                                (chosen_mo, chosen_fn)
                            )
                            conn.commit()
                            cur.close()
                            conn.close()
                            get_portal_stats.clear()
                            get_known_blocks.clear()
                            st.success(f"✅ '{chosen_fn}' के कुल {del_cnt:,} रिकॉर्ड डिलीट हो गए!")
                            st.rerun()

                # --- MONTH-WISE DELETE ---
                uploaded_months = sorted(logs_df["माह"].unique().tolist())
                with st.expander("🗑️ किसी पूरे माह का डेटा एक साथ डिलीट करें (Month-wise Delete)"):
                    del_month = st.selectbox("हटाने के लिए माह चुनें:", uploaded_months, key="del_mo_sel")
                    if st.button(f"'{del_month}' का पूरा डेटा हटाएं", width="stretch"):
                        conn = get_conn()
                        cur = conn.cursor()
                        cur.execute("DELETE FROM beneficiaries WHERE payment_month = %s", (del_month,))
                        cur.execute("DELETE FROM upload_logs WHERE payment_month = %s", (del_month,))
                        conn.commit()
                        cur.close()
                        conn.close()
                        get_portal_stats.clear()
                        get_known_blocks.clear()
                        st.success(f"✅ {del_month} का पूरा डेटा हटा दिया गया है।")
                        st.rerun()
            else:
                st.info("अभी तक किसी भी महीने का डेटा अपलोड नहीं किया गया है।")
        except Exception as e:
            st.error(f"फाइल रिकॉर्ड लोड करने में त्रुटि: {e}")

# --- FOOTER ---
st.markdown(
    '<div class="footer-bar">🌿 झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY) • जिला सामाजिक सुरक्षा कोषांग, चतरा • सुरक्षित क्लाउड पोर्टल</div>',
    unsafe_allow_html=True
)
