import re,json,urllib.request,urllib.parse
from flask import Flask,request,jsonify,render_template_string
app=Flask(__name__)
PAGE="""<!doctype html><html><meta name="viewport" content="width=device-width,initial-scale=1"><title>ClipForge AI</title><style>body{background:#10121c;color:white;font:16px system-ui;max-width:540px;margin:auto;padding:24px}section{background:#202332;padding:20px;border-radius:18px}input,button{box-sizing:border-box;width:100%;padding:14px;margin:8px 0;border-radius:10px;border:1px solid #50536a;background:#292d40;color:white;font:inherit}button{background:#7654dc;font-weight:bold}iframe,img{width:100%;border:0;border-radius:12px}small,p{color:#c0bdd0}a{color:#c4b5fd}</style><h1>✂ ClipForge AI</h1><p>Link-first highlight studio</p><section><label>YouTube or Twitch link</label><input id="url" type="url" placeholder="Paste video link"><button id="go">Recognize video</button><p id="status" role="status"></p><div id="result"></div></section><p><small>Free beta: video recognition and playback. Automatic highlight analysis, popularity data and MP4 downloads are not available yet.</small></p><script>
const q=id=>document.getElementById(id);let timer;
async function run(){let u=q('url').value.trim();if(!u)return;q('status').textContent='Recognizing video…';q('result').replaceChildren();try{let res=await fetch('/recognize?url='+encodeURIComponent(u));let d=await res.json();if(!res.ok)throw Error(d.error);if(q('url').value.trim()!==u)return;let h=document.createElement('h2');h.textContent=d.title;q('result').append(h);if(d.embed){let f=document.createElement('iframe');f.src=d.embed;f.height=240;f.allowFullscreen=true;f.allow='autoplay; encrypted-media; picture-in-picture';q('result').append(f)}let a=document.createElement('a');a.href=d.url;a.target='_blank';a.rel='noopener';a.textContent='Open original video';q('result').append(a);q('status').textContent=d.verified?'Video recognized.':'Video link recognized; title could not be verified.';let p=document.createElement('p');p.textContent='No highlight data available. AI analysis and downloads require authorized access to footage.';q('result').append(p)}catch(e){q('status').textContent=e.message}}
q('go').onclick=run;q('url').oninput=()=>{clearTimeout(timer);timer=setTimeout(run,700)};
</script></html>"""
@app.get('/')
def home(): return render_template_string(PAGE)
@app.get('/recognize')
def recognize():
    try:
        u=urllib.parse.urlparse(request.args.get('url',''))
        if u.scheme not in ('http','https'): raise ValueError()
        host=u.hostname or ''; parts=u.path.strip('/').split('/')
        if host in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'):
            ident=parts[0] if host=='youtu.be' else (parts[1] if len(parts)>1 and parts[0] in ('shorts','live','embed') else urllib.parse.parse_qs(u.query).get('v',[''])[0])
            if not re.fullmatch(r'[A-Za-z0-9_-]{11}',ident): raise ValueError()
            url='https://www.youtube.com/watch?v='+ident
            title='YouTube video '+ident; verified=False
            try:
                endpoint='https://www.youtube.com/oembed?'+urllib.parse.urlencode({'url':url,'format':'json'})
                with urllib.request.urlopen(endpoint,timeout=6) as response: data=json.loads(response.read(65536))
                title=data.get('title',title);verified=True
            except Exception: pass
            return jsonify(title=title,verified=verified,url=url,embed='https://www.youtube-nocookie.com/embed/'+ident)
        parent='clipforge-ai-monty2lazy.onrender.com'
        if host in ('twitch.tv','www.twitch.tv','m.twitch.tv') and len(parts)==2 and parts[0]=='videos' and parts[1].isdigit():
            ident=parts[1];return jsonify(title='Twitch VOD '+ident,verified=False,url='https://www.twitch.tv/videos/'+ident,embed='https://player.twitch.tv/?video=v'+ident+'&parent='+parent+'&autoplay=false')
        if host=='clips.twitch.tv' or (host in ('twitch.tv','www.twitch.tv') and len(parts)==3 and parts[1]=='clip'):
            ident=parts[0] if host=='clips.twitch.tv' else parts[2]
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,150}',ident): raise ValueError()
            return jsonify(title='Twitch clip '+ident,verified=False,url='https://clips.twitch.tv/'+ident,embed='https://clips.twitch.tv/embed?clip='+ident+'&parent='+parent)
        raise ValueError()
    except (ValueError,TypeError): return jsonify(error='Paste a valid YouTube video, Twitch VOD or Twitch clip link.'),400
