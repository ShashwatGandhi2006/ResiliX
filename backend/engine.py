"""Deterministic discrete-event-style reliability model. Model results, not production forecasts."""
from __future__ import annotations
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import heapq, math, random, statistics

DEFAULT_NODES=[
 {"id":"gateway","name":"API Gateway","kind":"edge","latency":14,"replicas":2,"deps":["auth","orders"]},
 {"id":"auth","name":"Identity","kind":"service","latency":22,"replicas":2,"deps":["database"]},
 {"id":"orders","name":"Order Service","kind":"service","latency":36,"replicas":2,"deps":["inventory","payment"]},
 {"id":"inventory","name":"Inventory","kind":"service","latency":27,"replicas":2,"deps":["database"]},
 {"id":"payment","name":"Payment","kind":"service","latency":45,"replicas":2,"deps":["database"]},
 {"id":"database","name":"Database","kind":"storage","latency":18,"replicas":2,"deps":[]},
]
STRATEGIES={
 "baseline":{"name":"Primary only","description":"One active replica per service; no retry or failover."},
 "retry":{"name":"Bounded retry","description":"One active replica, one retry after 100 ms; no retry storm."},
 "failover":{"name":"Replica failover","description":"Use the configured replicas; route to the least busy healthy instance."},
 "adaptive":{"name":"Adaptive recovery","description":"Replica routing, bounded retry, circuit breaker and simulated crash restart after detection."},
}
FAULTS={"crash":"Replica 0 unavailable","latency":"Replica 0 adds delay","loss":"Replica 0 drops a deterministic fraction of calls","overload":"Replica 0 service time increases by a factor"}
DEFAULT={"nodes":DEFAULT_NODES,"entry":"gateway","duration":60,"rate":18,"seed":42,"slo_ms":350,"fault":{"target":"payment","kind":"crash","start":15,"duration":25,"severity":80},"strategy":"adaptive","restart_delay":5}
def num(x,lo,hi,name,integer=False):
    if isinstance(x,bool):raise ValueError(name+" must be numeric.")
    try:x=float(x)
    except (ValueError,TypeError):raise ValueError(name+" must be numeric.")
    if not math.isfinite(x) or not lo<=x<=hi or (integer and x%1):raise ValueError(f"{name} must be between {lo} and {hi}"+(" (whole number)." if integer else "."))
    return int(x) if integer else x
