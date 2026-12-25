"""Exercise the headphone capsules and both independent bass motors in Full 3D."""
import numpy as np
from designs import library
from workmodel import Model,params,q,state

def idle(b):
 m=Model(b)
 m.attach(b.fs,0.)
 assert 0<m.mesh.mass.sum()<.2
 assert not m.mesh.webs and not m.mesh.parts['spider'] and not m.cut_spider()
 a=m.mesh
 assert {'Frame','Acoustic felt'}<=a.groups.keys() and not {'Cup','Cushion'}&a.groups.keys()
 sec=a.sections[0]
 assert sec['cap']==sec['cone']==sec['surround'] and sec['cone'].stock.name=='PET film'
 assert np.allclose(np.ptp(a.p,axis=0)*1000,b.box())
 assert b.box()[2]<.23*b.outer
 assert len(a.groups['Vent'])==12*16
 assert sec['basket'].stock.name=='ABS' and a.braidArea==a.strandArea
 film=set(a.parts['cone']+a.parts['surround'])
 for lead in np.reshape(a.parts['lead'],(2,48)):
  assert sum(i in film and j in lead and v[3]==7 for (i,j),v in a.pairs.items())>16
 assert m.mesh.sections[0]['former'].stock.name=='Bonding enamel'
 for _ in range(20):v=m.run(192)
 print(b.name,'silent peak mm',v[334,5]*1000,flush=True)
 assert np.isfinite(v).all() and v[334,5]*1000<b.xmax*.1
 assert not v[73,2] and not v[67,15]

def film_overload(b):
 # Accelerate heat transfer for a short regression. This is an ordering
 # check at a single input, not a time-to-failure specification.
 m=Model(b);a=m.mesh
 m.attach(2000.,45.)
 params[44,0]=50
 first={}
 for j in range(360):
  v=m.run(24)
  p=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
  assert np.isfinite(p).all()
  for key in ('cone','winding'):
   ids=a.parts[key]
   if p[ids,13].max()>.001:first.setdefault(key,j)
  if v[67,15] or 'winding' in first:break
 # An exposed lead can fuse first and remove the heat source.
 print('First melt, 24-tick blocks',first,'open',bool(v[67,15]),flush=True)
 assert 'cone' in first and ('winding' in first or v[67,15])
 if 'winding' in first:assert first['cone']<first['winding']
 # Isolate latent heat from the order in which the individual wires fuse.
 m.attach(2000.,0.)
 i=a.parts['winding'][0]
 q.write_buffer(state,64*i+32,np.array([1250.],'f'))
 m.run(1)
 sample=np.frombuffer(q.read_buffer(state,64*i,64),'f')
 assert np.isclose(sample[8],1085.) and 0.<sample[13]<1.

def opposed(b):
 m=Model(b)
 a=m.mesh
 _,coil,pole,edge,_=a.heads[0]
 assert len(a.drives)==2
 assert np.allclose(np.ptp(a.p,axis=0)*1000,b.box())
 assert len(a.finStrips)==13 and len(a.groups['Rear sockets'])>0
 for start,rows in a.finStrips:
  # Original triangles return as soon as either curvature support tears.
  mid=int(m.tri[start,7])-100000
  assert mid>0 and np.all(m.masks[mid-1:mid+1,3]>0)
  assert np.count_nonzero(m.tri[:,7]==200000+mid)==12
 for name in ('winding','former','spider','lead','motor','cone','skirt','cap','surround','terminal'):
  left,right=[a.parts[p+name] for p in a.drives]
  assert not set(left).intersection(right) and np.array_equal(a.mass[left],a.mass[right])
 assert len(coil)==1152 and len(a.webs)==2
 m.attach(b.test_hz,2.83)
 params[48,2]=2  # Bass pair, bypassing the crossover
 out=[]
 for _ in range(72):
  v=m.run(48)
  p=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
  z=1000*(p[:,2]-a.p[:,2])
  # Both displacements are positive when pushing air out of the box.
  out.append([z[a.parts['winding']].mean()-z[a.parts['motor']].mean(),
              z[pole].mean()-z[coil].mean(),z[pole].mean()-z[edge].mean(),v[335,0],v[0,2]])
  assert not v[73,2] and not v[67,15] and not v[335,3]
 x=np.asarray(out[24:])
 peak=np.max(abs(x),axis=0)
 corr=np.corrcoef(x.T)
 print(b.name,'motor peaks mm',peak[:2],'correlation',corr[0,1],flush=True)
 assert np.isfinite(x).all() and min(peak[:3])>.1 and max(peak[:3])<b.xmax
 assert abs(peak[0]-peak[1])<.1*peak[0]
 assert corr[0,1]>.95 and corr[1,2]>.9 and peak[3]>.01 and peak[4]>1.
 # Direct feeds must energize only the selected auxiliary output.
 for j,hz in enumerate((b.test_hz,680.,5100.)):
  m.attach(hz,1.)
  params[48,2]=3+j
  v=m.run(96)
  volts=v[335,1:12:4]
  assert np.flatnonzero(volts).tolist()==[j] and abs(v[335,4*j])>.001

 # A thermal open must leave the opposite driver powered.
 for unit,prefix in enumerate(a.drives):
  m.attach(b.test_hz,2.83)
  params[48,2]=2
  wire=a.parts[prefix+'winding'][144]
  q.write_buffer(state,64*wire+32,np.array([1700.],'f'))
  v=m.run(48)
  print('Open circuit test',unit,v[67,15],v[335,3],v[0,1],v[335,0],flush=True)
  assert [bool(v[67,15]),bool(v[335,3])]==[unit==0,unit==1]
  assert abs([v[335,0],v[0,1]][unit])>.001
 for feed in (3,6):
  m.attach(b.test_hz,2.83)
  params[48,2]=feed
  v=m.run(192)
  assert (v[0,0]!=0)==(feed==6) and (v[335,1]!=0)==(feed==3)
  p=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
  other=a.drives[int(feed==6)]
  ids=a.parts[other+'winding']
  pole=a.parts[other+'motor']
  displacement=p[:,2]-a.p[:,2]
  assert abs(v[0,2])>1. and abs(displacement[ids].mean()-displacement[pole].mean())>1.e-7

if __name__=='__main__':
 for design in library:
  if design.family=='phones':idle(design)
  if design.family=='opposed':opposed(design)
 film_overload(next(b for b in library if b.bare and b.outer==40))
 print('PASS')
