"""Measure the motion of the two ends of the coil relative to the moving bore."""
from workmodel import *
from designs import library,HOME
for idx in (0,39,HOME):
 m=Model(library[idx]);a=m.mesh
 m.attach(m.b.fs,1.)
 # In a vertical baffle, gravity loads the coil laterally. Remove only
 # the inner stitches in the second trial. Keep gravity, signal and supports.
 readings=[]
 for cut in (False,True):
  m.reset()
  if cut:
   mask=np.zeros(CUT_WORDS,'u4')
   for (i,j),flag in a.damage.items():
    if {a.labels[i],a.labels[j]}=={'Spider','Former'}:mask[flag]=1
   assert mask.sum()==144*(2 if m.b.xmax>=.28*m.b.outer else 1)
   q.write_buffer(cuts,0,mask)
  values=[]
  for j in range(120 if cut else 50):
   v=m.run(96)
   values.append([*v[334,8:12],v[2,12],v[334,4]])
  z=np.array(values,dtype=float)
  assert np.isfinite(z).all()
  avg=z[20:].mean(0)
  print(idx,'detached',cut,'mean/peak mm',avg[0]*1e3,z[-1,1]*1e3,'mean/peak degrees',np.rad2deg([avg[2],z[-1,3]]),'mean contact N',avg[4],'peak travel mm',abs(z[:,5]).max()*1000,'cuts',v[73,2],flush=True)
  readings.append(avg)
  if not cut:assert v[73,2]==0 and not v[67,15]
 assert readings[1][0]>readings[0][0]*3
 assert readings[0][4]==0 and readings[1][4]>0
print('PASS')
