"""M06 nominal uniaxial strain compatibility, symmetric two-layer RC.
N compression positive; M is magnitude; SI kN,m,kPa. No code factors.
Concrete stress block alpha*fc over beta*c, steel elastic-perfectly plastic.
Explicit trial parameters, not a standard-compliant capacity model.
"""
import math


def section(c,b,h,cover,area,fc,fy,Es,alpha,beta,ecu):
    a=min(beta*c,h)
    C=alpha*fc*b*a
    N=C
    M=C*(h/2-a/2)
    for y in (cover,h-cover):
        eps=ecu*(1-y/c)
        fs=max(-fy,min(fy,Es*eps))
        F=area/2*(fs-(alpha*fc if y<=a else 0))
        N+=F
        M+=F*(h/2-y)
    return N,M


def capacity(P,p):
    b,h,cover,area,fc,fy,Es,alpha,beta,ecu=(p[k] for k in ("b","h","cover","area","fc","fy","Es","alpha","beta","ecu"))
    if not(0<cover<h/2 and 0<area<b*h and min(fc,fy,Es,ecu)>0 and 0<alpha<=1 and 0<beta<=1):
        raise ValueError("invalid RC section")
    def f(c): return section(c,b,h,cover,area,fc,fy,Es,alpha,beta,ecu)
    # Sample the curve and interpolate over the target axial force; retain the
    # lower moment at crossings. Reject outside the sampled range.
    cs=[h*10**(-5+10*i/4000) for i in range(4001)]
    vals=[f(c) for c in cs]
    hits=[]
    for (n0,m0),(n1,m1) in zip(vals,vals[1:]):
        if min(n0,n1)<=P<=max(n0,n1) and n1!=n0:
            hits.append(abs(m0+(m1-m0)*(P-n0)/(n1-n0)))
    return min(hits) if hits else None


def run(portal,p):
    out=[]
    for a in portal["actions"]:
        if a["tag"] not in (1,3): continue
        f=a["global_end_actions"]
        # Both columns are oriented base->roof, global Y positive up.
        for end,j,sign in (("base",0,1),("top",3,-1)):
            N=sign*f[j+1]
            M=abs(f[j+2])
            cap=capacity(N,p)
            out.append(dict(member=f"PORTAL-C{a['tag']}",end=end,N_kN=N,M_kNm=M,nominal_M_kNm=cap,ratio=M/cap if cap and cap>0 else None,status="SCREEN_ONLY" if cap and M<=cap else "REVIEW",engineering_release=False))
    assert len(out)==4
    assert all(x["N_kN"]>0 for x in out)
    # Pure axial limiting states: tension and compression.
    N0,_=section(p["h"]*1e-9,**p)
    N1,M1=section(p["h"]*1e8,**p)
    assert math.isclose(N0,-p["area"]*p["fy"],rel_tol=1e-6)
    assert abs(M1)<1e-4
    assert N1>0
    return dict(records=out,tests=5,open_checks=["biaxial interaction","slenderness","shear","confinement","ductility","detailing","code factors"])
