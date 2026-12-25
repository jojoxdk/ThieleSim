from assembly import Assembly
from designs import library
from meshquality19 import aspects
from skin import build
import sys,numpy as np
for j in list(map(int,sys.argv[1:])) or range(len(library)):
 a=Assembly(library[j])
 tri=np.pad(a.faces,((0,0),(0,4)))
 f,sm,r,ms=build(a,tri)
 f=f[(f[:,7]<100000)|(f[:,7]>=200000)]
 f=f[~np.isin(f[:,3],[13,15,16,17])]
 q=aspects(r[:,:3],f)
 print(j,'samples',len(sm),'faces',len(f),'bad',sum(q>8),'worst',round(float(q.max()),2),[(m,round(float(q[f[:,3]==m].max()),1),int(sum(q[f[:,3]==m]>8))) for m in np.unique(f[q>8,3]).tolist()],flush=True)
 assert np.isfinite(q).all()
 for mat in [6,8,9,18,26]:
  samples=q[f[:,3]==mat]
  if len(samples):assert samples.max()<100,(j,mat,samples.max())
