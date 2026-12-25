"""Rigid motion cannot pump a cabinet or produce a baffled mic signal."""
from workmodel import *
from designs import library
import sys

for index in list(map(int,sys.argv[1:])) or [0,1,2,40,41,113]:
 m=Model(library[index]);a=m.mesh
 m.attach(m.b.fs,0.)
 params[3,:3]=0
 params[44,1]=1
 y=m.initial.copy()
 R=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
 p=a.p@R.T
 y[:a.count,:3]=p+[.05,a.H+np.max(abs(p[:,1]))+.1,.07]
 y[:a.count,4:7]=[.5,.2,-.3]+np.cross([.35,-.5,.63],p)
 q.write_buffer(state,0,y)
 q.write_buffer(grid,126000*4,bytes(48*4))
 v=m.run(1)
 flow=np.frombuffer(q.read_buffer(grid,126000*4,48*4),'i4')*a.flow_unit
 print(index,'Pa',v[0,2],'peak flow',abs(flow).max(),'EMF',v[3,9],flush=True)
 assert abs(v[7,4])<.01 and abs(v[7,10])<1.e-5, v[7,4:12]
 assert abs(v[0,2])<.001 and abs(flow).max()<1.e-7 and abs(v[3,9])<1.e-4

