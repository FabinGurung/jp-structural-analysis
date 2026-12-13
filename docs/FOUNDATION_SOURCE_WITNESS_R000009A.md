# Foundation calculation source witness — R000009-A

Non-authoritative text mirror of three generic synthetic-study kernels from the owner programming Google Doc. The native Google Doc and native owner Sheets remain authoritative. This file is not served by Pages; the publication workflow does not execute these kernels. The kernels have external dependencies and do not constitute a complete solver package or engineering approval. The R000009-A JavaScript diagnostic has not been integrated into the Python engine. No project records, private Drive identifiers, or source input datasets are included.

## sar_contact.py

```python
"""SAR-F02 R000007: rigid rectangular pad on uniform compression-only Winkler contact.
Research model, not soil bearing/settlement design. SI kN,m,kPa. No sliding,
soil stiffness calibration, torsion, uplift anchors, punching capacity or approval.
Pressure = max(0, affine field). Integrate actual compressed polygon, subtract
factored uniform footing weight over ALL plan area for structural net demand.
"""
import math,json,sys
import numpy as np
from scipy.optimize import least_squares
from sar_reference_extension import section_flexure

def clip(poly,c):
    if not poly:return []
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        fa=c[0]+c[1]*a[0]+c[2]*a[1];fb=c[0]+c[1]*b[0]+c[2]*b[1]
        if fa>=0:out.append(a)
        if (fa<0<fb) or (fb<0<fa):out.append(tuple(np.asarray(a)+(np.asarray(b)-a)*(fa/(fa-fb))))
    return out

def polygon_moments(poly):
    # Independent exact triangle integration for degree <=2; normalized x,y.
    H=np.zeros((3,3))
    for i in range(1,len(poly)-1):
        a,b,c=map(np.asarray,(poly[0],poly[i],poly[i+1]));u=b-a;v=c-a
        A=abs(u[0]*v[1]-u[1]*v[0])/2
        for p in ((4*a+b+c)/6,(a+4*b+c)/6,(a+b+4*c)/6):
            z=np.r_[1,p];H+=A/3*np.outer(z,z)
    return H

def box(rect):
    a,b,c,d=rect
    return [(a,b),(c,b),(c,d),(a,d)] if c>a and d>b else []

def contact(N,Mx,My,rect):
    a,b,c,d=rect;w=c-a;l=d-b;A=w*l
    if not all(map(math.isfinite,[N,Mx,My,a,b,c,d])) or min(w,l,N)<=0:raise ValueError('invalid compression resultant or rectangle')
    target=np.array([1.,-2*My/(N*w),2*Mx/(N*l)])
    if max(abs(target[1:]))>=1:raise ValueError('resultant outside open footprint')
    whole=box((-1,-1,1,1));initial=target*np.array([1,3,3])
    def H(c):return polygon_moments(clip(whole,c))/4
    def residual(c):return H(c)@c-target
    sol=least_squares(residual,initial,jac=H,xtol=1e-13,ftol=1e-13,gtol=1e-13,max_nfev=500)
    err=float(max(abs(residual(sol.x))))
    if err>1e-9:raise ArithmeticError(f'contact equilibrium not solved {err}')
    poly=clip(whole,sol.x);q=sol.x*N/A;area=polygon_moments(poly)[0,0]/4
    # Independent shoelace polygon moment formula, compared against quadrature.
    P=np.asarray(poly);Q=np.roll(P,-1,axis=0);cross=P[:,0]*Q[:,1]-Q[:,0]*P[:,1]
    x,y=P.T;X,Y=Q.T
    m0=sum(cross)/2;mx=sum((x+X)*cross)/6;my=sum((y+Y)*cross)/6
    xx=sum((x*x+x*X+X*X)*cross)/12;yy=sum((y*y+y*Y+Y*Y)*cross)/12;xy=sum((2*x*y+x*Y+X*y+2*X*Y)*cross)/24
    G=np.array([[m0,mx,my],[mx,xx,xy],[my,xy,yy]])/4
    independent=float(max(abs(G@sol.x-target)))
    if independent>1e-9:raise ArithmeticError('independent equilibrium failed')
    return dict(coeff_kPa=q.tolist(),contact_fraction=float(area),qmax_kPa=float(max(q[0]+q[1]*x+q[2]*y for x,y in whole)),qmin_kPa=float(max(0,min(q[0]+q[1]*x+q[2]*y for x,y in whole))),normalized_residual=err,independent_residual=independent,polygon_xy_m=[[(a+c)/2+x*w/2,(b+d)/2+y*l/2] for x,y in poly])

def net_wrench(sub,rect,q,weight):
    a,b,c,d=rect;w=c-a;l=d-b;xc=(a+c)/2;yc=(b+d)/2
    x0,y0,x1,y1=sub
    x0=max(x0,a);x1=min(x1,c);y0=max(y0,b);y1=min(y1,d)
    if x1<=x0 or y1<=y0:return np.zeros(3)
    P=box((2*(x0-xc)/w,2*(y0-yc)/l,2*(x1-xc)/w,2*(y1-yc)/l))
    # Physical force and first moments about pad centre (kN,kNm,kNm).
    v=(polygon_moments(clip(P,q))@q-polygon_moments(P)@np.array([weight,0,0]))*w*l/4
    return v*np.array([1,w/2,l/2])

def actions(r,rect,h,rho_factored,cw,ch,dx,dy,fc,fy):
    case,node,x,y,z,Rx,Ry,N,Mx,My,Mz=r
    a,b,c,d=rect;w=c-a;l=d-b;xc=(a+c)/2;yc=(b+d)/2;weight=rho_factored*h
    if min(h,cw,ch,dx,dy,fc,fy,weight)<=0 or max(dx,dy)>=h or not(a<=x-cw/2<x+cw/2<=c and b<=y-ch/2<y+ch/2<=d):raise ValueError('invalid section')
    mx=Mx-h*Ry+(y-yc)*N;my=My+h*Rx-(x-xc)*N
    p=contact(N+weight*w*l,mx,my,rect);q=p['coeff_kPa']
    v=net_wrench(rect,rect,q,weight);res=float(max(abs(v-np.array([N,-my,mx])))/max(1,abs(N),abs(mx),abs(my)))
    assert res<1e-8
    sides=[]
    for axis,sign,face,dep in [(0,-1,x-cw/2,dx),(0,1,x+cw/2,dx),(1,-1,y-ch/2,dy),(1,1,y+ch/2,dy)]:
        def region(t):
            return ((a,b,t,d) if sign<0 else (t,b,c,d)) if axis==0 else ((a,b,c,t) if sign<0 else (a,t,c,d))
        v=net_wrench(region(face),rect,q,weight);M=sign*(v[axis+1]+v[0]*((xc,yc)[axis]-face));V=net_wrench(region(face+sign*dep),rect,q,weight)[0];breadth=(l,w)[axis]*1000
        f=section_flexure(abs(M),breadth,dep*1000,fc,fy)
        sides.append(dict(axis='XY'[axis],side='minus' if sign<0 else 'plus',moment_kNm=float(M),shear_kN=float(V),shear_MPa=float(abs(V)*1000/(breadth*dep*1000)),tension_face='bottom' if M>=0 else 'top',**f))
    return dict(**p,net_equilibrium_residual=res,sides=sides,release=False)

def bench():
    rect=(-1,-1,1,1);a=contact(400,0,0,rect);b=contact(400,0,-200,rect);c=contact(400,0,200,rect);d=contact(400,200,0,rect)
    # e=B/4, compression width 3(B/2-e)=1.5 m; triangular pressure.
    t=actions(['ULS',0,0,0,0,0,0,400,0,0,0],rect,.5,37.5,.4,.4,.4,.388,25,500)
    z=contact(400,160,-180,rect);checks={'uniform':abs(a['qmax_kPa']-100)<1e-9 and abs(a['contact_fraction']-1)<1e-9,'uniaxial_area':abs(b['contact_fraction']-.75)<1e-10,'uniaxial_peak':abs(b['qmax_kPa']-800/3)<1e-8,'reflection':abs(c['qmax_kPa']-b['qmax_kPa'])<1e-9,'axis_swap':abs(d['qmax_kPa']-b['qmax_kPa'])<1e-9,'biaxial_independent':z['independent_residual']<1e-9,'net_uniform_moment':abs(t['sides'][0]['moment_kNm']-64)<1e-9,'net_uniform_shear':abs(t['sides'][0]['shear_kN']-80)<1e-9,'zero_tension':min(b['qmin_kPa'],c['qmin_kPa'],d['qmin_kPa'])==0}
    try:contact(400,0,400,rect);checks['outside_rejected']=False
    except ValueError:checks['outside_rejected']=True
    assert all(checks.values()),checks;return checks

```

