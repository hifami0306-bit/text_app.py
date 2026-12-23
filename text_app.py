import streamlit as st
from google import genai
import speech_recognition as sr
import sqlite3
import pypdf
import os
import uuid
import urllib.parse
import requests
import io
import time
import tempfile
import fitz
import pandas as pd
from PIL import Image
from gtts import gTTS
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
import base64

# ==========================================
# FINAL DARK THEME + WHITE TEXT
# ==========================================
st.markdown("""
<style>
[data-testid="stFileUploader"] section,
[data-testid="stFileUploader"] div,
[data-testid="stFileUploader"] {
    background-color: #1e293b !important;
    color: #ffffff !important;
}
[data-testid="stFileUploader"] * {
    color: #ffffff !important;
}
[data-testid="stFileUploader"] button {
    background-color: #8e44ad !important;
    color: #ffffff !important;
    border: none !important;
}
    .stApp, .main, .block-container, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #0f172a !important;
        color: #ffffff !important;
    }
    p, span, div, h1, h2, h3, h4, h5, h6, label, .stMarkdown, .stChatMessage {
        color: #ffffff !important;
    }
    /* ===== FORCE DARK FOR ALL WIDGETS ===== */

/* Expander box (Options) */
[data-testid="stExpander"] {
    background-color: #1e293b !important;
    border: 1px solid #8e44ad !important;
    border-radius: 10px !important;
}
[data-testid="stExpander"] summary {
    background-color: #1e293b !important;
    color: #ffffff !important;
}
[data-testid="stExpander"] summary * {
    color: #ffffff !important;
}

/* Text Input (Admin Password, DB sawal) */
.stTextInput input {
    background-color: #1e293b !important;
    color: #ffffff !important;
    border: 1px solid #8e44ad !important;
}
.stTextInput label {
    color: #ffffff !important;
}

/* Alert (Admin Mode ON) */
[data-testid="stAlert"] {
    background-color: #1e293b !important;
    color: #ffffff !important;
}
[data-testid="stAlert"] * {
    color: #ffffff !important;
}

/* File Uploader */
[data-testid="stFileUploader"] {
    background-color: #1e293b !important;
    color: #ffffff !important;
}
[data-testid="stFileUploader"] * {
    color: #ffffff !important;
}
[data-testid="stFileUploader"] button {
    background-color: #8e44ad !important;
    color: #ffffff !important;
}

/* Chat Input */
.stChatInput textarea, .stChatInput input {
    background-color: #1e293b !important;
    color: #ffffff !important;
}
/* st.info / st.success / st.warning - dark box + white text */
[data-testid="stAlert"] {
    background-color: #1e293b !important;
    color: #ffffff !important;
    border: 1px solid #8e44ad !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] div,
[data-testid="stAlert"] span,
[data-testid="stAlert"] * {
    color: #ffffff !important;
}

/* File uploader ka andar ka white area dark */
[data-testid="stFileUploader"] section,
[data-testid="stFileUploader"] div {
    background-color: #1e293b !important;
    color: #ffffff !important;
}
[data-testid="stFileUploader"] small,
[data-testid="stFileUploader"] span {
    color: #ffffff !important;
}
.stChatInput textarea::placeholder {
    color: #94a3b8 !important;
}
/* File Uploader - dark box + white text */
[data-testid="stFileUploader"] {
    background-color: #1e293b !important;
    border: 1px solid #8e44ad !important;
    border-radius: 10px !important;
    padding: 10px !important;
}
[data-testid="stFileUploader"] * {
    color: #ffffff !important;
}
[data-testid="stFileUploader"] button {
    background-color: #8e44ad !important;
    color: #ffffff !important;
    border: none !important;
}

/* Radio options - dark text */
.stRadio label, .stRadio div[role="radiogroup"] label p {
    color: #ffffff !important;
}
    .header-container {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 12px;
        margin-bottom: 5px;
    }
    .header-icon {
        width: 45px;
        height: 45px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid #8e44ad;
    }
    .main-title {
        font-size: 38px;
        font-weight: 800;
        background: linear-gradient(90deg, #8e44ad, #4b6cb7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .sub-title {
        text-align: center;
        color: #b0b0c0;
        font-size: 15px;
        margin-bottom: 20px;
    }
    .stChatMessage {
        background-color: #1e293b !important;
        border-radius: 12px !important;
        padding: 10px !important;
    }
    .stChatInput textarea, .stTextInput input {
        background-color: #1e293b !important;
        color: #ffffff !important;
    }
    .stChatInput textarea::placeholder {
        color: #94a3b8 !important;
    }
    .stButton > button {
        background: linear-gradient(90deg, #8e44ad, #4b6cb7);
        color: white;
        border-radius: 8px;
        border: none;
        padding: 8px 16px;
        font-weight: 600;
    }
    /* Error/Traceback box dark */
    .stException, [data-testid="stException"], pre, code {
        background-color: #1e293b !important;
        color: #ffffff !important;
    }
    .stException *, pre *, code * {
        color: #ffffff !important;
    }
    /* Success/Info messages dark */
    [data-testid="stAlert"] {
        background-color: #1e293b !important;
        color: #ffffff !important;
    }
    [data-testid="stAlert"] * {
        color: #ffffff !important;
    }
    /* Radio buttons labels white */
    .stRadio label {
        color: #ffffff !important;
    }
    /* Expander dark */
    [data-testid="stExpander"] summary {
        background-color: #1e293b !important;
        color: #ffffff !important;
        border: 1px solid #8e44ad !important;
    }
    [data-testid="stExpander"] summary * {
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# DATABASE SETUP (Chat History)
# ==========================================
DB_NAME = 'chat_history_v18.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, title TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (session_id TEXT, role TEXT, content TEXT)''')
    conn.commit()
    conn.close()

def create_new_session():
    session_id = str(uuid.uuid4())
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO sessions (id, title) VALUES (?, ?)", (session_id, "New Chat"))
    conn.commit()
    conn.close()
    return session_id

def get_all_sessions():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, title FROM sessions ORDER BY rowid DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def update_session_title(session_id, first_message):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    title = first_message[:20] + "..." if len(first_message) > 20 else first_message
    c.execute("UPDATE sessions SET title = ? WHERE id = ?", (title, session_id))
    conn.commit()
    conn.close()

def save_message(session_id, role, content):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO messages VALUES (?, ?, ?)", (session_id, role, content))
    conn.commit()
    conn.close()

def load_messages(session_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT role, content FROM messages WHERE session_id = ?", (session_id,))
    rows = c.fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in rows]

def delete_session(session_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    c.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()

init_db()
def save_data_from_chat(user_message, client_id="default"):
    """User ke message se data nikaal kar database mein save karta hai"""
    conn = sqlite3.connect('business_data.db')
    c = conn.cursor()
    
    # Table banayein agar nahi hai
    c.execute('''CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id TEXT,
        product TEXT,
        quantity INTEGER,
        price INTEGER,
        total INTEGER,
        date TEXT
    )''')
    
    # AI se SQL query banwayein
    prompt = f"""You are a SQL expert. Extract sales data from this message and create an INSERT query.
Message: "{user_message}"
Table: sales (client_id, product, quantity, price, total, date)
Return ONLY the SQL query. If no data found, return "NONE".
"""
    client = genai.Client(api_key=API_KEY)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    )
    sql = response.text.strip().replace("```sql", "").replace("```", "").strip()
    
    if sql and sql != "NONE":
        try:
            c.execute(sql)
            conn.commit()
            conn.close()
            return f"✅ Data save ho gaya! Query: {sql}"
        except Exception as e:
            conn.close()
            return f"❌ Error: {e}"
    else:
        conn.close()
        return "❌ Koi data nahi mila."
st.set_page_config(page_title="Talha AI", page_icon="🤖", layout="centered")

# Session State
if "current_session" not in st.session_state:
    sessions = get_all_sessions()
    if not sessions:
        st.session_state.current_session = create_new_session()
    else:
        st.session_state.current_session = sessions[0][0]

# Header
img_html = ""
if os.path.exists("talha.jpg.jpeg"):
    with open("talha.jpg.jpeg", "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
        img_html = f'<img src="data:image/jpeg;base64,{b64}" class="header-icon">'
elif os.path.exists("talha.jpg"):
    with open("talha.jpg", "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
        img_html = f'<img src="data:image/jpeg;base64,{b64}" class="header-icon">'

st.markdown(f'''
<div class="header-container">
    {img_html}
    <h1 class="main-title">Talha AI</h1>
</div>
<p class="sub-title">Your Intelligent AI Assistant for Education, Business & Beyond</p>
''', unsafe_allow_html=True)

API_KEY = st.secrets["API_KEY"]
os.environ["GOOGLE_API_KEY"] = API_KEY

# ==========================================
# OPTIONS EXPANDER
# ==========================================
with st.expander("➕ Options (Admin, Business Data, Image, Voice, History)", expanded=False):

    st.subheader("🔐 Admin Login")
    admin_password = st.text_input("Admin Password ", type="password", key="admin_pass")
    is_admin = (admin_password == "1134")

    uploaded_files = None
    if is_admin:
        st.markdown('<div style="background-color:#1e293b; padding:12px; border-radius:8px; border:1px solid #22c55e; color:#ffffff; font-weight:bold;">🟢 Admin Mode ON</div>', unsafe_allow_html=True)
        uploaded_files = st.file_uploader(
            "PDF ya Photos (10-15) Upload Karein",
            type=["pdf", "jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key="pdf_uploader"
        )
    else:
       st.markdown('<div style="background-color:#1e293b; padding:10px; border-radius:8px; border:1px solid #f59e0b; color:#ffffff;">ℹ️ Customer Mode: File upload ke liye Admin Login karein.</div>', unsafe_allow_html=True)
    st.write("---")

    # BUSINESS DATA ASSISTANT
    st.subheader("📊 Business Data Assistant")
    uploaded_data_file = st.file_uploader(
        "Excel (.xlsx), CSV, ya SQLite (.db) file upload karein",
        type=["db", "sqlite", "csv", "xlsx"],
        key="data_uploader"
    )

    schema_text = ""
    db_path = None

    if uploaded_data_file is not None:
        file_ext = os.path.splitext(uploaded_data_file.name)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_data:
            tmp_data.write(uploaded_data_file.getvalue())
            tmp_data_path = tmp_data.name

        try:
            if file_ext in [".csv", ".xlsx"]:
                db_path = tempfile.NamedTemporaryFile(delete=False, suffix=".db").name
                conn = sqlite3.connect(db_path)
                if file_ext == ".csv":
                    df_uploaded = pd.read_csv(tmp_data_path)
                else:
                    df_uploaded = pd.read_excel(tmp_data_path)
                # Unnamed columns hata dein
                df_uploaded = df_uploaded.loc[:, ~df_uploaded.columns.str.contains('^Unnamed')]
                df_uploaded.to_sql("business_data", conn, if_exists="replace", index=False)
                conn.close()
            else:
                db_path = tmp_data_path

            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            c.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = c.fetchall()
            for table in tables:
                c.execute(f"PRAGMA table_info({table[0]});")
                cols = c.fetchall()
                schema_text += f"Table {table[0]}: {[col[1] for col in cols]}\n"
            conn.close()
            st.success("Data ready! Ab sawal poochein.")
        except Exception as e:
            st.error(f"File process error: {e}")

    db_model = st.radio("AI Model Select Karein", ["Gemini", "OpenAI", "DeepSeek", "Grok", "Anthropic"], key="db_model", horizontal=True)
    db_chart = st.radio("Chart Type", ["Bar Chart", "Line Chart", "Pie Chart"], key="db_chart", horizontal=True)
    db_question = st.text_input("Business data se sawal poochein...", key="db_question")
    db_ask_btn = st.button("🚀 Answer Generate Karein", key="db_ask_btn")

    st.write("---")

    image_mode = st.toggle("🎨 Image Generation ON karein", key="img_mode")
    if image_mode:
        st.selectbox("Aspect Ratio", ["1:1 (Square)", "16:9 (Landscape)", "9:16 (Portrait)"], key="aspect_ratio")
        st.selectbox("Style", ["Realistic", "Anime", "3D Render", "Cyberpunk", "Fantasy"], key="image_style")

    st.write("---")

    if st.button("➕ New Chat", key="new_chat_btn"):
        st.session_state.current_session = create_new_session()
        if "vectorstore" in st.session_state:
            del st.session_state.vectorstore
        st.rerun()

    st.subheader("🕰️ Chat History")
    all_sessions = get_all_sessions()
    for sess_id, title in all_sessions:
        is_current = "🟢 " if sess_id == st.session_state.current_session else "💬 "
        col1, col2 = st.columns([5, 1])
        with col1:
            if st.button(f"{is_current}{title}", key=f"open_{sess_id}", use_container_width=True):
                st.session_state.current_session = sess_id
                if "vectorstore" in st.session_state:
                    del st.session_state.vectorstore
                st.rerun()
        with col2:
            if st.button("🗑️", key=f"del_{sess_id}"):
                delete_session(sess_id)
                if st.session_state.current_session == sess_id:
                    remaining = get_all_sessions()
                    st.session_state.current_session = remaining[0][0] if remaining else create_new_session()
                st.rerun()

    st.write("---")
    audio_value = st.audio_input("🎤 Voice Input", key="voice_recorder")

# ==========================================
# BUSINESS DATA ASSISTANT LOGIC
# ==========================================
if db_ask_btn and db_question and schema_text and db_path:
    with st.spinner("Answer ban raha hai..."):
        sql_prompt = f"""You are a SQL expert. Database schema:
{schema_text}
Convert this question into a valid SQLite SQL query. Return ONLY the SQL query, nothing else.
Question: {db_question}"""
        client_db = genai.Client(api_key=API_KEY)
        resp = client_db.models.generate_content(model="gemini-3.8-flash", contents=sql_prompt)
        sql_query = resp.text.strip().replace("```sql", "").replace("```", "").strip()
        st.code(sql_query, language="sql", line_numbers=False, wrap_lines=True)
        try:
            conn = sqlite3.connect(db_path)
            df = pd.read_sql_query(sql_query, conn)
            conn.close()
            st.dataframe(df)
            if len(df.columns) >= 2:
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    x_col = df.columns[0]
                    y_col = numeric_cols[0]
                    if db_chart == "Bar Chart":
                        st.bar_chart(df.set_index(x_col)[y_col])
                    elif db_chart == "Line Chart":
                        st.line_chart(df.set_index(x_col)[y_col])
        except Exception as e:
            st.error(f"Query error: {e}")

# ==========================================
# PDF/PHOTO PROCESSING
# ==========================================
if uploaded_files and not image_mode:
    current_files_key = ",".join([f.name for f in uploaded_files])
    if "current_files_key" not in st.session_state or st.session_state.current_files_key != current_files_key:
        st.session_state.current_files_key = current_files_key
        if "vectorstore" in st.session_state:
            del st.session_state.vectorstore
        with st.spinner("Files process ho rahi hain..."):
            try:
                text = ""
                client = genai.Client(api_key=API_KEY)
                total_files = len(uploaded_files)
                progress_bar = st.progress(0)
                for idx, file in enumerate(uploaded_files):
                    if file.type == "application/pdf":
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                            tmp_file.write(file.getvalue())
                            tmp_file_path = tmp_file.name
                        doc = fitz.open(tmp_file_path)
                        for page_num in range(len(doc)):
                            page = doc.load_page(page_num)
                            page_text = page.get_text()
                            if len(page_text.strip()) < 50:
                                pix = page.get_pixmap(dpi=150)
                                img = Image.open(io.BytesIO(pix.tobytes("png")))
                                response = client.models.generate_content(
                                    model="gemini-3.8-flash",
                                    contents=["Is tasveer mein jo likha hai, usay text mein badal do.", img]
                                )
                                page_text = response.text
                            text += page_text + "\n"
                        doc.close()
                    else:
                        img = Image.open(file)
                        response = client.models.generate_content(
                            model="gemini-3.8-flash",
                            contents=["Is tasveer mein jo likha hai, usay text mein badal do.", img]
                        )
                        text += response.text + "\n"
                    progress_bar.progress((idx + 1) / total_files)
                text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
                chunks = text_splitter.split_text(text)
                embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
                vectorstore = FAISS.from_texts(chunks, embedding=embeddings)
                st.session_state.vectorstore = vectorstore
                st.success("Files tayyar hain!")
            except Exception as e:
                st.error(f"Process error: {e}")

# Chat Display
messages = load_messages(st.session_state.current_session)
for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = None
if audio_value:
    r = sr.Recognizer()
    with sr.AudioFile(audio_value) as source:
        audio_data = r.record(source)
        try:
            prompt = r.recognize_google(audio_data, language='ur-PK')
        except Exception:
            st.error("Awaaz samajh nahi aayi.")

text_prompt = st.chat_input("Apna sawal likhein...")
if text_prompt:
    prompt = text_prompt

if prompt:
    # Agar user data save karna chahta hai
    if any(word in prompt.lower() for word in ["sale", "biki", "bika", "save karo", "add karo"]):
        result = save_data_from_chat(prompt, client_id="client_1")
        with st.chat_message("assistant"):
            st.markdown(result)
    else:
        # Normal chat response
        with st.chat_message("user"):
            st.markdown(prompt)
        if len(messages) == 0:
            update_session_title(st.session_state.current_session, prompt)
        save_message(st.session_state.current_session, "user", prompt)

                with st.chat_message("assistant"):
            try:
                if image_mode:
                    pass
                else:
                    client = genai.Client(api_key=API_KEY)
                    models_to_try = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3.8-flash"]
                    response = None
                    last_error = None
                    if "vectorstore" in st.session_state:
                        docs = st.session_state.vectorstore.similarity_search(prompt, k=3)
                        context = "\n\n".join([doc.page_content for doc in docs])
                        contents = f"Document Context:\n{context}\n\nUser Question: {prompt}"
                    else:
                        history = load_messages(st.session_state.current_session)
                        contents = [{"role": "user" if m["role"]=="user" else "model", "parts": [{"text": m["content"]}]} for m in history]

                    for model_name in models_to_try:
                        if response: break
                        for attempt in range(3):
                            try:
                                response = client.models.generate_content_stream(model=model_name, contents=contents)
                                break
                            except Exception as e:
                                last_error = e
                                if "503" in str(e) or "UNAVAILABLE" in str(e):
                                    time.sleep(2)
                                    continue
                                else:
                                    break

                    if response:
                        def generate_chunks():
                            for chunk in response:
                                if chunk.text:
                                    yield chunk.text
                        full_response = st.write_stream(generate_chunks())
                        save_message(st.session_state.current_session, "assistant", full_response)
                        try:
                            if any('\u0600' <= c <= '\u06FF' for c in full_response):
                                tts = gTTS(text=full_response, lang='ur', slow=False)
                            else:
                                tts = gTTS(text=full_response, lang='en', slow=False)
                            audio_bytes = io.BytesIO()
                            tts.write_to_fp(audio_bytes)
                            audio_bytes.seek(0)
                            st.audio(audio_bytes, format='audio/mp3')
                        except Exception as e:
                            st.warning(f"Voice error: {e}")
                    else:
                        st.error(f"AI server busy hai. (Error: {last_error})")
            except Exception as e:
                st.error(f"Error aya: {e}")
