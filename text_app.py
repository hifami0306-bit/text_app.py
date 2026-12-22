import streamlit as st # type: ignore
from google import genai
import speech_recognition as sr # type: ignore
import sqlite3
import pypdf # type: ignore
import os
import uuid
import urllib.parse
import requests
import io
import time
import tempfile
import fitz # type: ignore
from PIL import Image
from gtts import gTTS
from langchain_google_genai import GoogleGenerativeAIEmbeddings # type: ignore
from langchain_community.vectorstores import FAISS # type: ignore
from langchain_text_splitters import RecursiveCharacterTextSplitter # type: ignore
import base64
import pandas as pd # type: ignore
from openai import OpenAI  # type: ignore # type: ignore

# ==========================================
# PROFESSIONAL THEME + CHATGPT STYLE
# ==========================================
st.markdown("""
<style>
.stApp, .main, .block-container {
    background-color: #0e1117 !important;
    color: #ffffff !important;
}
/* Chat Input Text White */
[data-testid="stChatInput"] textarea,
[data-testid="stChatInput"] input,
.stChatInput textarea {
    color: #ffffff !important;
    background-color: #1e1e2f !important;
}
/* Placeholder text light gray */
[data-testid="stChatInput"] textarea::placeholder,
.stChatInput textarea::placeholder {
    color: #a0a0b0 !important;
}
    /* FORCE DARK BACKGROUND + WHITE TEXT */
.stApp, .main, .block-container, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background-color: #0e1117 !important;
    color: #ffffff !important;
}
p, span, div, h1, h2, h3, h4, h5, h6, label, .stMarkdown, .stChatMessage {
    color: #ffffff !important;
}
/* Chat bubbles dark */
.stChatMessage {
    background-color: #1e1e2f !important;
    border-radius: 12px !important;
}
/* Input box dark */
.stChatInput textarea, .stTextInput input {
    background-color: #1e1e2f !important;
    color: #ffffff !important;
}
    .stAPP, .main, ,block-container {
    background-colour: #0e1117 !important;
    colour: #ffffff !important;
}
    .stChatMessage p, .stChatMessage div, .stMarkdown p {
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
    /* Chat bar */
    .stChatInput {
        border-radius: 30px !important;
        border: 1px solid #8e44ad !important;
        background: #1e1e2f !important;
    }
    /* Plus button style */
    .stButton > button {
        background: linear-gradient(90deg, #8e44ad, #4b6cb7);
        color: white;
        border-radius: 50%;
        width: 45px;
        height: 45px;
        font-size: 20px;
        border: none;
        padding: 0;
    }
    .stButton > button:hover {
        background: linear-gradient(90deg, #4b6cb7, #8e44ad);
    }
    /* Chat bubbles */
    .stChatMessage {
        border-radius: 12px;
        background: rgba(255,255,255,0.05);
        padding: 10px;
    }
    /* Admin box */
    .admin-box {
        background: rgba(255,255,255,0.05);
        border: 1px solid #8e44ad;
        border-radius: 10px;
        padding: 12px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# DATABASE SETUP
# ==========================================
DB_NAME = 'chat_history_v13.db'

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
st.set_page_config(page_title="Talha AI", page_icon="🤖", layout="centered")

# Session state
if "current_session" not in st.session_state:
    sessions = get_all_sessions()
    if not sessions:
        st.session_state.current_session = create_new_session()
    else:
        st.session_state.current_session = sessions[0][0]

# Header with image + title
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

# ==========================================
# PLUS (+) BUTTON FOR ALL FEATURES
# ==========================================
with st.expander("➕ Options (Admin, Image, Voice, Chat History)", expanded=False):
    # Admin Login
    st.markdown('<div class="admin-box">', unsafe_allow_html=True)
    st.subheader("🔐 Admin Login")
    admin_password = st.text_input("Admin Password", type="password")
    is_admin = (admin_password == "1134")
    st.markdown('</div>', unsafe_allow_html=True)

    if is_admin:
        st.success("Admin Mode ON 🟢")
        uploaded_files = st.file_uploader(
            "PDF ya Photos (10-15) Upload Karein",
            type=["pdf", "jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key="pdf_uploader"
        )
    else:
        uploaded_files = None
        st.info("Customer Mode: File upload ke liye Admin Login karein.")

    st.write("---")
    # Image Mode
    image_mode = st.toggle("🎨 Image Generation ON karein")
    if image_mode:
        st.selectbox("Aspect Ratio", ["1:1 (Square)", "16:9 (Landscape)", "9:16 (Portrait)"], key="aspect_ratio")
        st.selectbox("Style", ["Realistic", "Anime", "3D Render", "Cyberpunk", "Fantasy"], key="image_style")

    st.write("---")
    # New Chat & History
    st.write("---")
    st.subheader("📊 DB TALK AI (Database Chat)")
    
    # Database file upload
    db_file = st.file_uploader("SQLite Database (.db) upload karein", type=["db", "sqlite"], key="db_uploader")
    
    if db_file is not None:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp_db:
            tmp_db.write(db_file.getvalue())
            db_path = tmp_db.name
        
        # Schema nikalein
        try:
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            c.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = c.fetchall()
            schema_text = ""
            for table in tables:
                c.execute(f"PRAGMA table_info({table[0]});")
                cols = c.fetchall()
                schema_text += f"Table {table[0]}: {[col[1] for col in cols]}\n"
            conn.close()
            st.success("Database schema ready!")
        except Exception as e:
            st.error(f"Database error: {e}")
            schema_text = ""
        
        # AI Model Dropdown
        ai_provider = st.selectbox(
            "AI Model Select Karein",
            ["Gemini", "OpenAI", "DeepSeek", "Grok", "Anthropic"],
            key="db_ai_provider"
        )
        
        # User ka sawal
        db_question = st.text_input("Database se sawal poochein (e.g., 'kitni sales hui?')", key="db_question")
        
        if st.button("Generate SQL & Answer", key="db_ask_btn") and db_question and schema_text:
            with st.spinner("SQL Query ban rahi hai..."):
                # AI ko SQL query banane ka instruction
                sql_prompt = f"""You are a SQL expert. Database schema:
{schema_text}

Convert this question into a valid SQLite SQL query. Return ONLY the SQL query, nothing else.
Question: {db_question}"""
                
                # Model ke hisaab se call karein
                if ai_provider == "Gemini":
                    client_db = genai.Client(api_key=API_KEY) # type: ignore
                    resp = client_db.models.generate_content(model="gemini-3.5-flash-lite", contents=sql_prompt)
                    sql_query = resp.text.strip()
                else:
                    # OpenAI-compatible providers
                    base_urls = {
                        "OpenAI": None,
                        "DeepSeek": "https://api.deepseek.com/v1",
                        "Grok": "https://api.x.ai/v1",
                        "Anthropic": None  # Anthropic alag SDK use karta hai
                    }
                    # Filhal sirf Gemini supported hai agar doosri keys nahi hain
                    st.warning(f"{ai_provider} ke liye API key nahi hai. Gemini use kar rahe hain.")
                    client_db = genai.Client(api_key=API_KEY) # type: ignore
                    resp = client_db.models.generate_content(model="gemini-3.5-flash-lite", contents=sql_prompt)
                    sql_query = resp.text.strip()
                
                # SQL query clean karein (extra text hata dein)
                sql_query = sql_query.replace("```sql", "").replace("```", "").strip()
                st.code(sql_query, language="sql")
                
                # Query run karein
                try:
                    conn = sqlite3.connect(db_path)
                    df = pd.read_sql_query(sql_query, conn)
                    conn.close()
                    
                    st.dataframe(df)
                    
                    # Graph banayein (agar numeric columns hain)
                    if len(df.columns) >= 2:
                        numeric_cols = df.select_dtypes(include=['number']).columns
                        if len(numeric_cols) > 0:
                            chart_type = st.selectbox("Chart Type", ["Bar Chart", "Line Chart", "Pie Chart"], key="chart_type")
                            x_col = df.columns[0]
                            y_col = numeric_cols[0]
                            
                            if chart_type == "Bar Chart":
                                st.bar_chart(df.set_index(x_col)[y_col])
                            elif chart_type == "Line Chart":
                                st.line_chart(df.set_index(x_col)[y_col])
                            elif chart_type == "Pie Chart":
                                st.echarts_chart({
                                    "series": [{
                                        "type": "pie",
                                        "data": [{"name": str(row[x_col]), "value": row[y_col]} for _, row in df.iterrows()]
                                    }]
                                })
                except Exception as e:
                    st.error(f"SQL Query error: {e}")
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
                    if remaining:
                        st.session_state.current_session = remaining[0][0]
                    else:
                        st.session_state.current_session = create_new_session()
                st.rerun()

    st.write("---")
    # Voice Input
    audio_value = st.audio_input("🎤 Voice Input", key="voice_recorder")

API_KEY = st.secrets["API_KEY"]
os.environ["GOOGLE_API_KEY"] = API_KEY

# ==========================================
# FILE PROCESSING (PDF + Photo)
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
                    st.info(f"Processing: {file.name} ({idx+1}/{total_files})")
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
                if len(text.strip()) < 50:
                    st.error("⚠️ In files se koi text nahi mila.")
                else:
                    text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
                    chunks = text_splitter.split_text(text)
                    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
                    vectorstore = FAISS.from_texts(chunks, embedding=embeddings)
                    st.session_state.vectorstore = vectorstore
                    st.success(f"✅ {total_files} files tayyar hain! Ab sawal poochhein.")
            except Exception as e:
                st.error(f"Process error: {e}")

# Chat Display
messages = load_messages(st.session_state.current_session)
for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Voice Logic
prompt = None
if audio_value:
    r = sr.Recognizer()
    with sr.AudioFile(audio_value) as source:
        audio_data = r.record(source)
        try:
            text = r.recognize_google(audio_data, language='ur-PK')
            prompt = text
        except Exception:
            st.error("Awaaz samajh nahi aayi.")

# Text Input
text_prompt = st.chat_input("Apna sawal likhein...")
if text_prompt:
    prompt = text_prompt

# ==========================================
# AI RESPONSE
# ==========================================
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    if len(messages) == 0:
        update_session_title(st.session_state.current_session, prompt)
    save_message(st.session_state.current_session, "user", prompt)

    with st.chat_message("assistant"):
        try:
            if image_mode:
                with st.spinner("Tasveer ban rahi hai..."):
                    aspect = st.session_state.get("aspect_ratio", "1:1 (Square)")
                    if "16:9" in aspect: base_w, base_h = 1920, 1080
                    elif "9:16" in aspect: base_w, base_h = 1080, 1920
                    else: base_w, base_h = 1024, 1024
                    style = st.session_state.get("image_style", "Realistic")
                    quality_boost = "masterpiece, best quality, ultra-detailed, 8k resolution, cinematic lighting, sharp focus, "
                    if style == "Realistic": s_prompt = quality_boost + "photorealistic, professional photography, hyper-realistic"
                    elif style == "Anime": s_prompt = quality_boost + "anime style, studio ghibli, vibrant colors, 2d illustration"
                    elif style == "3D Render": s_prompt = quality_boost + "3d render, octane render, unreal engine 5"
                    elif style == "Cyberpunk": s_prompt = quality_boost + "cyberpunk, neon lights, futuristic city"
                    elif style == "Fantasy": s_prompt = quality_boost + "fantasy art, magical, dreamy, epic composition"
                    else: s_prompt = quality_boost
                    final_prompt = prompt + ", " + s_prompt
                    models_to_try = ["flux", "turbo", "sana"]
                    image_loaded = False
                    for model_name in models_to_try:
                        if image_loaded: break
                        try:
                            encoded_prompt = urllib.parse.quote(final_prompt)
                            image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?model={model_name}&width={base_w}&height={base_h}&enhance=true&seed={int(time.time())}"
                            response = requests.get(image_url, timeout=40)
                            if response.status_code == 200:
                                img = Image.open(io.BytesIO(response.content))
                                width, height = img.size
                                cropped_img = img.crop((0, 0, width, height - 45))
                                st.image(cropped_img, caption=f"{prompt} (Style: {style})")
                                save_message(st.session_state.current_session, "assistant", f"🎨 Image generated: {prompt}")
                                image_loaded = True
                        except Exception:
                            continue
                    if not image_loaded:
                        st.error("Image service busy hai. Thodi der baad try karein.")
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
                    st.error(f"AI server busy hai. Thodi der baad try karein. (Error: {last_error})")
        except Exception as e:
            st.error(f"Error aya: {e}")