## sar_footing_steel.py

```python
"""SAR R000008 trial rectangular footing strip design, IS456:2000 reference only.
Fixed 12 mm straight bars, 50 mm cover, two touching orthogonal layers per face.
Full-width and bandwise actions from R000007 pressure; no anchorage approval.
All four mats receive conservative 0.12% gross steel per band, including top.
No BBS, punching, soil approval, local plate redistribution or construction release.
"""
import math, json, pathlib, collections
import numpy as np
from openpyxl import load_workbook
from sar_contact import net_wrench
from sar_reference_extension import section_flexure
P=[.15,.25,.5,.75,1,1.25,1.5,1.75,2,2.25,2.5,2.75,3]
T={20:[.28,.36,.48,.56,.62,.67,.72,.75,.79,.81,.82,.82,.82],25:[.29,.36,.49,.57,.64,.70,.74,.78,.82,.85,.88,.90,.92],30:[.29,.37,.50,.59,.66,.71,.76,.80,.84,.88,.91,.94,.96]}
DIA=12.; COVER=50.; A=math.pi*DIA**2/4; CLEAR=25.
def tau(fc,p):
    if fc not in T or p<0:raise ValueError('unsupported grade or steel ratio')
    return float(np.interp(p,P,T[fc]))
def bands(rect,axis):
    a,b,c,d=rect;run=(c-a,d-b)[axis];lo,hi=((b,d),(a,c))[axis];width=hi-lo
    if width<=run+1e-9:return [('whole',lo,hi,1.)]
    mid=(lo+hi)/2;f=2/(width/run+1)
    return [('outer-',lo,mid-run/2,(1-f)/2),('central',mid-run/2,mid+run/2,f),('outer+',mid+run/2,hi,(1-f)/2)]
def demands(rect,axis,side,face,depth,band,q,weight):
    a,b,c,d=rect;_,lo,hi,_=band;sign=-1 if side=='minus' else 1
    def region(t):
        if axis==0:return (a,lo,min(c,t),hi) if sign<0 else (max(a,t),lo,c,hi)
        return (lo,b,hi,min(d,t)) if sign<0 else (lo,max(b,t),hi,d)
    v=net_wrench(region(face),rect,q,weight);center=((a+c)/2,(b+d)/2)[axis]
    m=sign*(v[axis+1]+v[0]*(center-face));cut=face+sign*depth
    v2=net_wrench(region(cut),rect,q,weight)[0]
    return float(m),float(v2)
def table(path,tab):
    w=load_workbook(path,read_only=True,data_only=True)
    try:return [list(r) for r in w[tab].values if any(v is not None for v in r)]
    finally:w.close()
def capacity(As,b,d,fc,fy):
    x=.87*fy*As/(.36*fc*b);lim={415:.48,500:.46}[fy]*d
    return .87*fy*As*(d-.42*x)/1e6 if x<=lim else None

def run(folder, shear_size=True):
    paths={i:next(folder.glob(f'JP Structural — M{i:02d} — *.xlsx')) for i in [1,3,5,9]}
    mat={r[0]:r for r in table(paths[1],'R000005 benchmark inputs')[1:]}; combos={r[0]:json.loads(r[2]) for r in table(paths[3],'R000005 benchmark inputs')[1:]};cfg={r[0]:json.loads(r[1]) for r in table(paths[9],'R000005 foundation inputs')[1:]};react={(r[0],r[1],r[2]):r for r in table(paths[5],'R000005 support reactions')[1:]}
    cases=table(paths[9],'R000007 contact cases')[1:]; prior={(r[0],r[1],r[3],r[4],r[5]):r for r in table(paths[9],'R000007 face demands')[1:]};groups=collections.defaultdict(list)
    for r in cases:groups[r[0],r[1]].append(r)
    layouts=[]; checks=[]; summary=[]; delta=0; failures=0; continuation_count=0; distribution=[]
    for (scenario,pad),rows in groups.items():
        f=scenario.rsplit('_',1)[0]; fc,fy=mat[f][4:6];c=cfg[scenario];h=rows[0][8]*1000;rect=rows[0][4:8];cw,ch=c['column_m'];g={};status=True;governing=0
        assert fc in T and fy in (415,500) and h<=1000 and h>=4*DIA+2*COVER+CLEAR
        for axis in range(2):
            ax='XY'[axis];bs=bands(rect,axis);d=h-COVER-DIA/2-axis*DIA; width=(rect[3]-rect[1],rect[2]-rect[0])[axis]*1000
            vals={};full={};
            for r in rows:
                case,node=r[3],r[2]; rr=react[f,case,node]; x,y=rr[3:5]; weight=c['concrete_weight_kN_m3']*combos[f][case][0]*h/1000
                for side,sgn in [('minus',-1),('plus',1)]:
                    face=(x,y)[axis]+sgn*(cw,ch)[axis]/2
                    mvs=[demands(rect,axis,side,face,d/1000,b,r[13:16],weight) for b in bs]
                    pr=prior[scenario,pad,case,ax,side];diff=max(abs(sum(m for m,v in mvs)-pr[6]),abs(sum(v for m,v in mvs)-pr[7]));delta=max(delta,diff);assert diff<1e-7
                    full[case,side]=sum(m for m,v in mvs)
                    for b,(m,v) in zip(bs,mvs):vals[case,side,b[0]]=(m,v)
            for surface,sgn in [('bottom',1),('top',-1)]:
                fullreq=section_flexure(max(0,max(sgn*m for m in full.values())),width,d,fc,fy)['As_mm2']; assert fullreq is not None
                target=max(fullreq,.0012*width*h);allpos=[]; group=[]
                for b in bs:
                    name,lo,hi,frac=b;bw=(hi-lo)*1000;maxm=max(0,max(sgn*m for (ca,si,k),(m,v) in vals.items() if k==name));local=section_flexure(maxm,bw,d,fc,fy)['As_mm2'];assert local is not None
                    required=max(local,target*frac,.0012*bw*h)
                    # Invert monotonic table (first adequate percentage) to screen
                    # shear-driven additional longitudinal bars on BOTH faces.
                    stress=max(abs(v)*1000/(bw*d) for (ca,si,k),(m,v) in vals.items() if k==name)
                    shear_as=0.
                    if shear_size and stress>T[fc][0]:
                        shear_as=float(np.interp(stress,T[fc],P))*bw*d/100
                    n=math.ceil(max(required,shear_as)/A-1e-10);n=max(n,math.ceil(bw/min(3*d,300)))
                    # Equal cell-centre bars in band; trim actual outside cover separately.
                    low=lo*1000;high=hi*1000;outerlo=min(x[1] for x in bs)*1000;outerhi=max(x[2] for x in bs)*1000
                    l=low+(COVER+DIA/2 if abs(low-outerlo)<1e-6 else 0);u=high-(COVER+DIA/2 if abs(high-outerhi)<1e-6 else 0)
                    assert u>l
                    positions=[l+(i+.5)*(u-l)/n for i in range(n)];allpos.extend(positions);cap=capacity(n*A,bw,d,fc,fy);ok=cap is not None and cap+1e-8>=maxm
                    group.append((b,n,n*A,cap,ok,positions,max(required,shear_as),maxm));g[axis,surface,name]=n*A
                gaps=np.diff(sorted(allpos));spacing=bool(len(gaps)==0 or (min(gaps)>=DIA+CLEAR-1e-8 and max(gaps)<=min(3*d,300)+1e-8));status &= spacing
                # Record actual distribution (discrete extra steel can alter target fraction).
                total=sum(z[2] for z in group)
                for b,n,asv,cap,ok,pos,required,maxm in group:
                    distribution.append([scenario,pad,ax,surface,b[0],b[3],asv/total,target*b[3],asv,asv+1e-8>=target*b[3]])
                    status &= ok;layouts.append([scenario,pad,ax,surface,b[0],(b[2]-b[1])*1000,d,DIA,n,required,asv,maxm,cap if cap is not None else '',spacing,ok,json.dumps(pos), 'Trial straight bars; no anchorage'])
            for (case,side,name),(m,v) in vals.items():
                bw=next((b[2]-b[1])*1000 for b in bs if b[0]==name);asv=min(g[axis,'top',name],g[axis,'bottom',name]);p=100*asv/(bw*d);tc=tau(fc,p);tv=abs(v)*1000/(bw*d);ratio=tv/tc;governing=max(governing,ratio);ok=ratio<=1+1e-10;status &= ok;failures+=not ok
                rr=react[f,case,rows[0][2]]; coord=rr[3+axis]; sg=-1 if side=='minus' else 1
                face=coord+sg*(cw,ch)[axis]/2; cut=face+sg*d/1000;edge=rect[axis+(0 if sg<0 else 2)]
                continuation=max(0,sg*(edge-cut)*1000-COVER); cont=continuation+1e-8>=d
                continuation_count+=int(abs(v)>1e-8 and not cont)
                checks.append([scenario,pad,case,ax,side,name,m,v,bw,d,asv,p,tc,tv,ratio,ok,continuation,cont,'Conditional: steel continuation and anchorage not verified'])
        summary.append([scenario,pad,len(rows),governing,bool(status),'Trial strip screen only; punching and anchorage open'])
    tests={'uniform_band_fraction':bands([0,0,2,2],0)==[('whole',0,2,1.)], 'rectangular_band_fraction':abs(bands([0,0,1,3],0)[1][3]-.5)<1e-12,'table19_M25_knot':tau(25,.5)==.49,'table19_M25_interpolation':abs(tau(25,.375)-.425)<1e-12,'capacity_zero':capacity(0,1000,400,25,500)==0,'full_case_count':len(cases)==330,'pad_count':len(summary)==66,'band_sum_regression':delta<1e-7}
    assert all(tests.values()),tests
    return {'R000008 trial steel':[['Scenario','Pad','Direction','Face','Band','Band width mm','d mm','Dia mm','Count','Required As mm2','Trial As mm2','Demand kNm','Trial capacity kNm','Spacing screen','Flexure screen','Bar centre coordinates mm','Scope']]+layouts,'R000008 shear screen':[['Scenario','Pad','Case','Direction','Side','Band','Moment kNm','Shear kN','Width mm','d mm','Min top bottom As mm2','p percent','Reference tau_c MPa','Demand MPa','Ratio','Conditional screen','Straight continuation mm','At least d straight extension','Scope']]+checks,'R000008 pad summary':[['Scenario','Pad','Cases','Max shear ratio','Trial flexure spacing shear screen','Scope']]+summary,'R000008 distribution':[['Scenario','Pad','Direction','Face','Band','Target fraction','Actual fraction','Minimum allocation mm2','Provided mm2','Allocation screen']]+distribution,'R000008 checks':[['Check','Result']]+[[k,v] for k,v in tests.items()]+[['Max band sum delta',delta],['Shear states',len(checks)],['Failed shear states',failures],['Trial pad screens passed',sum(r[4] for r in summary)],['Nonzero shear states with insufficient straight continuation',continuation_count]]}
if __name__=='__main__':
    import sys
    r=run(pathlib.Path(sys.argv[1]));json.dump(r,open(sys.argv[2],'w'),allow_nan=False);print(r['R000008 checks']);print('layout count',len(r['R000008 trial steel'])-1)

```

