"""Engine B V000005: signed M05 -> member research diagnostics.
Synthetic only. No construction, detailing, code compliance, or quantity release.
All action values retained concurrently; no mixing extrema across combinations.
"""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import frame_shell as fs
from frame_shell_runner import handoff
import m06
from m07 import flexure, screen

KEYS = ("mode", "combination", "kind", "source_id", "station")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def key(row):
    return tuple(row[k] for k in KEYS)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def integrate_contact(coeff):
    """Integrate clipped plane over normalized base [-1,1]^2.
    Exact degree-two triangle quadrature: force, two moments and Jacobian.
    """
    a, b, c = coeff
    polygon = [(-1., -1.), (1., -1.), (1., 1.), (-1., 1.)]
    clipped = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        fp, fq = a+b*p[0]+c*p[1], a+b*q[0]+c*q[1]
        if fp >= 0:
            clipped.append(np.array(p))
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp-fq)
            clipped.append(np.array(p)+t*(np.array(q)-p))
    J = np.zeros((3, 3))
    area = 0.
    for i in range(1, len(clipped)-1):
        p, q, r = clipped[0], clipped[i], clipped[i+1]
        u, v = q-p, r-p
        A = abs(u[0]*v[1]-u[1]*v[0])/2
        area += A
        for x in ((4*p+q+r)/6, (p+4*q+r)/6, (p+q+4*r)/6):
            f = np.array([1., *x])
            J += A/3*np.outer(f, f)
    return J @ coeff, J, area


def biaxial_contact(P, Mx, My, B, L):
    """Rigid centered rectangular base, pressure max(0, a+b*x+c*y).
    x spans B, y spans L; Mx=integral(y*q), My=-integral(x*q).
    Excludes horizontal-force lever arms, settlement and structural strength.
    """
    require(all(math.isfinite(v) for v in (P,Mx,My,B,L)) and min(B,L)>0,
            "invalid footing input")
    if P <= 0:
        return dict(contact_status="NO_COMPRESSION", qmax_kPa=None)
    ex, ey = -My/P, Mx/P
    if abs(ex) >= B/2 or abs(ey) >= L/2:
        return dict(contact_status="RESULTANT_OUTSIDE_BASE", qmax_kPa=None)
    # normalized mean pressure = 1 and normalized force integral = 4.
    target = np.array([4.,4.*(2*ex/B),4.*(2*ey/L)])
    x = np.array([1.,3.*(2*ex/B),3.*(2*ey/L)])
    for iteration in range(100):
        z, J, area = integrate_contact(x)
        residual = float(np.linalg.norm(z-target, ord=np.inf))
        if residual <= 1e-10:
            break
        step = np.linalg.solve(J,target-z)
        norm = np.linalg.norm(z-target)
        for cut in range(40):
            trial = x+step*0.5**cut
            if np.linalg.norm(integrate_contact(trial)[0]-target)<norm:
                x=trial
                break
        else:
            raise ValueError("contact line search failed")
    else:
        raise ValueError("contact convergence failed")
    q0=P/(B*L)
    corners=[float(q0*max(0,x[0]+x[1]*u+x[2]*v)) for u in (-1,1) for v in (-1,1)]
    return dict(contact_status="FULL" if min(corners)>1e-9 else "PARTIAL_OR_EDGE",
                qmax_kPa=max(corners),qmin_kPa=min(corners),
                contact_fraction=min(1.,area/4),ex_m=ex,ey_m=ey,
                normalized_equilibrium_residual=residual,
                corner_pressures_kPa=corners)


