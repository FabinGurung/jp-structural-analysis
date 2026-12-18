"""M03: illustrative lateral actions and combinations, not a code spectrum."""
from m01 import positive
def run(m02, wind=4.0, seismic_coefficient=0.1):
    w=positive(wind)
    c=positive(seismic_coefficient)
    d,l=m02["dead_kN"],m02["live_kN"]
    e=c*(d+0.5*l)
    return dict(schema="jp.opensees.m03.v1",wind_kN=w,seismic_kN=e,combinations=[dict(id="TRIAL-W",Fx=w,Fy=-(d+l)),dict(id="TRIAL-E",Fx=e,Fy=-(d+0.5*l)),dict(id="TRIAL-E-REV",Fx=-e,Fy=-(d+0.5*l))],classification="SYNTHETIC_REFERENCE")
