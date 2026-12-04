from __future__ import annotations
import base64, hashlib, hmac, io, json, os, re, secrets, smtplib, sqlite3, uuid
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st
import plotly.express as px
from docx import Document
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from xml.sax.saxutils import escape as xml_escape

from run_experiments import call_llm

ROOT = Path(__file__).parent
DB = ROOT / "meeting_history.db"
PROMPT_FILE = ROOT / "prompts" / "v4_extract.txt"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
STATUSES = ["Pending", "In Progress", "Blocked", "Completed"]
PRIORITIES = ["High", "Medium", "Low"]

st.set_page_config(page_title="MeetingMinutes-PE | AI Workspace", page_icon="📝", layout="wide", initial_sidebar_state="expanded")

# ---------- DATABASE (keeps the original meetings table and its records) ----------
def db():
    conn = sqlite3.connect(DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS meetings (
        id TEXT PRIMARY KEY, title TEXT, created_at TEXT, transcript TEXT,
        result_json TEXT, status_json TEXT)""")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(meetings)")}
    if "owner" not in cols:
        conn.execute("ALTER TABLE meetings ADD COLUMN owner TEXT DEFAULT 'local'")
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY, salt TEXT NOT NULL, password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS app_settings (
        owner TEXT, setting_key TEXT, setting_value TEXT,
        PRIMARY KEY(owner, setting_key))""")
    conn.commit()
    return conn


def password_hash(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000).hex()


def create_user(username: str, password: str):
    conn = db()
    if conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
        conn.close(); return False, "That username already exists."
    salt = secrets.token_bytes(16)
    conn.execute("INSERT INTO users VALUES(?,?,?,?)", (username, salt.hex(), password_hash(password, salt), datetime.now().isoformat(timespec="seconds")))
    # Existing pre-login meetings are adopted by the first account, preserving history.
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1:
        conn.execute("UPDATE meetings SET owner=? WHERE owner='local'", (username,))
    conn.commit(); conn.close()
    return True, "Account created."


def authenticate(username: str, password: str) -> bool:
    conn = db(); row = conn.execute("SELECT salt,password_hash FROM users WHERE username=?", (username,)).fetchone(); conn.close()
    if not row: return False
    return hmac.compare_digest(password_hash(password, bytes.fromhex(row["salt"])), row["password_hash"])


def get_setting(owner, key, default=""):
    conn = db(); row = conn.execute("SELECT setting_value FROM app_settings WHERE owner=? AND setting_key=?", (owner,key)).fetchone(); conn.close()
    return row[0] if row else default


def set_setting(owner, key, value):
    conn = db(); conn.execute("INSERT OR REPLACE INTO app_settings VALUES(?,?,?)", (owner,key,str(value))); conn.commit(); conn.close()


def save_meeting(meeting_id, title, transcript, result, statuses, owner):
    conn = db()
    old = conn.execute("SELECT created_at FROM meetings WHERE id=?", (meeting_id,)).fetchone()
    created = old[0] if old else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("""INSERT OR REPLACE INTO meetings
        (id,title,created_at,transcript,result_json,status_json,owner)
        VALUES(?,?,?,?,?,?,?)""", (meeting_id,title,created,transcript,json.dumps(result,ensure_ascii=False),json.dumps(statuses,ensure_ascii=False),owner))
    conn.commit(); conn.close()


def list_meetings(owner):
    conn=db(); rows=conn.execute("SELECT id,title,created_at,transcript,result_json,status_json FROM meetings WHERE owner=? ORDER BY created_at DESC",(owner,)).fetchall(); conn.close(); return rows


def load_meeting(meeting_id, owner):
    conn=db(); row=conn.execute("SELECT id,title,created_at,transcript,result_json,status_json FROM meetings WHERE id=? AND owner=?",(meeting_id,owner)).fetchone(); conn.close(); return row


def delete_meeting(meeting_id, owner):
    conn=db(); conn.execute("DELETE FROM meetings WHERE id=? AND owner=?",(meeting_id,owner)); conn.commit(); conn.close()

# ---------- AI / STRUCTURED DATA ----------
def parse_json(raw):
    raw=re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    match=re.search(r"\{.*\}",raw,re.S)
    if not match: raise ValueError("AI response did not contain a JSON object.")
    data=json.loads(match.group())
    for k in ("decisions","action_items","open_questions"):
        if not isinstance(data.get(k),list): data[k]=[]
    return data


def enrich_result(result):
    tasks=result.get("action_items",[])
    for task in tasks:
        task.setdefault("priority", "Medium")
        task.setdefault("status", "Pending")
        task.setdefault("category", "General")
        task.setdefault("risk", "")
    result.setdefault("summary", "")
    result.setdefault("key_points", [])
    result.setdefault("participants", [])
    result.setdefault("sentiment", "Not analyzed")
    return result


def ai_text(prompt, model=DEFAULT_MODEL):
    key=st.session_state.get("api_key","").strip()
    if not key: raise RuntimeError("Add your Gemini API key in Settings first.")
    os.environ["GEMINI_API_KEY"]=key
    return call_llm("gemini",model,prompt)


def analyze_extra(transcript, result, model):
    prompt=f'''You are an assistant enriching meeting minutes. Use ONLY the transcript and extracted minutes below. Never invent people, deadlines, or decisions. Return valid JSON only with keys: summary (2-4 sentences), key_points (array of strings), participants (array of names explicitly present), sentiment (one of Positive, Neutral, Mixed, Negative), action_items_enrichment (array aligned in the same order as action items, each with priority High/Medium/Low, category, risk string or empty). Prioritize based on urgency, blockers, and impact. Sentiment is a lightweight interpretation, not a psychological diagnosis.\nTRANSCRIPT:\n{transcript}\nEXTRACTED:\n{json.dumps(result,ensure_ascii=False)}'''
    return parse_json(ai_text(prompt,model))


def transcribe_audio(upload, model):
    # Gemini inline audio support; audio bytes are sent directly for transcription.
    import urllib.request
    key=st.session_state.get("api_key","").strip()
    if not key: raise RuntimeError("Add your Gemini API key in Settings first.")
    mime=upload.type or "audio/wav"
    payload={"contents":[{"parts":[{"text":"Transcribe this meeting audio verbatim. Preserve speaker names or distinguish speakers as Speaker 1, Speaker 2, etc. Do not summarize. Return only the transcript."},{"inline_data":{"mime_type":mime,"data":base64.b64encode(upload.getvalue()).decode()}}]}],"generationConfig":{"temperature":0,"maxOutputTokens":8192}}
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=180) as response: data=json.loads(response.read().decode())
    return "".join(p.get("text","") for p in data["candidates"][0]["content"]["parts"])


