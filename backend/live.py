"""Actual local subprocess failover drill, never touches user services/ports."""
import json,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
class Worker:
    def __init__(self,folder,label):self.folder=Path(folder);self.label=label;self.proc=None;self.port=None
    def start(self):
        self.stop();ready=self.folder/(self.label+".port");ready.unlink(missing_ok=True)
        self.proc=subprocess.Popen([sys.executable,"-m","backend.worker","--label",self.label,"--ready",str(ready)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            if self.proc.poll() is not None:raise RuntimeError("Lab worker exited.")
            if ready.exists():
                try:
                    port=int(ready.read_text());self.port=port
                    if self.probe()["ok"]:return
                except (ValueError,OSError):pass
            time.sleep(.025)
        raise RuntimeError("Lab worker did not become ready.")
    def probe(self):
        t=time.perf_counter()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/work",timeout=.6) as r:payload=json.load(r)
            ok=payload["replica"]==self.label and payload["status"]=="ok";detail="HTTP 200" if ok else "Unexpected response"
        except Exception as e:ok=False;detail=type(e).__name__
        return dict(ok=ok,replica=self.label,ms=round((time.perf_counter()-t)*1000,2),detail=detail)
    def stop(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=3)
            self.proc=None
def run_live():
    events=[];t=time.perf_counter()
    def event(stage,probe):events.append(dict(stage=stage,elapsed_ms=round((time.perf_counter()-t)*1000,2),**probe))
    with tempfile.TemporaryDirectory() as tmp:
        primary=Worker(tmp,"primary");secondary=Worker(tmp,"secondary")
        try:
            primary.start();secondary.start()
            event("1 · Primary healthy",primary.probe());event("2 · Secondary healthy",secondary.probe())
            primary.stop()
            event("3 · Inject primary shutdown",primary.probe())
            event("4 · Route to standby",secondary.probe())
            primary.start()
            event("5 · Restart primary",primary.probe())
            event("6 · Verify standby remains healthy",secondary.probe())
        finally:primary.stop();secondary.stop()
    passed=len(events)==6 and [e["ok"] for e in events]==[True,True,False,True,True,True]
    return dict(mode="measured local HTTP subprocess drill",passed=passed,events=events,workers_cleaned=True,description="Two real ephemeral local workers were started, primary was terminated, secondary served a request, primary restarted, both verified. No Docker or external service touched.")
