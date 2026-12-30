import unittest,tempfile,sqlite3,json
from copy import deepcopy
from backend.engine import *
from backend.server import Workspace
from backend.live import run_live

class EngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=deepcopy(DEFAULT);cls.r=simulate(cls.cfg);cls.comparison=compare(cls.cfg)
    def test_deterministic(self):self.assertEqual(self.r,simulate(self.cfg))
    def test_conservation(self):
        r=self.r;m=r["metrics"]
        self.assertEqual(m["requests"],m["success"]+m["failed"])
        self.assertEqual(m["requests"],self.cfg["rate"]*self.cfg["duration"])
        self.assertEqual(sum(b["offered"] for b in r["timeline"]),m["requests"])
        self.assertTrue(all(v for v in r["proof"].values() if isinstance(v,bool)))
    def test_impact(self):
        self.assertEqual({i["id"] for i in self.r["impact"]},{"gateway","orders","payment"})
        self.assertEqual(next(i["hops"] for i in self.r["impact"] if i["id"]=="gateway"),2)
    def test_compare_same_workload(self):
        x=self.comparison["results"]
        self.assertEqual(len(x),4)
        self.assertEqual(len(set(r["metrics"]["requests"] for r in x)),1)
        self.assertEqual(len(set(tuple(b["offered"] for b in r["timeline"]) for r in x)),1)
    def test_failover(self):
        m={x["id"]:x["metrics"] for x in self.comparison["results"]}
        self.assertGreater(m["failover"]["availability"],m["baseline"]["availability"])
        self.assertGreater(m["failover"]["replica_seconds"],m["baseline"]["replica_seconds"])
    def test_recovery_ranking(self):
        x=self.comparison["results"]
        best=min(x,key=lambda r:(-r["metrics"]["slo_pass_pct"],r["metrics"]["replica_seconds"],r["metrics"]["p95"]))
        self.assertEqual(best["id"],self.comparison["recommended"])
    def test_restart(self):
        self.assertEqual(self.r["fault_end_s"],self.cfg["fault"]["start"]+self.cfg["restart_delay"])
        self.assertTrue(any(x["label"]=="Restart completed" for x in self.r["events"]))
    def test_all_injections(self):
        for kind in FAULTS:
            r=simulate({**self.cfg,"rate":5,"strategy":"baseline","fault":{**self.cfg["fault"],"kind":kind}})
            self.assertEqual(r["metrics"]["requests"],300)
            self.assertGreaterEqual(r["metrics"]["p95"],0)
            self.assertEqual(r["config"]["fault"]["kind"],kind)
    def test_cycle_rejected(self):
        c=deepcopy(DEFAULT);c["nodes"][-1]["deps"]=["gateway"]
        with self.assertRaises(ValueError):validate(c)
    def test_disconnected_rejected(self):
        c=deepcopy(DEFAULT);c["nodes"].append(dict(id="orphan",name="Orphan",deps=[]))
        with self.assertRaises(ValueError):validate(c)
    def test_invalid_dependency(self):
        c=deepcopy(DEFAULT);c["nodes"][0]["deps"]=["missing"]
        with self.assertRaises(ValueError):validate(c)
    def test_duplicate(self):
        c=deepcopy(DEFAULT);c["nodes"][1]["id"]="gateway"
        with self.assertRaises(ValueError):validate(c)
    def test_bounds(self):
        for invalid in (0,1000,float("nan"),True):
            with self.assertRaises(ValueError):validate({**DEFAULT,"rate":invalid})
    def test_fault_window(self):
        with self.assertRaises(ValueError):validate({**DEFAULT,"fault":{**DEFAULT["fault"],"duration":99}})
    def test_percentile(self):
        self.assertEqual(percentile([2,1,7,4],.95),7);self.assertIsNone(percentile([],.95))
    def test_single_replica_fault(self):
        c=deepcopy(DEFAULT)
        for n in c["nodes"]:n["replicas"]=1
        r=simulate({**c,"strategy":"failover"})
        self.assertGreater(r["metrics"]["failed"],0)
    def test_trace_accounting(self):
        for x in self.r["traces"]:
            self.assertGreaterEqual(x["latency"],0)
            self.assertTrue(x["steps"])
            self.assertEqual(x["ok"],not bool(x["reason"]))
    def test_json_serializable(self):json.dumps(self.r,allow_nan=False)
    def test_custom_graph(self):
        c=deepcopy(DEFAULT);c["nodes"].append(dict(id="audit",name="Audit",kind="service",replicas=1,latency=8,deps=[]));c["nodes"][0]["deps"].append("audit")
        r=simulate(c);self.assertGreater(next(x["calls"] for x in r["services"] if x["id"]=="audit"),0)
    def test_latency_slo(self):
        c={**DEFAULT,"slo_ms":50};r=simulate(c)
        self.assertLessEqual(r["metrics"]["slo_pass_pct"],r["metrics"]["availability"])
class ApiTest(unittest.TestCase):
    def test_archive_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Workspace(tmp);r=w.dispatch("POST","/api/archive",{"name":"test","config":DEFAULT})
            w=Workspace(tmp);self.assertEqual(w.dispatch("GET","/api/archive/"+r["id"])["result"],r["result"])
            w.dispatch("DELETE","/api/archive/"+r["id"]);self.assertEqual(w.dispatch("GET","/api/archive"),[])
    def test_connection_closes(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Workspace(tmp)
            with w.connect() as c:self.assertEqual(c.execute("SELECT 1").fetchone()[0],1)
            with self.assertRaises(sqlite3.ProgrammingError):c.execute("SELECT 1")
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Workspace(tmp)
            with self.assertRaises(RuntimeError):
                with w.connect() as c:
                    c.execute("INSERT INTO experiments VALUES(?,?,?,?)",("x","x",0,"{}"));raise RuntimeError("rollback")
            self.assertEqual(w.dispatch("GET","/api/archive"),[])
    def test_validation_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Workspace(tmp).dispatch("POST","/api/validate",{"config":DEFAULT})["config"],validate(DEFAULT))
    def test_live_proof(self):
        r=run_live();self.assertTrue(r["passed"]);self.assertTrue(r["workers_cleaned"]);self.assertEqual([x["ok"] for x in r["events"]],[True,True,False,True,True,True])
if __name__=="__main__":unittest.main()
