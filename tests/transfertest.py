"""Vulkan coupon tests. Fixture holds isolated hot wire samples against a free sheet."""
from workmodel import *
from designs import library
def check(design):
 m=Model(library[design]);m.attach(55,0);a=m.mesh
 params[3,:3]=0
 params[44,0]=50
 for part in ['lead','winding']:
  i,j=a.parts[part][23:25]
  edge=a.damage[tuple(sorted((i,j)))]
  for strain in [.46,.62,1.6]:
   m.reset();y=m.initial.copy()
   y[j,:3]+=strain*(a.p[j]-a.p[i])
   q.write_buffer(state,0,y);m.run(1)
   broken=int.from_bytes(q.read_buffer(cuts,4*edge,4),'little')
   print(part,strain,broken,flush=True)
   assert broken==int(strain>2.8*.525)
 def contact(part,mat,enabled=1,offset=0.,steps=1):
  m.reset();params[46,3]=enabled
  ids=a.parts[part][23:38];i=ids[0]
  for pair,index in a.damage.items():
   if set(ids).intersection(pair):q.write_buffer(cuts,4*index,bytes([1,0,0,0]))
  faces=a.faces[a.faces[:,3]==mat,:3]
  face=faces[len(faces)//3]
  p=a.p[face];normal=np.cross(p[1]-p[0],p[2]-p[0])
  wire=m.initial[ids].copy()
  wire[:,8]=990
  for t in range(steps):
   # Tangency, not interpenetration. Follow the sheet as it recoils.
   normal=np.cross(p[1]-p[0],p[2]-p[0])
   tangent=a.nodes[i,14]+(.006*m.b.outer*.0005 if mat==2 else .00006)
   wire[:,:3]=np.array([(h,k,6-h-k) for h in range(1,6) for k in range(1,7-h)])/6@p+(tangent+offset)*normal/np.linalg.norm(normal)
   q.write_buffer(state,64*i,wire)
   m.run(1)
   y=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
   p=y[face,:3]
   if y[face,12].max()>0:break
  print(part,mat,enabled,offset,t+1,y[i,8],y[face,8],y[face,12].max(),flush=True)
  return y[i,8],y[face,8].max(),y[face,12].max()
 for part,mat in [('winding',12),('lead',12),('lead',5),('winding',6),('winding',5),('winding',2)]:
  cold=contact(part,mat,0)
  far=contact(part,mat,1,.004)
  hot=contact(part,mat)
  assert hot[1]>max(cold[1],far[1]) and hot[0]<cold[0]
  # Allow sustained contact through thermal induction. 2400 steps at 50x = 2.5 thermal seconds.
  assert contact(part,mat,steps=2400)[2]>0
 print('PASS')
if __name__=='__main__':check(0)
