"""Impact one raised rib at the middle of a basket spoke."""
import numpy as np
from engine import state,q
def strike(mesh,speed,spoke=0):
 ids=np.asarray(mesh.parts['basket'][96:],int)
 # The first two rings form the rear seat. Each spoke is built in four-wide rows.
 rows=7 if len(ids)>=168 else 4
 start=(spoke*rows+rows//2)*4
 chosen=ids[start:start+4]
 assert np.all(np.diff(chosen)==1)
 data=np.frombuffer(q.read_buffer(state,64*int(chosen[0]),256),'f').reshape(4,16).copy()
 axis=data[3,:3]-data[0,:3]
 axis/=max(1e-8,np.linalg.norm(axis))
 data[:,4:7]+=axis*np.array([1,.78,-.78,-1])[:,None]*speed
 q.write_buffer(state,int(chosen[0])*64,data)
 return chosen
