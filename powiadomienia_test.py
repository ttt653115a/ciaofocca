from flask import Flask,request,session,abort,jsonify
import os,secrets,io,qrcode
from threading import Lock
from flask import send_file
app=Flask(__name__)
app.secret_key=secrets.token_hex(32)
orders={}
lock=Lock()
style='<meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font:20px system-ui;background:#163c2c;color:white;text-align:center;padding:20px}button,input{font:inherit;padding:15px;margin:8px;border-radius:12px;border:0}button{background:#e5c16c;color:#163c2c}img{width:240px;max-width:100%}article{border:1px solid #aaa;padding:15px;margin:15px auto;max-width:420px}h1{color:#e5c16c}</style><h1>CIAO FOCCA</h1>'
@app.route('/',methods=['GET','POST'])
def home():
 if request.method=='POST' and secrets.compare_digest(request.form.get('pin',''),os.environ['ADMIN_PIN']): session['admin']=True
 if not session.get('admin'): return style+'<form method=post><input name=pin type=password placeholder="PIN obsługi"><button>Wejdź</button></form>'
 return style+'<form action="/new" method=post><button>Nowe zamówienie</button></form>'+''.join(f'<article><h2>{o["n"]:03}</h2><img src="/qr/{k}"><p>{"GOTOWE" if o["ready"] else "W przygotowaniu"}</p><form method=post action="/ready/{k}"><button>GOTOWE</button></form></article>' for k,o in reversed(list(orders.items())))
@app.post('/new')
def new():
 if not session.get('admin'): abort(403)
 with lock: orders[secrets.token_urlsafe(18)]={'n':len(orders)+1,'ready':False}
 return home_redirect()
def home_redirect():
 from flask import redirect
 return redirect('/')
@app.post('/ready/<k>')
def ready(k):
 if not session.get('admin'): abort(403)
 if k not in orders: abort(404)
 orders[k]['ready']=True
 return home_redirect()
@app.get('/qr/<k>')
def qr(k):
 if not session.get('admin') or k not in orders: abort(404)
 b=io.BytesIO();qrcode.make(request.url_root+'c/'+k).save(b,format='PNG');b.seek(0)
 return send_file(b,mimetype='image/png')
@app.get('/status/<k>')
def status(k):
 if k not in orders: abort(404)
 r=jsonify(orders[k]);r.headers['Cache-Control']='no-store';return r
@app.get('/c/<k>')
def client(k):
 if k not in orders: abort(404)
 return style+f'<h2>Zamówienie {orders[k]["n"]:03}</h2><h2 id="s">W przygotowaniu</h2><select id="mode" style="font:inherit;padding:12px"><option value="voice">Głos + dzwonek</option><option value="bell">Dzwonek</option><option value="triple">Potrójny sygnał</option><option value="melody">Melodia</option></select><button id="b">Włącz i przetestuj dźwięk</button><p>Pozostaw tę stronę otwartą.</p>'+'''<script>let a,done=false;function play(n){let m=document.querySelector('#mode').value;let notes=m==='triple'?[850,850,850]:m==='melody'?[523,659,784,1047]:[784,1047];if(a){let t=a.currentTime;notes.forEach((f,i)=>{let x=a.createOscillator(),g=a.createGain();x.frequency.value=f;x.connect(g);g.connect(a.destination);g.gain.setValueAtTime(.15,t+i*.4);g.gain.exponentialRampToValueAtTime(.001,t+i*.4+.3);x.start(t+i*.4);x.stop(t+i*.4+.3)})}if(m==='voice'&&'speechSynthesis' in window){let u=new SpeechSynthesisUtterance(n?'Zamówienie numer '+n+' jest gotowe. Zapraszamy po odbiór.':'Próba dźwięku. Zapraszamy po odbiór.');u.lang='pl-PL';let v=speechSynthesis.getVoices().find(v=>v.lang.startsWith('pl'));if(v)u.voice=v;speechSynthesis.speak(u)}}document.querySelector('#b').onclick=()=>{a=new AudioContext();a.resume().then(()=>play(0));document.querySelector('#b').textContent='Dźwięk włączony'};async function check(){try{let r=await fetch(location.pathname.replace('/c/','/status/'),{cache:'no-store'});if(!r.ok){document.querySelector('#s').textContent='Zamówienie niedostępne';return}let o=await r.json();if(o.ready){document.querySelector('#s').textContent='GOTOWE! Zapraszamy po odbiór.';if(!done&&a){done=true;play(o.n);navigator.vibrate?.([300,100,300])}}}catch(e){}}check();setInterval(check,1500)</script>'''
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',10000)))
