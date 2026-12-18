"""Drive snapshot-driven M01-M05 synthetic benchmark runner."""
import json
import argparse
import hashlib
import math
from pathlib import Path
import m01,m02,m03,m04,m05,linear_frame
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--analytical-only",action="store_true")
    p.add_argument("--snapshot",type=Path,default=Path(__file__).with_name("trial_inputs.json"))
    args=p.parse_args()
    raw=args.snapshot.read_bytes()
    s=json.loads(raw)
    if s.get("schema")!="jp.opensees.trial-input.v2" or s.get("classification")!="SYNTHETIC_REFERENCE" or s.get("units")!="kN-m-s-kPa":
        raise ValueError("only the registered synthetic SI snapshot is supported")
    a=m01.run(**s["m01"])
    b=m02.run(a,**s["m02"])
    c=m03.run(b,**s["m03"])
    d=m04.run(a,b,c)
    actuals=dict(G_kPa=a["material"]["G_kPa"],A_m2=a["section"]["A_m2"],Iy_m4=a["section"]["Iy_m4"],Iz_m4=a["section"]["Iz_m4"],weight_kN_m=a["weight_kN_m"],selfweight_kN=b["selfweight_kN"],dead_kN=b["dead_kN"],seismic_kN=c["seismic_kN"],EA=d["elements"][0]["E"]*d["elements"][0]["A"],EI=d["elements"][0]["E"]*d["elements"][0]["I"])
    if set(actuals)!=set(s["expected"]):
        raise ValueError("incomplete Sheet reference snapshot")
    for k,v in actuals.items():
        assert math.isclose(v,s["expected"][k],rel_tol=1e-8,abs_tol=1e-10),(k,v,s["expected"][k])
    results=[]
    for case in d["loads"]:
        ref=m05.analytical(d,case)
        actual=None if args.analytical_only else m05.solve(d,case)
        assert abs(ref["rx"]+case["Fx"])<1e-10
        assert abs(ref["ry"]+case["Fy"])<1e-10
        assert abs(ref["rm"]-case["Fx"]*d["length_m"])<1e-10
        results.append(dict(id=case["id"],reference=ref,opensees=actual))
    extra=[] if args.analytical_only else linear_frame.benchmarks(a)
    print(json.dumps(dict(M01=a,M02=b,M03=c,M04=d,M05=results,frame_benchmarks=extra,snapshot_sha256=hashlib.sha256(raw).hexdigest(),sheet_checks_passed=len(actuals),solver_verified=not args.analytical_only,engineering_release=False),indent=2,allow_nan=False))
if __name__=="__main__":
    main()
