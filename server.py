import json, os, secrets, time, copy
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Condition, BoundedSemaphore
from urllib.parse import urlsplit,parse_qs
from game import Game,need
ROOT=Path(__file__).resolve().parent
ROOMS={}; CHANGE=Condition(); POLLS=BoundedSemaphore(100)
class Handler(BaseHTTPRequestHandler):
 protocol_version='HTTP/1.1'
 def reply(self,status,data,kind='application/json; charset=utf-8'):
  if not isinstance(data,bytes): data=json.dumps(data).encode()
  self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers()
  try: self.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError): pass
 def log_message(self,*a): pass
 def auth(self,code):
  entry=ROOMS.get(code);need(entry,'Room no longer exists.');g=entry[0];key=self.headers.get('Authorization','').removeprefix('Bearer ');need(key in g.keys,'Rejoin using your original browser or create a new room.');return g,g.keys[key]
 def do_GET(self):
  u=urlsplit(self.path)
  if u.path=='/': return self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
  if u.path=='/health': return self.reply(200,{'ok':True})
  if u.path!='/api/state': return self.reply(404,{'error':'Not found.'})
  if not POLLS.acquire(False): return self.reply(503,{'error':'Server busy.'})
  try:
   q=parse_qs(u.query);code=q.get('room',[''])[0];rev=int(q.get('rev',['-1'])[0]);until=time.monotonic()+20
   with CHANGE:
    g,i=self.auth(code)
    while g.rev==rev and time.monotonic()<until:
     CHANGE.wait(max(0,until-time.monotonic()));g,i=self.auth(code)
    data=copy.deepcopy(g.view(i))
   self.reply(200,data)
  except ValueError as e: self.reply(400,{'error':str(e)})
  finally: POLLS.release()
 def do_POST(self):
  path=urlsplit(self.path).path
  if path not in ('/api/create','/api/join','/api/action'): return self.reply(404,{'error':'Not found.'})
  try:
   self.connection.settimeout(30);n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=4096:
    self.close_connection=True;return self.reply(413,{'error':'Invalid request size.'})
   x=json.loads(self.rfile.read(n));need(isinstance(x,dict),'Invalid request.');now=time.monotonic()
   with CHANGE:
    code=str(x.get('room','')).upper()
    if path=='/api/action':
     g,i=self.auth(code);need(x.get('rev')==g.rev,'The board changed. Please try again.');g.action(i,x.get('action'),x);g.rev+=1;ROOMS[code][1]=now; result=copy.deepcopy(g.view(i))
    else:
     need(isinstance(x.get('name'),str),'Enter your name.')
     for k in list(ROOMS):
      if now-ROOMS[k][1]>86400: del ROOMS[k]
     if path=='/api/create':
      need(len(ROOMS)<100,'Room limit reached.');code=secrets.token_hex(3).upper()
      while code in ROOMS: code=secrets.token_hex(3).upper()
      g=Game();key=g.join(x['name']);ROOMS[code]=[g,now]
     else:
      need(code in ROOMS,'That room code was not found.');g=ROOMS[code][0];key=g.join(x['name']);ROOMS[code][1]=now
     result=dict(room=code,key=key,state=copy.deepcopy(g.view(g.keys[key])))
    CHANGE.notify_all()
   self.reply(200,result)
  except (ValueError,TypeError) as e: self.reply(400,{'error':str(e)})
  except (TimeoutError,ConnectionResetError): self.close_connection=True
if __name__=='__main__':
 port=int(os.environ.get('PORT','8000'));print(f'Estate Exchange listening on port {port}',flush=True);ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
