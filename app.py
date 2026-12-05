import streamlit as st
import pandas as pd
import sqlite3
import urllib.parse
import gc
import os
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
    /* Main Background */
    .stApp {
        background: linear-gradient(180deg, #ECFDF5 0%, #F0FDF4 50%, #FFFFFF 100%);
    }
    /* Header Banner */
    .hero-banner {
        background: linear-gradient(135deg, #065F46 0%, #059669 50%, #10B981 100%);
        padding: 24px 20px;
        border-radius: 16px;
        color: white;
        text-align: center;
        box-shadow: 0 8px 20px rgba(5, 150, 105, 0.25);
        margin-bottom: 20px;
    }
    .hero-banner h1 {
        color: #FFFFFF !important;
        font-size: 1.7rem;
        margin: 0;
        font-weight: 800;
    }
    .hero-banner p {
        color: #D1FAE5 !important;
        font-size: 1rem;
        margin-top: 6px;
        margin-bottom: 0;
    }
    /* Tabs Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: #D1FAE5;
        padding: 6px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        font-weight: 700;
        color: #065F46;
        padding: 8px 16px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #059669 !important;
        color: #FFFFFF !important;
    }
    /* Primary Buttons */
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #059669, #10B981) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        padding: 0.6rem 1.2rem !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(90deg, #047857, #059669) !important;
    }
    /* Status Badges */
    .badge-success {
        background-color: #DCFCE7;
        color: #166534;
        border: 1px solid #4ADE80;
        padding: 6px 14px;
        border-radius: 20px;
        font-weight: 700;
        display: inline-block;
    }
    .badge-error {
        background-color: #FEE2E2;
        color: #991B1B;
        border: 1px solid #F87171;
        padding: 6px 14px;
        border-radius: 20px;
        font-weight: 700;
        display: inline-block;
    }
    .badge-warn {
        background-color: #FEF3C7;
        color: #92400E;
        border: 1px solid #FBBF24;
        padding: 6px 14px;
        border-radius: 20px;
        font-weight: 700;
        display: inline-block;
    }
    /* Info Card */
    .metric-box {
        background: #FFFFFF;
        border-left: 5px solid #10B981;
        padding: 12px 16px;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

DB_FILE = "jmmmsy_data.db"
ADMIN_PASSWORD = "admin123"  # Isko apni marzi se badal lein

# --- DATABASE FUNCTIONS ---
def get_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def init_db():
    conn = get_conn()
    cursor = conn.cursor()
    # Purane schema conflict ko automatically fix karein
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='upload_logs'")
    if cursor.fetchone():
        cols = [r[1] for r in cursor.execute("PRAGMA table_info(upload_logs)").fetchall()]
        if "file_name" not in cols or "category" not in cols:
            cursor.execute("DROP TABLE upload_logs")
            conn.commit()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS upload_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_month TEXT,
            file_name TEXT,
            category TEXT,
            total_records INTEGER,
            uploaded_at TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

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
    if os.path.exists(DB_FILE):
        return round(os.path.getsize(DB_FILE) / (1024 * 1024), 2)
    return 0.0

# --- HEADER BANNER ---
st.markdown("""
    <div class="hero-banner">
        <h1>🌿 झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h1>
        <p>मासिक भुगतान स्थिति एवं लाभार्थी खोज पोर्टल</p>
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

    if st.button("🔍 स्थिति खोजें", type="primary", use_container_width=True):
        if not search_val:
            st.warning("कृपया खोजने के लिए कोई नंबर दर्ज करें।")
        else:
            try:
                conn = get_conn()
                query = """
                    SELECT * FROM beneficiaries
                    WHERE search_aadhaar = ?
                       OR search_account = ?
                       OR search_scheme = ?
                       OR search_ration = ?
                    ORDER BY payment_month DESC
                """
                df_res = pd.read_sql_query(
                    query, conn, params=(search_val, search_val, search_val, search_val)
                )
                conn.close()

                if not df_res.empty:
                    st.success(f"🎉 कुल {len(df_res)} रिकॉर्ड मिले:")

                    hide_cols = {"search_aadhaar", "search_account", "search_scheme", "search_ration"}

                    for idx, row in df_res.iterrows():
                        month = row.get("payment_month", "N/A")
                        status = str(row.get("sheet_status", "Unknown"))
                        s_low = status.lower()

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

                            details = {
                                k: str(v) for k, v in row.items()
                                if k not in hide_cols and pd.notna(v) and str(v).strip() not in ("", "nan", "None")
                            }
                            st.dataframe(
                                pd.DataFrame(list(details.items()), columns=["विवरण (Field)", "मान (Value)"]),
                                use_container_width=True,
                                hide_index=True
                            )

                            reason_col = find_matching_col(list(details.keys()), ["reason", "remark", "error", "fail"])
                            reason_val = details.get(reason_col, "") if reason_col else ""
                            st.info(get_solution_text(status, reason_val))

                            wa_msg = f"JMMMSY भुगतान विवरण ({month})\nस्थिति: {status}\nखोज नंबर: {search_val}"
                            wa_url = f"https://wa.me/?text={urllib.parse.quote(wa_msg)}"
                            st.link_button("📲 व्हाट्सएप पर विवरण भेजें", wa_url)
                else:
                    st.warning("कोई रिकॉर्ड नहीं मिला। कृपया नंबर सही से जांचें।")

            except sqlite3.OperationalError:
                st.error("डेटाबेस अभी खाली है। कृपया पहले 'एडमिन' टैब से Excel फाइल अपलोड करें।")
            except Exception as e:
                st.error(f"त्रुटि: {e}")

# ==========================================
# TAB 2: ADMIN MONTHLY EXCEL UPLOAD
# ==========================================
with tab2:
    pwd = st.text_input("एडमिन पासवर्ड दर्ज करें:", type="password")

    if pwd == ADMIN_PASSWORD:
        st.success("✅ एडमिन लॉगिन सफल!")

        # Database Health / Storage Box
        db_size = get_db_size_mb()
        st.markdown(f"""
            <div class="metric-box">
                <b>💾 वर्तमान डेटाबेस साइज:</b> {db_size} MB  | 
                <b>💡 सुझाव:</b> बड़ी Excel फाइलें (30MB+) एक-एक करके <b>Append</b> मोड में अपलोड करें।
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

        if uploaded_files and st.button("🚀 डेटा प्रोसेस और सेव करें", type="primary", use_container_width=True):
            conn = get_conn()
            cursor = conn.cursor()

            if upload_mode == "इस माह का पुराना डेटा बदलें (Replace)":
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='beneficiaries'")
                if cursor.fetchone():
                    cursor.execute("DELETE FROM beneficiaries WHERE payment_month = ?", (payment_month_str,))
                    cursor.execute("DELETE FROM upload_logs WHERE payment_month = ?", (payment_month_str,))
                    conn.commit()

            total_saved_all = 0
            progress_bar = st.progress(0)

            for f_idx, uploaded_file in enumerate(uploaded_files):
                with st.spinner(f"प्रोसेस हो रहा है: {uploaded_file.name} ..."):
                    try:
                        try:
                            xl = pd.ExcelFile(uploaded_file, engine="calamine")
                        except Exception:
                            xl = pd.ExcelFile(uploaded_file, engine="openpyxl")

                        file_rows = 0
                        for sheet_name in xl.sheet_names:
                            df = xl.parse(sheet_name, dtype=str)
                            if df.empty:
                                continue

                            df = df.dropna(how="all").copy()
                            # Duplicate column names fix
                            df.columns = [str(c).strip() for c in df.columns]
                            df = df.loc[:, ~df.columns.duplicated()]

                            status_label = detect_status(uploaded_file.name, sheet_name, file_category)
                            df["sheet_status"] = status_label
                            df["source_file"] = uploaded_file.name
                            df["payment_month"] = payment_month_str

                            cols = list(df.columns)
                            aadhaar_col = find_matching_col(cols, ["aadhaar", "aadhar", "uid"])
                            acc_col = find_matching_col(cols, ["account", "acc_no", "ac_no", "bank_ac"])
                            scheme_col = find_matching_col(cols, ["scheme", "beneficiary_id", "ben_id", "reg_no", "application"])
                            ration_col = find_matching_col(cols, ["ration", "rc_no", "rc"])

                            df["search_aadhaar"] = df[aadhaar_col].astype(str).str.strip() if aadhaar_col else ""
                            df["search_account"] = df[acc_col].astype(str).str.strip() if acc_col else ""
                            df["search_scheme"] = df[scheme_col].astype(str).str.strip() if scheme_col else ""
                            df["search_ration"] = df[ration_col].astype(str).str.strip() if ration_col else ""

                            # Add any new columns dynamically for future Excel files
                            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='beneficiaries'")
                            if cursor.fetchone():
                                existing_cols = [r[1] for r in cursor.execute("PRAGMA table_info(beneficiaries)").fetchall()]
                                for col in df.columns:
                                    if col not in existing_cols:
                                        cursor.execute(f'ALTER TABLE beneficiaries ADD COLUMN "{col}" TEXT')
                                conn.commit()

                            df.to_sql("beneficiaries", conn, if_exists="append", index=False, chunksize=5000)
                            file_rows += len(df)
                            total_saved_all += len(df)

                            del df
                            gc.collect()

                        cursor.execute("""
                            INSERT INTO upload_logs (payment_month, file_name, category, total_records, uploaded_at)
                            VALUES (?, ?, ?, ?, ?)
                        """, (payment_month_str, uploaded_file.name, file_category, file_rows, datetime.now().strftime("%Y-%m-%d %H:%M")))
                        conn.commit()

                    except Exception as e:
                        st.error(f"{uploaded_file.name} में त्रुटि: {e}")

                progress_bar.progress((f_idx + 1) / len(uploaded_files))

            # Create Indexes for <1 sec search
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='beneficiaries'")
            if cursor.fetchone():
                for idx_col in ["search_aadhaar", "search_account", "search_scheme", "search_ration", "payment_month"]:
                    cursor.execute(f'CREATE INDEX IF NOT EXISTS idx_{idx_col} ON beneficiaries("{idx_col}")')
                conn.commit()

            conn.close()
            if total_saved_all > 0:
                st.success(f"🎉 {payment_month_str} के कुल {total_saved_all:,} रिकॉर्ड सफलतापूर्वक सेव हो गए!")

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
                st.dataframe(logs_df, use_container_width=True, hide_index=True)

                # Option to delete an old month to free space
                uploaded_months = sorted(logs_df["माह"].unique().tolist())
                with st.expander("🗑️ किसी पुराने माह का डेटा डिलीट करें (स्पेस खाली करने के लिए)"):
                    del_month = st.selectbox("हटाने के लिए माह चुनें:", uploaded_months)
                    if st.button(f"'{del_month}' का डेटा हटाएं"):
                        conn = get_conn()
                        conn.execute("DELETE FROM beneficiaries WHERE payment_month = ?", (del_month,))
                        conn.execute("DELETE FROM upload_logs WHERE payment_month = ?", (del_month,))
                        conn.commit()
                        conn.execute("VACUUM")
                        conn.close()
                        st.success(f"✅ {del_month} का डेटा सफलतापूर्वक हटा दिया गया है।")
                        st.rerun()
            else:
                st.info("अभी तक किसी भी महीने का डेटा अपलोड नहीं किया गया है।")
        except Exception:
            st.info("अभी तक कोई रिकॉर्ड उपलब्ध नहीं है।")

    elif pwd != "":
        st.error("❌ गलत पासवर्ड!")
