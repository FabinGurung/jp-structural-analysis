"""M01 V000002: input-driven synthetic elastic materials and gross sections."""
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
    J=a*c**3*(1/3-0.21*c/a*(1-c**4/(12*a**4)))
    return dict(A_m2=b*h,Iy_m4=h*b**3/12,Iz_m4=b*h**3/12,J_m4=J)

def circular(d):
    d=positive(d)
    I=math.pi*d**4/64
    return dict(A_m2=math.pi*d**2/4,Iy_m4=I,Iz_m4=I,J_m4=2*I)

def selftest():
    m=material(25000000,0.2,25)
    s=rectangle(0.3,0.5)
    checks=[math.isclose(m["G_kPa"],10416666.666666666),math.isclose(s["A_m2"],0.15),
            math.isclose(s["Iy_m4"],0.001125),math.isclose(s["Iz_m4"],0.003125),
            math.isclose(rectangle(0.5,0.3)["J_m4"],s["J_m4"]),
            math.isclose(circular(0.4)["A_m2"],math.pi*0.04),
            math.isclose(circular(0.4)["J_m4"],2*circular(0.4)["Iy_m4"]),
            math.isclose(material(200000000,0.3,78.5)["G_kPa"],200000000/2.6)]
    for bad in (0,-1,float("nan"),True):
        try: rectangle(bad,0.5)
        except ValueError: checks.append(True)
        else: raise AssertionError("invalid dimension accepted")
    for bad in (-1,0.5,True,float("inf")):
        try: material(25000000,bad,25)
        except ValueError: checks.append(True)
        else: raise AssertionError("invalid Poisson ratio accepted")
    assert all(checks)
    return len(checks)

def run(E=25000000,nu=0.2,gamma=25,b=0.3,h=0.5):
    tests=selftest()
    m=material(E,nu,gamma)
    s=rectangle(b,h)
    out=dict(schema="jp.opensees.m01.v2",classification="SYNTHETIC_REFERENCE",material_id="MAT-TRIAL-001",section_id="SEC-TRIAL-001",material=m,section=s,weight_kN_m=m["gamma_kN_m3"]*s["A_m2"],unit_tests_passed=tests,engineering_release=False)
    out["fingerprint"]=hashlib.sha256(json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return out

if __name__=="__main__":
    print(json.dumps(run(),indent=2))
