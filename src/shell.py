"""Physical lofts for special cabinets. All faces are indexed into Assembly."""
import numpy as np
from waveguide import scroll,height,heads,floor
from math import pi
BLUE,STONE,SATIN,BEAD,ENAMEL=37,38,39,40,41

def circle(n):
 angle=np.arange(n)*2*pi/n
 return np.column_stack([np.cos(angle),np.sin(angle),np.zeros(n)])

def construct(a):
 a.cy=0.
 if a.b.special:a.H=floor
 a.inner={};a.fasteners=[];a.panels={};a.seams={}
 a.parts.update(nail=[],liner=[])
 a.prefixes=[''];a.centers[0]=(0.,0.,a.b.outer*.0005)
 a.groups={};a.heads=[];a.headAxes=[]
 def add(name,p,mass):
  ids=a.add('cabinet',p,mass)
  a.groups.setdefault(name,[]).extend(ids)
  return ids
 def tie(i,j,k=1.8e7,limit=.084,role=20):
  a.join(i,j,k,limit,axis=role)
 def bridge(x,y,tag,omit=(),**opts):
  assert len(x)==len(y)
  for h in range(len(x)):
   if h in omit:continue
   i,j,k,l=x[h-1],x[h],y[h-1],y[h]
   for u,v in ((i,j),(k,l),(i,k),(i,l),(j,k)):tie(u,v,**opts)
   a.faces.extend([(i,k,j,tag),(k,l,j,tag)])
 def cap(name,row,center,tag,mass,**opts):
  i=add(name,[center],mass)[0]
  for h,j in enumerate(row):
   tie(i,j,**opts);tie(row[h-1],j,**opts)
   a.faces.append((i,j,row[h-1],tag))
  return i
 def weld(row,target,limit,spacing=1):
  xyz=np.array([a.p[j] for j in target])
  for i in row[::spacing]:
   d=np.linalg.norm(xyz-a.p[i],axis=1)
   for j in d.argsort()[:3]:
    if d[j]<limit:tie(i,target[j],1.2e7,.095)
 def loft(name,rows,gauge):
  # Distribute mass by developed area using the two neighboring half strips.
  p=np.array(rows)
  ds=np.linalg.norm(np.diff(p,axis=0),axis=2)
  dh=np.linalg.norm(p-np.roll(p,1,axis=1),axis=2)
  area=.25*(dh[:-1]+dh[1:])*(ds+np.roll(ds,1,axis=1))
  weights=np.zeros_like(dh)
  weights[:-1]+=.5*area;weights[1:]+=.5*area
  weights*=gauge*1650.
  out=[]
  for pts,m in zip(p,weights):
   row=add(name,pts,0.)
   for i,value in zip(row,m):a.mass[i]=value
   if out:bridge(out[-1],row,BLUE)
   if len(out)>=2:
    for i,j in zip(out[-2],row):tie(i,j,5.e6,.105)
   out.append(row)
  cap(name,out[-1],p[-1].mean(0),BLUE,.005)
  return out
 # Bass neck shares the actual socket inserts and main driver stack.
 r=a.b.outer*.0005;unit=circle(48)
 # The small moulded cup takes a thin aluminium insert, not the heavy
 # cast annulus in the large moulded enclosures.
 collar=pi*(.937**2-.84**2)*r*r*.004*2700 if a.b.family=='phones' or a.b.printed else .55
 if a.b.bare:collar=pi*(.937**2-.84**2)*r*r*.036*r*1050
 aperture=add('Collar',unit*.84*r,collar*23/55)
 seats=add('Collar',unit*.937*r,collar*32/55)
 bridge(aperture,seats,BLUE)
 a.driver(0,0.,r,seats)
 if a.b.printed:
  import printed
  printed.build(a,seats,add,tie)
  return
 if not a.b.special:
  from moulded import build
  build(a,seats,add,tie,bridge,cap,weld)
  return
 # Finer sections at the tip where curvature is largest.
 ds,xy,rr=scroll(481)
 samples=np.cumsum(1/(.05+rr)+23.*np.exp(-(ds/.39)**2));samples-=samples[0]
 d=np.interp(np.linspace(0,samples[-1],122),samples,ds)
 path=np.column_stack([np.interp(d,ds,x) for x in xy.T])
 # Filter radius slopes in arc length before sampling the denser shoulder.
 def fair(x):
  kernel=np.hanning(13);kernel/=kernel.sum()
  smooth=np.convolve(np.pad(x,6,mode='reflect',reflect_type='odd'),kernel,'valid')
  return np.interp(d,ds,smooth)
 radii=fair(rr)
 direction=np.gradient(path,axis=0);direction/=np.linalg.norm(direction,axis=1)[:,None]
 direction[0]=1,0
 rows=[]
 for (z,y),(dz,dy),rx,ry in zip(path,direction,radii,fair(height(ds,rr))):
  rows.append(unit[:,0,None]*[rx,0,0]+unit[:,1,None]*[0,ry*dz,ry*dy]+[0,y,-z])
 shell=loft('Scroll',rows,a.wall)
 bridge(seats,shell[0],BLUE)
 # Rear pressure reaction on curved walls. Assemble oriented tributary areas.
 for i,j,k,tag in a.faces:
  if tag!=BLUE:continue
  v=np.cross(a.p[j]-a.p[i],a.p[k]-a.p[i])/6.
  for u in (i,j,k):a.load[u][4:7]+=v
 # Granite plinth with a rounded bevel and two supported landings.
 q=circle(48)[:,[0,2,1]]
 q/=np.maximum(abs(q[:,0]),abs(q[:,2]))[:,None]
 plinth=[]
 for h,b in [(0.,.005),(.005,0),(.080,0),(.085,.005)]:
  ring=add('Plinth',q*[.215-b,0,.237-b]+[0,-floor+h,-.516],7.)
  if plinth:bridge(plinth[-1],ring,STONE)
  plinth.append(ring)
 for row in (plinth[0],plinth[-1]):
  center=cap('Plinth',row,np.mean([a.p[i] for i in row],axis=0),STONE,7.)
  if row is plinth[-1]:
   weld([i for i in a.groups['Scroll'] if a.p[i][1]<-.615],row+[center],.16)
 # Upper lines are closed at the tip. Each moving head has its own winding.
 previous=a.groups['Scroll']
 for head,count in zip(heads,(36,24,18)):
  name=head.name;n=24;u=circle(n);R=head.body
  def ring(radius,z):return u*radius+[0,head.y,-head.depth-z]
  profile=np.linspace(0.,1.,count)**1.22
  # Rounded throat and continuously changing taper.
  def taper(t):
   if t<.06:return 1.-.13*(1.-t/.06)**2
   s=(t-.06)/.30
   return .115+.885/(1.+s*s*3.)**.89
  points=[ring(R*taper(t),t*head.length) for t in profile]
  if head is heads[-1]:
   scale=(.482-head.y)/(max(p[:,1].max() for p in points)-head.y)
   for row in points:row[:,:2]=[0.,head.y]+(row[:,:2]-[0.,head.y])*scale
  tube=loft(name,points,.004*(R/.085)**.5)
  weld([i for row in tube[:7] for i in row if a.p[i][1]<head.y-.5*R],previous,.65*R)
  # Moulded neck between adjacent waveguides, flared into each surface.
  lower,upper,depth,rx,rz=[(.152,.226,.184,.071,.120),(.311,.363,.153,.044,.083),(.395,.444,.15,.025,.051)][len(a.heads)]
  last=None
  for t in (0.,.25,.5,.75,1.):
   width=(.83+.21*(2*t-1)**2)
   neck=add(name,u[:,[0,2,1]]*[rx*width,0,rz*width]+[0.,lower+(upper-lower)*t,-depth],.018)
   if last:bridge(last,neck,BLUE)
   if t==0:weld(neck,previous,.085)
   if t==1:weld(neck,sum(tube[:10],[]),.066)
   last=neck
  previous=a.groups[name]
  attach_head(a,head,tube,ring,add,bridge,cap,tie)

