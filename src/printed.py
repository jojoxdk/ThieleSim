"""Mass, surface loads and cohesive bonds for printed shells."""
import math
import numpy as np
import fast_simplification
import printmesh
from materials import panels

def reduce_shell(p,f,budget):
 if len(f)>budget:
  lo,hi=p.min(0),p.max(0)
  p,f=fast_simplification.simplify(p.copy(),f.copy(),target_count=budget,agg=7)
  # Quadric collapses at crisp corners can extend beyond the source
  # envelope. Respect the original part bounds when building the mesh.
  p=np.clip(p,lo,hi)
 # Remove slivers collapsed by the decimator. Retain the mass of the
 # original solid even if a sharp edge was lost in the reduction.
 p,idx=np.unique(p.round(4),axis=0,return_inverse=True)
 f=idx[f]
 i,j,k=f.T
 f=f[(i!=j)&(j!=k)&(k!=i)]
 if len(f)<4:raise ValueError('Part too small for the simulation mesh')
 idx,f=np.unique(f.ravel(),return_inverse=True)
 return p[idx]*.001,f.reshape(-1,3)

def contacts(samples,faces,xyz,tolerance):
 # Test point to projected triangle rather than vertex to vertex. Two
 # matching flats often have completely different tessellations.
 triangles=xyz[faces]
 lo=triangles.min(1)-tolerance;hi=triangles.max(1)+tolerance
 a,b,c=triangles.transpose(1,0,2)
 u=b-a;v=c-a;normal=np.cross(u,v)
 denom=np.einsum('ij,ij->i',normal,normal)
 normal/=np.maximum(denom[:,None],1.e-25)
 for start in range(0,len(samples),64):
  group=samples[start:start+64]
  p=xyz[group,None,:]
  mask=(lo[:,0]<=p[:,:,0])&(hi[:,0]>=p[:,:,0])
  for k in (1,2):mask&=(lo[:,k]<=p[:,:,k])&(hi[:,k]>=p[:,:,k])
  j,f=np.where(mask)
  if not len(j):continue
  diff=xyz[group[j]]-a[f]
  def dot(p,q):return np.einsum('ij,ij->i',p,q)
  s=dot(np.cross(diff,v[f]),normal[f]);t=dot(np.cross(u[f],diff),normal[f])
  error=np.abs(dot(diff,normal[f]))*np.sqrt(denom[f])
  hits=np.flatnonzero((s>=-.002)&(t>=-.002)&(s+t<=1.002)&(error<=tolerance)&(denom[f]>1.e-24))
  used=set()
  for k in hits[np.argsort(error[hits])]:
   i=int(group[j[k]])
   if i in used:continue
   used.add(i)
   yield i,faces[f[k]],error[k]


