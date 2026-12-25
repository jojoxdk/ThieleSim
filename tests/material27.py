"""Material edits pass through persistence and into real Vulkan loads."""
from dataclasses import replace
from tempfile import TemporaryDirectory
from pathlib import Path
from assembly import record,from_record,load,save,Assembly
from designs import library,HOME
from workmodel import Model
import numpy as np
b=library[HOME]
old=record(b,55,1)
old['version']=3
del old['design']['cone_mm']
# V3 did not store a caliper. Preserve its automatic stock even when
# the current library entry has a manually specified sheet thickness.
assert from_record(old)[0]==replace(b,cone_mm=0.)
assert from_record(record(b,55,1))[0]==b
for mat in range(4):
 results=[]
 for mm in (.15,.30):
  design=replace(b,cone=mat,cone_mm=mm)
  with TemporaryDirectory() as root:
   f=Path(root)/'stock.json';save(f,design,55,2.83)
   accepted,hz,volts=load(f);assert accepted==design
  m=Model(accepted);a=m.mesh;m.attach(hz,volts)
  sec,area=a.sheetData['cone']
  assert np.isclose(sec.mm,mm)
  assert np.all(a.mass>0)
  v=m.run(384)
  results.append((a.movingMass,sec.areal*area,sec.EA,sec.D,sec.yield_line,sec.ultimate,a.strandArea,v[334,5]))
  print(mat,mm,results[-1],v[73,2],flush=True)
  assert np.isfinite(v).all() and not v[73,6]
 x,y=np.asarray(results)
 assert np.allclose(y[1:7]/x[1:7],[2,2,8,2,2,1])
 assert np.isclose(y[0]-x[0],y[1]-x[1]) and abs(x[-1]-y[-1])>1.e-6
print('PASS')
