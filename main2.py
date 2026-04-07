#!/usr/bin/env python3
"""
EPUB → PDF Converter — Full Stack (Single File)
================================================
Install:  pip install flask flask-cors ebooklib reportlab pillow beautifulsoup4 lxml
Run:      python main.py
Open:     http://localhost:5000
"""

import io
import re
import tempfile
from flask import Flask, request, jsonify, send_file, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = tempfile.mkdtemp()

# ─────────────────────────────────────────────────────────────────────────────
# FRONTEND HTML (served at /)
# ─────────────────────────────────────────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>EPUB → PDF Converter</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700;900&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet"/>
<style>
  :root {
    --ink: #0d0d1a; --paper: #faf8f4; --cream: #f0ece3;
    --gold: #c9a84c; --gold-light: #e8c96e; --rust: #b85c38;
    --muted: #8888aa; --line: #ddd8cc; --card: #ffffff;
    --shadow: 0 4px 32px rgba(13,13,26,0.10);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'DM Sans', sans-serif; background: var(--paper); color: var(--ink); min-height: 100vh; overflow-x: hidden; }
  body::before {
    content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background-image:
      repeating-linear-gradient(0deg, transparent, transparent 28px, rgba(201,168,76,0.04) 28px, rgba(201,168,76,0.04) 29px),
      repeating-linear-gradient(90deg, transparent, transparent 28px, rgba(201,168,76,0.04) 28px, rgba(201,168,76,0.04) 29px);
  }

  /* Header */
  header { position: relative; z-index: 1; text-align: center; padding: 56px 24px 36px; border-bottom: 1px solid var(--line); background: linear-gradient(180deg,#fff 0%,var(--paper) 100%); }
  .logo-badge { display: inline-flex; align-items: center; gap: 8px; background: var(--ink); color: var(--gold); font-family: 'DM Mono',monospace; font-size: 11px; letter-spacing: 3px; text-transform: uppercase; padding: 6px 16px; border-radius: 2px; margin-bottom: 22px; }
  .logo-badge span { color: var(--gold-light); }
  h1 { font-family: 'Playfair Display', serif; font-size: clamp(32px,5.5vw,66px); font-weight: 900; line-height: 1.05; letter-spacing: -2px; }
  h1 em { font-style: normal; color: var(--gold); position: relative; }
  h1 em::after { content: ''; position: absolute; bottom: 4px; left: 0; right: 0; height: 3px; background: var(--gold); border-radius: 2px; }
  .subtitle { margin-top: 12px; font-size: 15px; color: var(--muted); font-weight: 300; }

  /* Layout */
  main { position: relative; z-index: 1; max-width: 960px; margin: 0 auto; padding: 40px 24px 80px; display: grid; grid-template-columns: 1fr 320px; gap: 28px; align-items: start; }
  @media(max-width:700px){ main { grid-template-columns:1fr; } }

  /* Drop zone */
  .upload-card { background: var(--card); border: 2px dashed var(--line); border-radius: 12px; padding: 52px 28px; text-align: center; cursor: pointer; transition: all .25s ease; position: relative; overflow: hidden; }
  .upload-card::before { content:''; position:absolute; inset:0; background:linear-gradient(135deg,transparent 60%,rgba(201,168,76,0.05)); pointer-events:none; }
  .upload-card:hover, .upload-card.drag-over { border-color:var(--gold); background:#fffdf7; transform:translateY(-2px); box-shadow:var(--shadow); }
  .upload-card.drag-over { border-style: solid; }
  .upload-icon { width:68px; height:68px; margin:0 auto 18px; background:linear-gradient(135deg,var(--cream),#fff); border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:30px; border:1px solid var(--line); box-shadow:0 2px 12px rgba(0,0,0,.06); transition:transform .3s ease; }
  .upload-card:hover .upload-icon { transform:scale(1.08) rotate(-5deg); }
  .upload-title { font-family:'Playfair Display',serif; font-size:20px; font-weight:700; margin-bottom:8px; }
  .upload-hint { font-size:13px; color:var(--muted); line-height:1.6; }
  .upload-hint strong { color:var(--gold); font-weight:500; }
  #fileInput { display:none; }

  /* File preview */
  .file-preview { display:none; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:22px; box-shadow:var(--shadow); }
  .file-preview.visible { display:block; animation:slideIn .3s ease; }
  @keyframes slideIn { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
  .file-header { display:flex; align-items:flex-start; gap:14px; margin-bottom:18px; padding-bottom:18px; border-bottom:1px solid var(--line); }
  .file-icon-box { width:48px; height:48px; background:linear-gradient(135deg,#1a1a2e,#2d2d5e); border-radius:8px; display:flex; align-items:center; justify-content:center; font-size:20px; flex-shrink:0; }
  .file-meta h3 { font-family:'Playfair Display',serif; font-size:17px; font-weight:700; margin-bottom:3px; word-break:break-word; }
  .file-meta p { font-size:12px; color:var(--muted); }
  .book-info { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:16px; }
  .info-chip { background:var(--cream); border-radius:8px; padding:10px 12px; }
  .info-chip .label { font-size:10px; text-transform:uppercase; letter-spacing:1px; color:var(--muted); font-family:'DM Mono',monospace; margin-bottom:3px; }
  .info-chip .value { font-size:13px; font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .stats-row { display:flex; gap:12px; margin-bottom:16px; }
  .stat-box { flex:1; text-align:center; background:var(--cream); border-radius:8px; padding:12px 6px; }
  .stat-box .num { font-family:'DM Mono',monospace; font-size:20px; font-weight:500; color:var(--gold); }
  .stat-box .lbl { font-size:10px; color:var(--muted); margin-top:2px; }

  /* Sidebar */
  .options-panel { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:22px; box-shadow:var(--shadow); position:sticky; top:24px; }
  .panel-title { font-family:'Playfair Display',serif; font-size:15px; font-weight:700; margin-bottom:18px; display:flex; align-items:center; gap:8px; }
  .panel-title::after { content:''; flex:1; height:1px; background:var(--line); }
  .opt-group { margin-bottom:16px; }
  .opt-label { font-size:11px; font-family:'DM Mono',monospace; letter-spacing:.5px; color:var(--muted); text-transform:uppercase; margin-bottom:7px; display:block; }
  .seg-ctrl { display:flex; background:var(--cream); border-radius:8px; padding:3px; gap:2px; }
  .seg-btn { flex:1; border:none; background:transparent; padding:6px 4px; border-radius:6px; font-size:12px; font-family:'DM Sans',sans-serif; color:var(--muted); cursor:pointer; transition:all .2s ease; }
  .seg-btn.active { background:var(--card); color:var(--ink); font-weight:500; box-shadow:0 1px 4px rgba(0,0,0,.1); }
  .slider-wrap { display:flex; align-items:center; gap:10px; }
  input[type=range] { flex:1; accent-color:var(--gold); height:4px; }
  .slider-val { font-family:'DM Mono',monospace; font-size:12px; color:var(--ink); min-width:30px; text-align:right; }
  .toggle-row { display:flex; align-items:center; justify-content:space-between; }
  .toggle-lbl { font-size:13px; }
  .toggle { width:38px; height:20px; background:var(--line); border-radius:10px; position:relative; cursor:pointer; transition:background .2s; border:none; }
  .toggle.on { background:var(--gold); }
  .toggle::after { content:''; position:absolute; top:3px; left:3px; width:14px; height:14px; border-radius:50%; background:white; transition:transform .2s; box-shadow:0 1px 3px rgba(0,0,0,.2); }
  .toggle.on::after { transform:translateX(18px); }

  /* Convert button */
  .convert-btn { width:100%; padding:14px 20px; background:linear-gradient(135deg,var(--ink),#2d2d5e); color:white; border:none; border-radius:10px; font-family:'DM Sans',sans-serif; font-size:14px; font-weight:500; cursor:pointer; position:relative; overflow:hidden; transition:all .25s ease; margin-top:6px; letter-spacing:.3px; }
  .convert-btn::before { content:''; position:absolute; inset:0; background:linear-gradient(135deg,var(--gold),var(--gold-light)); opacity:0; transition:opacity .25s; }
  .convert-btn:hover::before { opacity:1; }
  .convert-btn:hover { color:var(--ink); transform:translateY(-2px); box-shadow:0 8px 24px rgba(201,168,76,.35); }
  .convert-btn span { position:relative; z-index:1; }
  .convert-btn:disabled { opacity:.45; cursor:not-allowed; transform:none; }
  .convert-btn:disabled::before { opacity:0; }

  /* Progress */
  .progress-wrap { display:none; margin-top:14px; }
  .progress-wrap.visible { display:block; animation:slideIn .2s ease; }
  .progress-bar { height:4px; background:var(--line); border-radius:2px; overflow:hidden; margin-bottom:7px; }
  .progress-fill { height:100%; background:linear-gradient(90deg,var(--gold),var(--gold-light)); border-radius:2px; width:0%; transition:width .4s ease; }
  .progress-fill.indeterminate { width:40%; animation:pslide 1.2s ease-in-out infinite; }
  @keyframes pslide { 0%{transform:translateX(-150%)} 100%{transform:translateX(350%)} }
  .progress-label { font-size:11px; color:var(--muted); font-family:'DM Mono',monospace; }

  /* Status messages */
  .status-msg { display:none; padding:12px 14px; border-radius:8px; font-size:12px; margin-top:12px; line-height:1.5; }
  .status-msg.visible { display:flex; align-items:flex-start; gap:8px; animation:slideIn .25s ease; }
  .status-msg.success { background:#f0faf2; border:1px solid #a8d8b4; color:#2d6a3f; }
  .status-msg.error { background:#fdf2f0; border:1px solid #e8b4a8; color:#6a2d2d; }
  .status-msg.info { background:#f0f4fa; border:1px solid #a8b8d8; color:#2d3f6a; }

  /* How it works */
  .how-it-works { grid-column:1/-1; margin-top:20px; display:grid; grid-template-columns:repeat(4,1fr); gap:14px; }
  @media(max-width:700px){ .how-it-works { grid-template-columns:repeat(2,1fr); } }
  .step-card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px; position:relative; overflow:hidden; }
  .step-card::after { content:attr(data-step); position:absolute; bottom:-10px; right:8px; font-family:'Playfair Display',serif; font-size:60px; font-weight:900; color:rgba(201,168,76,0.08); line-height:1; }
  .step-icon { font-size:22px; margin-bottom:8px; }
  .step-title { font-weight:600; font-size:13px; margin-bottom:4px; }
  .step-desc { font-size:11px; color:var(--muted); line-height:1.5; }

  /* Server notice */
  .server-notice { grid-column:1/-1; background:linear-gradient(135deg,#1a1a2e,#2d2d5e); color:rgba(255,255,255,.85); border-radius:10px; padding:14px 18px; font-size:12px; margin-top:16px; display:flex; gap:12px; align-items:flex-start; line-height:1.6; }
  .server-notice .icon { font-size:18px; flex-shrink:0; }
  .server-notice code { background:rgba(201,168,76,.2); color:var(--gold-light); padding:1px 6px; border-radius:4px; font-family:'DM Mono',monospace; font-size:11px; }

  @keyframes spin { to{transform:rotate(360deg)} }
  .spin { animation:spin 1s linear infinite; display:inline-block; }
  .reset-link { display:inline-flex; align-items:center; gap:5px; font-size:12px; color:var(--muted); cursor:pointer; border:none; background:none; font-family:'DM Sans',sans-serif; padding:0; margin-top:10px; text-decoration:underline; text-underline-offset:3px; }
  .reset-link:hover { color:var(--rust); }
  footer { position:relative; z-index:1; text-align:center; padding:28px; border-top:1px solid var(--line); font-size:12px; color:var(--muted); }
  footer strong { color:var(--ink); }
</style>
</head>
<body>

<header>
  <div class="logo-badge">📖 <span>EPUB</span> → PDF</div>
  <h1>Transform Your <em>EPUB</em><br>Into Perfect PDF</h1>
  <p class="subtitle">Beautifully typeset — preserving headings, images &amp; structure</p>
</header>

<main>
  <div>
    <div class="upload-card" id="dropZone" onclick="document.getElementById('fileInput').click()">
      <input type="file" id="fileInput" accept=".epub"/>
      <div class="upload-icon">📚</div>
      <div class="upload-title">Drop your EPUB here</div>
      <p class="upload-hint">or click to browse &nbsp;·&nbsp; <strong>.epub files only</strong><br>All processing is done locally on your machine</p>
    </div>

    <div class="file-preview" id="filePreview">
      <div class="file-header">
        <div class="file-icon-box">📕</div>
        <div class="file-meta">
          <h3 id="bookTitle">Book Title</h3>
          <p id="bookAuthor">Loading…</p>
        </div>
      </div>
      <div class="book-info" id="bookInfo" style="display:none">
        <div class="info-chip"><div class="label">Title</div><div class="value" id="metaTitle">—</div></div>
        <div class="info-chip"><div class="label">Author</div><div class="value" id="metaAuthor">—</div></div>
        <div class="info-chip"><div class="label">Language</div><div class="value" id="metaLang">—</div></div>
        <div class="info-chip"><div class="label">File Size</div><div class="value" id="metaSize">—</div></div>
      </div>
      <div class="stats-row" id="statsRow" style="display:none">
        <div class="stat-box"><div class="num" id="statChapters">—</div><div class="lbl">Sections</div></div>
        <div class="stat-box"><div class="num" id="statWords">—</div><div class="lbl">Words</div></div>
        <div class="stat-box"><div class="num" id="statHeadings">—</div><div class="lbl">Headings</div></div>
      </div>
      <div class="status-msg info visible" id="previewStatus"><span class="spin">⟳</span><span>Analysing EPUB…</span></div>
      <button class="reset-link" onclick="resetUpload()">✕ Remove &amp; start over</button>
    </div>
  </div>

  <!-- Sidebar -->
  <div class="options-panel">
    <div class="panel-title">⚙️ Options</div>

    <div class="opt-group">
      <label class="opt-label">Page Size</label>
      <div class="seg-ctrl">
        <button class="seg-btn active" onclick="setOpt('pageSize','A4',this)">A4</button>
        <button class="seg-btn" onclick="setOpt('pageSize','Letter',this)">Letter</button>
      </div>
    </div>

    <div class="opt-group">
      <label class="opt-label">Font Size</label>
      <div class="slider-wrap">
        <input type="range" id="fontSlider" min="9" max="16" value="11" oninput="document.getElementById('fontVal').textContent=this.value+'pt'"/>
        <span class="slider-val" id="fontVal">11pt</span>
      </div>
    </div>

    <div class="opt-group">
      <label class="opt-label">Margin</label>
      <div class="seg-ctrl">
        <button class="seg-btn" onclick="setOpt('margin','1.5',this)">Narrow</button>
        <button class="seg-btn active" onclick="setOpt('margin','2.0',this)">Normal</button>
        <button class="seg-btn" onclick="setOpt('margin','2.5',this)">Wide</button>
      </div>
    </div>

    <div class="opt-group">
      <label class="opt-label">Extras</label>
      <div class="toggle-row">
        <span class="toggle-lbl">Table of Contents</span>
        <button class="toggle on" id="tocToggle" onclick="this.classList.toggle('on')"></button>
      </div>
    </div>

    <div style="height:1px;background:var(--line);margin:8px 0 16px"></div>

    <button class="convert-btn" id="convertBtn" disabled onclick="startConvert()">
      <span id="convertBtnText">⬇ Convert to PDF</span>
    </button>

    <div class="progress-wrap" id="progressWrap">
      <div class="progress-bar"><div class="progress-fill indeterminate" id="progressFill"></div></div>
      <div class="progress-label" id="progressLabel">Parsing EPUB…</div>
    </div>

    <div class="status-msg" id="convertStatus"></div>
  </div>

  <!-- Steps -->
  <div class="how-it-works">
    <div class="step-card" data-step="1"><div class="step-icon">📂</div><div class="step-title">Upload EPUB</div><div class="step-desc">Drag & drop or click to select your .epub file.</div></div>
    <div class="step-card" data-step="2"><div class="step-icon">🔍</div><div class="step-title">Preview Metadata</div><div class="step-desc">Title, author, word count &amp; chapter stats shown instantly.</div></div>
    <div class="step-card" data-step="3"><div class="step-icon">⚙️</div><div class="step-title">Choose Options</div><div class="step-desc">Page size, font size, margins and table of contents.</div></div>
    <div class="step-card" data-step="4"><div class="step-icon">📄</div><div class="step-title">Download PDF</div><div class="step-desc">A beautifully formatted PDF downloads automatically.</div></div>
  </div>

  <div class="server-notice">
    <div class="icon">✅</div>
    <div>You are connected to the local server — this page is being served by <code>main.py</code>. Just upload an EPUB and click <strong style="color:white">Convert to PDF</strong>.</div>
  </div>
</main>

<footer>Built with <strong>Flask · ReportLab · EbookLib</strong> &nbsp;·&nbsp; All files processed locally — never uploaded to the cloud</footer>

<script>
  const opts = { pageSize:'A4', margin:'2.0' };
  let selectedFile = null;

  function setOpt(k,v,btn){
    opts[k]=v;
    btn.closest('.seg-ctrl').querySelectorAll('.seg-btn').forEach(b=>b.classList.remove('active'));
    btn.classList.add('active');
  }

  const dropZone = document.getElementById('dropZone');
  const fileInput = document.getElementById('fileInput');

  dropZone.addEventListener('dragover', e=>{ e.preventDefault(); dropZone.classList.add('drag-over'); });
  dropZone.addEventListener('dragleave', ()=>dropZone.classList.remove('drag-over'));
  dropZone.addEventListener('drop', e=>{
    e.preventDefault(); dropZone.classList.remove('drag-over');
    const f=e.dataTransfer.files[0];
    if(f&&f.name.endsWith('.epub')) handleFile(f);
    else showConvertStatus('error','⚠️ Please drop a valid .epub file.');
  });
  fileInput.addEventListener('change', ()=>{ if(fileInput.files[0]) handleFile(fileInput.files[0]); });

  function handleFile(file){
    selectedFile=file;
    dropZone.style.display='none';
    const fp=document.getElementById('filePreview');
    fp.classList.add('visible');
    document.getElementById('bookTitle').textContent=file.name.replace('.epub','');
    document.getElementById('bookAuthor').textContent=formatBytes(file.size);
    document.getElementById('metaSize').textContent=formatBytes(file.size);
    fetchPreview(file);
  }

  async function fetchPreview(file){
    const ps=document.getElementById('previewStatus');
    showEl(ps,'info','<span class="spin">⟳</span> Analysing EPUB…');
    const fd=new FormData(); fd.append('file',file);
    try{
      const res=await fetch('/api/preview',{method:'POST',body:fd});
      if(!res.ok) throw new Error(`Server error ${res.status}`);
      const data=await res.json();
      if(data.error) throw new Error(data.error);
      document.getElementById('bookTitle').textContent=data.metadata.title;
      document.getElementById('bookAuthor').textContent=data.metadata.author!=='Unknown'?`by ${data.metadata.author}`:'Author unknown';
      document.getElementById('metaTitle').textContent=data.metadata.title;
      document.getElementById('metaAuthor').textContent=data.metadata.author;
      document.getElementById('metaLang').textContent=data.metadata.language.toUpperCase();
      document.getElementById('statChapters').textContent=data.stats.chapters;
      document.getElementById('statWords').textContent=formatNum(data.stats.wordCount);
      document.getElementById('statHeadings').textContent=data.stats.headings;
      document.getElementById('bookInfo').style.display='grid';
      document.getElementById('statsRow').style.display='flex';
      ps.className='status-msg'; ps.style.display='none';
      document.getElementById('convertBtn').disabled=false;
    }catch(err){
      showEl(ps,'error',`❌ ${err.message}`);
      document.getElementById('convertBtn').disabled=false;
    }
  }

  async function startConvert(){
    if(!selectedFile) return;
    const btn=document.getElementById('convertBtn');
    const pw=document.getElementById('progressWrap');
    const pf=document.getElementById('progressFill');
    const pl=document.getElementById('progressLabel');
    btn.disabled=true;
    document.getElementById('convertBtnText').textContent='⟳ Converting…';
    pw.classList.add('visible');
    pf.className='progress-fill indeterminate';
    pl.textContent='Parsing EPUB structure…';

    const fd=new FormData();
    fd.append('file',selectedFile);
    fd.append('pageSize',opts.pageSize);
    fd.append('fontSize',document.getElementById('fontSlider').value);
    fd.append('includeToc',document.getElementById('tocToggle').classList.contains('on')?'true':'false');
    fd.append('margin',opts.margin);
    try{
      pl.textContent='Generating PDF (may take a moment for large books)…';
      const res=await fetch('/api/convert',{method:'POST',body:fd});
      if(!res.ok){ const e=await res.json().catch(()=>({error:'Server error'})); throw new Error(e.error||`HTTP ${res.status}`); }
      pl.textContent='Downloading…';
      pf.className='progress-fill'; pf.style.width='100%';
      const blob=await res.blob();
      const url=URL.createObjectURL(blob);
      const a=document.createElement('a');
      const title=document.getElementById('bookTitle').textContent.replace(/[^\w\s-]/g,'').trim().replace(/\s+/g,'_');
      a.href=url; a.download=`${title||'converted'}.pdf`; a.click();
      URL.revokeObjectURL(url);
      showConvertStatus('success','✓ PDF downloaded! Check your downloads folder.');
    }catch(err){
      showConvertStatus('error',`❌ ${err.message}`);
    }finally{
      btn.disabled=false;
      document.getElementById('convertBtnText').textContent='⬇ Convert to PDF';
      setTimeout(()=>{ pw.classList.remove('visible'); pf.style.width='0%'; },1800);
    }
  }

  function resetUpload(){
    selectedFile=null; fileInput.value='';
    dropZone.style.display='';
    document.getElementById('filePreview').classList.remove('visible');
    document.getElementById('bookInfo').style.display='none';
    document.getElementById('statsRow').style.display='none';
    document.getElementById('convertBtn').disabled=true;
    document.getElementById('convertBtnText').textContent='⬇ Convert to PDF';
    document.getElementById('convertStatus').className='status-msg';
    document.getElementById('progressWrap').classList.remove('visible');
  }

  function showEl(el,type,html){ el.className=`status-msg ${type} visible`; el.innerHTML=html; }
  function showConvertStatus(type,msg){ showEl(document.getElementById('convertStatus'),type,msg); }
  function formatBytes(b){ if(b<1024) return b+' B'; if(b<1048576) return (b/1024).toFixed(1)+' KB'; return (b/1048576).toFixed(2)+' MB'; }
  function formatNum(n){ return n>=1000?(n/1000).toFixed(1)+'k':n.toString(); }
</script>
</body>
</html>"""


# ─────────────────────────────────────────────────────────────────────────────
# EPUB PARSING
# ─────────────────────────────────────────────────────────────────────────────
def parse_epub(epub_bytes):
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup

    book = epub.read_epub(io.BytesIO(epub_bytes))

    def first(key):
        vals = book.get_metadata("DC", key)
        return vals[0][0] if vals else None

    metadata = {
        "title":       first("title")    or "Untitled",
        "author":      first("creator")  or "Unknown",
        "language":    first("language") or "en",
        "description": first("description") or "",
    }

    images = {}
    for item in book.get_items_of_type(ebooklib.ITEM_IMAGE):
        images[item.get_name()]  = item.get_content()
        images[item.file_name]   = item.get_content()

    chapters = []
    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        soup = BeautifulSoup(item.get_content(), "lxml")
        for tag in soup(["script", "style"]):
            tag.decompose()

        body = soup.find("body") or soup
        blocks = []

        for elem in body.descendants:
            if elem.name in ("h1","h2","h3","h4","h5","h6"):
                text = elem.get_text(strip=True)
                if text:
                    blocks.append({"type":"heading","level":int(elem.name[1]),"text":text})
            elif elem.name == "p":
                text = elem.get_text(strip=True)
                if text:
                    blocks.append({"type":"paragraph","text":text})
            elif elem.name == "img":
                src = elem.get("src","").split("/")[-1]
                for key in images:
                    if key.endswith(src):
                        blocks.append({"type":"image","data":images[key],"alt":elem.get("alt","")})
                        break
            elif elem.name == "li":
                text = elem.get_text(strip=True)
                if text:
                    blocks.append({"type":"listitem","text":text})

        if blocks:
            chapters.append({"items": blocks})

    return metadata, chapters


# ─────────────────────────────────────────────────────────────────────────────
# PDF GENERATION
# ─────────────────────────────────────────────────────────────────────────────
def generate_pdf(metadata, chapters, options):
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, PageBreak,
        Image as RLImage, HRFlowable,
    )
    from reportlab.platypus.tableofcontents import TableOfContents
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from PIL import Image as PILImage

    page_size   = A4 if options.get("pageSize","A4") == "A4" else letter
    font_size   = int(options.get("fontSize", 11))
    include_toc = options.get("includeToc", True)
    margin      = float(options.get("margin", 2.0)) * cm

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=page_size,
        leftMargin=margin, rightMargin=margin,
        topMargin=margin+0.5*cm, bottomMargin=margin,
        title=metadata["title"], author=metadata["author"])

    styles = getSampleStyleSheet()

    def sty(name, parent_name, **kw):
        return ParagraphStyle(name, parent=styles[parent_name], **kw)

    title_sty  = sty("BT","Title",  fontSize=28,leading=34,textColor=colors.HexColor("#1a1a2e"),spaceAfter=12,alignment=TA_CENTER)
    author_sty = sty("BA","Normal", fontSize=14,leading=18,textColor=colors.HexColor("#555577"),alignment=TA_CENTER,spaceAfter=40)
    h1  = sty("H1","Heading1", fontSize=font_size+6,leading=(font_size+6)*1.3,textColor=colors.HexColor("#1a1a2e"),spaceBefore=18,spaceAfter=8)
    h2  = sty("H2","Heading2", fontSize=font_size+3,leading=(font_size+3)*1.3,textColor=colors.HexColor("#2d2d5e"),spaceBefore=14,spaceAfter=6)
    h3  = sty("H3","Heading3", fontSize=font_size+1,leading=(font_size+1)*1.3,textColor=colors.HexColor("#3d3d6e"),spaceBefore=10,spaceAfter=4)
    body= sty("BD","Normal",   fontSize=font_size,leading=font_size*1.6,textColor=colors.HexColor("#222222"),alignment=TA_JUSTIFY,spaceAfter=6,firstLineIndent=18)
    li  = sty("LI","Normal",   fontSize=font_size,leading=font_size*1.6,textColor=colors.HexColor("#222222"),alignment=TA_JUSTIFY,firstLineIndent=0,leftIndent=20)
    hmap = {1:h1, 2:h2, 3:h3}

    def esc(t):
        return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

    story = []

    # Title page
    story += [Spacer(1,2*inch), Paragraph(metadata["title"], title_sty)]
    if metadata["author"] != "Unknown":
        story.append(Paragraph(f"by {metadata['author']}", author_sty))
    story.append(HRFlowable(width="60%",thickness=1,color=colors.HexColor("#ccccdd"),spaceAfter=20))
    if metadata["description"]:
        desc_sty = sty("DS","Normal",fontSize=font_size-1,leading=(font_size-1)*1.5,
                       textColor=colors.HexColor("#666688"),alignment=TA_CENTER,leftIndent=30,rightIndent=30)
        clean = re.sub(r"<[^>]+>","",metadata["description"])[:500]
        story.append(Paragraph(clean, desc_sty))
    story.append(PageBreak())

    # TOC
    if include_toc:
        toc = TableOfContents()
        toc.levelStyles = [
            ParagraphStyle("TOC1",fontSize=font_size,leading=font_size*1.4,leftIndent=0),
            ParagraphStyle("TOC2",fontSize=font_size-1,leading=(font_size-1)*1.4,leftIndent=20),
        ]
        story += [Paragraph("Table of Contents", h1), Spacer(1,0.2*inch), toc, PageBreak()]

    # Content
    page_w   = page_size[0] - 2*margin
    max_img_w= page_w * 0.85

    for ch in chapters:
        for item in ch["items"]:
            t = item["type"]
            if t == "heading":
                story.append(Paragraph(esc(item["text"]), hmap[min(item["level"],3)]))
            elif t == "paragraph":
                story.append(Paragraph(esc(item["text"]), body))
            elif t == "listitem":
                story.append(Paragraph("• "+esc(item["text"]), li))
            elif t == "image":
                try:
                    img_b = item["data"]
                    pil   = PILImage.open(io.BytesIO(img_b))
                    w,h   = pil.size
                    asp   = h/w
                    iw    = min(max_img_w, w)
                    ih    = iw * asp
                    if ih > page_size[1]*0.6:
                        ih = page_size[1]*0.6; iw = ih/asp
                    story += [Spacer(1,6), RLImage(io.BytesIO(img_b),width=iw,height=ih), Spacer(1,6)]
                    if item.get("alt"):
                        cap = sty("CAP","Normal",fontSize=9,alignment=TA_CENTER,textColor=colors.grey)
                        story.append(Paragraph(item["alt"], cap))
                except Exception:
                    pass

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica",8)
        canvas.setFillColor(colors.HexColor("#999999"))
        canvas.drawRightString(page_size[0]-margin, 0.5*cm,
                               f"{metadata['title']}  ·  {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    buf.seek(0)
    return buf


# ─────────────────────────────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return Response(HTML, mimetype="text/html")


@app.route("/api/health")
def health():
    return jsonify({"status":"ok","version":"1.0.0"})


@app.route("/api/preview", methods=["POST"])
def preview():
    if "file" not in request.files:
        return jsonify({"error":"No file uploaded"}), 400
    f = request.files["file"]
    if not f.filename.lower().endswith(".epub"):
        return jsonify({"error":"File must be an EPUB"}), 400
    try:
        epub_bytes = f.read()
        metadata, chapters = parse_epub(epub_bytes)
        word_count = sum(
            len(item["text"].split())
            for ch in chapters for item in ch["items"]
            if item["type"] in ("paragraph","listitem")
        )
        heading_count = sum(
            1 for ch in chapters for item in ch["items"]
            if item["type"] == "heading"
        )
        return jsonify({
            "metadata": metadata,
            "stats": {"chapters":len(chapters),"wordCount":word_count,"headings":heading_count}
        })
    except Exception as e:
        return jsonify({"error":str(e)}), 500


@app.route("/api/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify({"error":"No file uploaded"}), 400
    f = request.files["file"]
    if not f.filename.lower().endswith(".epub"):
        return jsonify({"error":"File must be an EPUB"}), 400
    options = {
        "pageSize":   request.form.get("pageSize","A4"),
        "fontSize":   request.form.get("fontSize","11"),
        "includeToc": request.form.get("includeToc","true").lower() == "true",
        "margin":     request.form.get("margin","2.0"),
    }
    try:
        epub_bytes = f.read()
        metadata, chapters = parse_epub(epub_bytes)
        pdf_buf = generate_pdf(metadata, chapters, options)
        safe = re.sub(r"[^\w\s-]","",metadata["title"]).strip().replace(" ","_")
        return send_file(pdf_buf, mimetype="application/pdf",
                         as_attachment=True, download_name=f"{safe or 'converted'}.pdf")
    except Exception as e:
        return jsonify({"error":str(e)}), 500


if __name__ == "__main__":
    print("═"*52)
    print("  EPUB → PDF Converter  |  http://localhost:5000")
    print("═"*52)
    app.run(debug=True, port=5000)