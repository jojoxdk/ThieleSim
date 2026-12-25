from workmodel import *
from designs import library,replace
for ix in [40,2]:
 m=Model(library[ix]);m.attach(55,0);a=m.mesh
 params[3,:3]=0
 back=np.array(a.panels['Back'])
 p=a.p[back]
 r=np.linalg.norm(p[:,:2]/[a.W,a.H],axis=1)
 ids=np.array([h for h,seat,i in a.fasteners])
 def stretch(p):
  head=ids[:,0];tip=ids[:,-1]
  def length(i,j):return np.linalg.norm(p[i]-p[j],axis=1)
  return np.array([length(head,tip),length(head,[s for h,s,i in a.fasteners]),length(tip,[i for h,s,i in a.fasteners])])
 rest=stretch(a.p)
 # Uniform excess pressure and no gravity. Measure center relative to edges.
 params[13,1]=500
 print('case',ix,a.b.panel,a.b.wall,a.W,a.H,a.D,flush=True)
 for j in range(8):
  v=m.run(96)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count,:3]
  z=x[back,2]-p[:,2]
  print(j,'Pa',round(float(v[0,2]+500),1),'back um',round(float((z[r<.2].mean()-z[r>.95].mean())*1e6),2),'shaft/seat/tip um',np.round(abs(stretch(x)-rest).max(1)*1e6,2),'cuts',v[73,2],flush=True)