def chat_answer(question, rows, model):
    context=[]
    for r in rows:
        context.append({"title":r["title"],"date":r["created_at"],"transcript":r["transcript"],"minutes":json.loads(r["result_json"] or "{}")})
    prompt="Answer only from these saved meetings. If the answer is not present, say so. Cite the meeting title in your answer.\nMEETINGS:\n"+json.dumps(context,ensure_ascii=False)+"\nQUESTION:\n"+question
    return ai_text(prompt,model)


def make_pdf(result,title,statuses,created_at=""):
    buf=io.BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=1.5*cm,leftMargin=1.5*cm,topMargin=1.5*cm,bottomMargin=1.5*cm)
    styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name="Brand",parent=styles["Title"],textColor=colors.HexColor("#3658a5"),alignment=TA_CENTER,fontSize=23,spaceAfter=8))
    styles.add(ParagraphStyle(name="SectionMM",parent=styles["Heading2"],textColor=colors.HexColor("#3658a5"),spaceBefore=14,spaceAfter=7))
    story=[Paragraph("MEETINGMINUTES-PE",styles["Brand"]),Paragraph(xml_escape(title),styles["Heading1"]),Paragraph(f"Meeting date: {created_at or 'Not specified'} · Generated: {datetime.now():%d %b %Y %I:%M %p}",styles["Normal"]),Spacer(1,12)]
    if result.get("summary"): story += [Paragraph("Executive Summary",styles["SectionMM"]),Paragraph(xml_escape(result["summary"]),styles["BodyText"])]
    for heading,key in [("Decisions","decisions"),("Key Discussion Points","key_points"),("Open Questions","open_questions")]:
        story.append(Paragraph(heading,styles["SectionMM"]))
        vals=result.get(key,[]) or ["None recorded."]
        for v in vals: story.append(Paragraph("• "+xml_escape(str(v)),styles["BodyText"]))
    story.append(Paragraph("Action Items",styles["SectionMM"]))
    data=[["Task","Owner","Deadline","Priority","Status"]]
    for i,t in enumerate(result.get("action_items",[])):
        data.append([xml_escape(str(t.get("task",""))),xml_escape(str(t.get("owner") or "Unassigned")),xml_escape(str(t.get("deadline") or "—")),xml_escape(str(t.get("priority","Medium"))),xml_escape(str(statuses.get(str(i),t.get("status","Pending"))))])
    if len(data)==1: data.append(["No action items","—","—","—","—"])
    table=Table(data,repeatRows=1,colWidths=[6.3*cm,2.4*cm,2.2*cm,1.8*cm,2.2*cm])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#253d75")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.HexColor("#b8c5dd")),("VALIGN",(0,0),(-1,-1),"TOP"),("FONTSIZE",(0,0),(-1,-1),7.5),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#edf2fa")]),("PADDING",(0,0),(-1,-1),6)])); story.append(table)
    doc.build(story); buf.seek(0); return buf.getvalue()


def make_docx(result,title,statuses,created_at=""):
    doc=Document(); doc.add_heading("MeetingMinutes-PE",0); doc.add_heading(title,1); doc.add_paragraph(f"Meeting date: {created_at or 'Not specified'} | Generated: {datetime.now():%d %B %Y, %I:%M %p}")
    if result.get("summary"): doc.add_heading("Executive Summary",1); doc.add_paragraph(result["summary"])
    for heading,key in [("Decisions","decisions"),("Key Discussion Points","key_points"),("Open Questions","open_questions")]:
        doc.add_heading(heading,1)
        for v in result.get(key,[]): doc.add_paragraph(str(v),style="List Bullet")
    doc.add_heading("Action Items",1); table=doc.add_table(rows=1,cols=5); table.style="Light Shading Accent 1"
    for c,v in zip(table.rows[0].cells,["Task","Owner","Deadline","Priority","Status"]): c.text=v
    for i,t in enumerate(result.get("action_items",[])):
        cells=table.add_row().cells
        for c,v in zip(cells,[t.get("task",""),t.get("owner") or "Unassigned",t.get("deadline") or "—",t.get("priority","Medium"),statuses.get(str(i),"Pending")]): c.text=str(v)
    b=io.BytesIO(); doc.save(b); b.seek(0); return b.getvalue()


def make_xlsx(result,title,statuses):
    wb=Workbook(); ws=wb.active; ws.title="Action Items"; ws.append(["Meeting",title]); ws.append(["Task","Owner","Deadline","Priority","Category","Status","Risk"])
    for i,t in enumerate(result.get("action_items",[])): ws.append([t.get("task",""),t.get("owner") or "Unassigned",t.get("deadline") or "",t.get("priority","Medium"),t.get("category","General"),statuses.get(str(i),"Pending"),t.get("risk","")])
    for cell in ws[2]: cell.style="Headline 2"
    for col,width in {"A":48,"B":22,"C":18,"D":14,"E":18,"F":16,"G":40}.items(): ws.column_dimensions[col].width=width
    b=io.BytesIO(); wb.save(b); b.seek(0); return b.getvalue()


def esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

