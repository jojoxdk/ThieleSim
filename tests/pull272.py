"""A radiator can still be damaged and repaired through the node grip."""
from workmodel import *
from designs import library
for ix in (40,39):
 m=Model(library[ix]);m.attach(55,0);a=m.mesh
 ids=a.parts['PR cap'];i=ids[5*48]
 keys=[key for (x,y),key in a.damage.items() if x in ids or y in ids]
 params[15]=[*list(a.p[i]+[.025,0,.045]),i];params[14,3]=1.e6
 v=m.run(960)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 f=np.frombuffer(q.read_buffer(cuts),'u4')
 print(ix,'moved mm',np.linalg.norm(x[i,:3]-a.p[i])*1e3,'PR cap cuts',f[keys].sum(),flush=True)
 assert np.isfinite(x).all() and np.linalg.norm(x[i,:3]-a.p[i])>.001 and f[keys].any()
 m.reset()
 assert not np.frombuffer(q.read_buffer(cuts),'u4')[keys].any()
