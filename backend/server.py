"""Local HTTP API and persistent experiment archive."""
import json,os,sqlite3,threading,time,uuid,mimetypes,traceback
from contextlib import contextmanager
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from .engine import DEFAULT,STRATEGIES,FAULTS,simulate,compare,validate,impact
from .live import run_live
ROOT=Path(__file__).resolve().parents[1];VERSION="1.0.0"
class Workspace:
    def __init__(self,path=None):
        self.root=Path(path or os.getenv("RESILIX_DATA",str(ROOT/"storage")));self.root.mkdir(parents=True,exist_ok=True);self.db=self.root/"experiments.sqlite3"
        with self.connect() as c:c.execute("CREATE TABLE IF NOT EXISTS experiments(id TEXT PRIMARY KEY,name TEXT,created REAL,payload TEXT)")
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.db,timeout=10);c.row_factory=sqlite3.Row
        try:
            with c:yield c
        finally:c.close()
    def dispatch(self,method,path,body=None):
        body={} if body is None else body
        if not isinstance(body,dict):raise ValueError("JSON object required.")
        if method=="GET":
            if path=="/api/health":return {"status":"online","version":VERSION}
            if path=="/api/default":return dict(config=DEFAULT,strategies=STRATEGIES,faults=FAULTS,version=VERSION,result=simulate(DEFAULT))
            if path=="/api/archive":
                with self.connect() as c:return [dict(id=r["id"],name=r["name"],created=r["created"],**json.loads(r["payload"])) for r in c.execute("SELECT * FROM experiments ORDER BY created DESC LIMIT 100")]
            if path.startswith("/api/archive/"):
                with self.connect() as c:r=c.execute("SELECT * FROM experiments WHERE id=?",(path.rsplit("/",1)[1],)).fetchone()
                if not r:raise KeyError("Not found")
                return dict(id=r["id"],name=r["name"],created=r["created"],**json.loads(r["payload"]))
        if method=="POST":
            if path=="/api/run":return simulate(body["config"])
            if path=="/api/compare":return compare(body["config"])
            if path=="/api/validate":
                cfg=validate(body["config"]);return dict(config=cfg,impact=impact(cfg,cfg["fault"]["target"]))
            if path=="/api/live":return run_live()
            if path=="/api/archive":
                name=str(body.get("name","")).strip()
                if not 1<=len(name)<=80:raise ValueError("Name must be 1–80 characters.")
                result=simulate(body["config"]);payload={"result":result};id=uuid.uuid4().hex;created=time.time()
                with self.connect() as c:
                    if c.execute("SELECT COUNT(*) FROM experiments").fetchone()[0]>=100:raise ValueError("Archive limit 100; delete an experiment first.")
                    c.execute("INSERT INTO experiments VALUES(?,?,?,?)",(id,name,created,json.dumps(payload,allow_nan=False)))
                return dict(id=id,name=name,created=created,**payload)
        if method=="DELETE" and path.startswith("/api/archive/"):
            with self.connect() as c:c.execute("DELETE FROM experiments WHERE id=?",(path.rsplit("/",1)[1],))
            return dict(deleted=True)
        raise KeyError("Not found")
class Handler(BaseHTTPRequestHandler):
    def send(self,status,data,ctype="application/json; charset=utf-8"):
        if not isinstance(data,bytes):data=json.dumps(data,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
        self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'");self.end_headers()
        try:self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):pass
    def handle_request(self):
        host=self.headers.get("Host","");origin=self.headers.get("Origin")
        if host not in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}") or origin and origin!="http://"+host:return self.send(403,{"error":"Only same-origin loopback requests allowed."})
        path=urlsplit(self.path).path
        if self.command=="GET" and not path.startswith("/api/"):
            root=(ROOT/"web").resolve();p=(root/(path.lstrip("/") or "index.html")).resolve()
            if p.is_relative_to(root) and p.is_file():return self.send(200,p.read_bytes(),mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            return self.send(404,{"error":"Not found"})
        try:
            body={}
            if self.command=="POST":
                if self.headers.get("Content-Type","").split(";")[0]!="application/json":return self.send(415,{"error":"JSON required"})
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=150000:return self.send(413,{"error":"Request too large"})
                body=json.loads(self.rfile.read(n))
            with self.server.lock:result=self.server.workspace.dispatch(self.command,path,body)
            self.send(200,result)
        except KeyError as e:self.send(404 if str(e)=="'Not found'" else 400,{"error":str(e)})
        except (ValueError,TypeError,OverflowError) as e:self.send(400,{"error":str(e)})
        except Exception:
            traceback.print_exc();self.send(500,{"error":"Local engine error. Check server-error.log."})
    do_GET=do_POST=do_DELETE=handle_request
def run():
    port=int(os.getenv("RESILIX_PORT","8791"))
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        server.workspace=Workspace();server.lock=threading.RLock()
        print(f"ResiliX ready: http://127.0.0.1:{port}",flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=="__main__":run()
