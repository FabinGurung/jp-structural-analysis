"""M04: fixed-base 2D elastic cantilever; stable tags."""
def run(m01,m02,m03):
    if m02["upstream"]!=m01["fingerprint"]:
        raise ValueError("stale M01 snapshot")
    L=m02["length_m"]
    return dict(schema="jp.opensees.m04.v1",nodes=[dict(id="N-BASE",tag=1,x=0,y=0,fix=[1,1,1]),dict(id="N-TIP",tag=2,x=0,y=L,fix=[0,0,0])],elements=[dict(id="E-COL-001",tag=1,i=1,j=2,A=m01["section"]["A_m2"],E=m01["material"]["E_kPa"],I=m01["section"]["Iz_m4"])],loads=m03["combinations"],length_m=L,classification="SYNTHETIC_REFERENCE")