def calibrate(a):
 # The reinforcement loading is fixed after calibration of the stock
 # assembly. A heavier custom diaphragm must increase the total mass.
 for i in a.groups['Scroll']:a.mass[i]*=1.0233001114202191

def attach_head(a,head,tube,ring,add,bridge,cap,tie,axis=(0.,0.,1.),convex=False,throat=None):
 name=head.name
 r=head.diameter*.5
 n=len(tube[0]);dome=head.diameter<.1 or convex
 bass=convex and r>.05
 half=(.873*head.body/r-1.)*.5 if bass else .04
 lip=add(name,ring((1+2*half)*r,0.),.022)
 bridge(lip,tube[0],42 if convex else BLUE)
 # The annular suspension and collar define the force and return paths.
 m=head.mms

 k=m*(2*pi*head.fs)**2
 # Four strips across the half-roll. The ply bridges are in series.
 prev=lip
 strips=10 if bass else 4
 for j in range(1,strips+1):
  t=pi*j/strips
  depth=(.118*head.body*np.sin(t)-.018*head.body*t/pi if bass else -1.65*half*r*np.sin(t))
  row=add(name,ring(r*(1+half*(1+np.cos(t))),depth),m*.1/strips)
  bridge(prev,row,BEAD,k=strips*k/(3*n),limit=1.45,role=21)
  prev=row
 edge=prev;carrier=edge
 rise=.218*head.body/r if bass else .21 if convex else .36
 # On a coaxial annulus, preserve the area fractions of the four strips.
 # The last row also carries the area normally assigned to the centre.
 inner=0. if throat is None else throat[0]/r
 for t in (.84,.63,.40,.19):
  fraction=np.sqrt(inner**2+(1.-inner**2)*t**2) if throat else t
  depth=(-rise*np.sqrt(1.-fraction*fraction) if dome else .26*(1-t))*r
  if bass:
   R=(1.+rise*rise)/(2.*rise)
   depth=-r*(np.sqrt(R*R-t*t)-R+rise)-.018*head.body
  row=add(name,ring(fraction*r,depth),m*.19)
  bridge(prev,row,SATIN,k=46000.,limit=.29,role=22)
  if t==.40 and (not dome or convex):carrier=row
  prev=row
 if throat:
  from dataclasses import replace
  center=prev[-1]
  bridge(prev,throat[1],BEAD,k=.25*k/(3*n),limit=1.45,role=21)
  head=replace(head,diameter=head.diameter*np.sqrt(1.-inner**2))
 else:
  center=cap(name,prev,ring(0.,r*(-rise if dome else .26)-(.018*head.body if bass else 0.))[0],SATIN,m*.14,k=46000.,limit=.29,role=22)
 # Developed area of a spun dome or the Al/polymer/Al sandwich.
 from sections import AL,PP,areas
 faces=np.asarray([f[:3] for f in a.faces if f[3]==SATIN and min(f[:3])>=edge[0]])
 skin=a.sections[0]['cone'] if bass else AL.sheet(.04 if head.diameter<.04 else .06 if dome else .11)
 core=PP.sheet(0. if dome else .24)
 areal=skin.areal*(1 if dome else 2)+core.areal
 if bass:areal=(.90*m-head.copper)/areas(np.asarray(a.p),faces).sum()
 membrane=skin.EA*(1 if dome else 2)+core.EA
 area=areas(np.asarray(a.p),faces)
 mpatch=np.bincount(faces.ravel(),np.repeat(area*areal/3,3))
 for i in range(edge[0],center+1):a.mass[i]=mpatch[i]
 for row in faces:
  for i,j in zip(row,np.roll(row,1)):
   key=tuple(sorted((i,j)))
   if key in a.pairs:
    k0,limit,d,role=a.pairs[key]
    if role==22:a.pairs[key]=(membrane*.1,skin.stock.rupture,d,role)
 # Radial flux gap, return iron and a closed ring of series copper segments.
 radius=(.94 if dome and not convex else np.sqrt(inner**2+(1.-inner**2)*.16))*r
 length=np.sqrt(head.copper*head.re/(8960*1.724e-8))
 turns=max(1,round(length/(2*pi*radius)))
 length=turns*2*pi*radius
 copper=length*(1.724e-8*length/head.re)*8960
 coil=add(name,ring(radius,.37*r),copper)
 pole=add(name,ring(radius*.87,.47*r),.026)
 iron=add(name,ring(radius*1.14,.47*r),.041)
 back=add(name,ring(.94*r,.98*r),.044)
 bridge(pole,iron,BEAD)
 bridge(iron,back,BEAD)
 bridge(back,tube[1],BEAD)
 for h,i in enumerate(coil):tie(i,coil[h-1],3.2e4,.48,23)
 bridge(carrier,coil,ENAMEL,k=3.2e4,limit=.38,role=22)
 for h,i in enumerate(coil):
  # The return-path suspension folds away from the steel. Yarn opens
  # over the developed meridian, not just the shortest gap to the pole.
  reach=r*(.35 if bass else .245)
  span=np.linalg.norm(a.p[i]-a.p[pole[h]])
  tie(i,pole[h],.25*k/n,reach/span,21)
  if bass:
   # Diagonal centering paths from the rear landing.
   for off in (-1,1):tie(i,back[(h+off)%n],.4*k/n,.75,21)
 a.heads.append((head,coil,pole,edge,center))
 a.headAxes.append(axis)
