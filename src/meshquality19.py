import sys
import numpy as np
from designs import library
from assembly import Assembly
def aspects(p,faces):
 q=p[faces[:,:3]]
 d=q-np.roll(q,1,axis=1)
 area=np.linalg.norm(np.cross(d[:,0],d[:,1]),axis=1)
 return np.square(d).sum(2).max(1)/np.maximum(area,1e-18)
if __name__=='__main__':
 for ix in (list(map(int,sys.argv[1:])) or range(len(library))):
  m=Assembly(library[ix])
  f=m.faces[~np.isin(m.faces[:,3],[13,15,16,17])]
  a=aspects(m.p,f)
  print(ix,m.count,len(f),'over 8',sum(a>8),'over 20',sum(a>20),'worst',round(a.max(),1),[(tag,round(float(a[f[:,3]==tag].max()),1),int(sum(a[f[:,3]==tag]>8))) for tag in np.unique(f[a>8,3]).tolist()],flush=True)
