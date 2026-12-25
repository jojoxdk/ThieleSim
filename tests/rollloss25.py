from workmodel import *
from designs import library,replace
for rubber in (0,1):
 b=replace(library[40],roll=rubber)
 m=Model(b);m.attach(55.,1000.)
 a=m.mesh;ids=a.parts['surround']
 tri=m.tri[np.isin(m.tri[:,3],[2,10,11])&np.isin(m.tri[:,:3],ids).any(1)]
 row=np.array(ids).reshape(17,2,48)
 cross=[a.damage[tuple(sorted(pair))] for pair in row.transpose(0,2,1).reshape(-1,2)]
 for t in (48,96,192,384,768,1536,3072,4864):
  while m.tick<t:aa=m.run(min(96,t-m.tick))
  mask=np.frombuffer(q.read_buffer(cuts),'u4')
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  assert np.isfinite(x).all()
  torn=np.any(mask[tri[:,4:7]]&1,axis=1)
  print(rubber,t,'torn',torn.sum(),'of',len(tri),'gauge broken',np.count_nonzero(mask[cross]),'roll distance mm',np.percentile(np.linalg.norm(x[ids,:3]-a.p[ids],axis=1)*1000,[10,50,90]).round(2),'char',x[ids,10].max(),'total',aa[73,2],flush=True)
