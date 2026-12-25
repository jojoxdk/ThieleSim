"""Check the stamped rear shelf against the last folds of the active spider."""
import numpy as np
from assembly import Assembly
from designs import library

def check(a):
 motor=np.array(a.parts['motor'][:48])
 basket=np.asarray(a.parts['basket'])
 faces=a.faces[a.faces[:,3]==18,:3]
 shelf=faces[np.isin(faces,motor).any(1)]
 assert len(shelf)==96,a.b.name
 lip=np.intersect1d(shelf,basket)
 assert len(lip)==48
 assert np.all(a.mass[lip]>0)
 for face in shelf:
  for i,j in zip(face,np.roll(face,1)):
   assert tuple(sorted((i,j))) in a.damage
 if not a.parts['spider']:return
 outer=a.p[lip]
 inner=a.p[motor]
 cloth=a.p[a.parts['spider']].reshape(-1,48,3)
 def radius(points):return np.linalg.norm(points[...,:2]-[0,a.cy],axis=-1)
 t=(radius(cloth)-radius(inner))/(radius(outer)-radius(inner))
 assert np.all(t<1),a.b.name
 back=inner[:,2]+np.clip(t,0,1)*(outer[:,2]-inner[:,2])
 clearance=cloth[:,:,2]-back
 assert np.all(clearance>.5*a.sections[0]['spider'].t),(a.b.name,clearance.min())
 print(a.b.name,round(1000*clearance.min(),3),'mm')

if __name__=='__main__':
 for b in library:check(Assembly(b))
