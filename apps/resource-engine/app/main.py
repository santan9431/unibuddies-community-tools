import hashlib
import os
import re
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from .database import connect, init_db, row_to_dict, uploads_dir

APP_VERSION = "0.1.0"
MAX_UPLOAD_BYTES = int(os.getenv("UB_MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".csv", ".txt", ".png", ".jpg", ".jpeg"}
ALLOWED_CHANNELS = {"manual", "website", "telegram", "whatsapp", "google_drive"}

@asynccontextmanager
async def lifespan(_app):
    init_db()
    uploads_dir().mkdir(parents=True, exist_ok=True)
    yield

app = FastAPI(title="UniBuddies Resource Engine", description="A shared catalogue and API for academic resources.", version=APP_VERSION, lifespan=lifespan)

class ResourceCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    subject: str = Field(default="", max_length=120)
    institution: str = Field(default="", max_length=160)
    course: str = Field(default="", max_length=120)
    semester: str = Field(default="", max_length=80)
    source_channel: str = "manual"
    original_url: str = Field(default="", max_length=1000)

def clean(value):
    return re.sub(r"\\s+", " ", value or "").strip()

def channel_value(value):
    value = clean(value).lower()
    if value not in ALLOWED_CHANNELS:
        raise HTTPException(status_code=400, detail="Unsupported source channel.")
    return value

def search_rows(q="", subject="", institution="", channel="", limit=50):
    clauses, params = [], []
    if q:
        clauses.append("(title LIKE ? OR description LIKE ? OR course LIKE ?)")
        params.extend([f"%{q}%"] * 3)
    if subject:
        clauses.append("subject LIKE ?")
        params.append(f"%{subject}%")
    if institution:
        clauses.append("institution LIKE ?")
        params.append(f"%{institution}%")
    if channel:
        clauses.append("source_channel = ?")
        params.append(channel_value(channel))
    sql = "SELECT * FROM resources"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
    params.append(limit)
    with connect() as db:
        return [row_to_dict(row) for row in db.execute(sql, params).fetchall()]

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_PAGE

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "unibuddies-resource-engine", "version": APP_VERSION}

@app.get("/api/resources")
def list_resources(q: str = Query("", max_length=200), subject: str = Query("", max_length=120),
                   institution: str = Query("", max_length=160), channel: str = Query("", max_length=40),
                   limit: int = Query(50, ge=1, le=200)):
    return {"items": search_rows(clean(q), clean(subject), clean(institution), clean(channel), limit)}

@app.post("/api/resources", status_code=201)
def create_link_resource(payload: ResourceCreate):
    title = clean(payload.title)
    if not title:
        raise HTTPException(status_code=400, detail="A title is required.")
    channel = channel_value(payload.source_channel)
    url = payload.original_url.strip()
    if url and not (url.startswith("https://") or url.startswith("http://")):
        raise HTTPException(status_code=400, detail="Resource URL must use http or https.")
    with connect() as db:
        cursor = db.execute("""INSERT INTO resources
          (title,description,subject,institution,course,semester,source_channel,original_url)
          VALUES (?,?,?,?,?,?,?,?)""",
          (title,clean(payload.description),clean(payload.subject),clean(payload.institution),
           clean(payload.course),clean(payload.semester),channel,url))
        row = db.execute("SELECT * FROM resources WHERE id=?", (cursor.lastrowid,)).fetchone()
    return row_to_dict(row)

@app.post("/api/resources/upload", status_code=201)
async def upload_resource(file: UploadFile = File(...), title: str = Form(...),
    description: str = Form(""), subject: str = Form(""), institution: str = Form(""),
    course: str = Form(""), semester: str = Form(""), source_channel: str = Form("manual")):
    title = clean(title)
    if not title:
        raise HTTPException(status_code=400, detail="A title is required.")
    channel = channel_value(source_channel)
    original_name = Path(file.filename or "upload").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="This file type is not allowed.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds the upload size limit.")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    digest = hashlib.sha256(content).hexdigest()
    with connect() as db:
        existing = db.execute("SELECT id FROM resources WHERE sha256=? AND sha256!=''", (digest,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Exact file already exists as resource {existing['id']}.")
    stored = uuid.uuid4().hex + extension
    destination = uploads_dir() / stored
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    try:
        with connect() as db:
            cursor = db.execute("""INSERT INTO resources
              (title,description,subject,institution,course,semester,source_channel,
               file_name,stored_name,mime_type,size_bytes,sha256)
              VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
              (title,clean(description),clean(subject),clean(institution),clean(course),clean(semester),
               channel,original_name,stored,file.content_type or "application/octet-stream",len(content),digest))
            row = db.execute("SELECT * FROM resources WHERE id=?", (cursor.lastrowid,)).fetchone()
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return row_to_dict(row)

@app.get("/api/resources/{resource_id}")
def get_resource(resource_id: int):
    with connect() as db:
        row = db.execute("SELECT * FROM resources WHERE id=?", (resource_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Resource not found.")
    return row_to_dict(row)

@app.get("/api/resources/{resource_id}/download")
def download_resource(resource_id: int):
    with connect() as db:
        row = db.execute("SELECT * FROM resources WHERE id=?", (resource_id,)).fetchone()
    if row is None or not row["stored_name"]:
        raise HTTPException(status_code=404, detail="Stored file not found.")
    path = uploads_dir() / row["stored_name"]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Stored file is missing.")
    return FileResponse(path, filename=row["file_name"] or path.name,
                        media_type=row["mime_type"] or "application/octet-stream")

HTML_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UniBuddies Resource Engine</title><style>
body{font-family:system-ui,Arial;background:#f4f6fa;color:#172033;margin:0}.wrap{max-width:1050px;margin:36px auto;padding:0 18px}
header{background:#15233d;color:white;padding:26px;border-radius:16px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px}
.card{background:white;border:1px solid #e1e7f0;border-radius:14px;padding:20px}label{display:block;font-size:13px;font-weight:650;margin:12px 0 5px}
input,select,textarea{box-sizing:border-box;width:100%;padding:10px;border:1px solid #ccd5e2;border-radius:8px;font:inherit}
button{background:#176b55;color:white;border:0;padding:11px 16px;border-radius:8px;margin-top:14px;cursor:pointer}
.muted{color:#68758a;font-size:13px}.resource{border-top:1px solid #e8edf4;padding:13px 0}.resource h3{margin:0 0 5px;font-size:16px}
a{color:#176b55}@media(max-width:760px){.grid{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<header><h1>UniBuddies Resource Engine</h1><p>One searchable catalogue for student learning resources.</p></header>
<div class="grid"><section class="card"><h2>Add a resource</h2><p class="muted">Upload a permitted academic file.</p>
<form id="upload"><label>Title *</label><input name="title" required maxlength="200" placeholder="e.g. Financial Accounting — Unit 1 Notes">
<label>File *</label><input name="file" type="file" required accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.csv,.txt,.png,.jpg,.jpeg">
<label>Subject</label><input name="subject"><label>Institution</label><input name="institution"><label>Course</label><input name="course">
<label>Semester</label><input name="semester"><label>Source channel</label><select name="source_channel">
<option>manual</option><option>website</option><option>telegram</option><option>whatsapp</option><option>google_drive</option></select>
<label>Description</label><textarea name="description"></textarea><button>Upload resource</button></form><p id="status" role="status"></p></section>
<section class="card"><h2>Find resources</h2><label>Search</label><input id="q" placeholder="Title, description or course">
<label>Subject</label><input id="subject"><label>Institution</label><input id="institution"><button id="search">Search catalogue</button>
<div id="results" aria-live="polite"></div></section></div>
<p class="muted">Development MVP. Do not expose publicly without authentication and security hardening.</p></div>
<script>
const results=document.getElementById('results');
async function searchResources(){const p=new URLSearchParams();['q','subject','institution'].forEach(k=>{const v=document.getElementById(k).value.trim();if(v)p.set(k,v)});
results.textContent='Searching…';try{const r=await fetch('/api/resources?'+p);const d=await r.json();results.replaceChildren();
if(!d.items.length){results.textContent='No resources found yet.';return}
d.items.forEach(item=>{const box=document.createElement('div');box.className='resource';const h=document.createElement('h3');h.textContent=item.title;
const m=document.createElement('p');m.className='muted';m.textContent=[item.subject,item.institution,item.course,item.semester,item.source_channel].filter(Boolean).join(' · ');box.append(h,m);
if(item.stored_name){const a=document.createElement('a');a.href='/api/resources/'+item.id+'/download';a.textContent='Download file';box.append(a)}
else if(item.original_url){const a=document.createElement('a');a.href=item.original_url;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Open source';box.append(a)}results.append(box)})}
catch(e){results.textContent='Could not load resources.'}}
document.getElementById('search').addEventListener('click',searchResources);
document.getElementById('upload').addEventListener('submit',async e=>{e.preventDefault();const s=document.getElementById('status');s.textContent='Uploading…';
try{const r=await fetch('/api/resources/upload',{method:'POST',body:new FormData(e.target)});const d=await r.json();if(!r.ok)throw Error(d.detail||'Upload failed');
s.textContent='Uploaded successfully. Resource ID: '+d.id;e.target.reset();searchResources()}catch(err){s.textContent='Error: '+err.message}});
searchResources();
</script></body></html>"""