def read_bundle(model_path, results_dir):
    spec=json.loads(model_path.read_text())
    require(spec["classification"]=="SYNTHETIC_REFERENCE","only synthetic source allowed")
    paths=results_dir
    manifest=json.loads((paths/"manifest.json").read_text())
    for f in ("frame-shell-results.json","signed-demand-handoff.json","signed-demand-handoff.csv","summary.json"):
        require(digest(paths/f)==manifest[f],"M05 manifestation mismatch: "+f)
    data=json.loads((paths/"frame-shell-results.json").read_text())
    rows=json.loads((paths/"signed-demand-handoff.json").read_text())
    require(data["classification"]=="SYNTHETIC_REFERENCE" and
            fs.digest(spec)==data["source_SHA256"],"model identity mismatch")
    require(data["engineering_approval"] is False,"unexpected approval state")
    expected=handoff(data)
    d={key(r):r["actions"] for r in rows}
    require(len(d)==len(rows)==len(expected),"duplicate or missing handoff key")
    require(d=={key(r):r["actions"] for r in expected},"signed handoff differs from M05")
    top=data["topology"]
    members={k:{v["key"] for v in top[k.lower()+"s"]} for k in ("COLUMN","BEAM")}
    members["SHELL"]={f"L{s['floor']}:CELL:{s['i']}:{s['j']}" for s in top["shell_cells"]}
    members["SUPPORT"]={fs.node_id(*s) for s in top["supports"]}
    stations={"COLUMN":("I","J"),"BEAM":("I","J"),"SHELL":tuple(f"GAUSS-{i}" for i in range(1,5)),"SUPPORT":("BASE",)}
    combos={c["id"] for c in spec["combinations"]}
    want={(mode,c,k,m,s) for mode in data["modes"] for c in combos
          for k, ids in members.items() for m in ids for s in stations[k]}
    require(set(d)==want,"topology/combination coverage mismatch")
    return spec, rows, data, manifest


def run(spec, rows, parameters):
    require(parameters["classification"]=="SYNTHETIC_REFERENCE","private input prohibited")
    col=spec["column"]; beam=spec["beam"]
    floors={f["level_index"]:f for f in spec["floors"]}
    out=[]
    for r in rows:
        a=r["actions"]; c=r["combination"]; kind=r["kind"]
        base={**r,"engineering_release":False}
        if kind=="COLUMN":
            p=dict(parameters["M06"],b=col["width_m"],h=col["depth_m"])
            # OpenSees localForce is resisting end action. I compression
            # positive; J compression negative. Retain the original signed row.
            N=a["N"]*(1 if r["station"]=="I" else -1)
            cy=m06.capacity(N,p)
            cz=m06.capacity(N,dict(p,b=p["h"],h=p["b"]))
            ry=abs(a["My"])/cy if cy and cy>0 else None
            rz=abs(a["Mz"])/cz if cz and cz>0 else None
            ind=ry+rz if ry is not None and rz is not None else None
            base.update(module="M06",N_compression_kN=N,width_m=p["b"],depth_m=p["h"],
                        nominal_My_kNm=cy,nominal_Mz_kNm=cz,axis_Y_ratio=ry,axis_Z_ratio=rz,
                        diagnostic_linear_sum=ind,nominal_screen="REVIEW" if ind is None or ind>1 else "WITHIN_DIAGNOSTIC",
                        open_checks=["true biaxial strain compatibility","bar layout","shear","slenderness","torsion","confinement","code factors"])
        elif kind=="BEAM":
            p=parameters["M07"]; cover=parameters["beam_effective_cover_m"]
            y=screen(abs(a["My"]),abs(a["Vz"]),dict(p,b=beam["width_m"],d=beam["depth_m"]-cover))
            z=screen(abs(a["Mz"]),abs(a["Vy"]),dict(p,b=beam["depth_m"],d=beam["width_m"]-cover))
            ind=(y["flexure_ratio"]+z["flexure_ratio"] if y["flexure_ratio"] is not None and z["flexure_ratio"] is not None else None)
            base.update(module="M07",strong_axis=y,weak_axis=z,
                        diagnostic_flexure_sum=ind,
                        nominal_screen="REVIEW" if ind is None or ind>1 or y["status"]=="REVIEW" or z["status"]=="REVIEW" else "WITHIN_DIAGNOSTIC",
                        open_checks=["axial-flexure interaction","torsion-shear interaction","joint","anchorage","span extrema","bar layout","code factors"])
        elif kind=="SHELL":
            level=int(r["source_id"].split(":")[0][1:])
            p=parameters["M08"]; h=floors[level]["thickness_m"]; d=h-parameters["slab_effective_cover_m"]
            cap=flexure(1.,d,p["As"],p["fc"],p["fy"],p["alpha"],p["max_a_over_d"])["nominal_M_kNm"]
            # Twist-added absolute moment sensitivity, not signed face-specific design.
            my=abs(a["m11"])+abs(a["m12"]); mz=abs(a["m22"])+abs(a["m12"])
            ratios=[my/cap,mz/cap] if cap else None
            base.update(module="M08",thickness_m=h,effective_depth_m=d,nominal_strip_M_kNm_per_m=cap,
                        twist_added_m11_kNm_per_m=my,twist_added_m22_kNm_per_m=mz,ratios=ratios,
                        nominal_screen="REVIEW" if ratios is None or max(ratios)>1 else "WITHIN_DIAGNOSTIC",
                        open_checks=["signed face design","membrane interaction","punching","transverse shear","mesh convergence","deflection","code factors"])
        elif kind=="SUPPORT":
            p=parameters["M09"]; W=p["B"]*p["L"]*p["h"]*p["gamma"]
            # Only service combination is compared to illustrative allowable pressure.
            # Factored support reactions retained, no unapproved footing weight factor.
            if c=="S_GRAV":
                q=biaxial_contact(a["Fz"]+W,a["Mx"],a["My"],p["B"],p["L"])
                ratio=q["qmax_kPa"]/p["q_allow"] if q["qmax_kPa"] is not None else None
                base.update(module="M09",footing_weight_kN=W,service_bearing_ratio=ratio,**q,
                            nominal_screen="REVIEW" if ratio is None or ratio>1 else "WITHIN_DIAGNOSTIC")
            else:
                base.update(module="M09",nominal_screen="FACTORED_REACTION_RETAINED_NO_BEARING_CHECK")
            base.update(open_checks=["soil data","foundation offset","sliding","settlement","uplift","strength","punching","code factors"])
        else:
            raise ValueError("unrecognized action kind")
        out.append(base)
    return out


