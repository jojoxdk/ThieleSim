"""Breakable impact props. Positions are in metres, link stiffness in N/m."""
import math
from functools import lru_cache
import numpy as np

# Dynamic rows are saved with a take. The immutable mesh is regenerated.
BASE=650000
POINTS=4096
BONDS=28000
FACES=8000
KINDS=('Baseball','.50 lead','Marble')
# specific heat, surface friction, yield strain, rupture strain
STOCK=((1650,.54,.13,.54),(1350,.46,.24,.78),(1830,.55,.38,1.6),
       (1400,.42,.07,.27),(128,.32,.035,.49),(470,.35,.028,.48),(840,.19,1.,.095))
# Leather, winding, rubber pill, cotton stitches, lead, steel
class Mesh:
 def __init__(self):
  self.xyz=[];self.props=[];self.faces=[];self.links={};self.thread=[];self.yarn=[];self.bedding=[]
 def row(self,p,mass,radius,material):
  ids=np.arange(len(self.xyz),len(self.xyz)+len(p))
  cp,mu,*_=STOCK[material]
  self.xyz.extend(p);self.props.extend([(len(p)/mass,radius,material,cp)]*len(p))
  return ids
 def link(self,i,j,k,stock,limit=None):
  pair=min(i,j),max(i,j)
  if pair not in self.links:
   _,_,yield_at,tear=STOCK[stock]
   self.links[pair]=(len(self.links),k,stock,yield_at,limit or tear)
  return self.links[pair][0]
 def face(self,i,j,k,stock,stiff):
  edges=[self.link(u,v,stiff,stock) for u,v in ((i,j),(j,k),(k,i))]
  self.faces.append((i,j,k,stock,*edges,0))
 def band(self,a,b,stock,k):
  i=j=0
  while i<len(a) or j<len(b):
   p=a[i%len(a)];q=b[j%len(b)]
   if (i+1)*len(b)<=(j+1)*len(a):
    i+=1;self.face(p,q,a[i%len(a)],stock,k)
   else:
    j+=1;self.face(p,q,b[j%len(b)],stock,k)
 def attach(self,a,b,count,k,stock,limit):
  pos=np.array(self.xyz)
  for i in a:
   d=pos[b]-pos[i]
   for j in np.argpartition((d*d).sum(1),count)[:count]:
    if i!=b[j]:self.link(i,b[j],k,stock,limit)
 def shell(self,radius,n,mass,stock,k):
  rows=[]
  for j in range(n+1):
   lat=math.pi*(j/n-.5)
   size=max(1,round(2*n*math.cos(lat)))
   t=np.arange(size)*math.tau/size
   p=radius*np.column_stack([np.cos(t)*math.cos(lat),np.sin(t)*math.cos(lat),np.full(size,math.sin(lat))])
   rows.append(p)
  ids=self.row(np.vstack(rows),mass,radius*1.65/n,stock)
  rings=np.split(ids,np.cumsum(list(map(len,rows)))[:-1])
  for a,b in zip(rings,rings[1:]):
   if len(a)==1 or len(b)==1:
    pole,ring=(a,b) if len(a)==1 else (b,a)
    for i,j in zip(ring,np.roll(ring,1)):self.face(i,j,pole[0],stock,k)
   else:self.band(a,b,stock,k)
  return ids
 def winding(self,inner,radius,turns,count,axis,mass):
  # Constant pitch on a sphere. Sample by length so pole turns have
  # approximately the same mass per metre as the equatorial turns.
  u=np.linspace(.02,.98,4097)
  lat=math.pi*(u-.5);lon=math.tau*turns*u
  path=radius*np.stack([np.cos(lon)*np.cos(lat),np.sin(lon)*np.cos(lat),np.sin(lat)],1)
  arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
  s=np.linspace(0,arc[-1],count)
  points=np.stack([np.interp(s,arc,x) for x in path.T],1)
  width=radius*math.pi/(2*turns)
  ids=self.row(np.roll(points,axis,1),mass,width,1)
  for i,j in zip(ids,ids[1:]):
   self.yarn.append((i,j,self.link(i,j,53000,1,.64),width))
  # Weaker inter-turn ties and shear stitches can release without
  # severing the continuous yarn. Each bundle still carries its own mass.
  phase=np.interp(s,arc,u)
  for i,k in enumerate(np.searchsorted(phase,phase+1/turns)):
   if k<count and k>i+2:
    for j in (k-1,k):self.link(ids[i],ids[j],11500,1,.38)
  # Use the same four bearing points for the fibre frame and load path.
  pos=np.array(self.xyz)
  for i in ids:
   d=pos[inner]-pos[i]
   bed=inner[np.argpartition((d*d).sum(1),4)[:4]]
   self.bedding.append((i,bed))
   for j in bed:self.link(i,j,26000,1,.49)
  return ids
 def baseball(self,legacy):
  pill=self.shell(.013,7,.024,2,65000)
  self.attach(pill,pill,12,24000,2,1.25)
  if legacy:
   # Saved 29.5.0 takes index both the old shell nodes and their links.
   wool=self.shell(.025,10,.047,1,45000)
   yarn=self.shell(.033,15,.048,1,34000)
   self.attach(wool,pill,6,45000,1,1.05)
   self.attach(yarn,wool,5,43000,1,.86)
  else:
   wool=self.winding(pill,.0168,8,224,0,.022)
   twist=self.winding(wool,.0237,11,403,1,.031)
   yarn=self.winding(twist,.0308,15,750,2,.042)
  # Two complementary covers. Sample the curved seam by arc length so
  # the stitch spacing stays uniform at the tightest turns.
  theta=np.linspace(0,math.tau,2161)
  def sphere(t,lat):
   return np.column_stack((np.cos(t)*np.cos(lat),np.sin(t)*np.cos(lat),np.sin(lat)))
  curve=sphere(theta,.91*np.cos(2*theta))
  arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve,axis=0),axis=1))]
  seam=[];sizes=[108,96,80,68,56,44,32,20,10]
  for side in (-1,1):
   rings=[]
   for j,count in enumerate(sizes):
    u=j/len(sizes);a=np.arange(count)/count
    t=np.interp(a*arc[-1],arc,theta)*(1-u)+math.tau*a*u
    lat=.91*np.cos(2*t)
    lat+=(side*math.pi/2-lat)*u+side*.014*(1-u)
    rings.append(.03665*sphere(t,lat))
   rings.append(np.array([[0.,0.,side*.03665]]))
   ids=self.row(np.vstack(rings),.013,.00245,0)
   rows=np.split(ids,np.cumsum(sizes))
   seam.append(rows[0])
   for a,b in zip(rows,rows[1:-1]):self.band(a,b,0,10000)
   for i,j in zip(rows[-2],np.roll(rows[-2],1)):self.face(i,j,rows[-1][0],0,10000)
   for row in rows[:-1]:
    for i,k in zip(row,np.roll(row,2)):self.link(i,k,1300,0,.85)
   self.attach(ids,yarn,3,8500,0,.27 if legacy else .36)
  for i,j,k in zip(*seam,np.roll(seam[1],1)):
   for end in (j,k):
    self.thread.append((i,end,self.link(i,end,6200,3,None if legacy else .41),3))
 def marble(self):
  mass=2500*math.tau*2/3*.008**3
  shell=self.shell(.008,12,mass*.68,6,48000)
  self.glass_surface=len(shell)
  core=self.shell(.0045,7,mass*.32,6,52000)
  self.attach(shell,core,4,24000,6,.12)
  self.attach(core,core,14,27000,6,.14)
  # Chords support the solid interior against local shell collapse.
  pos=np.array(self.xyz)
  for i in shell:
   d=pos[shell]+pos[i]
   for j in np.argpartition((d*d).sum(1),5)[:5]:
    self.link(i,shell[j],33000,6,.085)
 def slug(self):
  # Bare round-nose slug with solid concentric layers. Volume sets mass.
  rows=[];start=len(self.xyz)
  for j in range(9):
   z=.003*j-.012;r=.00635*(1.,1.,1.,1.,1.,1.,.94,.77,.42)[j]
   t=np.arange(12)*math.tau/12
   p=np.vstack((np.column_stack([np.cos(t)*r,np.sin(t)*r,np.full(12,z)]),[0.,0.,z]))
   ids=self.row(p,math.pi*r*r*.003*11340,.0018,4)
   if rows:self.band(rows[-1][:-1],ids[:-1],4,180000)
   if j in (0,8):
    for i,k in zip(ids[:-1],np.roll(ids[:-1],1)):self.face(i,k,ids[-1],4,135000)
   for i in ids[:-1]:self.link(i,ids[-1],110000,4)
   rows.append(ids)
  ids=np.arange(start,len(self.xyz))
  self.attach(ids,ids,12,120000,4,.57)
 def plate(self):
  # A free standing 360 x 288 x 14 mm plate on two broad feet.
  start=len(self.xyz)
  pts=np.array([[x*.012,y*.012,z] for z in (-.007,.007) for y in range(-12,13) for x in range(-15,16)])
  ids=self.row(pts,.36*.288*.014*7850,.006,5).reshape(2,25,31)
  def quads(q):
   for a,b in zip(q,q[1:]):
    for i,j,u,v in zip(a,a[1:],b,b[1:]):
     self.face(i,j,u,5,2050000);self.face(j,v,u,5,2050000)
     self.link(i,v,1600000,5)
  for q in (*ids,ids[:,:,0],ids[:,:,-1],ids[:,0],ids[:,-1]):quads(q)
  for a,b in zip(*ids):
   for i,j in zip(a,b):self.link(i,j,2400000,5)
  # Carry transverse shear through both skins, including the interior.
  for side in (ids,ids.transpose(0,2,1)):
   for row in side.transpose(1,0,2):
    for a,b in zip(row[0,1:],row[1,:-1]):self.link(a,b,1650000,5)
    for a,b in zip(row[1,1:],row[0,:-1]):self.link(a,b,1650000,5)
  for x in (-.12,.12):
   path=np.array([[x+dx,-.144,z] for z in (-.06,-.04,-.02,.02,.04,.06) for dx in (-.009,.009)])
   foot=self.row(path,.31,.006,5).reshape(-1,2)
   quads(foot);self.attach(foot[2:4].ravel(),ids[:,:2].ravel(),4,1700000,5,.36)
 def finish(self):
  self.xyz=np.array(self.xyz,'f');self.props=np.array(self.props,'f')
  self.mass=1./self.props[:,0]
  assert len(self.xyz)<=POINTS and len(self.links)<=BONDS and len(self.faces)<FACES
  bonds=[];coeff=[]
  for (i,j),(idx,k,mat,yield_at,tear) in self.links.items():
   length=np.linalg.norm(self.xyz[i]-self.xyz[j])
   assert i!=j and length>1.e-6
   bonds.append((i,j,length,k));coeff.append((yield_at,tear,mat,.16 if mat in (4,5) else .27))
  self.bonds=np.array(bonds,'f');self.coeff=np.array(coeff,'f')
  # Bound incident stiffness and damping per node for the explicit tick.
  ends=self.bonds[:,:2].astype(int)
  def scale(values,budget):
   total=np.bincount(ends.ravel(),weights=values.repeat(2))
   return np.minimum(1.,budget*self.mass/total)[ends].min(1)
  self.bonds[:,3]*=scale(self.bonds[:,3],.95*48000**2)
  drag=self.coeff[:,3]*np.sqrt(self.bonds[:,3]/self.props[ends,0].sum(1))
  self.coeff[:,3]*=scale(drag,.52*48000)
  damping=drag*scale(drag,.52*48000)
  self.rest=np.column_stack([self.xyz,np.bincount(ends.ravel(),weights=damping.repeat(2))/(48000*self.mass)])
  self.faces=np.array(self.faces,'f');self.thread=np.array(self.thread,'f')
  # Split the steel edge normals by side. Oriented incident triangles
  # share one normal on each continuous surface, even on two-sided skins.
  self.yarn=np.array(self.yarn,'f')
  tri=self.faces[:,:3].astype(int)
  a,b,c=self.xyz[tri].transpose(1,0,2)
  n=np.cross(b-a,c-a)
  axis=abs(n).argmax(1)
  plate=self.faces[:,3]==5
  sign=np.sign(np.where(plate,n[np.arange(len(n)),axis],(a*n).sum(1)))
  key=tri+np.where(plate,axis+1,0)[:,None]*POINTS
  _,groups=np.unique(key.ravel(),return_inverse=True)
  self.normals=np.zeros((len(tri),4),'f')
  self.normals[:,:3]=groups.reshape(-1,3)
  self.normals[:,3]=sign
  self.smooth=np.zeros((len(self.xyz),4),'f')
  self.smooth[tri.ravel(),0]=groups
  for i,bed in self.bedding:self.smooth[i]=bed
  order=groups.argsort(kind='stable')
  self.incident=np.zeros((len(order),4),'f')
  self.incident[:,0]=order//3
  ends=np.bincount(groups).cumsum()
  self.ranges=np.zeros((len(ends),4),'f')
  self.ranges[:,0]=np.r_[0,ends[:-1]]
  self.ranges[:,1]=ends
  assert len(ends)<8000
  self.vertices=len(tri)*12+len(self.thread)*144+len(self.yarn)*96
  return self

