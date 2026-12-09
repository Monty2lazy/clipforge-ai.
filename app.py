import os,tempfile,subprocess,uuid,threading
from flask import Flask,request,send_file,render_template_string
import imageio_ffmpeg
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=80*1024*1024
lock=threading.Lock()
PAGE="""<!doctype html><html><meta name="viewport" content="width=device-width,initial-scale=1"><title>ClipForge AI</title><style>body{background:#10121c;color:white;font:16px system-ui;max-width:540px;margin:auto;padding:24px}section{background:#202332;padding:20px;border-radius:18px}input,button,select{box-sizing:border-box;width:100%;padding:14px;margin:8px 0;border-radius:10px;border:1px solid #50536a;background:#292d40;color:white;font:inherit}button{background:#7654dc;font-weight:bold}video{width:100%}small{color:#c0bdd0}</style><h1>✂ ClipForge AI</h1><p>Free mobile clipping studio</p><section><form action="/clip" method="post" enctype="multipart/form-data"><label>YouTube or Twitch source link (reference only)</label><input type="url" placeholder="https://..." name="source"><small>Direct platform import is not available. Upload footage you own or have permission to edit.</small><input type="file" name="video" accept="video/*" required onchange="document.querySelector('video').src=URL.createObjectURL(this.files[0])"><video controls playsinline></video><label>Start seconds</label><input name="start" type="number" min="0" step=".1" value="0" required><label>Clip length (seconds)</label><input name="length" type="number" min="1" max="60" value="30" required><label>Format</label><select name="format"><option value="vertical">Vertical 9:16</option><option value="original">Original</option></select><button>Export MP4</button></form><small>Manual clipping beta. AI highlight detection and captions are not connected. Max upload 80 MB.</small></section></html>"""
@app.get('/')
def home(): return render_template_string(PAGE)
@app.post('/clip')
def clip():
    if not lock.acquire(blocking=False): return 'Server busy. Try again shortly.',429
    try:
        f=request.files.get('video')
        start=float(request.form.get('start',0))
        length=float(request.form.get('length',30))
        if not f or not 0<=start<=86400 or not 1<=length<=60: return 'Invalid clip settings',400
        with tempfile.TemporaryDirectory() as d:
            src=os.path.join(d,'input'); dst=os.path.join(d,'clip.mp4')
            f.save(src)
            cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-ss',str(start),'-i',src,'-t',str(length),'-map','0:v:0','-map','0:a?']
            if request.form.get('format')=='vertical': cmd+=['-vf','scale=540:960:force_original_aspect_ratio=increase,crop=540:960,setsar=1']
            else: cmd+=['-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2']
            cmd+=['-threads','1','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',dst]
            subprocess.run(cmd,check=True,timeout=120,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            import io
            with open(dst,'rb') as out: data=io.BytesIO(out.read())
            return send_file(data,mimetype='video/mp4',as_attachment=True,download_name='clipforge.mp4')
    except (ValueError,subprocess.SubprocessError,OSError): return 'Unable to process video. Try a smaller MP4 or different timestamps.',400
    finally: lock.release()
