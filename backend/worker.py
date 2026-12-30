"""Small loopback-only lab worker; inside an isolated container may bind 0.0.0.0."""
import argparse,json,os,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/health","/work"):self.send_error(404);return
        if self.path=="/work":time.sleep(.025)
        b=json.dumps({"status":"ok","replica":self.server.label}).encode()
        self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def log_message(self,*args):pass
def run():
    p=argparse.ArgumentParser();p.add_argument("--label",default="replica");p.add_argument("--port",type=int,default=0);p.add_argument("--container",action="store_true");p.add_argument("--ready");a=p.parse_args()
    with ThreadingHTTPServer(("0.0.0.0" if a.container else "127.0.0.1",a.port),Handler) as server:
        server.label=a.label
        if a.ready:Path(a.ready).write_text(str(server.server_port))
        server.serve_forever()
if __name__=="__main__":run()