@lru_cache(maxsize=8)
def model(kind,plate,legacy=False):
 m=Mesh()
 if kind==0:m.baseball(legacy)
 elif kind==1:m.slug()
 else:m.marble()
 m.shot=len(m.xyz);m.target=len(m.faces)
 if plate:m.plate()
 return m.finish()


# These rows are shared with the mechanical, raster and replay passes.
def install(m):
 import engine as e
 for row,data in ((688000,m.props),(692096,m.rest),
                  (696192,m.bonds),(724192,m.coeff),(752192,m.faces),(768192,m.thread),(772000,m.yarn),
                  (776101,m.smooth[:m.shot]),(780000,m.normals),(788000,m.ranges),(796000,m.incident),
                  (776100,np.float32([len(m.ranges),len(m.yarn),getattr(m,'glass_surface',0),0]))):
  if data.size:e.q.write_buffer(e.stats,row*16,np.ascontiguousarray(data,'f'))

def launch(solver,kind,origin,velocity,spin=0.,plate=None):
 import engine as e,render
 if solver.live:raise ValueError('Switch to Full 3D to launch')
 m=model(kind,plate is not None)
 install(m)
 axis=np.array(velocity,float);axis/=np.linalg.norm(axis)
 up=np.eye(3)[np.argmin(abs(axis))]
 x=np.cross(up,axis);x/=np.linalg.norm(x)
 rotation=np.array([x,np.cross(axis,x),axis])
 state=np.zeros((len(m.xyz),2,4),'f')
 state[:,0,3]=20.
 offset=m.xyz[:m.shot]@rotation
 state[:m.shot,0,:3]=origin+offset
 state[:m.shot,1,:3]=velocity+np.cross(x*spin*math.tau/60,offset)
 if plate is not None:state[m.shot:,0,:3]=m.xyz[m.shot:]+plate
 cfg=np.float32([[len(m.xyz),len(m.bonds),m.shot,m.target],
                 [len(m.faces),len(m.thread),kind,int(plate is not None)],[20,20,0,0],[0]*4])
 e.q.write_buffer(e.stats,180*16,cfg)
 e.q.write_buffer(e.stats,BASE*16,state)
 e.q.write_buffer(e.stats,658192*16,bytes(len(m.bonds)*16))
 e.q.write_buffer(e.grid,2225000*4,bytes(32))
 e.params[5,0]=-1
 solver.projectile=m
 render.studio.impact=m

def clear(solver):
 import engine as e,render
 solver.projectile=render.studio.impact=None
 e.q.write_buffer(e.stats,180*16,bytes(64))


SNAPSHOT=POINTS*32+BONDS*16

def snapshot():
 import engine as e
 # Keep plastic strain as well as breaks for continuation after a take.
 return np.frombuffer(e.q.read_buffer(e.stats,BASE*16,SNAPSHOT),'u1')

def restore(a,raw):
 import engine as e,render
 if raw is None:
  render.studio.impact=None
  return
 m=model(int(a[45,6]),bool(a[45,7]),a[45,2]==1510)
 if render.studio.impact is not m:install(m)
 render.studio.impact=m
 e.q.write_buffer(e.stats,BASE*16,raw)

def validate(a,raw):
 kind,plate=a[45,6:8]
 if kind not in (0,1,2) or plate not in (0,1):raise ValueError('Invalid impact model')
 m=model(int(kind),bool(plate),a[45,2]==1510)
 if not np.array_equal(a[45,:6],[len(m.xyz),len(m.bonds),m.shot,m.target,len(m.faces),len(m.thread)]) or not np.isfinite(np.frombuffer(raw,'f')).all():
  raise ValueError('Invalid impact frame')
