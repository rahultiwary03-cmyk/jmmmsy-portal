import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import urllib.parse
import json
import gc
import html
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
    border-radius: 18px;
    color: white;
    text-align: center;
    box-shadow: 0 10px 25px rgba(5, 150, 105, 0.28);
    margin-bottom: 22px;
}
.hero-banner h1 { color: #FFFFFF !important; font-size: 1.65rem; margin: 0; font-weight: 800; }
.hero-banner p { color: #D1FAE5 !important; font-size: 0.98rem; margin-top: 6px; margin-bottom: 0; }
.stTabs [data-baseweb="tab-list"] { gap: 10px; background-color: #D1FAE5; padding: 6px; border-radius: 12px; }
.stTabs [data-baseweb="tab"] { border-radius: 8px; font-weight: 700; color: #065F46; padding: 8px 16px; }
.stTabs [aria-selected="true"] { background-color: #059669 !important; color: #FFFFFF !important; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(90deg, #059669, #10B981) !important;
    color: white !important; border: none !important; border-radius: 10px !important;
    font-weight: 700 !important; padding: 0.65rem 1.2rem !important;
    box-shadow: 0 4px 14px rgba(16, 185, 129, 0.35);
}
.metric-box { background: #FFFFFF; border-left: 5px solid #10B981; padding: 12px 16px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 12px; }

/* VIP COLOURFUL RESULT CARD */
.result-card {
    background: #FFFFFF;
    border-radius: 18px;
    overflow: hidden;
    box-shadow: 0 12px 30px rgba(6, 95, 70, 0.14);
    border: 1px solid #A7F3D0;
    margin-bottom: 18px;
}
.card-header-success {
    background: linear-gradient(90deg, #047857, #10B981);
    color: white; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
}
.card-header-warn {
    background: linear-gradient(90deg, #D97706, #F59E0B);
    color: white; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
}
.card-header-error {
    background: linear-gradient(90deg, #DC2626, #EF4444);
    color: white; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
}
.status-pill {
    background: rgba(255,255,255,0.22);
    border: 1px solid rgba(255,255,255,0.55);
    padding: 5px 14px; border-radius: 20px; font-weight: 700; font-size: 0.88rem;
}
.ben-strip {
    background: linear-gradient(90deg, #ECFDF5, #EFF6FF);
    padding: 16px 20px;
    border-bottom: 1px dashed #CBD5E1;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}
.ben-name-title { font-size: 0.78rem; color: #059669; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; }
.ben-name-val { font-size: 1.35rem; color: #0F172A; font-weight: 800; margin-top: 2px; }

.amount-badge-success {
    background: linear-gradient(135deg, #059669, #0D9488);
    color: #FFFFFF; padding: 8px 18px; border-radius: 12px; font-size: 1.2rem; font-weight: 800;
    box-shadow: 0 4px 10px rgba(5, 150, 105, 0.25);
}
.amount-badge-warn {
    background: linear-gradient(135deg, #D97706, #F59E0B);
    color: #FFFFFF; padding: 8px 18px; border-radius: 12px; font-size: 1.2rem; font-weight: 800;
    box-shadow: 0 4px 10px rgba(217, 119, 6, 0.25);
}
.amount-badge-error {
    background: linear-gradient(135deg, #DC2626, #EF4444);
    color: #FFFFFF; padding: 8px 18px; border-radius: 12px; font-size: 1.2rem; font-weight: 800;
    box-shadow: 0 4px 10px rgba(220, 38, 38, 0.25);
}

.info-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px;
    padding: 18px 20px;
}
.info-item-green {
    background: #F0FDF4; border: 1px solid #BBF7D0; border-left: 4px solid #16A34A;
    border-radius: 10px; padding: 10px 14px;
}
.info-item-blue {
    background: #EFF6FF; border: 1px solid #BFDBFE; border-left: 4px solid #2563EB;
    border-radius: 10px; padding: 10px 14px;
}
.info-item-purple {
    background: #FAF5FF; border: 1px solid #E9D5FF; border-left: 4px solid #9333EA;
    border-radius: 10px; padding: 10px 14px;
}
.info-item-amber {
    background: #FFFBEB; border: 1px solid #FDE68A; border-left: 4px solid #D97706;
    border-radius: 10px; padding: 10px 14px;
}
.info-label { font-size: 0.76rem; color: #475569; font-weight: 700; margin-bottom: 3px; }
.info-value { font-size: 0.98rem; color: #0F172A; font-weight: 800; word-break: break-word; }

.solution-box {
    margin: 0 20px 18px 20px; padding: 13px 16px; border-radius: 12px;
    background: #ECFDF5; border: 1px solid #6EE7B7; color: #065F46; font-size: 0.93rem; font-weight: 600;
}
.solution-box-warn {
    margin: 0 20px 18px 20px; padding: 13px 16px; border-radius: 12px;
    background: #FFFBEB; border: 1px solid #FCD34D; color: #92400E; font-size: 0.93rem; font-weight: 600;
}
.solution-box-error {
    margin: 0 20px 18px 20px; padding: 13px 16px; border-radius: 12px;
    background: #FEF2F2; border: 1px solid #FCA5A5; color: #991B1B; font-size: 0.93rem; font-weight: 600;
}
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
    return str(col).strip().lower().replace(" ", "").replace("_", "").replace("/", "").replace("-", "")

def clean_date_str(val):
    """Date ke peeche se faltu 00:00:00 hatane ke liye."""
    if not val:
        return val
    s = str(val).strip()
    if s.endswith(" 00:00:00"):
        return s[:-9].strip()
    if s.endswith("T00:00:00"):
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

def is_error_or_non_success_label(text):
    t = str(text).lower().strip()
    bad_tokens = (
        "fail", "failed", "discontinue", "discountine", "reject", "rejected",
        "dbt", "mismatch", "error", "invalid", "hold", "pending", "stop", "unpaid"
    )
    return any(tok in t for tok in bad_tokens)

def detect_status(file_name, sheet_name, selected_cat):
    """Sheet ka naam sabse important hai."""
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
    """Sirf wahi record Success hai jo Success sheet se aaya ho aur usme error/fail na ho."""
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
    """
    Agar kisi beneficiary ka kisi mahine mein Success record mil jaye,
    to usi mahine ka uska Mismatch / Error record hide kar dega.
    """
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
            # Number search mein sabhi rows ek hi beneficiary ki hoti hain
            group_key = (str(month).strip().lower(), "SINGLE_USER")
        else:
            # Name search mein alag-alag beneficiaries ko distinguish karein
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

    # Agar us month + beneficiary ke liye Success mila hai, to non-success ko skip karein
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
        return f"✅ भुगतान सफल रहा है{acc_note}। किसी कार्रवाई की आवश्यकता नहीं है।"

    extra_credit = ""
    if credit_status:
        extra_credit = f" [शीट Status: {credit_status}"
        if paid_acc:
            extra_credit += f", खाता: {paid_acc}"
        extra_credit += "]"

    s = str(sheet_status).lower()
    if "discontinue" in s or "discountine" in s or "reject" in s:
        return f"❌ यह रिकॉर्ड '{sheet_status}' शीट में है (Success शीट में नहीं)। कारण: {reason if reason else 'विवरण देखें'}। समाधान: वैध दस्तावेज लेकर प्रखंड/अंचल कार्यालय में संपर्क करें।{extra_credit}"
    elif "dbt" in s or "aadhaar" in s or "npci" in s or "mismatch" in s:
        return f"⚠️ यह रिकॉर्ड '{sheet_status}' शीट में है (Success शीट में नहीं)। समाधान: आधार, बैंक पासबुक व NPCI/DBT सीडिंग का मिलान करवाएं तथा प्रखंड कार्यालय में जांच करवाएं।{extra_credit}"
    elif "fail" in s:
        return f"❌ यह रिकॉर्ड '{sheet_status}' शीट में है (Success शीट में नहीं)। कारण: {reason if reason else 'भुगतान विफल'}। समाधान: बैंक खाता (e-KYC/Active स्थिति), आधार सीडिंग और प्रखंड कार्यालय में जांच करवाएं।{extra_credit}"
    else:
        return f"⚠️ यह रिकॉर्ड '{sheet_status}' शीट में दर्ज है (Success शीट में नहीं)। समाधान: कृपया प्रखंड/अंचल कार्यालय में अपने विवरण और भुगतान स्थिति की जांच करवाएं।{extra_credit}"

def get_available_months():
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT payment_month FROM upload_logs ORDER BY payment_month DESC;")
        res = [r[0] for r in cur.fetchall() if r[0]]
        cur.close()
        conn.close()
        return res
    except Exception:
        return []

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
        f'<h2>🌿 झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h2>'
        f'<p class="sub">भुगतान स्थिति पावती रसीद | माह: {html.escape(str(month))} | स्थिति: {html.escape(str(status))}</p>'
        f'<table>{rows_html}</table>'
        f'<div class="sol"><b>समाधान / टिप्पणी:</b> {html.escape(solution_text)}</div>'
        f'<p style="text-align:right;font-size:11px;color:gray;margin-top:16px;">प्रिंट तिथि: {datetime.now().strftime("%d-%m-%Y %H:%M")}</p>'
        f'</div></body></html>'
    )
    safe_json = json.dumps(receipt_html)
    components.html(f"""
<button onclick="printReceipt()" style="width:100%;background:#FFFFFF;color:#065F46;border:2px solid #059669;border-radius:8px;padding:8px 14px;font-weight:700;font-size:14px;cursor:pointer;font-family:sans-serif;">🖨️ पावती रसीद प्रिंट करें</button>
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
""", height=46)

# --- HEADER BANNER ---
st.markdown(
    '<div class="hero-banner">'
    '<h1>🌿 झारखंड मुख्यमंत्री मंइयां सम्मान योजना (JMMMSY)</h1>'
    '<p>मासिक भुगतान स्थिति एवं स्थायी (Permanent) खोज पोर्टल</p>'
    '</div>',
    unsafe_allow_html=True
)

tab1, tab2 = st.tabs(["🔍 भुगतान स्थिति खोजें", "📤 एडमिन: मासिक Excel अपलोड"])

# ==========================================
# TAB 1: SEARCH BENEFICIARY STATUS
# ==========================================
with tab1:
    search_mode = st.radio(
        "खोज का तरीका चुनें:",
        ["🔢 नंबर से खोजें (आधार / खाता / स्कीम / राशन)", "👤 नाम + प्रखंड से खोजें (Name + Block)"],
        horizontal=True
    )

    avail_months = get_available_months()
    month_options = ["सभी माह (All Months)"] + avail_months

    with st.form("search_form", clear_on_submit=False):
        if search_mode.startswith("🔢"):
            c_in, c_mo = st.columns([2.2, 1])
            search_val = c_in.text_input(
                "आधार / बैंक खाता / राशन कार्ड / स्कीम आईडी दर्ज करें:",
                placeholder="नंबर दर्ज करें और Enter दबाएं..."
            ).strip()
            selected_month = c_mo.selectbox("माह (Month):", month_options)
            name_query, block_query = "", ""
        else:
            c_n, c_b, c_mo = st.columns([1.4, 1, 1])
            name_query = c_n.text_input(
                "लाभार्थी का नाम (Applicant Name):",
                placeholder="उदाहरण: Puja Kumari"
            ).strip()
            block_query = c_b.text_input(
                "प्रखंड (Block - वैकल्पिक):",
                placeholder="उदाहरण: PRATAPPUR"
            ).strip()
            selected_month = c_mo.selectbox("माह (Month):", month_options)
            search_val = ""

        submitted = st.form_submit_button("🔍 स्थिति खोजें", type="primary", width="stretch")

    if submitted:
        raw_rows = []
        is_num_search = search_mode.startswith("🔢")

        if is_num_search:
            cleaned_val = search_val.replace(" ", "").replace("-", "")
            if not cleaned_val:
                st.warning("कृपया खोजने के लिए कोई नंबर दर्ज करें।")
            else:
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
                st.warning("कृपया नाम के कम से कम 3 अक्षर दर्ज करें।")
            else:
                try:
                    conn = get_conn()
                    cur = conn.cursor()
                    query = """
                        SELECT payment_month, sheet_status, source_file,
                               search_aadhaar, search_account, search_scheme, details
                        FROM beneficiaries
                        WHERE details::text ILIKE %s
                    """
                    params = [f"%{name_query}%"]
                    if block_query:
                        query += " AND details::text ILIKE %s"
                        params.append(f"%{block_query}%")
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

        if submitted and ((is_num_search and search_val) or (not is_num_search and len(name_query) >= 3)):
            filtered_rows = filter_success_priority(raw_rows, is_num_search)

            if filtered_rows:
                st.success(f"🎉 कुल {len(filtered_rows)} रिकॉर्ड मिले:")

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
                        ("पिता / पति का नाम", ["father", "husband", "guardian"], [], "info-item-green"),
                        ("आधार संख्या", ["aadhaar", "aadhar", "uid"], [], "info-item-green"),
                        ("स्कीम / राशन आईडी", ["scheme", "ration", "regno", "application", "cpsms"], ["transaction"], "info-item-green"),
                        ("भुगतान तिथि (Payment Date)", ["credittedon", "creditedon", "paymentdate", "txndate", "transactiondate", "date"], ["birth", "dob", "upload", "update"], "info-item-green"),
                        ("भुगतान प्राप्त खाता (Paid A/C)", ["paidtoaccount", "creditedaccount", "paidaccount"], [], "info-item-blue"),
                        (reg_acc_label, ["account", "accno", "acno", "bankac"], ["paid", "credited"], "info-item-blue"),
                        ("बैंक का नाम", ["banknameasperbankinn", "banknameasperbank", "bankname", "bank", "branch"], ["ifsc", "account", "acno", "favoring"], "info-item-blue"),
                        ("आईएफएससी कोड (IFSC)", ["ifsc"], [], "info-item-blue"),
                        ("प्रखंड (Block)", ["block"], [], "info-item-purple"),
                        ("पंचायत (Panchayat)", ["panchayat", "ulb", "ward"], [], "info-item-purple"),
                        ("गाँव (Village)", ["village"], [], "info-item-purple"),
                        ("शीट भुगतान कॉलम (Credit_Status)", ["creditstatus", "paymentstatus"], [], "info-item-amber"),
                        ("कारण / टिप्पणी", ["reason", "remark", "error", "fail"], [], "info-item-amber"),
                    ]

                    card_fields = [("शीट / श्रेणी", str(sheet_status))]
                    grid_items_html = (
                        f'<div class="info-item-purple">'
                        f'<div class="info-label">शीट / श्रेणी</div>'
                        f'<div class="info-value">{html.escape(str(sheet_status))}</div>'
                        f'</div>'
                    )
                    paid_acc_val = ""
                    for label, kws, excl, css_cls in priority_map:
                        val, matched_col = get_val_by_keywords(clean_details, kws, excl)
                        if val and matched_col not in used_cols:
                            if "तिथि" in label:
                                val = clean_date_str(val)
                            if "भुगतान प्राप्त खाता" in label and not paid_acc_val:
                                paid_acc_val = val
                            card_fields.append((label, val))
                            used_cols.add(matched_col)
                            grid_items_html += (
                                f'<div class="{css_cls}">'
                                f'<div class="info-label">{html.escape(label)}</div>'
                                f'<div class="info-value">{html.escape(val)}</div>'
                                f'</div>'
                            )

                    if success_sheet_flag:
                        display_status = "Success"
                        header_cls, sol_cls, amt_cls, status_icon = "card-header-success", "solution-box", "amount-badge-success", "✅"
                    else:
                        display_status = str(sheet_status)
                        s_low = str(sheet_status).lower()
                        if "dbt" in s_low or "aadhaar" in s_low or "mismatch" in s_low or "pending" in s_low:
                            header_cls, sol_cls, amt_cls, status_icon = "card-header-warn", "solution-box-warn", "amount-badge-warn", "⚠️"
                        else:
                            header_cls, sol_cls, amt_cls, status_icon = "card-header-error", "solution-box-error", "amount-badge-error", "❌"

                    reason_val, _ = get_val_by_keywords(clean_details, ["reason", "remark", "error", "fail"])
                    solution_text = get_solution_text(
                        success_sheet_flag, sheet_status, credit_status_val or "", reason_val or "", paid_acc_val
                    )

                    card_html = (
                        f'<div class="result-card">'
                        f'<div class="{header_cls}">'
                        f'<div style="font-size:1.1rem; font-weight:800;">📅 माह: {html.escape(str(month))}</div>'
                        f'<div class="status-pill">{status_icon} {html.escape(str(display_status))}</div>'
                        f'</div>'
                        f'<div class="ben-strip">'
                        f'<div>'
                        f'<div class="ben-name-title">👤 लाभार्थी का नाम</div>'
                        f'<div class="ben-name-val">{html.escape(ben_name or "विवरण नीचे देखें")}</div>'
                        f'</div>'
                        f'<div class="{amt_cls}">{html.escape(amount_val or "₹2,500")}</div>'
                        f'</div>'
                        f'<div class="info-grid">{grid_items_html}</div>'
                        f'<div class="{sol_cls}">💡 <b>समाधान व अगला कदम:</b> {html.escape(solution_text)}</div>'
                        f'</div>'
                    )
                    st.markdown(card_html, unsafe_allow_html=True)

                    b_col1, b_col2 = st.columns(2)
                    with b_col1:
                        wa_msg = (
                            f"🌿 JMMMSY भुगतान विवरण ({month})\n"
                            f"लाभार्थी: {ben_name or 'N/A'}\n"
                            f"स्थिति: {display_status}\n"
                            f"राशि: {amount_val or '₹2,500'}\n"
                            f"सुझाव: {solution_text}"
                        )
                        wa_url = f"https://wa.me/?text={urllib.parse.quote(wa_msg)}"
                        st.link_button("📲 व्हाट्सएप पर विवरण भेजें", wa_url, width="stretch")

                    with b_col2:
                        render_print_button(month, display_status, ben_name or "N/A", amount_val or "₹2,500", card_fields, solution_text)

                    extra_details = {k: clean_date_str(v) for k, v in clean_details.items() if k not in used_cols}
                    extra_details["डेटा स्रोत फाइल"] = src_file
                    extra_details["शीट / श्रेणी"] = sheet_status
                    with st.expander("📋 अन्य सभी विवरण देखें (All Details)"):
                        st.dataframe(
                            pd.DataFrame(list(extra_details.items()), columns=["विवरण (Field)", "मान (Value)"]),
                            width="stretch",
                            hide_index=True
                        )
            else:
                st.warning("कोई रिकॉर्ड नहीं मिला। कृपया नंबर या नाम सही से जांचें।")

# ==========================================
# TAB 2: ADMIN MONTHLY EXCEL UPLOAD
# ==========================================
with tab2:
    pwd = st.text_input("एडमिन पासवर्ड दर्ज करें:", type="password")

    if pwd == ADMIN_PASSWORD:
        st.success("✅ एडमिन लॉगिन सफल (Supabase Cloud Connected)")

        db_size = get_db_size_mb()
        st.markdown(
            f'<div class="metric-box">'
            f'<b>☁️ Supabase क्लाउड स्टोरेज:</b> {db_size} MB / 500 MB (Free Tier)  |  '
            f'<b>💡 नियम:</b> यदि किसी माह में <b>Success</b> रिकॉर्ड मिल जाए, तो उसी माह का Mismatch कार्ड अपने आप छिप जाएगा।'
            f'</div>',
            unsafe_allow_html=True
        )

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
                            acc_col = find_matching_col(cols, ["account", "accno", "acno", "bankac"])
                            scheme_col = find_matching_col(cols, ["scheme", "beneficiaryid", "benid", "regno", "application"])
                            ration_col = find_matching_col(cols, ["ration", "rcno", "rc"])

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
