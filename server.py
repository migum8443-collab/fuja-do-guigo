from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import os, json, secrets, math, time, threading
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
rooms={}; lock=threading.Lock(); skins={'william','miguel','joao','vinicius','guigo'}
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,fmt,*args):
        if not self.path.startswith('/api/'): super().log_message(fmt,*args)
    def do_GET(self):
        if self.path not in ('/','/index.html'): return self.send_error(404)
        self.path='/index.html'; super().do_GET()
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=4096: return self.send_error(400)
            data=json.loads(self.rfile.read(n)); now=time.monotonic()
            with lock:
                for code,r in list(rooms.items()):
                    r['players']={k:p for k,p in r['players'].items() if now-p['time']<180}
                    if not r['players']: del rooms[code]
                    elif r['host'] not in r['players']: r['host']=next(iter(r['players']))
                room=data.get('room'); ident=data.get('id'); skin=data.get('skin','william')
                if skin not in skins: skin='william'
                if self.path=='/api/join':
                    if data.get('create'):
                        if len(rooms)>=100: return self.send_error(503)
                        room=secrets.token_hex(3).upper()
                        while room in rooms: room=secrets.token_hex(3).upper()
                        rooms[room]={'host':None,'started':False,'players':{}}
                    r=rooms.get(room)
                    if not r: return self.send_error(404)
                    if r['started'] or len(r['players'])>=5: return self.send_error(409)
                    ident=secrets.token_hex(16); public=secrets.token_hex(8)
                    if r['host'] is None: r['host']=ident
                    r['players'][ident]={'id':public,'skin':skin,'x':0,'y':0,'z':0,'yaw':0,'moving':False,'running':False,'inGame':False,'alive':True,'hidden':False,'time':now}
                else:
                    r=rooms.get(room)
                    if not r or ident not in r['players']: return self.send_error(404)
                    p=r['players'][ident]; p['time']=now
                    if self.path=='/api/leave':
                        del r['players'][ident]
                        if not r['players']: del rooms[room]
                        elif r['host']==ident: r['host']=next(iter(r['players']))
                        return self.send_json({'ok':True})
                    elif self.path=='/api/start':
                        if r['host']!=ident: return self.send_error(403)
                        r['started']=True
                    elif self.path=='/api/sync':
                        vals={k:float(data[k]) for k in ('x','y','z','yaw')}
                        if not all(math.isfinite(v) and abs(v)<10000 for v in vals.values()): return self.send_error(400)
                        p.update(vals,skin=skin,**{k:bool(data.get(k)) for k in ('moving','running','inGame','alive','hidden')})
                    else: return self.send_error(404)
                # Public player IDs are separate from private session tokens.
                result={'room':room,'id':ident,'selfPublic':r['players'][ident]['id'],'host':ident if r['host']==ident else None,'started':r['started'],'players':[{k:v for k,v in p.items() if k!='time'} for p in r['players'].values() if now-p['time']<20]}
            self.send_json(result)
        except (ValueError,TypeError,KeyError,AttributeError): self.send_error(400)
        except (BrokenPipeError,ConnectionResetError): pass
    def send_json(self,data):
        body=json.dumps(data).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=='__main__':
    port=int(os.environ.get('PORT','8000')); print(f'Fuja do Guigo: http://localhost:{port}',flush=True); ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
