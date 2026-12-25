"""Meter headroom, signed flow and old take compatibility."""
from workmodel import *
from designs import library
import recorder,tempfile,pathlib

for index in [40,119]:
 m=Model(library[index]);a=m.mesh
 for speed in (4.,-4.):
  m.attach(m.b.fs,0.)
  params[44,1]=1
  y=m.initial.copy()
  selected=(a.nodes[:,15]>=0)&(a.nodes[:,15]<16)
  y[np.where(selected)[0],6]=speed
  q.write_buffer(state,0,y)
  q.write_buffer(grid,126000*4,bytes(48*4))
  m.run(1)
  flow=np.frombuffer(q.read_buffer(grid,126000*4,48*4),'i4')*a.flow_unit
  expected=np.bincount(a.nodes[selected,15].astype(int),a.nodes[selected,4]*speed,minlength=16)
  print(index,a.flow_unit,flow[:16].sum(),expected.sum(),flush=True)
  assert np.allclose(flow[:16],expected,atol=1.e-5)
  if index==119:assert abs(flow).max()>.215
 m.attach(m.b.fs,1.)
 t=recorder.Tape();t.ms=6;t.start(m)
 params[44,1]=1
 for _ in range(3):t.capture(m.run(96))
 with tempfile.TemporaryDirectory() as td:
  if index==40:del t.description['flow_unit']
  path=pathlib.Path(td)/'test.cltake'
  t.export(path)
  design,hz,v,mic,frames,blocks,signature,kit,unit=recorder.load_take(path,True)
  assert unit==a.flow_unit
  assert np.allclose(t.signal,recorder.pressure(np.concatenate(blocks)*unit,mic,a.mic))
  assert abs(t.signal).max()>0
  t.monitor.close()
print('PASS')
