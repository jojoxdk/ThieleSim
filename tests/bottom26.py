from workmodel import *
from designs import library
import sys
m=Model(library[int(sys.argv[2]) if len(sys.argv)>2 else 40]);b=m.b;m.attach(b.fs*.5,float(sys.argv[1]) if len(sys.argv)>1 else 18.)
a=m.mesh
ids=[k for (i,j),k in a.damage.items() if a.labels[i]==a.labels[j]=='Former']
bonds=[k for (i,j),k in a.damage.items() if {a.labels[i],a.labels[j]}=={'Former','Winding'}]
print('bonds',len(ids),len(bonds),set(a.labels[i] for i in a.parts['winding']),flush=True)
if "--reverse" in sys.argv:q.write_buffer(stats,16,np.array([.5],"f"))
first=None
for j in range(int(sys.argv[3]) if len(sys.argv)>3 else 65):
 v=m.run(96)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[a.tube]
 cuts0=np.frombuffer(q.read_buffer(cuts),'u4')
 z=np.linalg.norm(np.diff(x[:,:,:3],axis=0),axis=2)/np.linalg.norm(np.diff(a.p[a.tube],axis=0),axis=2)
 dose=np.frombuffer(q.read_buffer(cuts,250000*4,16384*4),'u4')*.001
 if j in (0,11,23,43,55):
  end=x[-4:,:,:3];r=np.linalg.norm(end-end.mean(1,keepdims=True),axis=-1)
  print('end mm',np.round(r.mean(1)*1000,4),'length mm',np.round(np.linalg.norm(np.diff(end,axis=0),axis=-1).mean(1)*1000,4),'delamination',cuts0[bonds].sum(),flush=True)
 print('J/kg',np.round([dose[a.tube[-1]].mean(),dose[a.parts['winding']].max()],2),end=' ')
 print(j,round(v[0,6]*1000,2),round(float(x[-1,:,2].mean()*1000),2),np.round([x[:,:,7].max(),x[-1,:,7].mean(),z.min(),z.max()],3),cuts0[ids].sum(),cuts0[bonds].sum(),round(v[2,7]),flush=True)
 assert np.isfinite(x).all()

 if first is None and dose[a.tube[-1]].mean()>3:
  first=j
  if "--check" in sys.argv:assert not cuts0[ids].any() and not cuts0[bonds].any()
if '--check' in sys.argv:
 assert first is not None and j>first
 edge=x[-4:,:,:3]
 radii=np.linalg.norm(edge-edge.mean(1,keepdims=True),axis=-1).mean(1)
 assert radii[-1]>radii[-3]+1.e-5, radii
 assert np.linalg.norm(edge[-1]-edge[-2],axis=1).mean()<.99*np.linalg.norm(a.p[a.tube[-1]]-a.p[a.tube[-2]],axis=1).mean()
 assert x[-1,:,7].mean()>.03 and cuts0[bonds].mean()<.05
 assert cuts0[ids].sum()<.01*len(ids)
 assert x[:,:,8].max()<100
 w=np.array(a.parts['winding']);pairs=[a.damage[tuple(sorted((u,v)))] for u,v in zip(w,w[1:])]
 print('continuous conductor breaks',cuts0[pairs].sum(),flush=True)
 assert cuts0[pairs].sum()==0
 print('PASS')
