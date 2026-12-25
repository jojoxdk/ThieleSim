"""Detached steel node versus the middle of a moving rear panel triangle."""
from workmodel import *
from designs import library
m=Model(library[40]);m.attach(55,0);a=m.mesh
tri=m.wood[:,:3];tri=tri[(a.p[tri,2]==a.p[a.parts['cabinet'],2].min()).all(1)]
p=a.p[tri]
face=tri[np.argmax(np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1))]
center=a.p[face].mean(0)
i=a.parts['bolt'][0]
assert np.linalg.norm(a.p[face]-center,axis=1).min()>.002
mask=np.zeros(CUT_WORDS,'u4')
for pair,key in a.damage.items():
 if i in pair:mask[key]=1
q.write_buffer(cuts,0,mask)
node=m.initial[i].copy();node[:3]=center-[0,0,.0018];node[6]=8
q.write_buffer(state,i*64,node)
peak=0.;low=1.
for j in range(12):
 m.run(4)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 low=min(low,x[face,2].mean()-x[i,2])
 peak=max(peak,x[face,6].max())
print('Rear panel m/s',peak,'minimum clearance mm',low*1000,'outgoing m/s',x[i,6],flush=True)
assert peak>0 and low>0 and x[i,6]<1.
