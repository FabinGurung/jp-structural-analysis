"""M08 one-way simply-supported strip; uniform load and independent OpenSees check.
Uniform load in local transverse direction, 1 m strip; no continuity/two-way action.
"""
import math
from m07 import flexure
def strip(L,b,h,d,As,E,fc,fy,alpha,q_service,q_trial,ei_factor,max_a_over_d):
    if min(L,b,h,d,As,E,fc,fy,alpha,q_service,q_trial,ei_factor)>0 and 0<d<h and ei_factor<=1: pass
    else: raise ValueError("invalid strip inputs")
    I=b*h**3/12*ei_factor
    M=q_trial*L**2/8
    V=q_trial*L/2
    delta=5*q_service*L**4/(384*E*I)
    cap=flexure(b,d,As,fc,fy,alpha,max_a_over_d)["nominal_M_kNm"]
    return dict(L_m=L,service_load_kN_m=q_service,trial_load_kN_m=q_trial,M_kNm=M,V_kN=V,deflection_m=delta,I_effective_m4=I,nominal_M_kNm=cap,ratio=M/cap if cap else None,status="SCREEN_ONLY" if cap and M<=cap else "REVIEW")
def solve_strip(L,A,E,I,q):
    import openseespy.opensees as ops
    ops.wipe()
    ops.model("basic","-ndm",2,"-ndf",3)
    for i,x in enumerate((0,L/2,L),1): ops.node(i,x,0)
    ops.fix(1,1,1,0); ops.fix(3,0,1,0)
    ops.geomTransf("Linear",1)
    for i in (1,2): ops.element("elasticBeamColumn",i,i,i+1,A,E,I,1)
    ops.timeSeries("Linear",1); ops.pattern("Plain",1,1)
    ops.eleLoad("-ele",1,2,"-type","-beamUniform",-q)
    ops.constraints("Plain"); ops.numberer("RCM"); ops.system("BandGeneral")
    ops.algorithm("Linear"); ops.integrator("LoadControl",1); ops.analysis("Static")
    if ops.analyze(1)!=0: raise RuntimeError("strip analysis failure")
    ops.reactions()
    uy=ops.nodeDisp(2,2); r1=ops.nodeReaction(1,2); r3=ops.nodeReaction(3,2)
    end=ops.eleForce(1)
    ref=-5*q*L**4/(384*E*I)
    for actual,expected in ((uy,ref),(r1,q*L/2),(r3,q*L/2),(abs(end[5]),q*L**2/8)):
        assert math.isclose(actual,expected,rel_tol=1e-8,abs_tol=1e-9),(actual,expected)
    ops.wipe()
    return dict(uy_m=uy,reactions_kN=[r1,r3],midspan_M_kNm=abs(end[5]),comparisons=4)
def run(m01,p):
    E=m01["material"]["E_kPa"]; gamma=m01["material"]["gamma_kN_m3"]
    g=gamma*p["h"]*p["b"]+p["finish"]*p["b"]
    q=g+p["live"]*p["b"]
    u=p["dead_factor"]*g+p["live_factor"]*p["live"]*p["b"]
    x=strip(p["L"],p["b"],p["h"],p["d"],p["As"],E,p["fc"],p["fy"],p["alpha"],q,u,p["ei_factor"],p["max_a_over_d"])
    x["solver"]=solve_strip(p["L"],p["b"]*p["h"],E,x["I_effective_m4"],q)
    return dict(record=x,tests=4,open_checks=["two-way action","continuity","punching","shear capacity","long-term deflection","crack control","detailing","code combinations"],engineering_release=False)
