"""M02: synthetic gravity inventory; kN, m."""
from m01 import positive
def run(m01, length=3.0, extra_dead=10.0, live=5.0):
    L=positive(length)
    d=positive(extra_dead)
    q=positive(live)
    selfweight=m01["weight_kN_m"]*L
    return dict(schema="jp.opensees.m02.v1",length_m=L,selfweight_kN=selfweight,dead_kN=selfweight+d,live_kN=q,upstream=m01["fingerprint"],classification="SYNTHETIC_REFERENCE",gravity_model="lumped axial tip load; not distributed selfweight")
