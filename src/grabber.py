"""Visible-surface brush picking and distributed spring targets."""
import numpy as np
import engine as sim
from render import frame
from engine import dev,q,n,N,state,grid
mask=sim.buf(bytes(n*4))
brush=sim.buf(bytes(48),sim.U.UNIFORM)
group,pipes=sim.kernels('pick.wgsl',[('uniform',brush),('read-only-storage',frame),('storage',mask)],['mark'])
def positions():
 return np.frombuffer(q.read_buffer(state),'f').reshape(n,16)[:,:3]
def project(points,m,w,h):
 d=points-m[0,:3]
 z=d@m[3,:3]
 span=-m[3,3] if m[3,3]<0 else m[3,3]*np.maximum(.0001,z[:,None])
 xy=(d@m[1:3,:3].T)*np.array([h,-h])/span
 xy+=np.array([w,h])*.5
 xy[z<=0]=-1e5
 return xy
def select(x,y,r,m,w,h):
 size=m[:2,3].astype(int)
 scale=size/np.array([w,h])
 lo=np.maximum(0,np.floor((np.array([x,y])-r)*scale).astype(int))
 hi=np.minimum(size,np.ceil((np.array([x,y])+r)*scale).astype(int))
 info=np.array([*size,w,h,x,y,r,0,0,0,0,0],'f')
 info[8:].view('u4')[:]=*lo,*hi
 q.write_buffer(brush,0,info)
 enc=dev.create_command_encoder();enc.clear_buffer(mask)
 cp=enc.begin_compute_pass();cp.set_bind_group(0,group);cp.set_pipeline(pipes[0])
 cp.dispatch_workgroups(*map(int,(hi-lo+7)//8));cp.end();q.submit([enc.finish()])
 seen=np.frombuffer(q.read_buffer(mask),'u4')
 ids=np.flatnonzero((seen!=0)&(N[:,3]>0))
 pts=positions()[ids];xy=project(pts,m,w,h)
 d2=np.sum((xy-[x,y])**2,axis=1)
 keep=d2<=r*r
 return ids[keep],pts[keep],xy[keep]
def bind(ids,pts):
 # One offset and a normalized share of total stiffness per free node.
 center=pts.mean(0,dtype='d')
 weights=np.zeros((n,4),'f')
 weights[ids,:3]=pts-center;weights[ids,3]=1/len(ids)
 q.write_buffer(grid,sim.GRAB_START*4,weights)
 return center
