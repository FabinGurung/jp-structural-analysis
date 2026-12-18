"""M01-M05 synthetic benchmark runner. No engineering release."""
import json
import argparse
import m01,m02,m03,m04,m05
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--analytical-only",action="store_true")
    args=p.parse_args()
    a=m01.run()
    b=m02.run(a)
    c=m03.run(b)
    d=m04.run(a,b,c)
    results=[]
    for case in d["loads"]:
        ref=m05.analytical(d,case)
        actual=None if args.analytical_only else m05.solve(d,case)
        assert abs(ref["rx"]+case["Fx"])<1e-10
        assert abs(ref["ry"]+case["Fy"])<1e-10
        assert abs(ref["rm"]-case["Fx"]*d["length_m"])<1e-10
        results.append(dict(id=case["id"],reference=ref,opensees=actual))
    print(json.dumps(dict(M01=a,M02=b,M03=c,M04=d,M05=results,solver_verified=not args.analytical_only,engineering_release=False),indent=2))
if __name__=="__main__":
    main()
