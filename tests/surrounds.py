"""Validate the installed meridians and the physical path into every flange."""
from assembly import Assembly,K
from designs import library
import numpy as np

def validate(a):
 assert len(a.rollers)==len(a.prefixes)
 for index,prefix in enumerate(a.prefixes):
  lip,rim,links=a.rollers[index]
  rows=np.array(a.parts[prefix+'surround']).reshape(17,2,K)
  assert links.shape==(K,36) and np.all(links>0)
  assert (a.mass[rows]>0).all()
  assert np.all(np.diff(rows,axis=2)==1)
  paths=np.concatenate([np.tile(lip+np.arange(K),(1,2,1)),rows,np.tile(rim+np.arange(K),(1,2,1))])
  point=a.p[paths]
  skins=np.diff(point,axis=0)
  assert np.all((skins[:,0]*skins[:,1]).sum(2)>0)
  section=a.sections[index]['surround']
  # Subtracting two stored positions costs up to one ULP at cabinet scale.
  tolerance=max(6.e-8,np.spacing(np.abs(point).max()))
  assert np.allclose(np.linalg.norm(point[1:-1,0]-point[1:-1,1],axis=2),section.t,atol=tolerance)
  direction=-1 if a.b.family=="opposed" else 1
  assert (np.max(direction*(point[:,:,:,2]-point[0,:,:,2]),axis=0)>0).all()
  assert np.all(np.linalg.norm(skins,axis=3)>1.e-7)
  # The volume must be closed at both adhesive lands, including the wrap seam.
  tri=a.faces[np.isin(a.faces[:,3],[2,10,11])&np.isin(a.faces[:,:3],rows).any(1),:3]
  assert len(tri)==K*18*4
  edges=np.sort(np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1)
  assert np.all(np.unique(edges,axis=0,return_counts=True)[1]==2)
  actual=a.p[tri].astype(float)-point[0,0].mean(0)
  volume=np.einsum('ij,ij->',actual[:,0],np.cross(actual[:,1],actual[:,2]))/6.
  assert abs(volume)>.55*section.t*a.sheetData[prefix+'surround'][1]
 for head,coil,pole,edge,center in getattr(a,'heads',[]):
  assert len(coil)==len(pole)==len(edge)==24
  if a.b.family=='opposed' and head.name=='Midrange':
   # The annular skin ends on another full row. Its inner roll seals
   # against the tweeter post, leaving the bore unobstructed.
   assert center-edge[0]==119
   inside=range(center-23,center+1)
   post=set(a.groups['Grille'])
   assert sum(i in post and j in inside and law[3]==21 for (i,j),law in a.pairs.items())==72
   points=a.p[list(inside)]
   assert np.min(np.linalg.norm(points-points.mean(0),axis=1))>.014
  else:assert center-edge[0]==120
  links=[(i,j) for (i,j),law in a.pairs.items() if law[3]==21 and j in edge and i<edge[0]]
  assert len(links)==72
  assert np.all(np.isfinite(a.p[edge]))
  assert np.all(a.mass[edge]>0)

if __name__=='__main__':
 for i,b in enumerate(library):
  try:validate(Assembly(b))
  except Exception:
   print(i,b.name,flush=True)
   raise
 print('PASS',len(library),'assemblies')
