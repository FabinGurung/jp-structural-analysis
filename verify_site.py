from pathlib import Path
from html.parser import HTMLParser
import json, math, re, xml.etree.ElementTree as ET
site=Path("site")
expected=["design.html","force-My.svg","force-Mz.svg","force-N.svg","force-Rz.svg","force-T.svg","force-Vy.svg","force-Vz.svg","force-def.svg","foundation-screen.svg","geometry.html","index.html","model-FF.json","model-GF.json","model-TF.json","model-geometry.json","model-isometric.svg","model-plan.svg","model.css","model.js","more.html","projects.html","refinement.html","report.html","staircase.html","studio.html","style.css","truss.svg","visuals.css","visuals.js"]
expected=sorted(expected+["narayani.html","systems.html","systems-r000002.json","foundation-r000003.json","foundation-r000004.json","load-transfer-r000005.json","foundation-strength-r000009a.json"])
assert sorted(p.name for p in site.iterdir())==expected
class Document(HTMLParser):
    def __init__(self):
        super().__init__(); self.text=[]; self.links=[]; self.ids=[]
    def handle_data(self,d): self.text.append(d)
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ("href","src") and v: self.links.append(v)
            if k=="id": self.ids.append(v)
for p in site.glob("*.html"):
    h=Document();h.feed(p.read_text())
    assert not re.search(r"\b(?:AI|ChatGPT|OpenAI|Codex|audit|archive|memory wall|version control|revision history|GitHub|our engine|report versus)\b"," ".join(h.text),re.I),p
    for link in h.links:
        if link.startswith("https://"): continue
        name,_,anchor=link.partition("#")
        target=site/name if name else p
        assert target.is_file(),(p,link)
        if anchor:
            dest=Document();dest.feed(target.read_text());assert anchor in dest.ids,(p,link)
for p in site.glob("*.svg"):ET.parse(p)
g=json.loads((site/"model-geometry.json").read_text())
es=sum([json.loads((site/f"model-{st}.json").read_text()) for st in ["GF","FF","TF"]],[])
assert len(g["nodes"])==180 and len(es)==249 and len(g["shells"])==115
assert len({e["id"] for e in es})==165
assert all(len(e["cases"])==2 and all(len(stations)==9 and all(len(s)==10 and all(math.isfinite(v) for v in s) for s in stations) for stations in e["cases"]) for e in es)
assert all(0<=e["i"]<180 and 0<=e["j"]<180 for e in es)
assert all(len(r)==23 and all(len(v)==7 for v in r) for r in g["reactions"])
assert abs(sum(v[3] for v in g["reactions"][0])-7976.1227155)<0.001
assert abs(sum(v[3] for v in g["reactions"][1])-10022.255811)<0.001
report=(site/"report.html").read_text()
for k in ["chapter-1-0","chapter-2-0","chapter-3-0","chapter-4-0","chapter-5-0","chapter-6-0","chapter-6-1","chapter-6-2","chapter-6-3","chapter-6-4","chapter-6-5","chapter-7-0","annex"]:
    assert 'id="'+k+'"' in report
for k in ["N","Vy","Vz","T","My","Mz","def","Ux","Uy","Uz","Rx","Ry","Rz","RMx","RMy","RMz"]:
    assert 'value="'+k+'"' in report
assert "620.747" in report and "94.232" in report
assert "NOT SAFE" in report and "not for construction or procurement" in report
assert "53 / 460" in report and "3.276 m" in report
assert 'id="calculation-workbooks"' in (site/"projects.html").read_text()
for p in [site/"index.html",site/"projects.html",site/"report.html"]:
    assert 'src="visuals.js"' in p.read_text()
assert '@keyframes truss-tour' in (site/"visuals.css").read_text()
print("Structural presentation, model data, figures, quantities and links passed.")

design=(site/"design.html").read_text()
for label in ["Case envelopes (38)","Beam candidates (105)","Column candidates (60)","Slab candidates (115)","IF3 trial (4)","not for construction or procurement","990.611"]:
    assert label in design,label
assert 'href="design.html"' in report

refined=(site/"refinement.html").read_text()
for label in ["999.84623","779.99505","753.65217","Direct beam overlap","Indirect shell adjacency only","not for construction or procurement","Six alternative beam sections","IF3 original one-way shear failure"]:
    assert label in refined,label
assert 'href="refinement.html"' in design

geometry=(site/"geometry.html").read_text()
for label in ["23 support points mapped to 21 foundation footprints","12 out-of-storey surfaces","not for construction or procurement","104 of 105","Eleven unresolved column screens","Original IF3 one-way shear failure","foundation-screen.svg","Foundation screen (44)"]:
    assert label in geometry,label
for name in ["report.html","design.html","refinement.html"]:
    assert 'href="geometry.html"' in (site/name).read_text()

