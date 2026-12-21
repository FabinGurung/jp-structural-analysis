"""M01-M10 research chain, consumes fresh V2 OpenSees results and explicit Drive inputs.
No release and no automatic redesign of structural sections.
"""
import argparse,json,hashlib
from pathlib import Path
import m06,m07,m08,m09,m10
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--inputs",type=Path,default=Path(__file__).with_name("design_inputs.json"))
    args=p.parse_args()
    raw=args.upstream.read_bytes(); cfg=args.inputs.read_bytes()
    u=json.loads(raw); s=json.loads(cfg)
    if u.get("solver_verified") is not True or u.get("engineering_release") is not False: raise ValueError("unverified upstream")
    if s.get("schema")!="jp.opensees.design-trial.v1" or s.get("classification")!="SYNTHETIC_REFERENCE": raise ValueError("unsupported input")
    portal=next(x for x in u["frame_benchmarks"] if x["id"]=="PORTAL-2D")
    a=u["M01"]
    r=dict(M06=m06.run(portal,s["M06"]),M07=m07.run(portal,s["M07"]),M08=m08.run(a,s["M08"]),M09=m09.run(portal,s["M09"]),M10=m10.run(a,s["M10"]))
    print(json.dumps(dict(schema="jp.opensees.m01-m10.research.v1",upstream_sha256=hashlib.sha256(raw).hexdigest(),design_input_sha256=hashlib.sha256(cfg).hexdigest(),upstream=u,**r,tests=sum(x["tests"] for x in r.values()),engineering_release=False),indent=2,allow_nan=False))
if __name__=="__main__": main()
