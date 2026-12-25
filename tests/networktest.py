"""All library entries build, round-trip, transfer their data and drive physical nodes."""
from workmodel import *
from designs import library,replace
from assembly import save,load
from tempfile import TemporaryDirectory
def check(i,b):
 with TemporaryDirectory(dir='.') as td:
  p=pathlib.Path(td)/'one.json'
  save(p,b,55,2.83)
  assert load(p)==(b,55,2.83)
 m=Model(b);a=m.mesh
 if b.printed:
  dimensions=np.ptp(a.p[a.parts['cabinet']],axis=0)*1000
  assert np.allclose(dimensions,b.box(),atol=1.5),(i,dimensions,b.box())
  assert a.printBonds and a.printJoints and a.printReport[0]['seat_samples']>=12
  assert np.allclose(a.mic[32],a.micMouth) and np.isclose(m.b.area,b.area)
  assert np.all(a.mass>0)
 else:
  assert np.allclose(np.ptp((a.p if b.moulded else a.p[a.parts['cabinet']+a.parts['liner']] if b.layout else a.p[list(a.inner)]),axis=0)*1000,b.box(),atol=1.e-4)
  if b.layout:
   import chambers
   assert len(a.drives)==len(chambers.drivers(b))
   assert len(a.mouths)==sum(j<0 for i,j,*_ in chambers.net(b)[1])
   assert all(np.allclose(pos,a.mic[32+j]) for j,pos in enumerate(a.mouths))
  else:assert ('duct' in a.parts)==bool(b.area)
  if b.area:assert np.isclose(a.p[a.parts['duct'],2].min(),-b.length*.001)
 assert ('PR cone' in a.parts)==(b.kind==3)
 assert len(a.prefixes)==len(a.drives)+b.pr_count
 assert len(a.mounts)==len(a.drives)*b.bolts+b.pr_count*b.pr.bolts
 for prefix in a.prefixes[len(a.drives):]:
  assert bool(a.parts.get(prefix+"spider"))==b.pr.spider
  moving=sum(a.mass[a.parts.get(prefix+part,[])].sum() for part in ('cone','cap','weight','surround','spider'))
  assert np.isclose(moving,b.pr.mass+b.ballast*.001),(moving,b)
 assert np.isclose(np.abs(a.load[:,0]).sum(),len(a.drives)*a.sd+b.pr.sd*b.pr_count)
 assert len(a.webs)==len(a.drives)*(int(not b.bare)+int(b.long_stroke))+b.pr_count*int(b.pr.spider)
 assert len(a.fabrics)==len(a.webs)+2*len(a.drives)
 for spans,rows,patches in a.fabrics:
  assert rows.size==spans+1 and patches.shape==(48*spans,12)
  assert (patches[:,2:8]>0).all()
  assert (patches[:,8]>0).sum()>=spans*48-3
 m.attach(*b.audition)
 params[44,1]=1
 import recorder
 t=recorder.Tape();t.ms=6;t.start(m)
 for j in range(3):
  v=m.run(96);t.capture(v)
 assert np.isfinite(t.signal).all() and abs(t.signal).max()>0
 flow=np.concatenate(t.flow)
 if b.layout:
  if b.layout in (4,5,6,7,9,10,11):assert not flow[:,:32].any()
  if a.mouths:assert np.any(flow[:,32:32+len(a.mouths)])
  if b.pair:assert v[335,0]!=0
  if b.layout==7:assert np.all(v[7,12:15]!=0)
 elif b.family=='horn':
  assert np.any(flow[:,32]) and not np.any(flow[:,:16])
 else:assert np.any(flow[:,:16])
 if b.multiway:assert np.all(np.any(flow[:,16:19],axis=0))
 if b.kind==3:assert np.any(flow[:,16:32])
 if b.pr_count==2:assert np.any(flow[:,32:]) and v[332,5]!=0
 if b.area:assert np.any(flow[:,32])
 t.monitor.close()
 y=np.frombuffer(q.read_buffer(state),'f').reshape(n,16)
 print('peak crease',np.max(y[a.parts['cone'],7]),'offset mm',v[334,9]*1000,'gap N',v[2,13],flush=True)

 assert np.isfinite(v).all() and np.isfinite(np.frombuffer(q.read_buffer(state),'f')).all()
 assert v[0,6]!=0 and (v[0,2]!=0)==(b.layout!=1)
 if b.kind==3:assert v[0,7]!=0
 assert (v[0,5]!=0)==bool(b.outlet or getattr(a,"mouths",[]))
 print(i,b.name,a.count,'x %.5f mm   pressure %.2f Pa   cuts %d'%(v[0,6]*1000,v[0,2],v[73,2]),flush=True)
 return v
if __name__=='__main__':
 results=[check(i,b) for i,b in enumerate(library)]
 assert not any(v[73,2] for v in results)
 print('PASS')

