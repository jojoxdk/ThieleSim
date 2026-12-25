"""Panel-mounted fittings. All masses and connections join the cabinet solve."""
import numpy as np
import math
from shell import circle

# Roles use the cabinet substeps. Each fitting has a real load path back
# to one panel so a split cabinet can carry the pieces away independently.
def fit(a):
 b=a.b
 W,H,D=a.W,a.H,a.D
 a.groups={}
 def row(name,p,m):
  ids=a.add('cabinet',p,m)
  a.groups.setdefault(name,[]).extend(ids)
  return ids
 def tie(i,j,limit=.21):
  a.join(i,j,2.8e6,limit,axis=20)
 def bridge(x,y,mat):
  for h in range(len(x)):
   i,j,k,l=x[h-1],x[h],y[h-1],y[h]
   for u,v in ((i,j),(k,l),(i,k),(i,l),(j,k)):tie(u,v)
   a.faces.extend([(i,k,j,mat),(k,l,j,mat)])
 def screw(ring,panel):
  wall=a.panels[panel];ids=np.array(wall[:len(wall)//2])
  pts=np.asarray([a.p[i] for i in ids])
  for i in ring:
   dist=np.linalg.norm(pts-a.p[i],axis=1)
   for j in np.argsort(dist)[:2]:
    if dist[j]>.00005:tie(i,int(ids[j]),.28)
 def rail(name,path,rad,normal,mat,panel,density,segments=8):
  path=np.array(path);t=np.gradient(path,axis=0)
  axis=np.cross(t,normal);axis/=np.linalg.norm(axis,axis=1)[:,None]
  c=circle(segments);length=np.linalg.norm(np.diff(path,axis=0),axis=1)
  shares=.5*(np.r_[0.,length]+np.r_[length,0.])
  last=None
  for j,(p,weight) in enumerate(zip(path,shares)):
   pts=p+rad*(c[:,:1]*normal+c[:,1:2]*axis[j])
   ids=row(name,pts,weight*math.pi*rad*rad*density)
   if last:bridge(last,ids,mat)
   if j==0 or j==len(path)-1:
    screw(ids[::2],panel)
    for k in range(1,segments-1):
     tie(ids[0],ids[k+1])
     a.faces.append((ids[0],ids[k],ids[k+1],mat))
   last=ids
 if b.family=='guitar':
  # A strap and shaft-mounted knobs share the panel's breakable joints.
  span=min(.095,.54*W)
  path=[[span*x,H+y,-D] for x,y in [(-1,0),(-.84,.022),(-.64,.029),(-.32,.03),(0,.03),(.32,.03),(.64,.029),(.84,.022),(1,0)]]
  rail('Carry strap',path,.008,[0,0,1],44,'Top',1050)
  count=(6,6,9,5,5,7)[b.combo.voice]
  if b.combo.watts==5 and b.combo.inches==8:count=1
  pitch=min(.038,1.56*W/count)
  for x in (np.arange(count)-.5*(count-1))*pitch:
   last=None
   for y,r in ((0.,.008),(.011,.010),(.015,.008)):
    ring=row('Controls',[[x+r*c,H+y,-D*1.60+r*s] for c,s,_ in circle(10)],.004)
    if last:bridge(last,ring,44)
    else:screw(ring[::3],'Top')
    last=ring
   for k in range(1,9):
    tie(last[0],last[k+1])
    a.faces.append((last[0],last[k],last[k+1],43 if b.combo.finish==4 else 47))
 if b.family=='pa':
  # Bent tubular handles and pressed corner guards.
  for sx,side in [(-1,'Left'),(1,'Right')]:
   path=[[sx*(W+dx),dy*H,-D] for dx,dy in
         [(0.,-.27),(.023,-.27),(.036,-.22),(.036,-.11),(.036,0.),(.036,.11),(.036,.22),(.023,.27),(0.,.27)]]
   rail('Carry bar',path,.008,[0,0,1],46,side,1550)
   for sy in (-1,1):
    for z,sign,panel in [(0.,-1,'Baffle'),(-2*D,1,'Back')]:
     depth=min(.22*W,.046)
     corner=np.array([sx*(W+.0018),sy*(H-.0002),z-sign*.002])
     basis=np.diag([-sx,-sy,sign])*depth
     pts=[corner]+[corner+v for v in basis]+[corner+.82*(basis[k-1]+basis[k]) for k in range(3)]
     guide=row('Corner guard',np.asarray(pts),.002*depth**2*3*1280)
     for k in range(3):
      i,j,q,m=guide[0],guide[k+1],guide[(k-1)%3+1],guide[k+4]
      for x,y in ((i,j),(i,q),(j,q),(m,j),(m,q),(m,i)):tie(x,y)
      a.faces.extend([(i,j,m,46),(i,m,q,46)])
     screw(guide[:3],panel)
     screw(guide[3:4],side)
 if b.family=='radio':
  # Thin injection-moulded protective bars arch over the paper surround.
  r=b.outer*.0005
  for y in np.linspace(-.86,.86,9):
   end=r*math.sqrt(1.06**2-y*y)
   path=[[x*end,y*r,r*z] for x,z in [(-1.,.008),(-.94,.142),(-.65,.18),(0.,.19),(.65,.18),(.94,.142),(1.,.008)]]
   rail('Grille',path,.024*r,[0,1,0],47,'Baffle',1090,6)
  for sign in (-1,1):
   path=[[sign*W,y*H,-D] for y in (-.82,-.4,0,.4,.82)]
   rail('Side trim',path,.034*r,[0,0,1],43,'Left' if sign<0 else 'Right',1100,6)
 if b.area:
  # The flare returns over the front of the panel. The actual bore and
  # acoustic end correction are set by the design, independently of trim.
  tube=a.parts['duct'];p=np.asarray([a.p[i] for i in tube[:48]])
  p[:,2]=0.
  center=p.mean(0)
  normal=p-center;normal/=np.linalg.norm(normal,axis=1)[:,None]
  thickness=min(.004,.085*(b.gap if b.kind==2 else b.w)*.001)
  last=None
  for radius,z in [(0.,.1),(.34,.79),(1.,1.),(1.5,.18)]:
   pts=p+thickness*(normal*radius+[0,0,z])
   mass=1150*thickness**2*np.linalg.norm(np.roll(pts,1,axis=0)-pts,axis=1).sum()/2
   lip=row('Port trim',pts,mass)
   if last:bridge(last,lip,46)
   else:screw(lip,'Baffle')
   last=lip
  screw(last[::3],'Baffle')
