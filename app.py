import streamlit as st
import pandas as pd
import sqlite3
import urllib.parse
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
            payment_month TEXT PRIMARY KEY,
            total_records INTEGER,
            uploaded_at TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# --- HELPER: COLUMN NORMALIZER ---
def clean_col_name(col):
    return str(col).strip().lower().replace(" ", "_").replace("/", "_").replace("-", "_")

def find_matching_col(columns, keywords):
    for col in columns:
        c_low = clean_col_name(col)
        for kw in keywords:
            if kw in c_low:
                return col
    return None

def get_solution_text(status, reason=""):
    s = str(status).lower()
    if "success" in s or "paid" in s:
        return "✅ भुगतान सफल रहा है। किसी कार्रवाई की आवश्यकता नहीं है।"
    elif "discontinued" in s or "reject" in s:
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
                    st.success(f"कुल {len(df_res)} मासिक रिकॉर्ड मिले:")

                    # Internal search columns ko display se chhupayein
                    hide_cols = {"search_aadhaar", "search_account", "search_scheme", "search_ration"}

                    for idx, row in df_res.iterrows():
                        month = row.get("payment_month", "N/A")
                        status = row.get("sheet_status", "Unknown")
                        is_success = "success" in str(status).lower() or "paid" in str(status).lower()

                        with st.container(border=True):
                            col_a, col_b = st.columns([2, 1])
                            col_a.subheader(f"📅 माह: {month}")
                            if is_success:
                                col_b.success(f"स्थिति: {status}")
                            else:
                                col_b.error(f"स्थिति: {status}")

                            # Clean details table
                            details = {
                                k: str(v) for k, v in row.items()
                                if k not in hide_cols and pd.notna(v) and str(v).strip() not in ("", "nan", "None")
                            }
                            st.dataframe(
                                pd.DataFrame(list(details.items()), columns=["विवरण (Field)", "मान (Value)"]),
                                use_container_width=True,
                                hide_index=True
                            )

                            # Solution box
                            reason_col = find_matching_col(list(details.keys()), ["reason", "remark", "error", "fail"])
                            reason_val = details.get(reason_col, "") if reason_col else ""
                            st.info(get_solution_text(status, reason_val))

                            # WhatsApp Share Button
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

        # Month & Year Selector
        col1, col2 = st.columns(2)
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]
        sel_month = col1.selectbox("माह चुनें (Month)", months, index=datetime.now().month - 1)
        sel_year = col2.selectbox("वर्ष चुनें (Year)", [2024, 2025, 2026, 2027], index=2)
        payment_month_str = f"{sel_month} {sel_year}"

        uploaded_file = st.file_uploader(
            f"{payment_month_str} की Excel फाइल अपलोड करें (.xlsx)",
            type=["xlsx"]
        )

        if uploaded_file and st.button("🚀 डेटा प्रोसेस और सेव करें", type="primary"):
            with st.spinner("2 लाख+ रिकॉर्ड प्रोसेस हो रहे हैं, कृपया प्रतीक्षा करें..."):
                try:
                    # Fast reading with calamine (fallback to openpyxl)
                    try:
                        all_sheets = pd.read_excel(uploaded_file, sheet_name=None, dtype=str, engine="calamine")
                    except Exception:
                        all_sheets = pd.read_excel(uploaded_file, sheet_name=None, dtype=str, engine="openpyxl")

                    df_list = []
                    for sheet_name, df in all_sheets.items():
                        if df.empty:
                            continue
                        df = df.dropna(how="all").copy()
                        df["sheet_status"] = str(sheet_name).strip()
                        df["payment_month"] = payment_month_str

                        # Auto-detect key search columns for fast indexing
                        cols = list(df.columns)
                        aadhaar_col = find_matching_col(cols, ["aadhaar", "aadhar", "uid"])
                        acc_col = find_matching_col(cols, ["account", "acc_no", "ac_no", "bank_ac"])
                        scheme_col = find_matching_col(cols, ["scheme", "beneficiary_id", "ben_id", "reg_no", "application"])
                        ration_col = find_matching_col(cols, ["ration", "rc_no", "rc"])

                        df["search_aadhaar"] = df[aadhaar_col].astype(str).str.strip() if aadhaar_col else ""
                        df["search_account"] = df[acc_col].astype(str).str.strip() if acc_col else ""
                        df["search_scheme"] = df[scheme_col].astype(str).str.strip() if scheme_col else ""
                        df["search_ration"] = df[ration_col].astype(str).str.strip() if ration_col else ""

                        df_list.append(df)

                    if not df_list:
                        st.error("Excel फाइल में कोई डेटा नहीं मिला।")
                    else:
                        final_df = pd.concat(df_list, ignore_index=True)

                        conn = get_conn()
                        cursor = conn.cursor()

                        # Duplicate protection: agar isi month ka data pehle se hai to delete karein
                        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='beneficiaries'")
                        table_exists = cursor.fetchone()

                        if table_exists:
                            # Purane table aur naye df ke columns match karein
                            existing_cols = [r[1] for r in cursor.execute("PRAGMA table_info(beneficiaries)").fetchall()]
                            for col in final_df.columns:
                                if col not in existing_cols:
                                    cursor.execute(f'ALTER TABLE beneficiaries ADD COLUMN "{col}" TEXT')
                            cursor.execute("DELETE FROM beneficiaries WHERE payment_month = ?", (payment_month_str,))
                            conn.commit()

                        # Append to SQLite in chunks
                        final_df.to_sql("beneficiaries", conn, if_exists="append", index=False, chunksize=10000)

                        # Create Indexes for <1 sec search
                        for idx_col in ["search_aadhaar", "search_account", "search_scheme", "search_ration", "payment_month"]:
                            cursor.execute(f'CREATE INDEX IF NOT EXISTS idx_{idx_col} ON beneficiaries("{idx_col}")')

                        # Update Upload Log
                        cursor.execute("""
                            INSERT OR REPLACE INTO upload_logs (payment_month, total_records, uploaded_at)
                            VALUES (?, ?, ?)
                        """, (payment_month_str, len(final_df), datetime.now().strftime("%Y-%m-%d %H:%M")))

                        conn.commit()
                        conn.close()

                        st.success(f"✅ {payment_month_str} के कुल {len(final_df):,} रिकॉर्ड सफलतापूर्वक सेव हो गए!")

                except Exception as e:
                    st.error(f"अपलोड में त्रुटि: {e}")

        # --- SHOW UPLOADED MONTHS ---
        st.divider()
        st.subheader("📊 अपलोड किए गए महीनों का रिकॉर्ड")
        conn = get_conn()
        logs_df = pd.read_sql_query("SELECT * FROM upload_logs ORDER BY uploaded_at DESC", conn)
        conn.close()

        if not logs_df.empty:
            st.dataframe(logs_df, use_container_width=True, hide_index=True)
        else:
            st.info("अभी तक किसी भी महीने का डेटा अपलोड नहीं किया गया है।")

    elif pwd != "":
        st.error("गलत पासवर्ड!")
