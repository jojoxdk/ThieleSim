"""Rigid least-squares reference frames measured from deformable material."""
import numpy as np
from engine import U,buf,kernels,dev,state
from dataclasses import dataclass

@dataclass
class Pose:
 rotation:np.ndarray
 shift:np.ndarray
 def world(self,p):return np.asarray(p)@self.rotation.T+self.shift
 def local(self,p):return (np.asarray(p)-self.shift)@self.rotation
 def apply(self,m):
  m[0,:3]=self.world(m[0,:3])
  m[1:4,:3]=m[1:4,:3]@self.rotation.T
  return m
 def plane(self,center,offset=0.):
  axis=self.rotation[:,0]
  return np.r_[axis,-axis@self.world(center)-offset]

fixed=Pose(np.eye(3),np.zeros(3))
def fit(rest,current,prior=fixed):
 # Trim distant fragments with two robust reweighting passes. A bent
 # panel or an ejected chip must not drag the orbit center along with it.
 if not np.isfinite(current).all():return prior
 if np.array_equal(rest,current):return fixed
 weight=np.full(len(rest),1./len(rest))
 for turn in range(3):
  a=weight@rest;b=weight@current
  u,s,vh=np.linalg.svd(((current-b)*weight[:,None]).T@(rest-a))
  if s[1]<1e-10:return prior
  if np.linalg.det(u@vh)<0:u[:,2]*=-1
  r=u@vh
  result=Pose(r,b-r@a)
  if turn==2:break
  d=np.linalg.norm(current-result.world(rest),axis=1)
  if d.max()<1.e-7:break
  bound=max(1.e-6,2.8*np.median(d))
  weight=1./(1.+(d/bound)**4)
  weight/=weight.sum()
 return result

def landmarks(mesh):
 # Equal representation from each panel. The scroll has a moulded body
 # and a very heavy base, so use points from both, avoiding its drivers.
 panels=list(mesh.panels.values()) or [mesh.groups['Scroll'],mesh.groups['Plinth']]
 box=[]
 for ids in panels:
  points=mesh.p[ids]
  i=int(np.argmax(np.linalg.norm(points-points.mean(0),axis=1)))
  distances=np.full(len(ids),np.inf)
  for _ in range(min(16,len(ids))):
   box.append(ids[i])
   distances=np.minimum(distances,((points-points[i])**2).sum(1))
   i=int(distances.argmax())
 p=mesh.parts
 return dict(Box=box,Driver=p['rim'][:48],Motor=p['motor'][48:96],Coil=p['former'][-48:])

class Tracker:
 def __init__(self,mesh):
  self.mesh=mesh
  marks=landmarks(mesh)
  # Include the real outer skin for the displacement gauge.
  outer=sum(mesh.panels.values(),[]) if mesh.panels else mesh.groups['Scroll']
  if mesh.kit:outer=outer+[mesh.tip]
  self.ids,idx=np.unique(np.array(sum(marks.values(),[])+outer,'u4'),return_inverse=True)
  self.lookup=np.full(mesh.count,-1,int);self.lookup[self.ids]=np.arange(len(self.ids))
  self.targets={k:self.lookup[v] for k,v in marks.items()}
  self.rest=mesh.p[self.ids].astype('d')
  self.buffer=buf(bytes(len(self.ids)*16))
  self.bind,self.pipes=kernels('landmarks.wgsl',[('read-only-storage',state),('read-only-storage',buf(self.ids)),('storage',self.buffer)],['gather'])
  self.reset()
 def reset(self):
  self.bursts=0;self.glow_until=-1
  self.frame={key:fixed for key in self.targets}
  self.points=self.rest
  self.previous=None
 def encode(self,e,out,start):
  cp=e.begin_compute_pass();cp.set_bind_group(0,self.bind)
  cp.set_pipeline(self.pipes[0]);cp.dispatch_workgroups((len(self.ids)+127)//128);cp.end()
  e.copy_buffer_to_buffer(self.buffer,0,out,start,self.buffer.size)
 def update(self,points):
  self.previous=None;self.points=np.asarray(points,dtype='d')
  for k,ids in self.targets.items():
   self.frame[k]=fit(self.rest[ids],self.points[ids],self.frame[k])
 def recorded(self,raw):
  if raw is self.previous:return
  self.update(np.frombuffer(raw,'f').reshape(-1,16)[self.ids,:3])
  self.previous=raw
 def measured(self,part):
  ids=self.lookup[part]
  return self.frame['Box'].local(self.points[ids])-self.rest[ids]
