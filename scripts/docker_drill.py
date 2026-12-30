"""Optional real Docker Compose drill. Fixed project and demo services only."""
import subprocess, time, urllib.request,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CMD=["docker","compose","-f",str(ROOT/"docker/compose.yaml"),"-p","resilix-drill"]
def cmd(*args):subprocess.run([*CMD,*args],cwd=ROOT,check=True,timeout=180)
def probe(port,label,wait=False):
    deadline=time.monotonic()+15
    while True:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/work",timeout=.6) as response:ok=json.load(response)["replica"]==label
        except Exception:ok=False
        if ok or not wait or time.monotonic()>=deadline:return ok
        time.sleep(.3)
def main():
    # Refuse to interfere with existing containers in this fixed project.
    existing=subprocess.check_output([*CMD,"ps","-aq"],cwd=ROOT,text=True,timeout=20).strip()
    if existing:raise SystemExit("Existing resilix-drill containers found. Stop them yourself before this experiment.")
    try:
        cmd("up","-d","--build")
        assert probe(18911,"primary",True) and probe(18912,"secondary",True)
        cmd("stop","primary");assert not probe(18911,"primary")
        assert probe(18912,"secondary")
        cmd("start","primary");assert probe(18911,"primary",True)
        print("PASS: primary shutdown, standby HTTP response, primary restart.")
    finally:cmd("down")
if __name__=="__main__":main()
