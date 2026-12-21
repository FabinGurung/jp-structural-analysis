"""M07 nominal singly reinforced section, link shear screen.
SI kN,m,kPa. Joint design is explicitly unresolved. No code acceptance.
"""
import math
def flexure(b,d,As,fc,fy,alpha,max_a_over_d):
    if min(b,d,As,fc,fy,alpha,max_a_over_d)<=0: raise ValueError("invalid flexure inputs")
    a=As*fy/(alpha*fc*b)
    return dict(a_m=a,nominal_M_kNm=As*fy*(d-a/2) if a<=max_a_over_d*d else None)
def screen(M,V,p):
    q=flexure(*(p[k] for k in ("b","d","As","fc","fy","alpha","max_a_over_d")))
    link=p["Av"]*p["fyv"]*p["d"]/p["spacing"]
    cap=q["nominal_M_kNm"]
    return dict(M_kNm=M,V_kN=V,nominal_M_kNm=cap,nominal_link_V_kN=link,flexure_ratio=M/cap if cap else None,link_ratio=V/link,status="SCREEN_ONLY" if cap and M<=cap and V<=link else "REVIEW")
def run(portal,p):
    a=next(x for x in portal["actions"] if x["tag"]==2)
    f=a["global_end_actions"]
    out=[dict(member="PORTAL-B2",end=end,**screen(abs(f[j+2]),abs(f[j+1]),p)) for end,j in (("i",0),("j",3))]
    q=flexure(.3,.45,.001,25000,500000,.85,.8)
    assert math.isclose(q["a_m"],.001*500000/(.85*25000*.3))
    assert math.isclose(q["nominal_M_kNm"],500*(.45-q["a_m"]/2))
    assert flexure(.3,.45,.02,25000,500000,.85,.8)["nominal_M_kNm"] is None
    assert len(out)==2
    return dict(records=out,tests=4,joint_status="OPEN: requires joint geometry, anchorage, bar forces, ductility and concurrent demands",engineering_release=False)