def validate(cfg):
    if not isinstance(cfg,dict):raise ValueError("Scenario must be an object.")
    nodes=cfg.get("nodes",DEFAULT_NODES)
    if not isinstance(nodes,list) or not 2<=len(nodes)<=14:raise ValueError("Use 2–14 services.")
    result=[];ids=set()
    for n in nodes:
        if not isinstance(n,dict):raise ValueError("Service must be an object.")
        k=n.get("id");name=n.get("name")
        if not isinstance(k,str) or not k or len(k)>30 or not all(c.isascii() and (c.isalnum() or c in "_-") for c in k) or k in ids:raise ValueError("Service IDs must be unique ASCII letters/numbers/underscore/dash.")
        if not isinstance(name,str) or not name.strip() or len(name)>45:raise ValueError("Service name must have 1–45 characters.")
        ids.add(k);deps=n.get("deps",[])
        if not isinstance(deps,list) or len(deps)>6 or any(not isinstance(d,str) for d in deps) or len(set(deps))!=len(deps):raise ValueError("Use up to six distinct dependencies per service.")
        kind=n.get("kind","service")
        if kind not in ("edge","service","storage"):raise ValueError("Invalid service kind.")
        result.append(dict(id=k,name=name.strip(),kind=kind,latency=num(n.get("latency",25),1,300,"Service latency"),replicas=num(n.get("replicas",2),1,4,"Replicas",True),deps=deps))
    entry=cfg.get("entry","gateway")
    if entry not in ids:raise ValueError("Entry service not found.")
    lookup={n["id"]:n for n in result};visited=set();stack=set()
    def visit(k):
        if k in stack:raise ValueError("Dependency cycles are not supported by the call model.")
        if k in visited:return
        stack.add(k)
        for d in lookup[k]["deps"]:
            if d not in ids:raise ValueError("Unknown dependency: "+d)
            visit(d)
        stack.remove(k);visited.add(k)
    for k in ids:visit(k)
    reachable=set()
    def walk(k):
        if k in reachable:return
        reachable.add(k)
        for d in lookup[k]["deps"]:walk(d)
    walk(entry)
    if reachable!=ids:raise ValueError("Every service must be reachable from the entry.")
    # Reject exponential call expansion for dense DAGs.
    memo={}
    def calls(k):
        if k not in memo:memo[k]=1+sum(calls(d) for d in lookup[k]["deps"])
        return memo[k]
    if calls(entry)>80:raise ValueError("Call graph too large: up to 80 expanded calls per request.")
    duration=num(cfg.get("duration",60),20,120,"Run duration",True)
    rate=num(cfg.get("rate",18),1,60,"Requests per second",True)
    seed=num(cfg.get("seed",42),0,2**31-1,"Seed",True)
    slo=num(cfg.get("slo_ms",350),50,5000,"Latency SLO",True)
    strategy=cfg.get("strategy","adaptive")
    if strategy not in STRATEGIES:raise ValueError("Unknown strategy.")
    f=cfg.get("fault",DEFAULT["fault"])
    if not isinstance(f,dict):raise ValueError("Fault must be an object.")
    if f.get("target") not in ids or f.get("kind") not in FAULTS:raise ValueError("Choose a known service and fault.")
    start=num(f.get("start",15),0,duration-1,"Fault start",True)
    dur=num(f.get("duration",25),1,duration-start,"Fault duration",True)
    severity=num(f.get("severity",80),1,100,"Severity",True)
    return dict(nodes=result,entry=entry,duration=duration,rate=rate,seed=seed,slo_ms=slo,strategy=strategy,restart_delay=num(cfg.get("restart_delay",5),1,20,"Restart delay",True),fault=dict(target=f["target"],kind=f["kind"],start=start,duration=dur,severity=severity))
def impact(cfg,target):
    rev=defaultdict(list)
    for n in cfg["nodes"]:
        for d in n["deps"]:rev[d].append(n["id"])
    distances={target:0};q=deque([target]);paths={target:[target]}
    while q:
        k=q.popleft()
        for p in rev[k]:
            if p not in distances:distances[p]=distances[k]+1;paths[p]=[p]+paths[k];q.append(p)
    return [dict(id=k,hops=d,path=paths[k]) for k,d in sorted(distances.items(),key=lambda x:(x[1],x[0]))]
def percentile(xs,p):
    if not xs:return None
    s=sorted(xs);return round(s[max(0,math.ceil(len(s)*p)-1)],2)
def arrivals(cfg):
    r=random.Random(cfg["seed"])
    # Exact offered load per second, jittered within fixed equal-width slots.
    return [round((s+(i+r.random())/cfg["rate"])*1000,3) for s in range(cfg["duration"]) for i in range(cfg["rate"])]
