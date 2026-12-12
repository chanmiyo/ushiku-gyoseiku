# GitHub の contents API のまねをする、テスト用のにせサーバー（8768）
import json,hashlib,base64
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
FILES={}; PUTS=[0]
def sha(b): return hashlib.sha1(b).hexdigest()
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _h(self,code,body=None,extra=None):
        self.send_response(code)
        self.send_header('Access-Control-Allow-Origin','*'); self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type, If-None-Match, Accept')
        self.send_header('Access-Control-Allow-Methods','GET, PUT, DELETE, OPTIONS'); self.send_header('Access-Control-Expose-Headers','ETag')
        for k,v in (extra or {}).items(): self.send_header(k,v)
        data=b'' if body is None else (body if isinstance(body,bytes) else json.dumps(body).encode())
        self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_OPTIONS(self): self._h(204)
    def auth(self):
        a=self.headers.get('Authorization','')
        if a=='Bearer github_pat_'+'t'*40 or a=='Bearer github_pat_'+'w'*40: return a[-1]
        self._h(401,{'message':'Bad credentials'}); return None
    def do_GET(self):
        p=self.path.split('?')[0]
        if p=='/_state': return self._h(200,{'files':{n:len(c) for n,c in FILES.items()},'puts':PUTS[0]})
        k=self.auth()
        if not k: return
        if p=='/user': return self._h(200,{'login':'tester'})
        if p=='/user/repos': return self._h(200,[{'name':'ushiku-gyoseiku-team','full_name':'tester/ushiku-gyoseiku-team','private':True},{'name':'other','full_name':'tester/other','private':True}])
        if p=='/repos/tester/other/contents/': return self._h(200 if k=='w' else 404,[])
        if p=='/repos/tester/ushiku-gyoseiku-team': return self._h(200,{'private':True})
        base='/repos/tester/ushiku-gyoseiku-team/contents/members'
        if p==base:
            if not FILES: return self._h(404,{'message':'Not Found'})
            lst=[{'name':n,'sha':sha(c),'size':len(c)} for n,c in sorted(FILES.items())]; et='"'+sha(json.dumps(lst).encode())+'"'
            if self.headers.get('If-None-Match')==et: return self._h(304,None,{'ETag':et})
            return self._h(200,lst,{'ETag':et})
        if p.startswith(base+'/'):
            n=p[len(base)+1:]
            if n not in FILES: return self._h(404,{'message':'Not Found'})
            if 'raw' in self.headers.get('Accept',''): return self._h(200,FILES[n])
            return self._h(200,{'name':n,'sha':sha(FILES[n])})
        if p=='/_state': return self._h(200,{'files':{n:len(c) for n,c in FILES.items()},'puts':PUTS[0]})
        self._h(404,{'message':'Not Found'})
    def do_PUT(self):
        if not self.auth(): return
        p=self.path; base='/repos/tester/ushiku-gyoseiku-team/contents/members/'
        if not p.startswith(base): return self._h(404,{})
        n=p[len(base):]; b=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
        if n in FILES:
            if 'sha' not in b: return self._h(422,{'message':'sha missing'})
            if b['sha']!=sha(FILES[n]): return self._h(409,{'message':'conflict'})
        new=n not in FILES; FILES[n]=base64.b64decode(b['content']); PUTS[0]+=1
        self._h(201 if new else 200,{'content':{'name':n,'sha':sha(FILES[n])}})
def do_DELETE(self):
    if not self.auth(): return
    base='/repos/tester/ushiku-gyoseiku-team/contents/members/'; n=self.path[len(base):]
    raw=self.rfile.read(int(self.headers.get('Content-Length','0') or 0)); b=json.loads(raw or b'{}')
    if n not in FILES: return self._h(404,{})
    if b.get('sha')!=sha(FILES[n]): return self._h(409,{})
    del FILES[n]; self._h(200,{'commit':{}})
H.do_DELETE=do_DELETE
ThreadingHTTPServer(('127.0.0.1',8768),H).serve_forever()
