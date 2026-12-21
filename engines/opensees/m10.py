"""M10 inclined simply supported waist strip; gravity normal component.
Horizontal projected surface loads; waist own weight on sloped area.
Use M08 local transverse strip solver. Axial/support interaction not solved.
"""
import math
from m08 import strip,solve_strip
def run(m01,p):
    E=m01["material"]["E_kPa"]; gamma=m01["material"]["gamma_kN_m3"]
    L=math.hypot(p["run"],p["rise"]); c=p["run"]/L
    if not(0<c<=1 and p["rise"]>0): raise ValueError("invalid stair geometry")
    # Per sloped metre: projected finishes/live + actual waist/steps.
    g=(gamma*(p["h"]+p["step_equiv"])*p["b"]+p["finish"]*p["b"]*c)
    live=p["live"]*p["b"]*c
    qs=(g+live)*c; qu=(p["dead_factor"]*g+p["live_factor"]*live)*c
    x=strip(L,p["b"],p["h"],p["d"],p["As"],E,p["fc"],p["fy"],p["alpha"],qs,qu,p["ei_factor"],p["max_a_over_d"])
    x["solver"]=solve_strip(L,p["b"]*p["h"],E,x["I_effective_m4"],qs)
    x.update(cos_theta=c,vertical_service_weight_kN=(g+live)*L,normal_service_total_kN=qs*L)
    assert math.isclose(qs*L,(g+live)*p["run"])
    assert math.isclose(x["solver"]["reactions_kN"][0]+x["solver"]["reactions_kN"][1],qs*L)
    return dict(record=x,tests=6,open_checks=["axial action","landing continuity","support transfer","shear capacity","deflection limits","detailing","code combinations"],engineering_release=False)
