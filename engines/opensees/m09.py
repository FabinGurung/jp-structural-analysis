"""M09 rectangular footing: uniaxial compression-only soil contact.
Service reactions plus explicit trial footing weight. No soil or strength approval.
"""
import math
def contact(P,M,B,L):
    if min(P,B,L)<=0: raise ValueError("nonpositive P or dimensions")
    e=M/P
    a=abs(e)
    if a>=B/2: return dict(status="OUTSIDE_BASE",qmax=None,qmin=None,contact_fraction=0,e_m=e)
    if a<=B/6:
        q=P/(B*L); dq=6*abs(M)/(L*B**2)
        return dict(status="FULL",qmax=q+dq,qmin=q-dq,contact_fraction=1,e_m=e)
    c=3*(B/2-a)
    return dict(status="PARTIAL",qmax=2*P/(L*c),qmin=0,contact_fraction=c/B,e_m=e)
def run(portal,p):
    rows=[]
    for node,j in ((1,0),(4,9)):
        r=portal["reactions"]
        W=p["B"]*p["L"]*p["h"]*p["gamma"]
        P=r[j+1]+W
        M=r[j+2]
        q=contact(P,M,p["B"],p["L"])
        rows.append(dict(support=f"PORTAL-N{node}",P_kN=P,M_kNm=M,footing_weight_kN=W,**q,bearing_ratio=q["qmax"]/p["q_allow"] if q["qmax"] is not None else None,engineering_release=False))
    assert math.isclose(contact(120,0,2,3)["qmax"],20)
    assert math.isclose(contact(120,40,2,3)["qmin"],0,abs_tol=1e-9)
    q=contact(120,60,2,3)
    assert math.isclose(q["qmax"]*q["contact_fraction"]*2*3/2,120)
    assert math.isclose(q["contact_fraction"],.75)
    assert contact(120,120,2,3)["status"]=="OUTSIDE_BASE"
    return dict(records=rows,tests=5,open_checks=["biaxial pressure","settlement","sliding","overturning","flexure","one-way shear","punching","geotechnical approval"],engineering_release=False)
