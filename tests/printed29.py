"""Apply custom meshes to the same GPU model. Pull a printed wall to rupture."""
from workmodel import *
from designs import library,replace
import printmesh
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pathlib import Path

def pull(b):
 m=Model(b)
 m.attach(b.fs,.5)
 a=m.mesh
 v=m.run(96)
 assert not v[73,2] and np.isfinite(v).all()
 layers={e for e in a.printBonds if a.pairs[e][3]==17}
 assert layers
 point=max(set(i for e in layers for i in e),key=lambda i:a.p[i,1])
 params[15]=[*list(a.p[point]+[.05,.14,.08]),point]
 params[14,3]=100000.
 for _ in range(5):v=m.run(96)
 params[15,3]=-1
 v=m.run(96)
 broken=np.frombuffer(q.read_buffer(cuts),'u4')
 lost=sum(bool(broken[a.damage[e]]) for e in layers)
 print(b.name,point,'layer cuts',lost,'telemetry',v[6,:4],flush=True)
 assert lost and v[6,1]>0 and np.isfinite(v).all()
 m.attach(b.fs,.5)
 v=m.run(96)
 assert not v[6,:4].any()
for index in (122,127,134):pull(replace(library[index],bond=.35))
with TemporaryDirectory() as td:
 printmesh.folder=Path(td)
 with ZipFile(printmesh.archive) as z:
  (printmesh.folder/'tower.stl').write_bytes(z.read('work/Pocket/Tower.stl'))
 pull(replace(printmesh.custom(library[3],'tower.stl',3),cx=0,cy=0,cz=185.,outer=50.2/.937,holes=4,clocking=6))
print('PASS')