## sar_r9a_diagnostic.js

```javascript
function diagnostic(cases,steel,reacts,mats,shear){
 const key=(...x)=>x.join("|"), cMap=new Map(cases.map(r=>[key(r[0],r[1],r[3]),r])),sMap=new Map(steel.map(r=>[key(...r.slice(0,5)),r])),rMap=new Map(reacts.map(r=>[key(...r.slice(0,3)),r])),mMap=new Map(mats.map(r=>[r[0],r]));
 if(cases.length!==330||steel.length!==516||shear.length!==2580||reacts.length!==186)throw Error("incomplete input");
 let counts={states:0,faceMomentNonzero:0,fullYieldLengthPass:0,bondLimitedFacePass:0,bondLimitedFaceFail:0,nonzeroShear:0,shearContinuationFail:0,shearContinuationPass:0,interiorPerimeterCases:0,edgePerimeterCases:0};
 let badPads=new Set(),contPads=new Set(),fullFailPads=new Set(),minL=Infinity,maxRatio=0,worst=null,maxContinuationDelta=0,sc={},detail=[];
 for(const row of shear){
 const [scenario,pad,load,dir,side,band,m,v,b,d]=row;
 const f=scenario.slice(0,scenario.lastIndexOf("_")),c=cMap.get(key(scenario,pad,load)),re=rMap.get(key(f,load,c[2])),mat=mMap.get(f),axis=dir==="X"?0:1,sg=side==="minus"?-1:1,face=re[3+axis]+sg*JSON.parse(mat[6]).column[axis]/2,edge=c[4+axis+(sg===1?2:0)],available=Math.max(0,sg*(edge-face)*1000-50);
 const st=sMap.get(key(scenario,pad,dir,m>=0?"bottom":"top",band)),as=st[10],fc=mat[4],fy=mat[5],tau=1.6*({20:1.2,25:1.4,30:1.5}[fc]),ld=12*.87*fy/(4*tau),T=as*Math.min(.87*fy,4*tau*available/12),x=T/(.36*fc*b),cap=T*(d-.42*x)/1e6,ratio=cap>0?Math.abs(m)/cap:Infinity;
 if(!Number.isFinite(ratio)||x>.46*d+1e-8)throw Error("section outside diagnostic scope");
 counts.states++;
 if(Math.abs(m)>1e-8){counts.faceMomentNonzero++;if(available>=ld-1e-8)counts.fullYieldLengthPass++;else fullFailPads.add(key(scenario,pad));if(ratio<=1+1e-8)counts.bondLimitedFacePass++;else{counts.bondLimitedFaceFail++;badPads.add(key(scenario,pad))}if(ratio>maxRatio){maxRatio=ratio;worst=[scenario,pad,load,dir,side,band,m,available,cap,ratio]}minL=Math.min(minL,available)}
 const calcCont=Math.max(0,available-d);maxContinuationDelta=Math.max(maxContinuationDelta,Math.abs(calcCont-row[16]));
 if(Math.abs(v)>1e-8){counts.nonzeroShear++;if(calcCont+1e-8<d){counts.shearContinuationFail++;contPads.add(key(scenario,pad))}else counts.shearContinuationPass++}
 let z=sc[scenario]??={states:0,momentFail:0,fullYieldShort:0,continuationFail:0};z.states++;z.momentFail+=Math.abs(m)>1e-8&&ratio>1+1e-8?1:0;z.fullYieldShort+=Math.abs(m)>1e-8&&available<ld-1e-8?1:0;z.continuationFail+=Math.abs(v)>1e-8&&calcCont+1e-8<d?1:0;
 detail.push([key(scenario,pad,load,dir,side,band),available,ld,ratio,Math.abs(v)<=1e-8?"ZERO_SHEAR":calcCont+1e-8>=d?"STRAIGHT_EXTENSION_ONLY":"HOLD_EXTENSION"]);
 }
 for(const c of cases){const f=c[0].slice(0,c[0].lastIndexOf("_")),r=rMap.get(key(f,c[3],c[2])),mat=mMap.get(f),[cw,ch]=JSON.parse(mat[6]).column,dd=(c[8]*1000-62)/2000;const interior=r[3]-cw/2-dd>=c[4]-1e-9&&r[4]-ch/2-dd>=c[5]-1e-9&&r[3]+cw/2+dd<=c[6]+1e-9&&r[4]+ch/2+dd<=c[7]+1e-9;counts[interior?"interiorPerimeterCases":"edgePerimeterCases"]++}
 return {counts,minL,maxRatio,worst,maxContinuationDelta,pads:{bondFail:badPads.size,fullYieldShort:fullFailPads.size,continuationFail:contPads.size},sc,detail};
}
```

