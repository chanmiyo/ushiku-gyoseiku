import http.server, os
os.chdir('/tmp/tiles'); seen=set()
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parts=self.path.strip('/').split('/')
        if len(parts)==3 and parts[2].endswith('.pbf'):
            x=int(parts[1]); y=int(parts[2][:-4])
            if (x+y)%9==0 and self.path not in seen:   # 一部のタイルは、1回目だけ失敗させる
                seen.add(self.path); self.send_response(503); self.send_header('Access-Control-Allow-Origin','*'); self.end_headers(); return
        super().do_GET()
    def end_headers(self): self.send_header('Access-Control-Allow-Origin','*'); super().end_headers()
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8767),H).serve_forever()
