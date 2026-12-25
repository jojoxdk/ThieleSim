"""Geometric checks on the original print meshes, independent of the reduced shell."""
import numpy as np
import printmesh

def raster(p,f,shape):
 # A vertical ray crosses a solid at alternating heights. A generic
 # fractional offset on the grid avoids rays through shared vertices.
 events=np.zeros(shape,bool)
 triangle=p[f]
 low=np.ceil(triangle.min(1)).astype(int)
 high=np.floor(triangle.max(1)).astype(int)
 a,b,c=triangle.transpose(1,0,2)
 u=b-a;v=c-a
 det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
 valid=(low[:,0]<=high[:,0])&(low[:,1]<=high[:,1])&(abs(det)>1.e-12)
 for k in np.flatnonzero(valid):
  x0,y0=low[k,:2];x1,y1=high[k,:2]+1
  x=np.arange(x0,x1)[:,None]-a[k,0]
  y=np.arange(y0,y1)-a[k,1]
  s=(v[k,1]*x-v[k,0]*y)/det[k]
  t=(u[k,0]*y-u[k,1]*x)/det[k]
  i,j=np.nonzero((s>=0)&(t>=0)&(s+t<=1))
  z=np.ceil(a[k,2]+u[k,2]*s[i,j]+v[k,2]*t[i,j]).astype(int)
  events[i+x0,j+y0,z]^=True
 return np.bitwise_xor.accumulate(events,axis=2)

def reach(air,source):
 # One graph vertex per uninterrupted vertical run. Flood by joining
 # runs across common faces. Corner contacts do not conduct flow.
 start=air.copy()
 start[:,:,1:]&=~air[:,:,:-1]
 labels=np.cumsum(start,dtype='i4').reshape(air.shape)
 parent=np.arange(int(labels.flat[-1])+1,dtype='i4')
 for x,y in ((np.s_[1:,:,:],np.s_[:-1,:,:]),(np.s_[:,1:,:],np.s_[:,:-1,:])):
  overlap=air[x]&air[y]&(start[x]|start[y])
  left=labels[x][overlap];right=labels[y][overlap]
  while True:
   i=parent[left];j=parent[right]
   if np.array_equal(i,j):break
   np.minimum.at(parent,np.maximum(i,j),np.minimum(i,j))
   while not np.array_equal(parent,parent[parent]):parent=parent[parent]
 labels[~air]=0
 root=parent[labels[source]]
 return (parent[labels]==root) if root else np.zeros_like(air)

def audit(b,spacing=1.5):
 if not b.printed:raise ValueError('Select a print')
 parts=printmesh.geometry(b)
 points=np.vstack([p for _,p,*_ in parts])
 step=max(.25,float(spacing),np.ptp(points,axis=0).max()/180)
 origin=points.min(0)-step*np.array([3.2357,3.3891,3.6923])
 shape=tuple(np.ceil((points.max(0)-origin)/step).astype(int)+5)
 if sum(len(f) for _,_,f,*_ in parts)>150000:raise ValueError('Section check limited to 150k source triangles')
 solid=np.zeros(shape,bool);overlap=0;odd=0
 for _,p,f,*_ in parts:
  part=raster((p-origin)/step,f,shape)
  odd+=int(part[:,:,-1].sum())
  overlap+=int((part&solid).sum())
  solid|=part
 x,y,z=[origin[j]+np.arange(n)*step for j,n in enumerate(shape)]
 r2=x[:,None]**2+y[None,:]**2
 # Close only the circular mouth occupied by the driver's sealing land.
 # Deliberately leave vents and missing plugs open.
 throat=r2<(.32*b.outer)**2
 front=np.argmin(abs(z))
 opened=1.-solid[:,:,front][throat].mean() if throat.any() else 0.
 disk=r2<(.48*b.outer)**2
 blocked=solid.copy();blocked[:,:,front]|=disk
 seed=tuple(int(np.argmin(abs(t-goal))) for t,goal in zip((x,y,z),(0.,0.,-.37*b.outer)))
 cavity=reach(~blocked,seed)
 exterior=bool(cavity[0,0,0])
 # Chord lengths are sampled along the print-check Z rays. Curved
 # surfaces and grazing incidence prevent interpreting them as calipers.
 starts=solid[:,:,1:]&~solid[:,:,:-1]
 ends=solid[:,:,:-1]&~solid[:,:,1:]
 chords=np.nonzero(ends)[2]-np.nonzero(starts)[2] if not odd else []
 low=float(np.percentile(chords,5)*step) if len(chords) else None
 return dict(grid_mm=step,odd_rays=odd,overlap_ml=overlap*step**3/1000,
             axial_chord_p05_mm=low,center_clear=bool(cavity[seed]),front_open_fraction=float(opened),
             reaches_exterior=exterior,expected_vent=bool(b.area),
             trapped_litres=None if exterior or not cavity[seed] else float(cavity.sum()*step**3/1.e6),
             note='Grid estimate. Open paths include vents, leaks and unresolved features. Check multiple spacings.')

