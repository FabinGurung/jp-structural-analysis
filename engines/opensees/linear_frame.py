"""Independent matrix-stiffness comparator for 2D prismatic elastic frames.
Nodal loads only; rigid joints, small displacement, no releases within elements.
The model is synthetic; no code capacity or construction approval.
"""
import math
import numpy as np

def frame(nodes,elements,loads,fix,props):
    import openseespy.opensees as ops
    n=len(nodes)
    tags=sorted(nodes)
    if tags!=list(range(1,n+1)):
        raise ValueError("node tags must be contiguous positive integers")
    K=np.zeros((3*n,3*n))
    F=np.zeros(3*n)
    for tag,val in loads.items():
        F[3*(tag-1):3*tag]=val
    A,E,I=props
    records=[]
    for et,i,j in elements:
        dx,dy=np.array(nodes[j])-np.array(nodes[i])
        L=math.hypot(dx,dy)
        if L<=0: raise ValueError("zero-length element")
        c,s=dx/L,dy/L
        T=np.array([[c,s,0,0,0,0],[-s,c,0,0,0,0],[0,0,1,0,0,0],[0,0,0,c,s,0],[0,0,0,-s,c,0],[0,0,0,0,0,1]])
        a=E*A/L
        b=12*E*I/L**3
        g=6*E*I/L**2
        d=4*E*I/L
        e=2*E*I/L
        k=np.array([[a,0,0,-a,0,0],[0,b,g,0,-b,g],[0,g,d,0,-g,e],[-a,0,0,a,0,0],[0,-b,-g,0,b,-g],[0,g,e,0,-g,d]])
        kg=T.T@k@T
        dofs=list(range(3*(i-1),3*i))+list(range(3*(j-1),3*j))
        K[np.ix_(dofs,dofs)]+=kg
        records.append((et,dofs,kg))
    fixed=[3*(tag-1)+q for tag,bits in fix.items() for q,v in enumerate(bits) if v]
    free=sorted(set(range(3*n))-set(fixed))
    U=np.zeros(3*n)
    U[free]=np.linalg.solve(K[np.ix_(free,free)],F[free])
    R=K@U-F
    ops.wipe()
    ops.model("basic","-ndm",2,"-ndf",3)
    for tag in tags:
        ops.node(tag,*nodes[tag])
        if tag in fix: ops.fix(tag,*fix[tag])
    ops.geomTransf("Linear",1)
    for et,i,j in elements: ops.element("elasticBeamColumn",et,i,j,A,E,I,1)
    ops.timeSeries("Linear",1)
    ops.pattern("Plain",1,1)
    for tag,load in loads.items(): ops.load(tag,*load)
    ops.constraints("Plain")
    ops.numberer("RCM")
    ops.system("BandGeneral")
    ops.algorithm("Linear")
    ops.integrator("LoadControl",1)
    ops.analysis("Static")
    if ops.analyze(1)!=0: raise RuntimeError("OpenSees frame solve failed")
    ops.reactions()
    Ou=np.array([ops.nodeDisp(tag) for tag in tags]).reshape(-1)
    Or=np.array([ops.nodeReaction(tag) for tag in tags]).reshape(-1)
    np.testing.assert_allclose(Ou,U,rtol=1e-8,atol=1e-10)
    np.testing.assert_allclose(Or,R,rtol=1e-8,atol=1e-8)
    actions=[]
    for et,dofs,kg in records:
        q=kg@U[dofs]
        oq=np.array(ops.eleForce(et))
        np.testing.assert_allclose(oq,q,rtol=1e-8,atol=1e-8)
        actions.append(dict(tag=et,global_end_actions=oq.tolist(),max_abs_error=float(np.max(np.abs(oq-q)))))
    checks=6*n+6*len(elements)
    ops.wipe()
    return dict(nodes=n,elements=len(elements),comparisons=checks,displacements=Ou.tolist(),reactions=Or.tolist(),actions=actions,max_displacement_error=float(np.max(np.abs(Ou-U))),max_reaction_error=float(np.max(np.abs(Or-R))))

def benchmarks(m):
    p=(m["section"]["A_m2"],m["material"]["E_kPa"],m["section"]["Iz_m4"])
    beam=frame({1:(0,0),2:(2,0),3:(4,0)},[(1,1,2),(2,2,3)],{2:(0,-10,0)},{1:(1,1,0),3:(0,1,0)},p)
    expected=-10*4**3/(48*p[1]*p[2])
    assert math.isclose(beam["displacements"][4],expected,rel_tol=1e-8,abs_tol=1e-10)
    assert math.isclose(beam["reactions"][1],5,rel_tol=1e-8)
    assert math.isclose(beam["reactions"][7],5,rel_tol=1e-8)
    beam.update(id="BEAM-SS-CENTRE",analytical_checks=3)
    portal=frame({1:(0,0),2:(0,3),3:(4,3),4:(4,0)},[(1,1,2),(2,2,3),(3,4,3)],{2:(5,-10,0),3:(0,-10,0)},{1:(1,1,1),4:(1,1,1)},p)
    r=portal["reactions"]
    assert math.isclose(r[0]+r[9],-5,abs_tol=1e-8)
    assert math.isclose(r[1]+r[10],20,abs_tol=1e-8)
    assert math.isclose(r[2]+r[11]+4*r[10],55,abs_tol=1e-8)
    portal.update(id="PORTAL-2D",analytical_checks=3)
    return [beam,portal]