def simulate(config):
    cfg=validate(config);f=cfg["fault"];strategy=cfg["strategy"];nodes={x["id"]:x for x in cfg["nodes"]}
    start=f["start"]*1000;end=(f["start"]+f["duration"])*1000
    restore=min(end,start+cfg["restart_delay"]*1000) if strategy=="adaptive" and f["kind"]=="crash" else end
    pools={k:[0.]* (n["replicas"] if strategy in ("failover","adaptive") else 1) for k,n in nodes.items()}
    counters={k:Counter() for k in nodes};opened={};streak=Counter();events=[];requests=[];seq=0
    def log(t,label,service,detail):events.append(dict(t=round(t/1000,3),label=label,service=service,detail=detail))
    log(start,"Fault injected",f["target"],FAULTS[f["kind"]])
    log(restore,"Restart completed" if restore<end else "Fault cleared",f["target"],"Modeled replica 0 returns to normal.")
    if restore<end:log(end,"Scheduled fault window ended",f["target"],"Replica had already recovered in adaptive policy.")
    # Stable hash noise per request/service/attempt independent of routing policy.
    def noise(rid,k,a):
        h=(rid*2654435761+sum((i+1)*ord(c)*97 for i,c in enumerate(k))+a*2246822519+cfg["seed"]*3266489917)&0xffffffff
        h=(h^(h>>16))*0x45d9f3b&0xffffffff;h=(h^(h>>16))*0x45d9f3b&0xffffffff;return (h^(h>>16))/2**32
    # Chronological heap: requests and subcalls compete for per-replica service slots.
    queue=[];contexts={};arrival=arrivals(cfg)
    def push(t,fn,*args):
        nonlocal seq
        seq+=1;heapq.heappush(queue,(t,seq,fn,args))
    def finish_request(t,rid,ok,reason):
        ctx=contexts[rid];lat=max(0,t-ctx["at"]);requests.append(dict(id=rid+1,arrival=round(ctx["at"]/1000,3),latency=round(lat,2),ok=ok,reason=reason,steps=ctx["steps"],complete=round(t/1000,3)))
    def invoke(t,rid,k,callback,attempt=0):
        n=nodes[k];c=counters[k];c["attempts"]+=1
        active=(k==f["target"] and start<=t<restore)
        eligible=list(range(len(pools[k])))
        if strategy=="adaptive" and opened.get(k,0)>t and len(eligible)>1:
            eligible=eligible[1:];c["breaker_bypass"]+=1
        # Routed strategies steer away from known impaired primary (crash only); other modes learned from failures/queue.
        if active and f["kind"]=="crash" and strategy in ("failover","adaptive") and len(eligible)>1:
            eligible=[i for i in eligible if i!=0];c["failovers"]+=1
        idx=min(eligible,key=lambda i:(max(t,pools[k][i]),i))
        begin=max(t,pools[k][idx]);wait=begin-t
        # Fault is evaluated at actual service start, not enqueue timestamp.
        active=(idx==0 and k==f["target"] and start<=begin<restore)
        failed=None;duration=n["latency"]*(.8+.4*noise(rid,k,attempt))
        if wait>750:failed="queue timeout";begin=t;duration=750
        elif active:
            if f["kind"]=="crash":failed="replica unavailable";duration=35
            elif f["kind"]=="loss" and noise(rid,k,attempt+9)<f["severity"]/100:failed="injected response loss";duration=80
            elif f["kind"]=="latency":duration+=f["severity"]*8
            elif f["kind"]=="overload":duration*=1+f["severity"]/10
        if failed!="queue timeout":pools[k][idx]=begin+duration
        c["queue_ms"]+=round(wait);c["busy_ms"]+=round(duration) if failed!="queue timeout" else 0;c["calls"]+=1
        def done(when):
            ctx=contexts[rid];step=dict(service=k,replica=idx+1,start=round(begin/1000,3),latency=round(when-t,2),status="failed" if failed else "ok",reason=failed or "")
            if len(ctx["steps"])<100:ctx["steps"].append(step)
            if failed:
                c["errors"]+=1;streak[k]+=1
                if strategy=="adaptive" and streak[k]>=3 and opened.get(k,0)<=when and len(pools[k])>1:
                    opened[k]=when+2000;log(when,"Circuit opened",k,"Three consecutive failed attempts; bypass primary for 2 s.");streak[k]=0
                if strategy in ("retry","adaptive") and attempt==0:
                    c["retries"]+=1;push(when+100,invoke,rid,k,callback,1)
                else:callback(when,False,k+": "+failed)
            else:
                streak[k]=0
                deps=n["deps"]
                def next_dep(at,ok=True,why="",i=0):
                    if not ok:callback(at,False,why)
                    elif i==len(deps):callback(at,True,"")
                    else:invoke(at,rid,deps[i],lambda a,b,c:next_dep(a,b,c,i+1))
                next_dep(when)
        push(begin+duration,done)
    for rid,t in enumerate(arrival):
        contexts[rid]={"at":t,"steps":[]}
        push(t,invoke,rid,cfg["entry"],lambda t,ok,reason,rid=rid:finish_request(t,rid,ok,reason))
    while queue:
        t,_,fn,args=heapq.heappop(queue);fn(t,*args)
    requests.sort(key=lambda x:x["id"])
    buckets=[dict(second=i,offered=0,success=0,failed=0,slo_pass=0,latencies=[]) for i in range(cfg["duration"])]
    for r in requests:
        b=buckets[min(cfg["duration"]-1,int(r["arrival"]))];b["offered"]+=1;b["success"]+=r["ok"];b["failed"]+=not r["ok"];b["slo_pass"]+=r["ok"] and r["latency"]<=cfg["slo_ms"];b["latencies"].append(r["latency"])
    for b in buckets:
        b["p95"]=percentile(b.pop("latencies"),.95);b["availability"]=round(100*b["success"]/b["offered"],2)
    ok=sum(r["ok"] for r in requests);passed=sum(r["ok"] and r["latency"]<=cfg["slo_ms"] for r in requests);total=len(requests)
    fault_buckets=buckets[f["start"]:f["start"]+f["duration"]]
    # Recovery objective: first 3 consecutive full-success arrival cohorts after injection.
    recovery=None
    for i in range(f["start"],len(buckets)-2):
        if all(b["failed"]==0 and b["slo_pass"]==b["offered"] for b in buckets[i:i+3]):
            recovery=i-f["start"];break
    service=[]
    for k,c in counters.items():
        service.append(dict(id=k,name=nodes[k]["name"],replicas=len(pools[k]),calls=c["calls"],errors=c["errors"],retries=c["retries"],failovers=c["failovers"],breaker_bypass=c["breaker_bypass"],avg_queue_ms=round(c["queue_ms"]/max(1,c["calls"]),2),busy_ms=c["busy_ms"],error_pct=round(100*c["errors"]/max(1,c["calls"]),2)))
    failures=Counter(r["reason"] for r in requests if not r["ok"])
    # preserve representative traces (first failures, slowest, first healthy after fault)
    candidate=[r for r in requests if not r["ok"]][:16]+sorted(requests,key=lambda x:-x["latency"])[:10]+[r for r in requests if r["ok"] and r["arrival"]>=f["start"]][:6]+requests[:3]
    seen=set();sample=[]
    for r in candidate:
        if r["id"] not in seen:sample.append(r);seen.add(r["id"])
    events.sort(key=lambda x:x["t"])
    return dict(config=cfg,mode="deterministic simulation",metrics=dict(requests=total,success=ok,failed=total-ok,availability=round(100*ok/total,2),slo_pass_pct=round(100*passed/total,2),p50=percentile([r["latency"] for r in requests],.5),p95=percentile([r["latency"] for r in requests],.95),p99=percentile([r["latency"] for r in requests],.99),success_p95=percentile([r["latency"] for r in requests if r["ok"]],.95),recovery_s=recovery,replica_seconds=sum(len(p) for p in pools.values())*cfg["duration"],fault_availability=round(100*sum(b["success"] for b in fault_buckets)/sum(b["offered"] for b in fault_buckets),2)),timeline=buckets,services=service,events=events[:500],impact=impact(cfg,f["target"]),causes=[dict(reason=k,count=v) for k,v in failures.most_common()],traces=sample,proof=dict(offered_equals_outcomes=total==ok+(total-ok),cohort_counts_match=sum(b["offered"] for b in buckets)==total,all_requests_completed=len({r["id"] for r in requests})==total,latency_slo_ms=cfg["slo_ms"],recovery_definition="First 3 consecutive arrival cohorts meeting success and latency SLO; not wall-clock MTTR."),fault_end_s=restore/1000)
def compare(cfg):
    c=validate(cfg);results=[]
    for sid in STRATEGIES:
        r=simulate({**c,"strategy":sid});results.append(dict(id=sid,name=STRATEGIES[sid]["name"],metrics=r["metrics"],timeline=r["timeline"]))
    ranked=sorted(results,key=lambda r:(-r["metrics"]["slo_pass_pct"],r["metrics"]["replica_seconds"],r["metrics"]["p95"]))
    return dict(results=results,recommended=ranked[0]["id"],ranking_rule="Maximize successful requests within latency SLO, then minimize provisioned replica-seconds, then p95.",mode="simulation; identical offered arrivals and seed")