# Author edition: reader-facing chapters and public-safe links.
for name in ["index.html","projects.html","report.html","design.html","refinement.html","geometry.html"]:
    page=(site/name).read_text()
    assert 'aria-label="Primary navigation"' in page and 'not for construction or procurement' in page
    assert not re.search(r'\b(?:HOLD|demo|audit log|checkpoint)\b',page,re.I),name
    assert 'docs.google.com' not in page and 'drive.google.com' not in page,name
    assert page.count('aria-current="page"')==1,name
assert 'Free residual' not in geometry and 'Force moment residual' not in geometry
assert 'Global equilibrium residual' not in report
assert '984.19' in (site/"narayani.html").read_text() and '0.74041' in (site/"narayani.html").read_text()

# Client portfolio contains published studies only, without empty project cards.
assert 'Harisharan' not in (site/'projects.html').read_text()
for name in ['narayani.html','projects.html','report.html','design.html','refinement.html','geometry.html']:
    page=(site/name).read_text()
    assert 'Earlier frame-based design study' in page, name

# Universal public projection, separate from the historical building study.
pub=json.loads((site/"systems-r000002.json").read_text())
assert pub["edition"]=="R000002" and len(pub["models"])==4
assert pub["longitudinal"]=={"segments":238,"states":6544,"inside":6544}
assert sum(m["members"] for m in pub["models"])==238
systems=(site/"systems.html").read_text()
for m in pub["models"]:
    for key in ["strip_deflection_mm","frame_node_deflection_mm","gross_frame_m3"]:
        assert f'{m[key]:.3f}' in systems, (m["id"],key)
for name in ["index.html","systems.html","narayani.html"]:
    page=(site/name).read_text()
    assert 'not for construction or procurement' in page
    assert 'docs.google.com' not in page and 'drive.google.com' not in page
    assert page.count('aria-current="page"')==1
assert "From load path to structural detail." in (site/"index.html").read_text()
assert 'href="narayani.html"' in (site/"projects.html").read_text()
assert "synthetic models" in systems and "not an order quantity" in systems
print("Universal structural arrangements and separate project presentation passed.")

foundation=json.loads((site/"foundation-r000003.json").read_text())
assert foundation["edition"]=="R000003"
assert [r["allowable_gross_kPa"] for r in foundation["groups"]]==[150,80,35]
assert [r["complete_arrays"] for r in foundation["groups"]]==[4,4,1]
assert 'id="foundation-contact"' in systems and "not site soil recommendations" in systems
for r in foundation["groups"]:
    assert f'<tr><th>{r["allowable_gross_kPa"]}</th><td>{r["configurations"]}</td><td>{r["complete_arrays"]} of {r["configurations"]}</td></tr>' in systems

layout=json.loads((site/"foundation-r000004.json").read_text())
assert layout["edition"]=="R000004-R02"
assert [m["complete"] for m in layout["modes"]]==[9,12,12]
assert all(m["scenarios"]==12 for m in layout["modes"])
assert len(layout["weak_soil_comparison"])==12
assert 'id="foundation-alternatives"' in systems and "not order quantities" in systems
assert sum(r["area_m2"] is None for r in layout["weak_soil_comparison"])==3
for r in layout["weak_soil_comparison"]:
    if r["area_m2"] is not None: assert f'{r["area_m2"]:.3f}' in systems

load=json.loads((site/"load-transfer-r000005.json").read_text())
assert load["edition"]=="R000005" and len(load["models"])==4
assert 'id="load-transfer"' in systems
for m in load["models"]:
    assert abs(m["total_applied_kN"]-m["vertical_reactions_kN"])<1e-8
    assert abs(m["slab_dead_kN"]+m["live_kN"]+m["frame_weight_kN"]-m["total_applied_kN"])<1e-8
    for k in ("slab_dead_kN","live_kN","frame_weight_kN","total_applied_kN","vertical_reactions_kN"): assert f'{m[k]:.3f}' in systems

# Public foundation strength study; derived values, no solver execution.
strength=json.loads((site/"foundation-strength-r000009a.json").read_text())
assert strength["edition"]=="R000009-A"
assert strength["contact"]["cases"]==330 and strength["contact"]["partial"]==28
assert strength["steel"]=={"pads":66,"bands":516,"states":2580,"conditional_shear_exceedances":0}
a=strength["anchorage"]
assert a["straight_extension"]+a["insufficient_extension"]==a["nonzero_shear"]==1480
assert a["insufficient_extension"]==830 and a["affected_pads"]==39
assert a["interior_perimeters"]+a["edge_crossing_perimeters"]==330
assert 'id="foundation-strength"' in systems
assert not re.search(r'STUDY EDITION R[0-9]+',systems)
for v in ("330","28","49.78%","479.04 kPa","66","516","2580","650 of 1480","830","150 / 180"):
    assert v in systems,v
assert "conditional on development and continuation" in systems
assert "applicable Nepal code compliance" in systems
assert "docs.google.com" not in systems and "drive.google.com" not in systems
