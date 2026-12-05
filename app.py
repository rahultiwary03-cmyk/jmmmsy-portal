import streamlit as st
import pandas as pd
import sqlite3
import urllib.parse
import gc
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="JMMMSY Payment Status Portal",
    page_icon="🏛️",
    layout="centered"
)

DB_FILE = "jmmmsy_data.db"
ADMIN_PASSWORD = "admin123"  # Isko baad mein apni marzi se badal lein

# --- DATABASE FUNCTIONS ---
def get_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def init_db():
    conn = get_conn()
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

# --- HEADER ---
st.markdown("""
    <h2 style='text-align: center; color: #1E3A8A;'>🏛️ झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h2>
    <p style='text-align: center; color: gray;'>मासिक भुगतान स्थिति एवं लाभार्थी खोज पोर्टल</p>
    <hr>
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

    if st.button("🔍 खोजें", type="primary", use_container_width=True):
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
                    st.success(f"कुल {len(df_res)} रिकॉर्ड मिले:")

                    hide_cols = {"search_aadhaar", "search_account", "search_scheme", "search_ration"}

                    for idx, row in df_res.iterrows():
                        month = row.get("payment_month", "N/A")
                        status = row.get("sheet_status", "Unknown")
                        is_success = "success" in str(status).lower() or "sucess" in str(status).lower() or "paid" in str(status).lower()

                        with st.container(border=True):
                            col_a, col_b = st.columns([2, 1])
                            col_a.subheader(f"📅 माह: {month}")
                            if is_success:
                                col_b.success(f"स्थिति: {status}")
                            else:
                                col_b.error(f"स्थिति: {status}")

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
        st.success("एडमिन लॉगिन सफल!")

        col1, col2 = st.columns(2)
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]
        sel_month = col1.selectbox("माह चुनें (Month)", months, index=datetime.now().month - 1)
        sel_year = col2.selectbox("वर्ष चुनें (Year)", [2024, 2025, 2026, 2027], index=2)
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
            f"{payment_month_str} की Excel फाइल(ें) अपलोड करें (.xlsx) — बड़ी फाइल एक-एक करके अपलोड करें",
            type=["xlsx"],
            accept_multiple_files=True
        )

        if uploaded_files and st.button("🚀 डेटा प्रोसेस और सेव करें", type="primary"):
            conn = get_conn()
            cursor = conn.cursor()

            # Replace mode selected -> delete old data for this month first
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

                            # Add any new columns dynamically to SQLite table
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

                            # Free RAM after each sheet
                            del df
                            gc.collect()

                        # Log this file
                        cursor.execute("""
                            INSERT INTO upload_logs (payment_month, file_name, category, total_records, uploaded_at)
                            VALUES (?, ?, ?, ?, ?)
                        """, (payment_month_str, uploaded_file.name, file_category, file_rows, datetime.now().strftime("%Y-%m-%d %H:%M")))
                        conn.commit()

                    except Exception as e:
                        st.error(f"{uploaded_file.name} में त्रुटि: {e}")

                progress_bar.progress((f_idx + 1) / len(uploaded_files))

            # Create Indexes for instant search
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='beneficiaries'")
            if cursor.fetchone():
                for idx_col in ["search_aadhaar", "search_account", "search_scheme", "search_ration", "payment_month"]:
                    cursor.execute(f'CREATE INDEX IF NOT EXISTS idx_{idx_col} ON beneficiaries("{idx_col}")')
                conn.commit()

            conn.close()
            if total_saved_all > 0:
                st.success(f"✅ {payment_month_str} के कुल {total_saved_all:,} रिकॉर्ड सफलतापूर्वक सेव हो गए!")

        # --- SHOW UPLOADED FILES LOG ---
        st.divider()
        st.subheader("📊 अपलोड की गई फाइलों का रिकॉर्ड")
        conn = get_conn()
        logs_df = pd.read_sql_query("SELECT payment_month AS माह, file_name AS फाइल, category AS श्रेणी, total_records AS रिकॉर्ड, uploaded_at AS समय FROM upload_logs ORDER BY id DESC", conn)
        conn.close()

        if not logs_df.empty:
            st.dataframe(logs_df, use_container_width=True, hide_index=True)
        else:
            st.info("अभी तक किसी भी महीने का डेटा अपलोड नहीं किया गया है।")

    elif pwd != "":
        st.error("गलत पासवर्ड!")