def selftest():
    checks=0
    def close(a,b):
        nonlocal checks
        require(math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-8),(a,b))
        checks+=1
    q=biaxial_contact(120,0,0,2,3)
    close(q["qmax_kPa"],20);close(q["contact_fraction"],1)
    q=biaxial_contact(120,20,-10,2,3)
    close(q["qmax_kPa"],20+6*20/(2*3**2)+6*10/(3*2**2))
    q=biaxial_contact(120,0,60,2,3)
    close(q["contact_fraction"],.75);close(q["qmax_kPa"],2*120/(3*1.5))
    u=biaxial_contact(120,70,35,2,3);v=biaxial_contact(120,-70,-35,2,3)
    close(u["qmax_kPa"],v["qmax_kPa"]);close(u["contact_fraction"],v["contact_fraction"])
    close(u["normalized_equilibrium_residual"],0)
    require(biaxial_contact(120,0,120,2,3)["contact_status"]=="RESULTANT_OUTSIDE_BASE","outside")
    checks+=1
    require(biaxial_contact(0,0,0,2,3)["contact_status"]=="NO_COMPRESSION","uplift")
    checks+=1
    return checks


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--parameters",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    spec,rows,data,manifest=read_bundle(args.model,args.results)
    params=json.loads(args.parameters.read_text())
    report=run(spec,rows,params)
    require(len(report)==len(rows) and all(key(a)==key(b) and a["actions"]==b["actions"] for a,b in zip(report,rows)),"row loss")
    tests=selftest()
    summary=dict(version="V000005",classification="SYNTHETIC_REFERENCE",
                 upstream_model_sha256=data["source_SHA256"],upstream_handoff_sha256=manifest["signed-demand-handoff.json"],
                 parameter_sha256=digest(args.parameters),row_count=len(report),
                 module_counts=dict(Counter(r["module"] for r in report)),
                 screen_counts={m:dict(Counter(r["nominal_screen"] for r in report if r["module"]==m)) for m in ("M06","M07","M08","M09")},
                 M10_status="NOT_ADMITTED_NO_STAIR_GEOMETRY_OR_DOF_TRANSFER; existing standalone strip retained",
                 contact_benchmarks=tests,engineering_release=False,
                 model_feedback="NOT_RUN; no physical sizing accepted based on diagnostics")
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"signed-design-diagnostics.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    (args.output/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    (args.output/"manifest.json").write_text(json.dumps({f.name:digest(f) for f in args.output.iterdir() if f.is_file() and f.name!="manifest.json"},indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
