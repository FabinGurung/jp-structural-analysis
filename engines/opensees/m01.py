"""M01 V000001: synthetic elastic material and rectangular section research."""
import math
import json
import hashlib

def positive(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<=0:
        raise ValueError("positive finite number required")
    return float(x)

def material(E,nu,gamma):
    E,gamma=positive(E),positive(gamma)
    if isinstance(nu,bool) or not isinstance(nu,(int,float)) or not math.isfinite(nu) or not -1<nu<0.5:
        raise ValueError("invalid Poisson ratio")
    return dict(E_kPa=E,nu=nu,G_kPa=E/(2*(1+nu)),gamma_kN_m3=gamma,rho_t_m3=gamma/9.80665)

def rectangle(b,h):
    b,h=positive(b),positive(h)
    a,c=max(b,h),min(b,h)
    # Saint-Venant torsion approximation, not polar moment.
    J=a*c**3*(1/3-0.21*c/a*(1-c**4/(12*a**4)))
    return dict(A_m2=b*h,Iy_m4=h*b**3/12,Iz_m4=b*h**3/12,J_m4=J)

def run():
    m=material(25000000,0.2,25)
    s=rectangle(0.3,0.5)
    assert math.isclose(m["G_kPa"],10416666.666666666)
    assert math.isclose(s["A_m2"],0.15)
    assert math.isclose(s["Iy_m4"],0.001125)
    assert math.isclose(s["Iz_m4"],0.003125)
    assert math.isclose(rectangle(0.5,0.3)["J_m4"],s["J_m4"])
    for bad in (0,-1,float("nan"),True):
        try: rectangle(bad,0.5)
        except ValueError: pass
        else: raise AssertionError("invalid dimension accepted")
    out=dict(schema="jp.opensees.m01.v1",classification="SYNTHETIC_REFERENCE",material_id="MAT-TRIAL-001",section_id="SEC-TRIAL-001",material=m,section=s,weight_kN_m=m["gamma_kN_m3"]*s["A_m2"],engineering_release=False)
    out["fingerprint"]=hashlib.sha256(json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return out

if __name__=="__main__":
    print(json.dumps(run(),indent=2))