## sar_r9b_geometry_trial.js

Backend-only geometric candidate pre-screen. Does not establish renewed contact equilibrium or strength, and is not incorporated into the published R000009-A numerical projection.

```javascript
function geometryTrial(cases,configs,shear,anchors){
 const key=(...xs)=>xs.join("|"), cfg=new Map(configs.map(r=>[r[0],JSON.parse(r[1])])), amap=new Map(anchors.map(r=>[r[0],r])), pads=new Map;
 for(const r of cases){const k=key(r[0],r[1]);const rect=r.slice(4,8);if(!pads.has(k))pads.set(k,{scenario:r[0],pad:r[1],rect,ext:[0,0,0,0],states:0});else if(rect.some((v,i)=>Math.abs(v-pads.get(k).rect[i])>1e-9))throw Error("case geometry differs");}
 if(pads.size!==66||amap.size!==2580||shear.length!==2580||cases.length!==330)throw Error("source coverage");
 let count=0, maxExtension=0;
 for(const r of shear){const a=amap.get(key(...r.slice(0,6)));if(!a)throw Error("missing anchorage state");if(a[4]!=="HOLD_EXTENSION")continue;const p=pads.get(key(r[0],r[1]));const ax=r[3]==="X"?0:1,si=ax+(r[4]==="plus"?2:0);const required=Math.max(0,2*r[9]-a[1]);if(!(required>0&&Math.abs(r[7])>1e-8))throw Error("invalid state");p.ext[si]=Math.max(p.ext[si],required);p.states++;count++;maxExtension=Math.max(maxExtension,required);}
 const overlap=(a,b)=>Math.min(a[2],b[2])-Math.max(a[0],b[0])>1e-8&&Math.min(a[3],b[3])-Math.max(a[1],b[1])>1e-8;
 const area=a=>(a[2]-a[0])*(a[3]-a[1]);
 for(const p of pads.values()){p.trial=p.rect.map((x,i)=>x+(i<2?-1:1)*p.ext[i]/1000);const b=cfg.get(p.scenario).bounds_m;p.inside=p.trial.every((x,i)=>i<2?x>=b[i]-1e-8:x<=b[i]+1e-8);p.delta=area(p.trial)-area(p.rect);}
 let baselineOverlap=0;for(const p of pads.values()){const others=[...pads.values()].filter(q=>q.scenario===p.scenario&&q.pad!==p.pad);p.oldConflicts=others.filter(q=>overlap(p.rect,q.rect)).map(q=>q.pad);baselineOverlap+=p.oldConflicts.length;p.individual=others.filter(q=>overlap(p.trial,q.rect)).map(q=>q.pad);p.simultaneous=others.filter(q=>overlap(p.trial,q.trial)).map(q=>q.pad);}
 if(baselineOverlap)throw Error("baseline overlaps");
 const affected=[...pads.values()].filter(p=>p.states), scenarios=[...new Set(affected.map(p=>p.scenario))].map(s=>{const t=[...pads.values()].filter(p=>p.scenario===s),a=t.filter(p=>p.states);return [s,a.length,a.reduce((n,p)=>n+p.states,0),a.filter(p=>p.inside&&!p.individual.length).length,t.every(p=>p.inside&&!p.simultaneous.length),a.reduce((n,p)=>n+p.delta,0)]});
 return {count,affected:affected.length,maxExtension,inside:affected.filter(p=>p.inside).length,individual:affected.filter(p=>p.inside&&!p.individual.length).length,simultaneous:affected.filter(p=>p.inside&&!p.simultaneous.length).length,boundaryFail:affected.filter(p=>!p.inside).length,individualOverlap:affected.filter(p=>p.individual.length).length,simultaneousOverlap:affected.filter(p=>p.simultaneous.length).length,scenarios,affectedRows:affected.map(p=>[p.scenario+"|"+p.pad,p.states,JSON.stringify(p.ext),JSON.stringify(p.trial),!p.inside?"BOUNDARY":p.individual.length?"NEIGHBOR_OVERLAP":p.simultaneous.length?"COMBINED_OVERLAP":"GEOMETRY_ONLY"])};
}
```
