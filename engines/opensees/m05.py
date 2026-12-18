"""M05: analytical reference and actual OpenSees linear static solver."""
import math
def analytical(model,case):
    L=model["length_m"]
    e=model["elements"][0]
    p,n=case["Fx"],case["Fy"]
    return dict(ux=p*L**3/(3*e["E"]*e["I"]),uy=n*L/(e["E"]*e["A"]),rz=-p*L**2/(2*e["E"]*e["I"]),rx=-p,ry=-n,rm=p*L)
def solve(model,case):
    import openseespy.opensees as ops
    ops.wipe()
    ops.model("basic","-ndm",2,"-ndf",3)
    for n in model["nodes"]:
        ops.node(n["tag"],n["x"],n["y"])
        ops.fix(n["tag"],*n["fix"])
    ops.geomTransf("Linear",1)
    for e in model["elements"]:
        ops.element("elasticBeamColumn",e["tag"],e["i"],e["j"],e["A"],e["E"],e["I"],1)
    ops.timeSeries("Linear",1)
    ops.pattern("Plain",1,1)
    ops.load(2,case["Fx"],case["Fy"],0)
    ops.constraints("Plain")
    ops.numberer("RCM")
    ops.system("BandGeneral")
    ops.algorithm("Linear")
    ops.integrator("LoadControl",1)
    ops.analysis("Static")
    if ops.analyze(1)!=0:
        raise RuntimeError("OpenSees failed")
    ops.reactions()
    u=ops.nodeDisp(2)
    r=ops.nodeReaction(1)
    actual=dict(zip(("ux","uy","rz","rx","ry","rm"),list(u)+list(r)))
    expected=analytical(model,case)
    for k in expected:
        if not math.isclose(actual[k],expected[k],rel_tol=1e-9,abs_tol=1e-9):
            raise AssertionError((k,actual[k],expected[k]))
    ops.wipe()
    return actual
