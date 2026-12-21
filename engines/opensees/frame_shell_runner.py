"""Engine B frame-shell research runner; exact signed handoff and axis regression."""
import argparse,csv,hashlib,json,math
from pathlib import Path
import frame_shell as fs
import model_source


def axes():
    import openseespy.opensees as ops
    b,h,L,E,P,nu=.3,.5,3.,25000000.,10.,.2
    A,J,Iy,Iz=fs._section(b,h)
    assert math.isclose(Iy,b*h**3/12)
    assert math.isclose(Iz,h*b**3/12)
    result=[]
    for dof,I in ((2,Iz),(3,Iy)):
        ops.wipe(); ops.model("basic","-ndm",3,"-ndf",6)
        ops.node(1,0,0,0); ops.node(2,L,0,0)
        ops.fix(1,1,1,1,1,1,1)
        ops.geomTransf("Linear",1,0,0,1)
        ops.element("elasticBeamColumn",1,1,2,A,E,E/(2*(1+nu)),J,Iy,Iz,1)
        ops.timeSeries("Linear",1); ops.pattern("Plain",1,1)
        f=[0.]*6; f[dof-1]=P; ops.load(2,*f)
        ops.constraints("Plain"); ops.numberer("RCM"); ops.system("BandGeneral")
        ops.algorithm("Linear"); ops.integrator("LoadControl",1); ops.analysis("Static")
        assert ops.analyze(1)==0
        actual=ops.nodeDisp(2,dof); expected=P*L**3/(3*E*I)
        assert math.isclose(actual,expected,rel_tol=1e-9,abs_tol=1e-11)
        ops.reactions(); assert math.isclose(ops.nodeReaction(1,dof),-P,abs_tol=1e-9)
        result.append(dict(dof=dof,actual_m=actual,reference_m=expected))
    ops.wipe(); return result


def handoff(data):
    rows=[]
    for mode,combos in data["signed_combinations"].items():
        for cid,combo in combos.items():
            for member,ends in combo["signed_member_end_actions"].items():
                for end,action in ends.items():
                    rows.append(dict(mode=mode,combination=cid,kind="COLUMN" if member.startswith("C:") else "BEAM",source_id=member,station=end,actions=action))
            for node,reaction in combo["signed_support_reactions"].items():
                rows.append(dict(mode=mode,combination=cid,kind="SUPPORT",source_id=node,station="BASE",actions=reaction))
            # Shell results at the same Gauss point, with signed concurrent components.
            raw=data["solutions"][mode]
            first=next(iter(combo["factors"]))
            for shell,points in raw[first]["shell_gauss_section_resultants"].items():
                for i,p in enumerate(points):
                    action={k:math.fsum(f*raw[c]["shell_gauss_section_resultants"][shell][i][k] for c,f in combo["factors"].items()) for k in p}
                    rows.append(dict(mode=mode,combination=cid,kind="SHELL",source_id=shell,station=f"GAUSS-{i+1}",actions=action))
    assert rows and len({(r["mode"],r["combination"],r["kind"],r["source_id"],r["station"]) for r in rows})==len(rows)
    assert all(math.isfinite(x) for r in rows for x in r["actions"].values())
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    s=model_source.load(args.model,args.output)
    u=json.loads(args.upstream.read_text())
    if u.get("solver_verified") is not True: raise ValueError("upstream M01-M05 not verified")
    m=u["M01"]["material"]
    for a,b in ((s["concrete"]["E_kN_m2"],m["E_kPa"]),(s["concrete"]["poisson"],m["nu"]),(s["concrete"]["unit_weight_kN_m3"],m["gamma_kN_m3"])):
        assert math.isclose(a,b,rel_tol=1e-12)
    tests=axes()
    data=fs.build(s)
    if s["classification"]=="SYNTHETIC_REFERENCE":
        # Exact independent source ledger for the registered two-storey 4x4 fixture.
        assert data["topology"]["floor_areas_m2"]=={"1":16.0,"2":15.0}
        assert data["topology"]["shell_count"]==31
        g=data["source_ledger"]["gravity_totals_kN"]
        assert math.isclose(g["SHELL_DL"],31*(.12*25+1.5),abs_tol=1e-8)
        assert math.isclose(g["FRAME_DL"],32*.3*(.45-.12)*25+8*3*.4*.4*25+(2.5*4-1)*.15*18,abs_tol=1e-8)
        assert math.isclose(g["LL"],62,abs_tol=1e-8)
    rows=handoff(data)
    data["axis_regressions"]=tests
    data["demand_handoff_count"]=len(rows)
    data["upstream_material_fingerprint"]=u["M01"]["fingerprint"]
    data["engineering_approval"]=False
    out=args.output; out.mkdir(parents=True,exist_ok=True)
    (out/"frame-shell-results.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    (out/"signed-demand-handoff.json").write_text(json.dumps(rows,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    with (out/"signed-demand-handoff.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["mode","combination","kind","source_id","station","component","signed_value"])
        for r in rows:
            for k,v in r["actions"].items(): w.writerow([r["mode"],r["combination"],r["kind"],r["source_id"],r["station"],k,v])
    summary=dict(case_id=s["case_id"],source_sha256=data["source_SHA256"],counts=next(iter(next(iter(data["solutions"].values())).values()))["counts"],cases=len(data["cases"])*len(data["modes"]),combinations=sum(len(x) for x in data["signed_combinations"].values()),handoff_records=len(rows),gravity=data["source_ledger"]["gravity_totals_kN"],max_equilibrium=max(x["max_equilibrium_residual"] for y in data["solutions"].values() for x in y.values()),axis_regressions=tests,engineering_approval=False)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    manifest={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir()) if f.is_file() and f.name!="manifest.json"}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()
