from flask import Flask,request,session,abort,jsonify
import os,secrets,io,qrcode,base64,hashlib,hmac
from datetime import timedelta
from threading import Lock
from flask import send_file
app=Flask(__name__)
app.secret_key=os.environ.get('SESSION_SECRET') or hmac.new(os.environ['ADMIN_PIN'].encode(),b'ciao-session-v2',hashlib.sha256).hexdigest()
app.config.update(PERMANENT_SESSION_LIFETIME=timedelta(days=365),SESSION_COOKIE_SECURE=True,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
orders={}
lock=Lock()
style='<meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font:20px system-ui;background:#163c2c;color:white;text-align:center;padding:20px}button,input{font:inherit;padding:15px;margin:8px;border-radius:12px;border:0}button{background:#e5c16c;color:#163c2c}img{width:240px;max-width:100%}article{border:1px solid #aaa;padding:15px;margin:15px auto;max-width:420px}h1{color:#e5c16c}</style><h1>CIAO FOCCA</h1>'
@app.route('/',methods=['GET','POST'])
def home():
 if request.method=='POST' and secrets.compare_digest(request.form.get('pin',''),os.environ['ADMIN_PIN']): session['admin']=True; session.permanent=True
 if not session.get('admin'): return style+'<form method=post><input name=pin type=password placeholder="PIN obsługi"><button>Wejdź</button></form>'
 cards=[]
 for k,o in reversed(list(orders.items())):
  status='ODEBRANO' if o.get('picked') else 'GOTOWE' if o['ready'] else 'W przygotowaniu'
  controls='' if o.get('picked') else f'<form method="post" action="/ready/{k}"><button>{"PRZYWOŁAJ PONOWNIE" if o["ready"] else "GOTOWE"}</button></form>'
  if o['ready'] and not o.get('picked'): controls+=f'<form method="post" action="/picked/{k}"><button style="background:#ddd">ODEBRANO</button></form>'
  cards.append(f'<article><h2>{o["n"]:03}</h2><p>{status}</p>'+('' if o.get('picked') else f'<img src="/qr/{k}">')+controls+'</article>')
 return style+'<form action="/new" method=post><button>Nowe zamówienie</button></form>'+''.join(cards)
@app.post('/new')
def new():
 if not session.get('admin'): abort(403)
 with lock: orders[secrets.token_urlsafe(18)]={'n':len(orders)+1,'ready':False,'picked':False,'calls':0}
 return home_redirect()
def home_redirect():
 from flask import redirect
 return redirect('/')
@app.post('/ready/<k>')
def ready(k):
 if not session.get('admin'): abort(403)
 if k not in orders: abort(404)
 with lock:
  if not orders[k].get('picked'):
   orders[k]['ready']=True
   orders[k]['calls']=orders[k].get('calls',0)+1
 return home_redirect()
@app.post('/picked/<k>')
def picked(k):
 if not session.get('admin'): abort(403)
 if k not in orders: abort(404)
 with lock:
  if orders[k]['ready']: orders[k]['picked']=True
 return home_redirect()
@app.get('/qr/<k>')
def qr(k):
 if not session.get('admin') or k not in orders: abort(404)
 b=io.BytesIO();qrcode.make('https://ciaofocca-powiadomienia-test.onrender.com/c/'+k).save(b,format='PNG');b.seek(0)
 return send_file(b,mimetype='image/png')
@app.get('/status/<k>')
def status(k):
 if k not in orders: abort(404)
 r=jsonify(orders[k]);r.headers['Cache-Control']='no-store';return r
@app.get('/komunikat.mp3')
def komunikat():
 data=os.environ.get('AUDIO_BASE64','')
 if not data: abort(404)
 return send_file(io.BytesIO(base64.b64decode(data)),mimetype='audio/mpeg')
@app.get('/c/<k>')
def client(k):
 if k not in orders: abort(404)
 return style+f'<h2>Zamówienie {orders[k]["n"]:03}</h2><h2 id="s">Przetestuj głos</h2><button id="b">TEST GŁOSU</button><p>Pozostaw tę stronę otwartą i włącz dźwięk telefonu.</p>'+'''<script>
let enabled=false,lastCall=0,busy=false,closed=false;
const audio=new Audio('/komunikat.mp3'),b=document.querySelector('#b'),s=document.querySelector('#s');
audio.preload='auto';
b.onclick=async()=>{b.disabled=true;try{audio.currentTime=0;await audio.play();audio.onended=()=>{if(closed)return;enabled=true;b.hidden=true;s.textContent='Czekamy na przygotowanie Twojego zamówienia';check()};}catch(e){b.disabled=false;s.textContent='Nie udało się odtworzyć głosu. Spróbuj ponownie.'}};
async function check(){if(busy||closed)return;busy=true;try{let r=await fetch(location.pathname.replace('/c/','/status/'),{cache:'no-store'});if(!r.ok){s.textContent='Zamówienie niedostępne';return}let o=await r.json();if(o.picked){closed=true;audio.pause();b.hidden=true;s.textContent='Zamówienie odebrane. Dziękujemy!';return}if(o.ready){s.textContent='GOTOWE! Zapraszamy po odbiór.';if(enabled&&o.calls>lastCall){audio.onended=null;audio.currentTime=0;await audio.play();lastCall=o.calls;navigator.vibrate?.([300,100,300]);}}}catch(e){}finally{busy=false}}check();setInterval(check,1500);
</script>'''
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',10000)))
