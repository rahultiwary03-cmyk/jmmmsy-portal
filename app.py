import streamlit as st
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import urllib.parse
import json
import gc
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="JMMMSY Payment Status Portal",
    page_icon="🌿",
    layout="centered"
)

# --- CUSTOM GREEN & COLOURFUL THEME CSS ---
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #ECFDF5 0%, #F0FDF4 50%, #FFFFFF 100%);
    }
    .hero-banner {
        background: linear-gradient(135deg, #065F46 0%, #059669 50%, #10B981 100%);
        padding: 24px 20px;
        border-radius: 16px;
        color: white;
        text-align: center;
        box-shadow: 0 8px 20px rgba(5, 150, 105, 0.25);
        margin-bottom: 20px;
    }
    .hero-banner h1 { color: #FFFFFF !important; font-size: 1.7rem; margin: 0; font-weight: 800; }
    .hero-banner p { color: #D1FAE5 !important; font-size: 1rem; margin-top: 6px; margin-bottom: 0; }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; background-color: #D1FAE5; padding: 6px; border-radius: 12px; }
    .stTabs [data-baseweb="tab"] { border-radius: 8px; font-weight: 700; color: #065F46; padding: 8px 16px; }
    .stTabs [aria-selected="true"] { background-color: #059669 !important; color: #FFFFFF !important; }
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #059669, #10B981) !important;
        color: white !important; border: none !important; border-radius: 10px !important;
        font-weight: 700 !important; padding: 0.6rem 1.2rem !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
    }
    .badge-success { background-color: #DCFCE7; color: #166534; border: 1px solid #4ADE80; padding: 6px 14px; border-radius: 20px; font-weight: 700; display: inline-block; }
    .badge-error { background-color: #FEE2E2; color: #991B1B; border: 1px solid #F87171; padding: 6px 14px; border-radius: 20px; font-weight: 700; display: inline-block; }
    .badge-warn { background-color: #FEF3C7; color: #92400E; border: 1px solid #FBBF24; padding: 6px 14px; border-radius: 20px; font-weight: 700; display: inline-block; }
    .metric-box { background: #FFFFFF; border-left: 5px solid #10B981; padding: 12px 16px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 12px; }
</style>
""", unsafe_allow_html=True)

ADMIN_PASSWORD = "admin123"  # Isko baad mein badal lein

# --- SUPABASE DATABASE CONNECTION ---
def get_conn():
    if "DATABASE_URL" not in st.secrets:
        st.error("❌ Streamlit Secrets mein `DATABASE_URL` set nahi hai!")
        st.stop()
    return psycopg2.connect(st.secrets["DATABASE_URL"])

def init_db():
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
            details JSONB
        );
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_aadhaar ON beneficiaries(search_aadhaar);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_account ON beneficiaries(search_account);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_scheme ON beneficiaries(search_scheme);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ration ON beneficiaries(search_ration);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_month ON beneficiaries(payment_month);")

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
    conn.commit()
    cur.close()
    conn.close()

try:
    init_db()
except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

# --- HELPER FUNCTIONS ---
def clean_col_name(col):
    return str(col).strip().lower().replace(" ", "_").replace("/", "_").replace("-", "_")

def find_matching_col(columns, keywords):
    for col in columns:
        c_low = clean_col_name(col)
        for kw in keywords:
            if kw in c_low:
                return col
    return None

def detect_status(file_name, sheet_name, selected_cat):
    if selected_cat != "Auto (File/Sheet ke naam se)":
        return selected_cat
    combined = f"{file_name} {sheet_name}".lower()
    if "success" in combined or "sucess" in combined or "paid" in combined:
        return "Success"
    elif "discontinue" in combined or "discountine" in combined or "reject" in combined:
        return "Discontinued"
    elif "dbt" in combined or "npci" in combined or "aadhaar" in combined:
        return "DBT / Aadhaar Mismatch"
    elif "fail" in combined:
        return "Failed"
    else:
        return f"{sheet_name}"

def get_solution_text(status, reason=""):
    s = str(status).lower()
    if "success" in s or "sucess" in s or "paid" in s:
        return "✅ भुगतान सफल रहा है। किसी कार्रवाई की आवश्यकता नहीं है।"
    elif "discontinue" in s or "discountine" in s or "reject" in s:
        return f"⚠️ पोर्टल से निरस्त (Discontinued): {reason if reason else 'विवरण देखें'}। समाधान: संबंधित वैध दस्तावेज लेकर प्रखंड/अंचल कार्यालय (Block Office) में संपर्क कर सुधार करवाएं।"
    elif "dbt" in s or "aadhaar" in s or "npci" in s or "seed" in s:
        return "⚠️ आधार/DBT सीडिंग समस्या: अपने बैंक शाखा में जाकर आधार को NPCI/DBT से लिंक (Seed) करवाएं।"
    else:
        return "⚠️ भुगतान विफल (Failed): कृपया अपने बैंक खाते की e-KYC, आधार सीडिंग और प्रखंड कार्यालय में विवरण की जांच करवाएं।"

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

# --- HEADER BANNER ---
st.markdown("""
    <div class="hero-banner">
        <h1>🌿 झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h1>
        <p>मासिक भुगतान स्थिति एवं स्थायी (Permanent) खोज पोर्टल</p>
    </div>
""", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["🔍 भुगतान स्थिति खोजें", "📤 एडमिन: मासिक Excel अपलोड"])

# ==========================================
# TAB 1: SEARCH BENEFICIARY STATUS
# ==========================================
with tab1:
    search_val = st.text_input(
        "आधार संख्या / बैंक खाता संख्या / राशन कार्ड / स्कीम आईडी दर्ज करें:",
        placeholder="उदाहरण: 202004974662 या खाता संख्या..."
    ).strip()

    if st.button("🔍 स्थिति खोजें", type="primary", width="stretch"):
        if not search_val:
            st.warning("कृपया खोजने के लिए कोई नंबर दर्ज करें।")
        else:
            try:
                conn = get_conn()
                cur = conn.cursor()
                cur.execute("""
                    SELECT payment_month, sheet_status, source_file, details
                    FROM beneficiaries
                    WHERE search_aadhaar = %s
                       OR search_account = %s
                       OR search_scheme = %s
                       OR search_ration = %s
                    ORDER BY id DESC
                """, (search_val, search_val, search_val, search_val))
                rows = cur.fetchall()
                cur.close()
                conn.close()

                if rows:
                    st.success(f"🎉 कुल {len(rows)} रिकॉर्ड मिले:")

                    for month, status, src_file, details_dict in rows:
                        s_low = str(status).lower()
                        if "success" in s_low or "sucess" in s_low or "paid" in s_low:
                            badge_html = f'<span class="badge-success">✅ {status}</span>'
                        elif "dbt" in s_low or "aadhaar" in s_low:
                            badge_html = f'<span class="badge-warn">⚠️ {status}</span>'
                        else:
                            badge_html = f'<span class="badge-error">❌ {status}</span>'

                        with st.container(border=True):
                            col_a, col_b = st.columns([2, 1])
                            col_a.markdown(f"### 📅 माह: {month}")
                            col_b.markdown(f"<div style='text-align:right; margin-top:8px;'>{badge_html}</div>", unsafe_allow_html=True)

                            clean_details = {
                                k: str(v) for k, v in (details_dict or {}).items()
                                if v is not None and str(v).strip() not in ("", "nan", "None")
                            }
                            clean_details["डेटा स्रोत फाइल"] = src_file

                            st.dataframe(
                                pd.DataFrame(list(clean_details.items()), columns=["विवरण (Field)", "मान (Value)"]),
                                width="stretch",
                                hide_index=True
                            )

                            reason_col = find_matching_col(list(clean_details.keys()), ["reason", "remark", "error", "fail"])
                            reason_val = clean_details.get(reason_col, "") if reason_col else ""
                            st.info(get_solution_text(status, reason_val))

                            wa_msg = f"JMMMSY भुगतान विवरण ({month})\nस्थिति: {status}\nखोज नंबर: {search_val}"
                            wa_url = f"https://wa.me/?text={urllib.parse.quote(wa_msg)}"
                            st.link_button("📲 व्हाट्सएप पर विवरण भेजें", wa_url)
                else:
                    st.warning("कोई रिकॉर्ड नहीं मिला। कृपया नंबर सही से जांचें।")
            except Exception as e:
                st.error(f"त्रुटि: {e}")

# ==========================================
# TAB 2: ADMIN MONTHLY EXCEL UPLOAD
# ==========================================
with tab2:
    pwd = st.text_input("एडमिन पासवर्ड दर्ज करें:", type="password")

    if pwd == ADMIN_PASSWORD:
        st.success("✅ एडमिन लॉगिन सफल (Supabase Cloud Connected)")

        db_size = get_db_size_mb()
        st.markdown(f"""
            <div class="metric-box">
                <b>☁️ Supabase क्लाउड स्टोरेज:</b> {db_size} MB / 500 MB (Free Tier)  | 
                <b>💡 सुझाव:</b> बड़ी फाइलें एक-एक करके <b>Append</b> मोड में अपलोड करें।
            </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]
        sel_month = col1.selectbox("माह चुनें (Month)", months, index=datetime.now().month - 1)
        sel_year = col2.selectbox("वर्ष चुनें (Year)", [2024, 2025, 2026, 2027, 2028, 2029, 2030], index=2)
        payment_month_str = f"{sel_month} {sel_year}"

        col3, col4 = st.columns(2)
        file_category = col3.selectbox(
            "फाइल की श्रेणी (Status Category)",
            ["Auto (File/Sheet ke naam se)", "Success", "Discontinued", "Failed", "DBT / Aadhaar Mismatch"]
        )
        upload_mode = col4.radio(
            "अपलोड मोड:",
            ["इस माह में जोड़ें (Append)", "इस माह का पुराना डेटा बदलें (Replace)"],
            index=0
        )

        uploaded_files = st.file_uploader(
            f"{payment_month_str} की Excel फाइल अपलोड करें (.xlsx)",
            type=["xlsx"],
            accept_multiple_files=True
        )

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
                            acc_col = find_matching_col(cols, ["account", "acc_no", "ac_no", "bank_ac"])
                            scheme_col = find_matching_col(cols, ["scheme", "beneficiary_id", "ben_id", "reg_no", "application"])
                            ration_col = find_matching_col(cols, ["ration", "rc_no", "rc"])

                            batch_size = 5000
                            records = df.to_dict(orient="records")
                            for i in range(0, len(records), batch_size):
                                chunk = records[i:i + batch_size]
                                values = []
                                for rec in chunk:
                                    clean_rec = {k: str(v).strip() for k, v in rec.items() if pd.notna(v) and str(v).strip() != ""}
                                    s_aad = clean_rec.get(aadhaar_col, "") if aadhaar_col else ""
                                    s_acc = clean_rec.get(acc_col, "") if acc_col else ""
                                    s_sch = clean_rec.get(scheme_col, "") if scheme_col else ""
                                    s_rat = clean_rec.get(ration_col, "") if ration_col else ""
                                    values.append((
                                        payment_month_str,
                                        status_label,
                                        uploaded_file.name,
                                        s_aad,
                                        s_acc,
                                        s_sch,
                                        s_rat,
                                        json.dumps(clean_rec, ensure_ascii=False)
                                    ))

                                execute_values(
                                    cur,
                                    """
                                    INSERT INTO beneficiaries
                                    (payment_month, sheet_status, source_file, search_aadhaar, search_account, search_scheme, search_ration, details)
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
                        """, (payment_month_str, uploaded_file.name, file_category, file_rows, datetime.now().strftime("%Y-%m-%d %H:%M")))
                        conn.commit()

                    except Exception as e:
                        conn.rollback()
                        st.error(f"{uploaded_file.name} में त्रुटि: {e}")

                progress_bar.progress((f_idx + 1) / len(uploaded_files))

            cur.close()
            conn.close()
            if total_saved_all > 0:
                st.success(f"🎉 {payment_month_str} के कुल {total_saved_all:,} रिकॉर्ड Supabase क्लाउड पर स्थायी रूप से सेव हो गए!")

        # --- SHOW UPLOADED FILES LOG & DELETE OPTION ---
        st.divider()
        st.subheader("📊 अपलोड की गई फाइलों का रिकॉर्ड")
        try:
            conn = get_conn()
            logs_df = pd.read_sql_query(
                "SELECT payment_month AS माह, file_name AS फाइल, category AS श्रेणी, total_records AS रिकॉर्ड, uploaded_at AS समय FROM upload_logs ORDER BY id DESC",
                conn
            )
            conn.close()

            if not logs_df.empty:
                st.dataframe(logs_df, width="stretch", hide_index=True)

                uploaded_months = sorted(logs_df["माह"].unique().tolist())
                with st.expander("🗑️ किसी पुराने माह का डेटा डिलीट करें (स्पेस खाली करने के लिए)"):
                    del_month = st.selectbox("हटाने के लिए माह चुनें:", uploaded_months)
                    if st.button(f"'{del_month}' का डेटा हटाएं"):
                        conn = get_conn()
                        cur = conn.cursor()
                        cur.execute("DELETE FROM beneficiaries WHERE payment_month = %s", (del_month,))
                        cur.execute("DELETE FROM upload_logs WHERE payment_month = %s", (del_month,))
                        conn.commit()
                        cur.close()
                        conn.close()
                        st.success(f"✅ {del_month} का डेटा हटा दिया गया है।")
                        st.rerun()
            else:
                st.info("अभी तक किसी भी महीने का डेटा अपलोड नहीं किया गया है।")
        except Exception:
            st.info("अभी तक कोई रिकॉर्ड उपलब्ध नहीं है।")

    elif pwd != "":
        st.error("❌ गलत पासवर्ड!")