# ---------- VISUAL SYSTEM ----------
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
:root{--mm-bg:#080d1c;--mm-panel:#141f3c;--mm-border:rgba(132,160,255,.22);}
.stApp{background:radial-gradient(ellipse at 8% 5%,rgba(48,91,190,.24),transparent 34%),radial-gradient(ellipse at 95% 18%,rgba(123,61,205,.18),transparent 34%),#080d1c;color:#f3f6ff;font-family:Inter,sans-serif}
[data-testid="stHeader"]{background:rgba(8,13,28,.75);backdrop-filter:blur(16px)}
.main .block-container{max-width:1500px;padding-top:1.5rem;padding-bottom:4rem}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#101a36,#101326 75%,#17113b);border-right:1px solid var(--mm-border)}
section[data-testid="stSidebar"] *{color:#e6ecff}
h1,h2,h3{color:#f5f7ff!important;letter-spacing:-.7px;font-weight:800!important}
p,label,.stMarkdown{color:#d5def4}
div[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(38,59,108,.94),rgba(18,28,58,.96));padding:18px;border-radius:18px;border:1px solid rgba(123,157,255,.3);box-shadow:0 13px 28px rgba(0,0,0,.28),inset 0 1px rgba(255,255,255,.09);transition:.22s}
div[data-testid="stMetric"]:hover{transform:translateY(-4px);border-color:#69b9ff;box-shadow:0 18px 34px rgba(47,105,255,.2)}
div[data-testid="stMetricLabel"]{color:#b9c9ef!important} div[data-testid="stMetricValue"]{color:white!important;font-weight:850}
.stTextArea textarea,.stTextInput input,[data-baseweb="select"]>div{background:#0b142c!important;color:#f4f7ff!important;border:1px solid rgba(123,157,255,.34)!important;border-radius:12px!important}
.stButton>button,.stDownloadButton>button{background:linear-gradient(110deg,#6547ed,#347ff3 60%,#21b6e8);color:white!important;border:1px solid rgba(188,202,255,.35);border-radius:12px;font-weight:700;min-height:42px;box-shadow:0 8px 22px rgba(63,92,245,.22);transition:.2s}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-2px);box-shadow:0 13px 28px rgba(79,112,255,.35);border-color:#9edaff}
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stExpander"]{background:linear-gradient(145deg,rgba(29,44,82,.72),rgba(15,23,49,.82));border:1px solid var(--mm-border);border-radius:17px}
[data-testid="stFileUploader"]{background:rgba(27,43,83,.45);padding:12px;border:1px dashed rgba(100,165,255,.5);border-radius:15px}
[data-testid="stProgressBar"]>div>div{background:linear-gradient(90deg,#20d5c5,#398cff,#a45cff);border-radius:20px}
.mm-hero{position:relative;overflow:hidden;padding:34px 40px;margin:8px 0 25px;border-radius:25px;border:1px solid rgba(135,163,255,.28);background:radial-gradient(ellipse at 85% 20%,rgba(119,72,255,.35),transparent 42%),radial-gradient(ellipse at 12% 100%,rgba(29,150,255,.25),transparent 45%),linear-gradient(115deg,#101c3b,#17234b 52%,#211747);box-shadow:0 22px 55px rgba(0,0,0,.3),inset 0 1px rgba(255,255,255,.1)}
.mm-kicker{font-size:10px;letter-spacing:2px;color:#b8caff;font-weight:800}.mm-title{font-size:clamp(30px,4vw,46px);font-weight:900;letter-spacing:-1.8px;color:#fff;margin:16px 0 8px}.mm-title span{background:linear-gradient(90deg,#91c5ff,#b6a2ff,#e0b9ff);-webkit-background-clip:text;background-clip:text;color:transparent}.mm-sub{color:#c1cce5;max-width:720px;font-size:14px;line-height:1.7}.mm-chip{display:inline-block;border:1px solid rgba(153,180,255,.22);background:rgba(8,17,42,.35);padding:6px 10px;border-radius:99px;color:#c6d5ff;font-size:10px;letter-spacing:1px;margin-top:18px}
.mm-card{background:linear-gradient(145deg,rgba(30,48,91,.8),rgba(14,23,48,.85));border:1px solid rgba(123,157,255,.24);border-radius:17px;padding:16px 18px;margin:5px 0;box-shadow:0 10px 24px rgba(0,0,0,.18)}
.mm-muted{color:#9eafd3;font-size:12px}.mm-task{border-left:3px solid #7d9dff;padding:10px 13px;margin:7px 0;background:rgba(24,38,72,.55);border-radius:0 12px 12px 0}
@media(max-width:760px){.mm-hero{padding:25px 20px}.mm-title{font-size:30px}}
</style>""",unsafe_allow_html=True)
if st.session_state.get("theme","Dark")=="Light":
    st.markdown("""<style>
    .stApp{background:#f3f6fc!important;color:#17223b!important}
    h1,h2,h3,p,label,.stMarkdown{color:#17223b!important}
    section[data-testid="stSidebar"]{background:linear-gradient(180deg,#e5edff,#f3f6fc)!important}
    section[data-testid="stSidebar"] *{color:#17223b!important}
    div[data-testid="stMetric"]{background:linear-gradient(145deg,#fff,#eaf0ff)!important;border-color:#cbd7f0!important}
    div[data-testid="stMetricLabel"]{color:#536482!important} div[data-testid="stMetricValue"]{color:#17223b!important}
    .mm-hero{box-shadow:0 18px 42px rgba(38,60,110,.16)}
    </style>""",unsafe_allow_html=True)

# ---------- AUTH ----------
conn=db(); user_count=conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]; conn.close()
if "owner" not in st.session_state: st.session_state.owner=None
if not st.session_state.owner:
    st.markdown('<div class="mm-hero"><div class="mm-kicker">AI WORKSPACE / MEETING INTELLIGENCE</div><div class="mm-title">Meetings, <span>made actionable.</span></div><div class="mm-sub">A secure local workspace for meeting intelligence, decisions, and follow-through.</div><span class="mm-chip">MEETINGMINUTES-PE 2.0</span></div>',unsafe_allow_html=True)
    left,center,right=st.columns([1,1.2,1])
    with center:
        st.subheader("Welcome to your workspace")
        if user_count==0:
            st.info("Create the first local account. Existing meetings from the original app will be kept and assigned to this account.")
        mode=st.radio("",["Sign in","Create account"],horizontal=True)
        with st.form("auth_form"):
            username=st.text_input("Username",max_chars=40).strip()
            password=st.text_input("Password",type="password")
            confirm=st.text_input("Confirm password",type="password") if mode=="Create account" else ""
            submitted=st.form_submit_button("Continue",use_container_width=True)
        if submitted:
            if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}",username): st.error("Username must be 3–40 characters: letters, numbers, dot, underscore, hyphen.")
            elif len(password)<8: st.error("Use a password with at least 8 characters.")
            elif mode=="Create account" and password!=confirm: st.error("Passwords do not match.")
            elif mode=="Create account":
                ok,msg=create_user(username,password)
                if ok: st.session_state.owner=username; st.rerun()
                else: st.error(msg)
            elif authenticate(username,password): st.session_state.owner=username; st.rerun()
            else: st.error("Incorrect username or password.")
    st.caption("Accounts and data are stored in the local SQLite database on this machine. This is not yet production-grade cloud authentication.")
    st.stop()

owner=st.session_state.owner
if "api_key" not in st.session_state: st.session_state.api_key=""
if "active_id" not in st.session_state: st.session_state.active_id=None
if "draft_transcript" not in st.session_state: st.session_state.draft_transcript=""
if "draft_title" not in st.session_state: st.session_state.draft_title=""
model=DEFAULT_MODEL
if "theme" not in st.session_state:
    st.session_state.theme=get_setting(owner,"theme","Dark")



# ---------- CUSTOM PREMIUM SIDEBAR ----------

st.markdown("""
<style>
section[data-testid="stSidebar"] {
    background: linear-gradient(160deg,#080f20 0%,#101b34 55%,#11152d 100%) !important;
    border-right: 1px solid #263858;
}
section[data-testid="stSidebar"] > div {
    padding: 1.4rem 1rem;
}
section[data-testid="stSidebar"] .mm-brand {
    display:flex;
    align-items:center;
    gap:12px;
    padding:8px 5px 22px;
}
section[data-testid="stSidebar"] .mm-logo {
    width:48px;height:48px;
    display:flex;align-items:center;justify-content:center;
    border-radius:15px;
    font-size:27px;color:white;
    background:linear-gradient(135deg,#4778d7,#754bd1);
    box-shadow:0 5px 25px #426bd855;
}
section[data-testid="stSidebar"] .mm-brand-name {
    font-size:15px;font-weight:850;letter-spacing:1px;
    color:#fff;
}
section[data-testid="stSidebar"] .mm-brand-sub {
    font-size:9px;letter-spacing:1.5px;
    color:#91a9d4;margin-top:4px;
}
section[data-testid="stSidebar"] .mm-section {
    font-size:10px;font-weight:800;letter-spacing:1.7px;
    color:#8299bd;padding:12px 7px 9px;
}
section[data-testid="stSidebar"] hr {
    border-color:#293957;margin:15px 0;
}
section[data-testid="stSidebar"] .stButton > button {
    text-align:left !important;
    border-radius:11px !important;
    min-height:44px !important;
    padding:8px 13px !important;
    font-size:13px !important;
    font-weight:650 !important;
    transition:all .18s ease !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background:transparent !important;
    color:#b9c8e2 !important;
    border:1px solid transparent !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
    background:#1c2b49 !important;
    border-color:#344d76 !important;
    color:#fff !important;
    transform:translateX(3px);
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background:linear-gradient(105deg,#315da8,#5946a4) !important;
    color:white !important;
    border:1px solid #789ce0 !important;
    box-shadow:0 5px 18px #315da844,inset 0 1px #ffffff30 !important;
}
section[data-testid="stSidebar"] .stTextInput input,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
    background:#111f38 !important;
    border:1px solid #30466a !important;
    border-radius:10px !important;
    color:#eaf0ff !important;
}
section[data-testid="stSidebar"] .mm-account {
    padding:13px;
    border:1px solid #34496b;
    border-radius:13px;
    background:linear-gradient(130deg,#1d3154,#202344);
    color:#eef3ff;
    font-size:12px;
    line-height:1.8;
}
section[data-testid="stSidebar"] .mm-account small {
    color:#9db2d6;
}
</style>
""", unsafe_allow_html=True)

if "mm_page" not in st.session_state:
    st.session_state.mm_page = "Overview"

with st.sidebar:
    st.markdown("""
    <div class="mm-brand">
      <div class="mm-logo">◈</div>
      <div>
        <div class="mm-brand-name">MEETINGMINUTES</div>
        <div class="mm-brand-sub">AI INTELLIGENCE WORKSPACE</div>
      </div>
    </div>
    <div class="mm-section">WORKSPACE</div>
    """, unsafe_allow_html=True)

    navigation = [
        ("◫", "Overview"),
        ("＋", "New meeting"),
        ("◷", "Meeting history"),
        ("▦", "Task board"),
        ("▣", "Calendar"),
        ("✧", "AI meeting chat"),
    ]

    for i, (symbol, label) in enumerate(navigation):
        selected = st.session_state.mm_page == label
        if st.button(
            f"{symbol}     {label}",
            key=f"mm_custom_nav_{i}",
            type="primary" if selected else "secondary",
            use_container_width=True
        ):
            st.session_state.mm_page = label
            st.rerun()

    st.markdown('<div class="mm-section">PREFERENCES</div>',
                unsafe_allow_html=True)

    if st.button(
        "⚙     Settings",
        key="mm_custom_settings",
        type="primary" if st.session_state.mm_page == "Settings" else "secondary",
        use_container_width=True
    ):
        st.session_state.mm_page = "Settings"
        st.rerun()

    page = st.session_state.mm_page

    st.divider()

    st.markdown('<div class="mm-section">GEMINI AI CONFIGURATION</div>',
                unsafe_allow_html=True)

    st.text_input(
        "Gemini API key",
        key="api_key",
        type="password",
        help="Your API key is used for this browser session."
    )

    if st.button("Apply API key", key="mm_apply_key",
                 use_container_width=True):
        if st.session_state.api_key.strip():
            st.success("API key active for this session.")
        else:
            st.warning("Enter your Gemini API key first.")

    st.divider()

    st.markdown('<div class="mm-section">APPEARANCE</div>',
                unsafe_allow_html=True)

    st.selectbox("Theme", ["Dark", "Light"], key="theme")

    if st.button("Save appearance", key="mm_save_theme",
                 use_container_width=True):
        set_setting(owner, "theme", st.session_state.theme)
        st.rerun()

    st.markdown(
        f'<div class="mm-account">◉ &nbsp; WORKSPACE ACCOUNT<br>'
        f'<strong>{owner}</strong><br>'
        f'<small>Gemini-powered meeting workspace</small></div>',
        unsafe_allow_html=True
    )

    if st.button("↪   Sign out", key="mm_signout",
                 use_container_width=True):
        st.session_state.owner = None
        st.session_state.active_id = None
        st.rerun()

    st.caption("MEETING INTELLIGENCE · VERSION 2.0")


rows=list_meetings(owner)
meeting_by_id={r["id"]:r for r in rows}

# ---------- COMMON HELPERS ----------
def current_record():
    if st.session_state.active_id and st.session_state.active_id in meeting_by_id: return meeting_by_id[st.session_state.active_id]
    return None

def save_current(record,result,statuses):
    save_meeting(record["id"],record["title"],record["transcript"],result,statuses,owner)

def meeting_result(row):
    try: return enrich_result(json.loads(row["result_json"] or "{}"))
    except Exception: return enrich_result({})

def meeting_status(row):
    try: return json.loads(row["status_json"] or "{}")
    except Exception: return {}

def all_task_rows():
    items=[]
    for r in rows:
        res=meeting_result(r); sts=meeting_status(r)
        for i,t in enumerate(res.get("action_items",[])):
            items.append({"meeting_id":r["id"],"meeting":r["title"],"task_index":i,"task":t.get("task",""),"owner":t.get("owner") or "Unassigned","deadline":t.get("deadline") or "","priority":t.get("priority","Medium"),"category":t.get("category","General"),"status":sts.get(str(i),t.get("status","Pending")),"risk":t.get("risk","")})
    return items

# ---------- HEADER ----------
st.markdown('<div class="mm-hero"><div class="mm-kicker">● &nbsp; AI WORKSPACE &nbsp; / &nbsp; MEETING INTELLIGENCE</div><div class="mm-title">Meetings, <span>made actionable.</span></div><div class="mm-sub">Transform conversations into clear decisions, organized action items, and meaningful outcomes — all in one intelligent workspace.</div><span class="mm-chip">MEETINGMINUTES-PE 2.0 &nbsp; · &nbsp; POWERED BY GEMINI AI</span></div>',unsafe_allow_html=True)



# ---------- OVERVIEW ----------

if page=="Overview":

    st.markdown("""
    <style>
    .dash-section-label {
        color:#91b8ff;
        font-size:10px;
        font-weight:800;
        letter-spacing:2px;
        margin:8px 0 12px;
    }
    .dash-panel {
        background:linear-gradient(145deg,rgba(31,49,91,.82),rgba(13,22,47,.94));
        border:1px solid rgba(129,163,244,.24);
        border-radius:18px;
        padding:18px;
        box-shadow:0 12px 30px rgba(0,0,0,.16),inset 0 1px rgba(255,255,255,.06);
        margin-bottom:12px;
    }
    .dash-panel-title {
        font-size:15px;
        font-weight:800;
        color:#edf3ff;
        margin-bottom:5px;
    }
    .dash-panel-sub {
        font-size:11px;
        color:#91a7ce;
        margin-bottom:14px;
    }
    .dash-number {
        font-size:27px;
        font-weight:850;
        color:#fff;
    }
    .dash-item {
        padding:12px;
        border:1px solid rgba(130,160,220,.17);
        border-radius:12px;
        background:rgba(26,41,75,.55);
        margin:8px 0;
    }
    .dash-item-title {
        color:#eef3ff;
        font-weight:700;
        font-size:13px;
    }
    .dash-item-meta {
        color:#9aafd3;
        font-size:11px;
        margin-top:5px;
    }
    </style>
    """, unsafe_allow_html=True)

    tasks = all_task_rows()
    total = len(tasks)
    done = sum(t["status"] == "Completed" for t in tasks)
    blocked = sum(t["status"] == "Blocked" for t in tasks)
    overdue_tasks = []

    for t in tasks:
        if t["status"] == "Completed" or not t["deadline"]:
            continue
        try:
            if date.fromisoformat(str(t["deadline"])[:10]) < date.today():
                overdue_tasks.append(t)
        except (ValueError, TypeError):
            pass

    overdue = len(overdue_tasks)
    in_progress = sum(t["status"] == "In Progress" for t in tasks)
    pending = sum(t["status"] == "Pending" for t in tasks)
    completion = done / total if total else 0

    st.markdown(
        '<div class="dash-section-label">WORKSPACE PERFORMANCE</div>',
        unsafe_allow_html=True
    )

    metrics = st.columns(5)
    metric_data = [
        ("TOTAL MEETINGS", len(rows), "▣"),
        ("ACTION ITEMS", total, "☷"),
        ("COMPLETED", done, "✓"),
        ("IN PROGRESS", in_progress, "↗"),
        ("NEEDS ATTENTION", overdue + blocked, "⚠"),
    ]

    for col, (label, value, symbol) in zip(metrics, metric_data):
        with col:
            st.markdown(
                f'<div class="dash-panel">'
                f'<div style="font-size:21px;color:#91baff">{symbol}</div>'
                f'<div class="dash-panel-sub">{label}</div>'
                f'<div class="dash-number">{value}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

    left, right = st.columns([1.15, 1])

    with left:
        st.markdown(
            '<div class="dash-panel">'
            '<div class="dash-panel-title">Task completion</div>'
            '<div class="dash-panel-sub">Overall progress across your saved meetings</div>'
            '</div>',
            unsafe_allow_html=True
        )

        st.progress(completion)
        st.caption(
            f"{done} of {total} tasks completed · "
            f"{round(completion * 100)}% completion"
        )

        if tasks:
            status_counts = (
                pd.DataFrame(tasks)
                .groupby("status")
                .size()
                .reset_index(name="Tasks")
            )

            fig = px.pie(
                status_counts,
                names="status",
                values="Tasks",
                hole=.72,
                template="plotly_dark",
                color="status",
                color_discrete_map={
                    "Completed": "#31c99a",
                    "In Progress": "#4b9cff",
                    "Pending": "#f1b95b",
                    "Blocked": "#fa6682"
                }
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=20,b=15,l=5,r=5),
                legend_title_text="Task status",
                height=285,
                font=dict(color="#dce7ff")
            )
            st.plotly_chart(
                fig,
                use_container_width=True,
                key="dashboard_status_chart"
            )
        else:
            st.info("Your task analytics will appear after your first meeting.")

    with right:
        st.markdown(
            '<div class="dash-panel">'
            '<div class="dash-panel-title">Priority distribution</div>'
            "<div class='dash-panel-sub'>Where your team's attention is needed</div>"
            '</div>',
            unsafe_allow_html=True
        )

        if tasks:
            priority_counts = (
                pd.DataFrame(tasks)
                .groupby("priority")
                .size()
                .reindex(PRIORITIES, fill_value=0)
                .reset_index(name="Tasks")
            )

            fig = px.bar(
                priority_counts,
                x="priority",
                y="Tasks",
                color="priority",
                template="plotly_dark",
                color_discrete_map={
                    "High": "#fa6682",
                    "Medium": "#f1b95b",
                    "Low": "#31c99a"
                },
                text="Tasks"
            )
            fig.update_traces(
                textposition="outside",
                marker_line_width=0,
                cliponaxis=False
            )
            fig.update_layout(
                showlegend=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=25,b=20,l=5,r=15),
                height=285,
                font=dict(color="#dce7ff"),
                xaxis_title="",
                yaxis_title="Number of tasks"
            )
            st.plotly_chart(
                fig,
                use_container_width=True,
                key="dashboard_priority_chart"
            )
        else:
            st.info("Priority analytics will appear when you create tasks.")

    st.markdown(
        '<div class="dash-section-label">ACTIVITY & ATTENTION</div>',
        unsafe_allow_html=True
    )

    activity_col, attention_col = st.columns([1.2, 1])

    with activity_col:
        st.markdown(
            '<div class="dash-panel">'
            '<div class="dash-panel-title">Meeting activity</div>'
            '<div class="dash-panel-sub">Meetings created over the last seven days</div>'
            '</div>',
            unsafe_allow_html=True
        )

        activity_dates = pd.date_range(
            end=pd.Timestamp.today().normalize(),
            periods=7,
            freq="D"
        )

        activity = pd.DataFrame({"Date": activity_dates})
        activity["Meetings"] = 0

        if rows:
            meeting_dates = pd.to_datetime(
                [r["created_at"] for r in rows],
                errors="coerce"
            )
            counts = (
                pd.Series(meeting_dates)
                .dropna()
                .dt.normalize()
                .value_counts()
            )
            activity["Meetings"] = [
                int(counts.get(d, 0)) for d in activity["Date"]
            ]

        fig = px.area(
            activity,
            x="Date",
            y="Meetings",
            template="plotly_dark",
            markers=True
        )
        fig.update_traces(
            line=dict(color="#72a9ff", width=3),
            fillcolor="rgba(73,132,235,.18)",
            marker=dict(size=7)
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=20,b=10,l=5,r=5),
            height=245,
            font=dict(color="#dce7ff"),
            xaxis_title="",
            yaxis_title="Meetings"
        )
        st.plotly_chart(
            fig,
            use_container_width=True,
            key="dashboard_activity_chart"
        )

    with attention_col:
        st.markdown(
            '<div class="dash-panel">'
            '<div class="dash-panel-title">Attention required</div>'
            '<div class="dash-panel-sub">Tasks that may need immediate action</div>'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f'<div class="dash-item">'
            f'<div class="dash-item-title">🔴 {overdue} overdue tasks</div>'
            f'<div class="dash-item-meta">Deadlines that have already passed</div>'
            f'</div>'
            f'<div class="dash-item">'
            f'<div class="dash-item-title">🟠 {blocked} blocked tasks</div>'
            f'<div class="dash-item-meta">Tasks currently marked as blocked</div>'
            f'</div>'
            f'<div class="dash-item">'
            f'<div class="dash-item-title">🟡 {pending} pending tasks</div>'
            f'<div class="dash-item-meta">Tasks waiting to be started</div>'
            f'</div>',
            unsafe_allow_html=True
        )

        if overdue_tasks:
            with st.expander("View overdue tasks"):
                for t in overdue_tasks[:10]:
                    st.write(
                        f"**{t['task']}** — {t['deadline']} "
                        f"· {t['meeting']}"
                    )

    st.markdown(
        '<div class="dash-section-label">RECENT MEETINGS</div>',
        unsafe_allow_html=True
    )

    if rows:
        recent_cols = st.columns(min(3, len(rows[:6])))

        for i, r in enumerate(rows[:6]):
            with recent_cols[i % len(recent_cols)]:
                st.markdown(
                    f'<div class="dash-item">'
                    f'<div class="dash-item-title">{esc(r["title"])}</div>'
                    f'<div class="dash-item-meta">{esc(r["created_at"])}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
    else:
        st.info("No saved meetings yet. Create your first meeting to get started.")

    st.caption("Analytics are calculated from your locally saved meeting records.")


# ---------- NEW MEETING ----------
elif page=="New meeting":
    if "pending_transcript" in st.session_state:
        st.session_state.draft_transcript=st.session_state.pending_transcript
        st.session_state.new_transcript=st.session_state.pending_transcript
        del st.session_state["pending_transcript"]
    st.subheader("Create meeting minutes")
    template=st.selectbox("Start with a template",["Blank transcript","Team stand-up","Project review","Client meeting","Interview","Lecture / class notes"])
    templates={"Blank transcript":"","Team stand-up":"MEETING: Team Stand-up\nDATE: YYYY-MM-DD\nParticipants:\n\nYesterday:\nToday:\nBlockers:\n","Project review":"MEETING: Project Review\nDATE: YYYY-MM-DD\nProject status:\nDecisions:\nRisks / blockers:\nAction items:\nNext review:\n","Client meeting":"MEETING: Client Meeting\nDATE: YYYY-MM-DD\nClient needs:\nDiscussion:\nAgreements:\nOpen questions:\nFollow-ups:\n","Interview":"MEETING: Interview\nDATE: YYYY-MM-DD\nCandidate / role:\nTopics discussed:\nStrengths:\nConcerns:\nFollow-up decision:\n","Lecture / class notes":"MEETING: Lecture Notes\nDATE: YYYY-MM-DD\nTopic:\nKey concepts:\nQuestions:\nAssignments / deadlines:\n"}
    if st.button("Load selected template"):
        st.session_state.draft_transcript=templates[template]
        st.session_state.new_transcript=templates[template]
        st.rerun()
    title=st.text_input("Meeting title",value=st.session_state.draft_title or (template if template!="Blank transcript" else "Meeting Minutes"),key="new_title")
    st.session_state.draft_title=title
    tab_text,tab_audio=st.tabs(["📝 Transcript", "🎙️ Audio transcription"])
    with tab_text:
        uploaded=st.file_uploader("Upload transcript (.txt)",type=["txt"],key="transcript_upload")
        if uploaded:
            try:
                st.session_state.draft_transcript=uploaded.getvalue().decode("utf-8")
                st.session_state.new_transcript=st.session_state.draft_transcript
            except UnicodeDecodeError:
                st.error("Please upload a UTF-8 text file.")
        transcript=st.text_area("Paste or edit transcript",value=st.session_state.draft_transcript,height=260,placeholder="Paste your meeting conversation here...",key="new_transcript")
        st.session_state.draft_transcript=transcript
    with tab_audio:
        audio=st.file_uploader("Upload meeting audio",type=["mp3","wav","m4a","aac","ogg","flac"],key="audio_upload")
        if audio:
            st.audio(audio)
            if st.button("Transcribe audio with Gemini",use_container_width=True):
                try:
                    with st.spinner("Transcribing audio…"):
                        st.session_state.pending_transcript=transcribe_audio(audio,model)
                    st.success("Transcript ready. Review it in the Transcript tab before generating minutes.")
                    st.rerun()
                except Exception as e: st.error(f"Audio transcription failed: {e}")
    if st.button("✨ Generate intelligent meeting minutes",type="primary",use_container_width=True):
        transcript=st.session_state.draft_transcript.strip()
        if not st.session_state.api_key.strip(): st.error("Add your Gemini API key in the sidebar.")
        elif not transcript: st.warning("Add or transcribe a meeting first.")
        elif not PROMPT_FILE.exists(): st.error("V4 extraction prompt is missing.")
        else:
            try:
                template_text=PROMPT_FILE.read_text(encoding="utf-8"); prompt=template_text.replace("<<TRANSCRIPT>>",transcript)
                with st.spinner("Gemini is extracting decisions and action items…"): result=enrich_result(parse_json(ai_text(prompt,model)))
                try:
                    with st.spinner("Generating summary, priorities, and risk insights…"):
                        extra=analyze_extra(transcript,result,model)
                    result["summary"]=extra.get("summary",""); result["key_points"]=extra.get("key_points",[]); result["participants"]=extra.get("participants",[]); result["sentiment"]=extra.get("sentiment","Neutral")
                    for i,meta in enumerate(extra.get("action_items_enrichment",[])):
                        if i<len(result["action_items"]): result["action_items"][i].update({k:meta.get(k,result["action_items"][i].get(k)) for k in ("priority","category","risk")})
                except Exception as e: st.warning(f"Core minutes were generated, but optional AI insights were unavailable: {e}")
                mid=str(uuid.uuid4()); statuses={str(i):t.get("status","Pending") for i,t in enumerate(result.get("action_items",[]))}
                save_meeting(mid,title,transcript,result,statuses,owner); st.session_state.active_id=mid; st.session_state.draft_transcript=""; st.success("Meeting minutes generated and saved."); st.rerun()
            except Exception as e: st.error(f"Could not generate minutes: {e}")
    if st.session_state.active_id:
        st.caption("Last opened meeting is available in Meeting history.")

# ---------- MEETING HISTORY / DETAIL ----------
elif page=="Meeting history":
    st.subheader("Meeting library")
    query=st.text_input("Search meetings and transcripts",placeholder="Search title, participant, topic, or transcript…")
    filtered=[r for r in rows if query.lower() in (r["title"]+" "+r["transcript"]).lower()] if query else rows
    if not filtered: st.info("No matching meetings found.")
    else:
        labels={f'{r["title"]} · {r["created_at"]}':r["id"] for r in filtered}
        selected_label=st.selectbox("Select a meeting",list(labels.keys()))
        selected=load_meeting(labels[selected_label],owner)
        st.session_state.active_id=selected["id"]
        result=meeting_result(selected); statuses=meeting_status(selected)
        st.markdown(f"### {esc(selected['title'])}")
        st.caption(f"Created {selected['created_at']} · {len(result.get('action_items',[]))} action items")
        with st.expander("Original transcript"): st.text(selected["transcript"])
        if result.get("summary"): st.markdown("#### Executive summary"); st.write(result["summary"])
        if result.get("sentiment") and result["sentiment"]!="Not analyzed": st.caption(f"Discussion sentiment (AI estimate): {result['sentiment']}")
        if result.get("participants"): st.markdown("**Participants:** "+", ".join(result["participants"]))
        if result.get("key_points"):
            st.markdown("#### Key discussion points")
            for point in result["key_points"]: st.markdown(f"- {point}")
        x,y,z=st.columns(3); x.metric("Decisions",len(result.get("decisions",[]))); y.metric("Action items",len(result.get("action_items",[]))); z.metric("Open questions",len(result.get("open_questions",[])))
        st.markdown("#### Decisions")
        for v in result.get("decisions",[]): st.markdown(f"- {v}")
        st.markdown("#### Action items")
        for i,t in enumerate(result.get("action_items",[])):
            with st.container(border=True):
                a,b,c=st.columns([2,1,1]); a.markdown(f"**{t.get('task','')}**\n\nOwner: {t.get('owner') or 'Unassigned'} · Deadline: {t.get('deadline') or 'Not specified'}")
                priority=a.selectbox("Priority",PRIORITIES,index=PRIORITIES.index(t.get("priority","Medium")) if t.get("priority") in PRIORITIES else 1,key=f"hist_pr_{selected['id']}_{i}")
                status=b.selectbox("Status",STATUSES,index=STATUSES.index(statuses.get(str(i),"Pending")) if statuses.get(str(i),"Pending") in STATUSES else 0,key=f"hist_st_{selected['id']}_{i}")
                c.write(t.get("risk") or "No risk noted")
                t["priority"]=priority; statuses[str(i)]=status
        if st.button("Save task updates",use_container_width=True): save_meeting(selected["id"],selected["title"],selected["transcript"],result,statuses,owner); st.success("Updates saved."); st.rerun()
        with st.expander("Edit structured minutes JSON"):
            raw=st.text_area("JSON",json.dumps(result,indent=2,ensure_ascii=False),height=300,key=f"editjson_{selected['id']}")
            if st.button("Save edited minutes"):
                try: save_meeting(selected["id"],selected["title"],selected["transcript"],enrich_result(parse_json(raw)),statuses,owner); st.success("Saved."); st.rerun()
                except Exception as e: st.error(f"Invalid JSON: {e}")
        st.markdown("#### Export meeting")
        p,w,x,j=st.columns(4)
        p.download_button("Download PDF",make_pdf(result,selected["title"],statuses,selected["created_at"]),file_name="meeting_minutes.pdf",mime="application/pdf",use_container_width=True)
        w.download_button("Download Word",make_docx(result,selected["title"],statuses,selected["created_at"]),file_name="meeting_minutes.docx",mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",use_container_width=True)
        x.download_button("Download Excel",make_xlsx(result,selected["title"],statuses),file_name="meeting_action_items.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
        j.download_button("Download JSON",json.dumps(result,ensure_ascii=False,indent=2),file_name="meeting_minutes.json",mime="application/json",use_container_width=True)
        mail_body=f"{result.get('summary','')}\n\nDecisions:\n"+"\n".join(result.get("decisions",[]))+"\n\nAction items:\n"+"\n".join(t.get("task","") for t in result.get("action_items",[]))
        st.link_button("Prepare email summary",f"mailto:?subject={quote('Meeting minutes: '+selected['title'])}&body={quote(mail_body)}")
        with st.expander("Delete this meeting"):
            st.warning("Deleting a meeting is permanent for this local database.")
            if st.button("Delete selected meeting",type="secondary"):
                delete_meeting(selected["id"],owner); st.session_state.active_id=None; st.rerun()

# ---------- TASK BOARD ----------
elif page=="Task board":
    st.subheader("Action board")
    tasks=all_task_rows()
    if not tasks: st.info("Generate meeting minutes to populate your task board.")
    else:
        filters=st.columns(3); status_filter=filters[0].selectbox("Status",["All"]+STATUSES); priority_filter=filters[1].selectbox("Priority",["All"]+PRIORITIES); owner_filter=filters[2].text_input("Filter by owner")
        tasks=[t for t in tasks if (status_filter=="All" or t["status"]==status_filter) and (priority_filter=="All" or t["priority"]==priority_filter) and (not owner_filter or owner_filter.lower() in t["owner"].lower())]
        lanes=st.columns(4)
        for lane,status in zip(lanes,STATUSES):
            lane.markdown(f"### {status}")
            lane_tasks=[t for t in tasks if t["status"]==status]
            lane.caption(f"{len(lane_tasks)} tasks")
            for t in lane_tasks:
                with lane.container(border=True):
                    stt="🔴" if t["priority"]=="High" else "🟡" if t["priority"]=="Medium" else "🟢"
                    lane.markdown(f"**{stt} {t['task']}**")
                    lane.caption(f"{t['meeting']} · {t['owner']} · {t['deadline'] or 'No deadline'}")
                    new_status=lane.selectbox("Move task",STATUSES,index=STATUSES.index(status),key=f"board_{t['meeting_id']}_{t['task_index']}")
                    if new_status!=status and lane.button("Save status",key=f"boardsave_{t['meeting_id']}_{t['task_index']}"):
                        r=load_meeting(t["meeting_id"],owner); res=meeting_result(r); sts=meeting_status(r); sts[str(t["task_index"])]=new_status; save_meeting(r["id"],r["title"],r["transcript"],res,sts,owner); st.rerun()

# ---------- CALENDAR ----------
elif page=="Calendar":
    st.subheader("Deadlines calendar")
    tasks=all_task_rows(); dated=[]
    for t in tasks:
        if re.match(r"^\d{4}-\d{2}-\d{2}$",t["deadline"]):
            try: dated.append({**t,"date":date.fromisoformat(t["deadline"])})
            except ValueError: pass
    if not dated: st.info("No ISO-formatted deadlines found. Tasks with dates like YYYY-MM-DD will appear here.")
    else:
        month=st.date_input("Choose month",value=date.today().replace(day=1))
        month_tasks=[t for t in dated if t["date"].year==month.year and t["date"].month==month.month]
        st.markdown(f"### {month.strftime('%B %Y')} · {len(month_tasks)} dated tasks")
        df=pd.DataFrame([{ "Date":t["date"].strftime("%d %b %Y"),"Task":t["task"],"Meeting":t["meeting"],"Owner":t["owner"],"Status":t["status"],"Priority":t["priority"]} for t in sorted(month_tasks,key=lambda x:x["date"])])
        st.dataframe(df,use_container_width=True,hide_index=True)
        for t in sorted(month_tasks,key=lambda x:x["date"]):
            delta=(t["date"]-date.today()).days; label="Overdue" if delta<0 and t["status"]!="Completed" else "Today" if delta==0 else f"In {delta} days"
            st.markdown(f'<div class="mm-task"><b>{t["date"]:%d %b}</b> · {esc(t["task"])} <span class="mm-muted">— {label} · {esc(t["owner"])}</span></div>',unsafe_allow_html=True)

# ---------- CHAT WITH MEETINGS ----------
elif page=="AI meeting chat":
    st.subheader("Ask your meeting history")
    if not rows: st.info("Save meetings first to chat with them.")
    else:
        scope=st.selectbox("Knowledge scope",["All saved meetings"]+[r["title"] for r in rows])
        question=st.text_area("Ask a question",placeholder="What did we decide about the database? Which tasks are still pending? Who owns the presentation?")
        if st.button("Ask Gemini",type="primary",use_container_width=True):
            if not st.session_state.api_key.strip(): st.error("Add your Gemini API key in Settings.")
            elif not question.strip(): st.warning("Enter a question.")
            else:
                selected_rows=rows if scope=="All saved meetings" else [r for r in rows if r["title"]==scope]
                with st.spinner("Searching your saved meeting context…"):
                    try: answer=chat_answer(question,selected_rows,model); st.session_state.last_chat_answer=answer
                    except Exception as e: st.error(f"Could not answer: {e}")
        if st.session_state.get("last_chat_answer"): st.markdown("### Answer"); st.markdown(st.session_state.last_chat_answer)
        st.caption("Answers are grounded in the selected saved transcripts and minutes. Verify important decisions against the original transcript.")

# ---------- SETTINGS ----------
elif page=="Settings":
    st.subheader("Workspace settings")
    st.info("This build stores accounts, settings, and meetings in a local SQLite database. Use a trusted deployment and a managed database before exposing it publicly.")
    st.markdown("Use the Gemini API key field in the sidebar and click **Apply API key**. The key stays in this browser session and is not saved in the database; re-enter it after restarting the app.")
    st.markdown("#### Data management")
    st.write(f"**Workspace:** {owner}  ")
    st.write(f"**Saved meetings:** {len(rows)}  ")
    if st.button("Download workspace backup (JSON)"):
        payload=[{"id":r["id"],"title":r["title"],"created_at":r["created_at"],"transcript":r["transcript"],"result":meeting_result(r),"statuses":meeting_status(r)} for r in rows]
        st.download_button("Download backup file",json.dumps(payload,ensure_ascii=False,indent=2),file_name="meetingminutes_backup.json",mime="application/json")
    st.markdown("#### Capability notes")
    st.markdown("- **Audio transcription:** Gemini inline audio upload; not live conferencing or continuous recording.\n- **Speaker labels:** transcription requests speaker separation where possible; accuracy depends on audio quality and model support.\n- **Sentiment and priority:** AI-generated suggestions; review before relying on them.\n- **Kanban:** status-based columns with manual status controls; native drag-and-drop is not provided by Streamlit.\n- **Email:** creates an email draft in your mail app; it does not send mail automatically.\n- **Authentication:** local password-protected accounts; use a managed identity provider for public production.\n- **Cloud database:** configure a managed PostgreSQL backend before multi-instance deployment; this package currently uses SQLite locally.")

st.divider()
st.caption("MeetingMinutes-PE · Prompt Engineering Mini Project · Bennett University | Review AI-generated minutes before sharing.")
