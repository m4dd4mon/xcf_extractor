#!/usr/bin/env python3
"""
XCF → PNG Layer Extractor
Run: python xcf_to_png_app.py
Then open: http://localhost:7860
"""
import os, io, zipfile, tempfile, webbrowser, threading, time
from pathlib import Path
from flask import Flask, request, jsonify, make_response

app = Flask(__name__)

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>XCF → PNG Extractor</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=Syne+Mono&display=swap');
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg: #0e0e10; --surface: #18181c; --border: #2a2a32;
    --accent: #c8f04a; --accent2: #4af0c8; --text: #e8e8ec;
    --muted: #6a6a7a; --danger: #f04a4a;
  }
  body { background:var(--bg); color:var(--text); font-family:'Syne',sans-serif; min-height:100vh; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:2rem; }
  h1 { font-size:clamp(2rem,5vw,3.5rem); font-weight:800; letter-spacing:-0.03em; margin-bottom:0.3rem; line-height:1; }
  h1 span { color:var(--accent); }
  .subtitle { color:var(--muted); font-size:0.95rem; letter-spacing:0.08em; text-transform:uppercase; margin-bottom:2.5rem; }
  .card { background:var(--surface); border:1px solid var(--border); border-radius:1.2rem; padding:2.5rem; width:100%; max-width:560px; }
  #drop-zone { border:2px dashed var(--border); border-radius:0.8rem; padding:3rem 2rem; text-align:center; cursor:pointer; transition:all 0.2s ease; }
  #drop-zone:hover, #drop-zone.drag-over { border-color:var(--accent); background:rgba(200,240,74,0.04); }
  #drop-zone .icon { font-size:3rem; margin-bottom:0.8rem; display:block; }
  #drop-zone p { color:var(--muted); font-size:0.9rem; line-height:1.6; }
  #drop-zone strong { color:var(--text); }
  #file-input { display:none; }
  .selected-file { display:none; align-items:center; gap:0.8rem; margin-top:1.2rem; padding:0.8rem 1rem; background:rgba(200,240,74,0.07); border:1px solid rgba(200,240,74,0.2); border-radius:0.6rem; font-family:'Syne Mono',monospace; font-size:0.82rem; color:var(--accent); }
  .selected-file.visible { display:flex; }
  .selected-file .fname { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .btn { display:block; width:100%; margin-top:1.2rem; padding:0.9rem 1.5rem; background:var(--accent); color:#0e0e10; border:none; border-radius:0.6rem; font-family:'Syne',sans-serif; font-size:1rem; font-weight:700; letter-spacing:0.04em; cursor:pointer; transition:all 0.15s ease; }
  .btn:hover:not(:disabled) { background:#d8ff5a; transform:translateY(-1px); }
  .btn:disabled { opacity:0.4; cursor:not-allowed; }
  .progress-wrap { display:none; margin-top:1.2rem; height:4px; background:var(--border); border-radius:2px; overflow:hidden; }
  .progress-wrap.visible { display:block; }
  .progress-bar { height:100%; background:linear-gradient(90deg,var(--accent),var(--accent2)); width:0%; transition:width 0.3s ease; border-radius:2px; }
  .status { margin-top:0.8rem; font-size:0.85rem; color:var(--muted); min-height:1.2em; text-align:center; }
  .status.error { color:var(--danger); }
  .status.success { color:var(--accent2); }
  .results { display:none; margin-top:1.5rem; border-top:1px solid var(--border); padding-top:1.5rem; }
  .results.visible { display:block; }
  .results h3 { font-size:0.75rem; text-transform:uppercase; letter-spacing:0.1em; color:var(--muted); margin-bottom:1rem; }
  .download-btn { display:flex; align-items:center; gap:0.7rem; padding:0.75rem 1rem; background:var(--bg); border:1px solid var(--border); border-radius:0.5rem; color:var(--text); text-decoration:none; font-family:'Syne',sans-serif; font-size:0.88rem; cursor:pointer; transition:all 0.15s ease; width:100%; margin-bottom:0.5rem; }
  .download-btn:hover { border-color:var(--accent2); color:var(--accent2); }
  .download-btn .dl-name { flex:1; text-align:left; font-family:'Syne Mono',monospace; font-size:0.78rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .zip-btn { margin-top:0.8rem; display:flex; align-items:center; justify-content:center; gap:0.5rem; padding:0.75rem; background:rgba(74,240,200,0.08); border:1px solid rgba(74,240,200,0.25); border-radius:0.5rem; color:var(--accent2); font-family:'Syne',sans-serif; font-size:0.88rem; font-weight:700; cursor:pointer; width:100%; text-decoration:none; transition:all 0.15s ease; }
  .zip-btn:hover { background:rgba(74,240,200,0.15); }
</style>
</head>
<body>
<h1>XCF <span>→</span> PNG</h1>
<p class="subtitle">Layer Extractor</p>
<div class="card">
  <div id="drop-zone">
    <span class="icon">🎨</span>
    <p><strong>Drop your XCF file here</strong><br>or click to browse</p>
    <input type="file" id="file-input" accept=".xcf">
  </div>
  <div class="selected-file" id="selected-file">
    <span>📄</span>
    <span class="fname" id="fname-label"></span>
    <span id="fsize-label"></span>
  </div>
  <button class="btn" id="convert-btn" disabled>Extract PNGs</button>
  <div class="progress-wrap" id="progress-wrap"><div class="progress-bar" id="progress-bar"></div></div>
  <div class="status" id="status"></div>
  <div class="results" id="results">
    <h3 id="results-title">Extracted Layers</h3>
    <div id="layer-list"></div>
    <a class="zip-btn" id="zip-download" href="#" download>⬇ Download All as ZIP</a>
  </div>
</div>
<script>
  const dropZone=document.getElementById('drop-zone'),fileInput=document.getElementById('file-input'),convertBtn=document.getElementById('convert-btn'),selectedFile=document.getElementById('selected-file'),fnameLabel=document.getElementById('fname-label'),fsizeLabel=document.getElementById('fsize-label'),progressWrap=document.getElementById('progress-wrap'),progressBar=document.getElementById('progress-bar'),status=document.getElementById('status'),results=document.getElementById('results'),layerList=document.getElementById('layer-list'),zipDownload=document.getElementById('zip-download');
  let selectedXcf=null,zipBlob=null;
  function formatSize(b){if(b<1024)return b+' B';if(b<1048576)return(b/1024).toFixed(1)+' KB';return(b/1048576).toFixed(1)+' MB';}
  function setFile(file){if(!file)return;if(!file.name.toLowerCase().endsWith('.xcf')){setStatus('Please select an XCF file.','error');return;}selectedXcf=file;fnameLabel.textContent=file.name;fsizeLabel.textContent=formatSize(file.size);selectedFile.classList.add('visible');convertBtn.disabled=false;results.classList.remove('visible');setStatus('');}
  function setStatus(msg,type=''){status.textContent=msg;status.className='status'+(type?' '+type:'');}
  function animateProgress(target,duration=600){const start=parseFloat(progressBar.style.width)||0,startTime=performance.now();function step(now){const t=Math.min((now-startTime)/duration,1);progressBar.style.width=(start+(target-start)*t)+'%';if(t<1)requestAnimationFrame(step);}requestAnimationFrame(step);}
  dropZone.addEventListener('click',()=>fileInput.click());
  fileInput.addEventListener('change',()=>setFile(fileInput.files[0]));
  dropZone.addEventListener('dragover',e=>{e.preventDefault();dropZone.classList.add('drag-over');});
  dropZone.addEventListener('dragleave',()=>dropZone.classList.remove('drag-over'));
  dropZone.addEventListener('drop',e=>{e.preventDefault();dropZone.classList.remove('drag-over');setFile(e.dataTransfer.files[0]);});
  convertBtn.addEventListener('click',async()=>{
    if(!selectedXcf)return;
    convertBtn.disabled=true;results.classList.remove('visible');layerList.innerHTML='';
    progressWrap.classList.add('visible');progressBar.style.width='0%';
    setStatus('Uploading…');animateProgress(30);
    const formData=new FormData();formData.append('file',selectedXcf);
    try{
      animateProgress(60,800);setStatus('Processing layers…');
      const resp=await fetch('/convert',{method:'POST',body:formData});
      if(!resp.ok){const err=await resp.json();throw new Error(err.error||'Conversion failed');}
      animateProgress(90,400);
      zipBlob=await resp.blob();
      const {BlobReader,ZipReader,BlobWriter}=await import('https://cdn.jsdelivr.net/npm/@zip.js/zip.js@2.7.52/index.js');
      const zipReader=new ZipReader(new BlobReader(zipBlob));
      const entries=await zipReader.getEntries();
      await zipReader.close();
      animateProgress(100,200);
      setStatus(entries.length+' layer(s) extracted!','success');
      for(const entry of entries){
        const btn=document.createElement('a');
        btn.className='download-btn';
        btn.innerHTML=`<span>🖼</span><span class="dl-name">${entry.filename}</span><span>↓</span>`;
        btn.addEventListener('click',async(e)=>{
          e.preventDefault();
          const writer=new BlobWriter('image/png');
          const zipR=new ZipReader(new BlobReader(zipBlob));
          const ents=await zipR.getEntries();
          const target=ents.find(x=>x.filename===entry.filename);
          const blob=await target.getData(writer);
          await zipR.close();
          const url=URL.createObjectURL(blob);
          const a=document.createElement('a');a.href=url;a.download=entry.filename;a.click();
          URL.revokeObjectURL(url);
        });
        layerList.appendChild(btn);
      }
      const zipUrl=URL.createObjectURL(zipBlob);
      zipDownload.href=zipUrl;
      zipDownload.download=selectedXcf.name.replace('.xcf','_layers.zip');
      results.classList.add('visible');
      document.getElementById('results-title').textContent=entries.length+' Layer'+(entries.length!==1?'s':'')+' Extracted';
    }catch(err){setStatus(err.message,'error');animateProgress(0,200);setTimeout(()=>progressWrap.classList.remove('visible'),500);}
    convertBtn.disabled=false;
  });
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return HTML

@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    f = request.files["file"]
    if not f.filename.lower().endswith(".xcf"):
        return jsonify({"error": "Please upload an XCF file"}), 400
    base_name = Path(f.filename).stem
    with tempfile.TemporaryDirectory() as tmpdir:
        xcf_path = os.path.join(tmpdir, f.filename)
        f.save(xcf_path)
        try:
            from gimpformats.gimpXcfDocument import GimpDocument
            from PIL import Image
            doc = GimpDocument()
            doc.load(xcf_path)
            layers = doc.walkTree().children
            if not layers:
                return jsonify({"error": "No layers found in XCF file"}), 400
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for i, layer in enumerate(layers):
                    try:
                        img = layer.image
                    except Exception:
                        continue
                    if img is None:
                        continue
                    w, h = img.size
                    layer_name = (layer.name or f"layer_{i}").strip().replace("/","_").replace(" ","_")
                    out_name = f"{base_name}_{layer_name}_{w}x{h}.png"
                    png_buf = io.BytesIO()
                    img.save(png_buf, format="PNG")
                    zf.writestr(out_name, png_buf.getvalue())
            zip_buf.seek(0)
            response = make_response(zip_buf.read())
            response.headers["Content-Type"] = "application/zip"
            response.headers["Content-Disposition"] = f'attachment; filename="{base_name}_layers.zip"'
            return response
        except Exception as e:
            return jsonify({"error": str(e)}), 500

def open_browser():
    time.sleep(1.2)
    webbrowser.open("http://localhost:7860")

if __name__ == "__main__":
    print("✦ XCF → PNG Extractor")
    print("  Open: http://localhost:7860")
    print("  Press Ctrl+C to quit\n")
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(port=7860, debug=False)