def build(a,seats,add,tie):
 b=a.b
 parts=printmesh.geometry(b)
 stock=panels[b.panel]
 # A closed mesh with many through-holes needs more faces per vertex.
 # Reserve both rims of each hole before distributing the remaining detail.
 faces=np.array([len(f) for _,p,f,up,v in parts])
 holes=np.array([max(0,1+len(f)//4-len(p)//2) for _,p,f,up,v in parts])
 reserve=np.minimum(faces,holes*18)
 limit=18000
 if reserve.sum()>limit*.65:reserve=reserve*(limit*.65/reserve.sum())
 weights=(faces-reserve)**.87/(1+holes*.025)
 budgets=np.maximum(32,(reserve+(limit-reserve.sum())*weights/max(1,weights.sum())).astype(int))
 a.printBonds={};a.printReport=[];a.printJoints=[];a.printAxes=[]
 # A nominal wall contains solid perimeters on both sides of an
 # infilled core. Filling the entire CAD volume overstates heavy bases.
 solids=[];loads=[];areas=[]
 for (name,raw,tri,up,volume),budget in zip(parts,budgets):
  p,f=reduce_shell(raw,tri,int(budget))
  u,v,w=p[f].transpose(1,0,2)
  area=.5*np.cross(v-u,w-u)
  sizes=np.linalg.norm(area,axis=1)
  gauge=2*volume/(sizes.sum()*1e6)
  perimeter=min(1.,2*b.walls*b.line/max(gauge,.01))
  fill=perimeter+(1-perimeter)*b.infill*.01
  mass=volume*1e-9*stock.rho*fill
  ids=np.asarray(add(name,p,mass))
  solids.append((name,ids,ids[f]))
  a.printAxes.append((ids,up))
  allocation=np.bincount(f.ravel(),np.repeat(sizes,3),minlength=len(p))
  allocation=np.maximum(allocation,.08*allocation.mean())
  for i,m in zip(ids,mass*allocation/allocation.sum()):a.mass[i]=m
  # The interior skin faces into the chamber. Approximate the loaded
  # patches from an interior sample. Do not load a dry base or grille.
  if not any(s in name for s in ('Foot','Tilt','Grille','Base')):
   inside=np.array([0.,0.,-.45*abs(p[:,2].min())])
   mask=np.einsum('ij,ij->i',area,inside-(u+v+w)/3)>0
   load=np.zeros_like(p)
   np.add.at(load,f[mask].ravel(),np.repeat(-area[mask]/3,3,axis=0))
   loads.append((ids,load))
   areas.append(np.linalg.norm(load,axis=1))
  # Triangulated skin plus fold-resistant opposite corners. Rest spans
  # rotate with their real neighbours, including after a layer separates.
  a.faces.extend((*t,0) for t in ids[f].tolist())
  edges={};cross=[]
  for i,j,k in f.tolist():
   for x,y,z in [(i,j,k),(j,k,i),(k,i,j)]:
    key=(min(x,y),max(x,y))
    if key in edges:
     other=edges[key]
     if other!=z:cross.append((other,z))
    else:edges[key]=z
  pairs=np.asarray(list(edges)+cross)
  left,right=pairs.T
  delta=p[right]-p[left];length=np.linalg.norm(delta,axis=1)
  direction=np.abs(delta@up)/np.maximum(length,1.e-10)
  center=.5*(p[left]+p[right])
  seam=np.cos(np.arctan2(center[:,1],center[:,0])-math.radians(b.seam))>.999
  # Coupon values, if specified, are in-plane ultimate stresses in MPa.
  strength=(b.coupon or 1000*stock.E*stock.yield_strain)*1.e6
  cohesion=b.bond*(1-.36*b.moisture)*np.clip(1.12-.25*b.layer/b.line,.55,1.)
  modulus=stock.E*1e9*(1-(1-stock.cross)*direction**2)*fill
  strength=strength*(1-(1-cohesion)*direction**2)*np.where(seam,.8,1.)*fill
  onset=strength/modulus*length
  release=onset+np.maximum(.00004,stock.tear*length)*(.7+cohesion*.3)
  for (i,j),d,z,E,start,end in zip(ids[pairs].tolist(),length,direction,modulus,onset,release):
   if d<1.e-8:continue
   tie(i,j,1.e6,start,17 if z>.6 else 16)
   a.printBonds[tuple(sorted((i,j)))]=(E,end)
  a.printReport.append(dict(name=name,faces=len(f),original=len(tri),grams=mass*1000,
    mean_mm=gauge,axis=up.tolist(),volume_mm3=volume,layer_links=int((direction>.6).sum())))
 if len(a.p)>16384:raise ValueError('Print exceeds the node budget')
 # Balance the lumped pressure reaction with the annular aperture.
 # Unbalanced area otherwise lets pressure propel a closed cabinet.
 if not loads:raise ValueError('No chamber wall')
 net=sum(load.sum(0) for _,load in loads)+[0.,0.,24*math.sin(math.tau/48)*(.84*b.outer*.0005)**2]
 total=sum(t.sum() for t in areas)
 if not total:raise ValueError('No interior surface')
 for (ids,load),area in zip(loads,areas):
  for i,t in zip(ids,load-net*area[:,None]/total):a.load[i][4:7]=t
 def joint(i,j):
  # Coincident vertices have no gauge length for a strain law. The
  # other triangle corners carry the shear across the bonded patch.
  if math.dist(a.p[i],a.p[j])<.0001:return
  tie(int(i),int(j),3.e5,.09)
  a.printJoints.append((int(i),int(j)))
 # Only join near the shared surfaces. Never bond a whole return tube
 # alongside its neighbours just because the air passage is narrow.
 xyz=np.asarray(a.p)
 body=np.vstack([f for name,ids,f in solids if 'Grille' not in name])
 support=list(contacts(np.array(seats),body,xyz,.003))
 if len(support)<12:raise ValueError('Driver seat misses the mesh. Check baffle and center.')
 for i,face,d in support:
  for j in face:joint(i,j)
 a.printReport[0]['seat_samples']=len(support)
 for n,(name,ids,faces) in enumerate(solids[1:],1):
  old=np.concatenate([s[1] for s in solids[:n]])
  targets=np.vstack([s[2] for s in solids[:n]])
  limit=.00065
  if 'Grille' in name:limit=.0015
  hits=list(contacts(ids,targets,xyz,limit))+list(contacts(old,faces,xyz,limit))
  if 'Return' in name or 'Lid' in name:
   z=xyz[ids,2].min()+.012
   hits=[r for r in hits if xyz[r[0],2]<z]
  if not hits:raise ValueError('No surface contact for '+name+'. Check assembly transforms.')
  for i,face,d in hits:
   for j in face:joint(i,j)
  a.printReport[n]['joint_count']=len(hits)
  a.printReport[n]['max_join_mm']=1000*max(d for i,face,d in hits)
 ids=np.asarray(a.parts['cabinet'])
 p=np.asarray(a.p)[ids];lo=p.min(0);hi=p.max(0)
 a.H=-lo[1]
 a.micMouth=np.array([0.,.001*printmesh.examples[b.print_id-1][4] if b.print_id else .5*lo[1],0.])
 for j,(left,right) in enumerate([('Left','Right'),('Bottom','Top'),('Back','Baffle')]):
  t=(p[:,j]-lo[j])/(hi[j]-lo[j])
  a.panels[left]=ids[t<.22].tolist();a.panels[right]=ids[t>.78].tolist()

