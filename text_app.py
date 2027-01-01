import streamlit as st # type: ignore
st.set_page_config(
    page_title="GrowthDoctor AI | Universal Business & Sales Audit Bot",
    page_icon="🚀",
    layout="wide"
)
import os
import os
import glob
import os
import glob
from dotenv import load_dotenv # type: ignore
import os
import requests
import pandas as pd # type: ignore
from bs4 import BeautifulSoup # type: ignore
from supabase import create_client, Client # type: ignore
from google import genai
from google.genai import types # type: ignore

# ==========================================
# MODERN DARK SAAS UI
# ==========================================
st.markdown("""
<style>
    .stApp, .main, [data-testid="stAppViewContainer"] {
        background-color: #090d16 !important;
        color: #f8fafc !important;
    }
    h1, h2, h3, p, label, .stMarkdown {
        color: #f8fafc !important;
    }
    .hero-title {
        font-size: 38px;
        font-weight: 800;
        background: linear-gradient(90deg, #38bdf8, #818cf8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0px;
    }
    .hero-sub {
        color: #94a3b8 !important;
        font-size: 16px;
        margin-bottom: 20px;
    }
    .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] {
        background-color: #1e293b !important;
        color: #ffffff !important;
        border: 1px solid #334155 !important;
    }
    .stButton > button {
        background: linear-gradient(90deg, #2563eb, #7c3aed) !important;
        color: white !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
        border: none !important;
    }
    .metric-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 15px;
        text-align: center;
    }
    [data-testid="stSidebar"] {
        background-color: #0b1120 !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# INITIALIZE GEMINI & SUPABASE
# ==========================================


# Automatically find .env file in G:\ drive even if named .env.txt
env_files = glob.glob("G:\\*.env*") + glob.glob(".env*")
for env_path in env_files:
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")

def get_secret(key_name):
    val = os.environ.get(key_name)
    if val:
        return val
    try:
        return st.secrets[key_name]
    except Exception:
        return None

API_KEY = get_secret("API_KEY")
SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_KEY")


if "is_pro" not in st.session_state:
    st.session_state.is_pro = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""

# ==========================================
# DATABASE FUNCTIONS (PERMANENT STORAGE)
# ==========================================
def save_audit_to_cloud(email, industry, url, report):
    if not email:
        return
    try:
        supabase.table("audits").insert({ # type: ignore
            "user_email": email.strip().lower(),
            "industry": industry,
            "target_url": url or "Manual / Data Audit",
            "report": report
        }).execute()
    except Exception as e:
        st.warning(f"Could not sync to cloud: {e}")

def get_user_audits(email):
    if not email:
        return []
    try:
        res = supabase.table("audits").select("*").eq("user_email", email.strip().lower()).order("created_at", desc=True).execute() # type: ignore
        return res.data
    except Exception:
        return []

# ==========================================
# LIVE WEBSITE SCRAPER (UNIQUE EDGE)
# ==========================================
def scan_live_website(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        res = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")

        title = soup.title.string.strip() if soup.title else "Missing"
        meta_tag = soup.find("meta", attrs={"name": "description"})
        meta_desc = meta_tag["content"].strip() if (meta_tag and meta_tag.get("content")) else "Missing"
        h1_tags = [h.get_text(strip=True) for h in soup.find_all("h1")][:3]
        images = soup.find_all("img")
        missing_alt = sum(1 for img in images if not img.get("alt"))
        body_text = " ".join(soup.get_text(separator=" ").split())[:3000]

        return {
            "status": "success",
            "title": title,
            "meta_description": meta_desc,
            "h1_tags": h1_tags,
            "total_images": len(images),
            "missing_alt": missing_alt,
            "content": body_text
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

# ==========================================
# SIDEBAR: CLIENT WORKSPACE, PRO & SAVED HISTORY
# ==========================================
with st.sidebar:
    st.markdown("### 👤 Client Workspace")
    email_input = st.text_input("Enter Email to Save & Load Reports", value=st.session_state.user_email, placeholder="client@business.com")
    if email_input != st.session_state.user_email:
        st.session_state.user_email = email_input
        st.rerun()

    st.markdown("---")
    st.markdown("### 💎 Pro Plan Access")
    if not st.session_state.is_pro:
        st.caption("Unlock unlimited multi-industry audits, CSV financial diagnostics & downloadable reports.")
        st.link_button("Upgrade to Pro ($19/mo) ↗", "https://lemonsqueezy.com", use_container_width=True)
        key = st.text_input("License Key", type="password", placeholder="Demo: PRO2026")
        if key == "PRO2026":
            st.session_state.is_pro = True
            st.success("Pro Activated!")
            st.rerun()
    else:
        st.success("Pro License Active ✅")

    st.markdown("---")
    st.markdown("### ☁️ Saved Cloud Reports")
    if st.session_state.user_email:
        past_audits = get_user_audits(st.session_state.user_email)
        if past_audits:
            for item in past_audits[:10]:
                label = f"📄 {item['industry'][:15]} - {item['target_url'][:18]}"
                with st.expander(label):
                    st.markdown(item["report"])
        else:
            st.caption("No saved reports yet for this email.")
    else:
        st.caption("Enter your email above to access permanent cloud history.")

# ==========================================
# MAIN INTERFACE
# ==========================================
st.markdown('<h1 class="hero-title">🚀 GrowthDoctor AI</h1>', unsafe_allow_html=True)
st.markdown('<p class="hero-sub">Universal AI Sales, Conversion & Profit Optimization Engine for Any Business</p>', unsafe_allow_html=True)

tab1, tab2 = st.tabs([
    "🌐 Live Business & Website Audit (Any Industry)",
    "📊 Profit, Cash-Flow & Sales Sheet Analyzer (CSV/Excel)"
])

# ------------------------------------------
# TAB 1: MULTI-INDUSTRY LIVE AUDIT
# ------------------------------------------
with tab1:
    c1, c2 = st.columns([1, 2])
    with c1:
        industry = st.selectbox(
            "Select Client Business Type",
            [
                "E-Commerce & Online Stores (Shopify, Etsy, Amazon)",
                "Freelancers, Consultants & Digital Agencies",
                "SaaS, Software & Mobile Apps",
                "Local Service Business (Real Estate, Clinics, Gyms, Legal)",
                "B2B Wholesale & Manufacturing",
                "Content Creators, Coaches & Course Sellers"
            ]
        )
    with c2:
        target_url = st.text_input("Client Website, Store, or Landing Page URL (Optional)", placeholder="https://example.com")

    problem_desc = st.text_area(
        "Describe Business Bottleneck, Offer, or Current Numbers",
        placeholder="e.g., We get 1,000 monthly visitors on our agency site but very few discovery calls booked. Our main service costs $1,500..."
    )

    if st.button("Generate Custom Growth & Sales Fix 🚀"):
        if not target_url and not problem_desc:
            st.warning("Please provide a Website URL or describe your business problem.")
        else:
            with st.spinner("Scanning live page & diagnosing growth bottlenecks..."):
                scan_result = scan_live_website(target_url) if target_url else {}

                if scan_result.get("status") == "success":
                    m1, m2, m3 = st.columns(3)
                    with m1:
                        st.markdown(f'<div class="metric-card"><h4>SEO Title</h4><p>{"✅ Present" if scan_result["title"] != "Missing" else "❌ Missing"}</p></div>', unsafe_allow_html=True)
                    with m2:
                        st.markdown(f'<div class="metric-card"><h4>Meta Description</h4><p>{"✅ Present" if scan_result["meta_description"] != "Missing" else "❌ Missing"}</p></div>', unsafe_allow_html=True)
                    with m3:
                        st.markdown(f'<div class="metric-card"><h4>Images Missing Alt</h4><p>{scan_result["missing_alt"]} / {scan_result["total_images"]}</p></div>', unsafe_allow_html=True)
                    st.write("")

                prompt = f"""
                You are an elite International Business Growth, Conversion, and Revenue Consultant specializing in: {industry}.
                Analyze the client's live website data and business problem below.

                Live Website Scan: {scan_result}
                Client Problem & Context: {problem_desc}

                Deliver a sharp, high-value, industry-specific execution plan containing:
                1. **Business Health & Conversion Score (0-100/100)** with exact reasoning.
                2. **Top 3 Revenue Leaks / Bottlenecks** costing them clients right now.
                3. **Rewritten High-Converting Headline / Offer Pitch** tailored to {industry}.
                4. **30-Day Customer Acquisition & Marketing Action Plan** (exact channels, outreach scripts, or ad angles).
                5. **Pricing & Cash-Flow Optimization Tip** to boost profit margins immediately.
                """

                try:
                    resp = client.models.generate_content( # type: ignore
                        model="gemini-2.5-flash",
                        contents=prompt,
                        config=types.GenerateContentConfig(temperature=0.35)
                    )
                    report = resp.text
                    st.markdown("## 📋 Custom Executive Growth Blueprint")
                    st.markdown(report)

                    # Save permanently to Supabase
                    if st.session_state.user_email:
                        save_audit_to_cloud(st.session_state.user_email, industry, target_url, report)
                        st.success("✅ Report permanently saved to your Cloud Workspace!")

                    if st.session_state.is_pro:
                        st.download_button(
                            "📥 Download Client Report (.txt)",
                            data=report,
                            file_name="GrowthDoctor_Blueprint.txt",
                            mime="text/plain"
                        )
                    else:
                        st.info("💡 Enter Demo License Key `PRO2026` in the sidebar to download reports.")
                except Exception as e:
                    st.error(f"Analysis error: {e}")

# ------------------------------------------
# TAB 2: CSV / EXCEL FINANCIAL & SALES ANALYZER
# ------------------------------------------
with tab2:
    st.subheader("📊 Instant Profit, Expense & Sales Data Diagnostic")
    st.caption("Upload any business CSV or Excel sheet to uncover profit leaks, top-performing products, and trends.")

    uploaded_file = st.file_uploader("Upload Sales or Expense File (.csv, .xlsx)", type=["csv", "xlsx"])
    data_question = st.text_input("What do you want to find out?", placeholder="e.g., Which product/service has the highest profit margin and where are we losing money?")

    if uploaded_file and st.button("Analyze Business Numbers 📈"):
        with st.spinner("Crunching numbers and generating executive insights..."):
            try:
                df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
                df = df.loc[:, ~df.columns.str.contains("^Unnamed")]
                st.dataframe(df.head(15), use_container_width=True)

                numeric_cols = df.select_dtypes(include=["number"]).columns
                if len(numeric_cols) >= 1 and len(df.columns) >= 2:
                    st.bar_chart(df.set_index(df.columns[0])[numeric_cols[0]].head(20))

                summary_stats = df.describe(include="all").to_string()
                sample_rows = df.head(30).to_string()

                finance_prompt = f"""
                You are a CFO and Senior Business Data Analyst.
                Analyze this business spreadsheet data:
                Columns: {list(df.columns)}
                Summary Stats:
                {summary_stats}
                Sample Data:
                {sample_rows}

                User Question: {data_question or "Provide a full financial & sales health check."}

                Provide:
                1. **Key Financial & Sales Findings** (exact numbers).
                2. **Hidden Profit Leaks or Cost Issues**.
                3. **3 Concrete Actions to Increase Net Profit**.
                """

                fin_resp = client.models.generate_content( # type: ignore
                    model="gemini-2.5-flash",
                    contents=finance_prompt
                )
                fin_report = fin_resp.text
                st.markdown("### 💡 CFO Diagnostic Summary")
                st.markdown(fin_report)

                if st.session_state.user_email:
                    save_audit_to_cloud(st.session_state.user_email, "Financial Data Audit", uploaded_file.name, fin_report)
                    st.success("✅ Financial report saved to your Cloud Workspace!")

            except Exception as e:
                st.error(f"Error reading file: {e}")
