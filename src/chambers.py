"""Pressure nodes in physical order rear, front, intermediate. SI at the solver boundary."""
import math
from dataclasses import replace
import numpy as np

names=['Standard','Infinite baffle','Sealed','Vented','4th order bandpass','6th order parallel','6th order series',
       '3 chamber 6th order','Transmission line','Folded horn','Straight horn','8th order bandpass']
pairs=['Single','Isobaric tandem','Compound push-pull','Twin parallel']
rho=1.204
c=343.

def configure(b,layout,pair=None):
 if layout==0:return replace(b,layout=0,pair=0)
 if not 0<layout<len(names):raise ValueError('Unknown layout')
 if pair is None:pair=b.pair
 if layout==7:pair=2
 if layout in (1,11) and pair in (1,2):raise ValueError("Select single or parallel drivers for this cabinet")
 if b.layout and b.pair==pair and b.layout==layout:return b
 d=b.outer
 scale=2 if pair==3 else 1
 vol=max(b.V/(2 if b.pair==3 else 1),d**3*1.45e-6)*scale
 bore=.15*d
 return replace(b,layout=layout,pair=pair,kind=0,braced=0,feed=0,capacitor=0.,resistance=0.,trim=0,
                print_id=0,print_file='',panel=min(7,b.panel),bare=0,V=vol,w=0.,length=0.,gap=0.,
                front_l=.72*vol,middle_l=(.85 if pair==1 else .36)*vol,
                bore_a=.32*d if layout in (8,9,10) else bore,bore_b=bore*1.2,bore_c=bore,duct_a=.51*d,duct_b=.29*d,duct_c=.34*d,
                path_mm=max(4*d,85750/b.fs),flare=12.)
def ports(b):
 # Each path has an origin chamber and either a destination or free space.
 return {3:((0,-1),),4:((1,-1),),5:((0,-1),(1,-1)),6:((0,1),(1,-1)),
         7:((0,-1),(1,-1),(2,-1)),11:((0,-1),(1,2),(2,-1))}.get(b.layout,())
def volumes(b):
 return [b.V,b.front_l if b.layout in (4,5,6,7,9,10,11) else 0.,
         b.middle_l if b.pair in (1,2) or b.layout==11 else 0.]
def drivers(b):
 front=1 if volumes(b)[1] else -1
 if b.pair==3:return [(0,front,1)]*2
 if b.pair==1:return [(0,2,1),(2,front,1)]
 if b.pair==2:return [(0,2,1),(front,2,1 if b.layout==7 else -1)]
 return [(0,front,1)]
def duct(b,i):
 return [(b.bore_a,b.duct_a),(b.bore_b,b.duct_b),(b.bore_c,b.duct_c)][i]

def passage(b):
 # With tandem drivers the transfer pipe crosses the entire sealed
 # coupling space as well as the entered extension into the rear.
 return dict(dimensions(b)[2])[2]+b.wall if b.layout==6 and b.pair in (1,2) else 0.
def net(b):
 # Compliance, duct inertance and resistance. Discretize long ducts as
 # short, coupled air volumes with a matched resistive mouth.
 vol=np.array(volumes(b))*.001
 edges=[]
 for i,j in ports(b):
  d,l=duct(b,i)
  area=math.pi*(.0005*d)**2
  m=rho*.001*(l+.73*d+(passage(b) if j>=0 else 0.))/area
  edges.append((i,j,m,b.damping*math.sqrt(m*rho*c*c/vol[i])/14,area))
 if b.layout in (8,9,10):
  z=int(b.layout!=8)
  n=min(16,max(1,int(b.path_mm/12)))
  dx=b.path_mm*.001/n
  areas=np.geomspace(b.bore_a**2*math.pi*.25e-6,b.bore_a**2*math.pi*.25e-6*(1 if z==0 else b.flare),n+1)
  for k in range(n):
   m=rho*dx/areas[k]
   edges.append((z,3+k,m,70*b.damping*m,areas[k]))
   z=3+k
  vol=np.r_[vol,dx*.5*(areas[1:]+areas[:-1])]
  edges.append((z,-1,.5*rho*dx/areas[-1],rho*c/areas[-1],areas[-1]))
 return vol/(rho*c*c),edges

def table(b):
 cap,edges=net(b)
 t=np.zeros((64,4),'f')
 t[0]=len(cap),len(edges),len(drivers(b)),b.layout
 for k,(i,j,pol) in enumerate(drivers(b)):t[1+k]=i,j,pol,-1 if k and b.pair==2 else 1
 for k,v in enumerate(cap):
  if v and b.layout!=1:t[4+k,:2]=1/(48000*v),1/(1+math.tau*b.fs*b.damping/480000) if k<3 else 1
 for k,(i,j,m,r,area) in enumerate(edges):
  t[24+k]=i,j,1/(m*48000+r),m*48000/(m*48000+r)
  t[46+k,0]=area
 return t

def solve(b,f,volts,motor):
 sd,cms,mass,rms,bl=motor(b)
 s=2j*math.pi*np.asarray(f)
 z=b.re+s*b.le*.001
 zm=rms+s*mass+1/(s*cms)+bl**2/z
 cap,edges=net(b)
 # Eliminate the line from its mouth back to the throat.
 Y=np.zeros(s.shape+(3,3),complex)
 for i,v in enumerate(cap[:3]):Y[...,i,i]=(s+math.tau*b.fs*b.damping/10)*v if v else 1.
 if b.layout==1:Y[...,0,0]=1e9
 def branch(i,j,y):
  if i>=0:Y[...,i,i]+=y
  if j>=0:Y[...,j,j]+=y
  if min(i,j)>=0:Y[...,i,j]-=y;Y[...,j,i]-=y
 line=b.layout in (8,9,10)
 if line:
  load=0.;transfer=1.
  for i,j,m,r,area in reversed(edges):
   load+=r+s*m
   if i>=3:
    transfer/=1+s*cap[i]*load
    load/=1+s*cap[i]*load
  branch(i,-1,1/load)
 else:
  for i,j,m,r,area in edges:branch(i,j,1/(m*s+r))
 src=np.zeros(s.shape+(3,),complex)
 for i,j,pol in drivers(b):
  branch(i,j,sd**2/zm)
  q=sd*pol*volts*bl/(z*zm)
  if i>=0:src[...,i]-=q
  if j>=0:src[...,j]+=q
 p=np.linalg.solve(Y,src[...,None])[...,0]
 def pressure(i):return p[...,i] if i>=0 else 0.
 radiation=0.;amps=0.
 for k,(i,j,pol) in enumerate(drivers(b)):
  dp=pressure(i)-pressure(j)
  speed=(pol*volts*bl/z+sd*dp)/zm
  if k==0:v=speed;box=dp
  amps+=(volts-pol*bl*speed)/z
  if j<0:radiation+=sd*speed
  if i<0:radiation-=sd*speed
 up=0.;peak=0.
 for i,j,m,r,area in edges:
  flow=pressure(edges[0][0])*transfer/load if line else (pressure(i)-pressure(j))/(m*s+r)
  if j<0:up+=flow
  peak=np.maximum(peak,abs(flow)/area)
 mic=rho*s*(radiation+up)/math.tau
 if not volts:
  adm=solve(b,f,1.,motor)[8]
 else:adm=amps/volts
 return 20*np.log10(np.maximum(abs(mic),1e-12)/.00002),abs(1/adm),1000*math.sqrt(2)*abs(v/s),np.zeros_like(abs(s))+math.sqrt(2)*peak,abs(box),v/s,up,mic,adm

def tuning(b):
 if b.layout in (8,9,10):return 85750/max(1,b.path_mm)
 if not ports(b):return 0.
 i=ports(b)[0][0]
 d,l=duct(b,i)
 return c/math.tau*math.sqrt(math.pi*.25*d*d/max(1.,volumes(b)[i]*(l+.73*d+passage(b))))

def dimensions(b):
 d=b.outer
 width=d*1.12*(2 if b.pair==3 else 1)
 height=d*1.14+(b.bore_a*1.35 if b.layout==6 else 0)
 if b.layout==1:return width*2,height*2,[]
 volumes_mm=np.array(volumes(b))*1e6
 depth=max(b.depth_mm,(b.setback-b.backplate)*d*.5)
 displaced=math.pi*(.29*d)**2*depth
 volumes_mm[0]+=displaced*(2 if b.pair==3 else 1)
 if b.pair==1:volumes_mm[2]+=displaced
 if b.pair==2 and volumes_mm[1]:volumes_mm[1]+=displaced
 order=[0,1,2] if b.layout==11 else [0,2,1]
 return width,height,[(j,volumes_mm[j]/(width*height)) for j in order if volumes_mm[j]]
def size(b):
 w,h,z=dimensions(b)
 return np.array([w+2*b.wall,h+2*b.wall,sum(d for i,d in z)+(len(z)+1)*b.wall])
def error(b):
 if type(b.layout)!=int or b.layout not in range(1,len(names)) or type(b.pair)!=int or b.pair not in range(4):return 'Choose a cabinet and driver arrangement'
 if b.kind or b.printed or b.bare or b.capacitor or b.braced:return 'Use a plain panel driver for this layout'
 if b.layout==7 and b.pair!=2:return 'Three chambers require opposing drivers'
 if b.layout in (1,11) and b.pair in (1,2):return 'Select single or parallel drivers'
 if not all(.001<=v<=25000 for v in [b.front_l,b.middle_l,b.V]):return 'Check chamber litres'
 if not 20<=b.path_mm<=25000 or not 1<=b.flare<=25:return 'Check path length or flare'
 if any(min(duct(b,j))<1 or max(duct(b,j))>12000 for j in range(3)):return 'Check bore or duct length'
 w,h,z=dimensions(b)
 depth=dict(z)
 if z and depth[0] < max(b.depth_mm,(b.setback-b.backplate)*b.outer*.5)+2:return 'Increase rear litres for the magnet'
 if b.layout==11 and b.bore_b>.8*min(h,w):return 'Reduce transfer bore'
 if b.layout==6 and b.bore_a>w*.7:return 'Reduce transfer bore'
 if b.layout in (8,9,10) and b.bore_a>.8*min(h,depth[int(b.layout!=8)]):return 'Increase air space or reduce throat'
 if b.pair==1 and depth[2]<max(b.depth_mm,(b.setback-b.backplate)*b.outer*.5)+b.xmax:return 'Increase tandem spacing'
 if b.pair==2 and depth[2]<.1*b.outer+2*b.xmax:return 'Increase centre litres for cone clearance'
 for i,j in ports(b):
  d,l=duct(b,i)
  if d>.8*min(depth[i],h) and j==-1:return 'Increase chamber volume or reduce bore'
  if j>=0 and l>depth[i]+b.wall:return 'Reduce internal duct length'
 return ''

def build(a):
 from materials import panels
 from waveguide import Head
 b=a.b
 w,h,depth=dimensions(b)
 w*=.0005;h*=.0005
 t=a.wall
 a.parts['nail']=[]
 a.panels={k:[] for k in ('Baffle','Back','Left','Right','Top','Bottom')}
 a.seams={};a.fasteners=[];a.inner={};a.zones={};a.mouths=[]
 rims=[];boundaries=[]
 a.cy= -.000675*b.bore_a if b.layout==6 else 0.
 def circle(n):
  angles=np.arange(n)*math.tau/n
  return np.array([np.cos(angles),np.sin(angles)]).T
 def strip(u,v,tag=0):
  for k,i in enumerate(u):
   j,l,r=u[k-1],v[k-1],v[k]
   for x,y in ((i,j),(j,l),(l,r),(r,i),(i,l),(j,r)):a.join(x,y,7e5,.16)
   a.faces.extend([(j,i,l,tag),(l,i,r,tag)])
 def plate(label,axis,sign,at,x,y,rx,ry,zone,opening=None):
  # Duplicate each panel's inner skin and tie the edge to its neighbours.
  axes=[i for i in range(3) if i!=axis]
  def points(xy):
   p=np.zeros((len(xy),3));p[:,axis]=at
   p[:,axes]=xy+[x,y]
   return p
  driver=opening=='seat'
  n=48 if driver else 16
  angles=circle(n)
  outer=angles/np.abs(angles).max(axis=1)[:,None]*[rx,ry]
  rho_wall=panels[b.panel].rho
  normal=np.eye(3)[axis]*sign
  start=len(a.faces)
  ids=[]
  def add(points):
   row=a.add('cabinet',points,0.)
   if ids:strip(ids[-n:],row)
   ids.extend(row)
   return row
  if opening is None:
   row=add(points(.45*outer))
   center=a.add('cabinet',points(np.zeros((1,2))),0.)[0]
   for k,i in enumerate(row):
    a.join(i,center,7e5,.16);a.faces.append((row[k-1],i,center,0))
  elif driver:
   r=b.outer*.0005
   add(points(angles*.84*r))
   rims.append((add(points(angles*.937*r)),x,y,at,sign))
  else:
   radius=opening*.0005
   mouth=add(points(angles*radius))
  edge=add(points(outer))
  if opening is None:ids.append(center)
  boundaries.append(edge)
  for i,j,k,_ in a.faces[start:]:
   area=np.linalg.norm(np.cross(a.p[j]-a.p[i],a.p[k]-a.p[i]))/6
   for v in (i,j,k):
    a.mass[v]+=area*t*rho_wall*.5
    a.load[v][4:7]+=area*normal
    a.zones[v]=zone
  for v in ids:
   inner=a.add('liner',[a.p[v]-normal*t],a.mass[v])[0]
   a.inner[v]=inner;a.join(v,inner,6e5,.16)
   a.panels[label].extend((v,inner))
  for i,j,k,_ in a.faces[start:].copy():
   a.faces.append((a.inner[k],a.inner[j],a.inner[i],0))
   for l,r in ((i,j),(j,k),(k,i)):
    a.join(a.inner[l],a.inner[r],7e5,.16);a.join(l,a.inner[r],4e5,.22)
  for row in [edge]+([ids[:n]] if opening else []):strip(row,[a.inner[i] for i in row])
  if opening and not driver:return mouth
 def tube(row,i,axis,sign,external):
  d,l=duct(b,i)
  line=b.layout in (8,9,10)
  length=(b.path_mm if line else l)*.001
  start=np.array([a.p[v] for v in row]);origin=start.mean(0)
  normal=np.eye(3)[axis]*sign
  folded=b.layout in (8,9)
  radius=.001*d*math.sqrt(b.flare if b.layout==9 else 1)
  if folded:radius=min(radius*.58,.25*length)
  straight=(length-math.pi*radius)/2
  # Concentrate samples in the return bend. Uniform spacing facets
  # short elbows on a long run.
  if folded:
   coords=np.r_[np.linspace(0,straight,10),straight+radius*np.linspace(0,math.pi,17)[1:],np.linspace(length-straight,length,10)[1:]]
  else:coords=np.linspace(0,length,16 if line else 7)
  for dist in coords[1:]:
   turn=np.clip((dist-straight)/radius,0,math.pi) if folded else 0.
   offset=normal*dist;radial=start-origin
   if folded:
    travel=min(dist,straight)+radius*math.sin(turn)-max(0.,dist-straight-math.pi*radius)
    offset=normal*travel+[0,radius*(1-math.cos(turn)),0]
    radial=radial+radial[:,1,None]*((math.cos(turn)-1)*np.eye(3)[1]-math.sin(turn)*normal)
   scale=b.flare**(.5*dist/length) if b.layout in (9,10) else 1
   if line:
    # A round throat blends into a rectangular mouth of equal area.
    section=start-origin
    shape=np.linalg.norm(section,axis=1)/np.maximum(1.e-8,abs(section).max(axis=1))
    radial*=1+min(1.,dist/(.16*length))*(math.sqrt(math.pi/4)*shape[:,None]-1)
   nxt=a.add('duct',origin+offset+radial*scale,.002)
   strip(row,nxt,18);row=nxt
  if external:
   a.mouths.append(origin+offset)
   # Rolled outlet lip. A narrow return gives the mouth a finite edge.
   end=origin+offset
   lip=a.add('duct',end+1.08*radial*scale,.001)
   strip(row,lip,18)
 # Rear to front stack. A divider is shared by the chambers on either side.
 z=0.
 spans=[]
 for index,mm in depth:
  spans.append((index,z,z+mm*.001+t));z+=mm*.001+t
 if spans:plate('Back',2,-1,-t,0.,0.,w+t,h+t,(0,-1))
 for j,(index,lo,hi) in enumerate(spans):
  zone=(index,-1)
  for side in (-1,1):
   vent=(index,-1) in ports(b) or (b.layout==8 and index==0) or (b.layout in (9,10) and index==1)
   bore=duct(b,index)[0] if vent and side==(-1 if index==0 else 1) else None
   if bore and b.layout in (9,10):bore=b.bore_a
   mouth=plate('Left' if side<0 else 'Right',0,side,side*(w+t),0.,(lo+hi-t)/2,h,(hi-lo-t)/2,zone,bore)
   if mouth:tube(mouth,index,0,side,True)
   plate('Bottom' if side<0 else 'Top',1,side,side*(h+t),0.,(lo+hi-t)/2,w+t,(hi-lo-t)/2,zone)
 for j,(index,lo,hi) in enumerate(spans or [(0,0.,0.)]):
  nextzone=spans[j+1][0] if j+1<len(spans) else -1
  zone=(index,nextzone)
  if j==0 or (index==2 and b.pair in (1,2)):
   count=2 if b.pair==3 else 1
   direction=-1 if j and b.pair==2 else 1
   for k in range(count):
    plate('Baffle',2,direction,hi if direction==1 else hi-t,(2*k+1-count)*(w+t)/count,a.cy,(w+t)/count,h+t+a.cy,zone if direction==1 else zone[::-1],'seat')
   if b.layout==6 and j==1:
    upper=plate('Baffle',2,1,hi,0.,h+t+a.cy,w+t,-a.cy,zone,b.bore_a)
    strip(transfer,upper,18)
   if b.layout==6 and j==0:
    mouth=plate('Baffle',2,1,hi,0.,h+t+a.cy,w+t,-a.cy,zone,b.bore_a)
    transfer=mouth
    tube(mouth,0,2,-1,False)
  elif b.layout==11 and index==1:
   mouth=plate('Baffle',2,1,hi,0.,0.,w+t,h+t,zone,b.bore_b)
   tube(mouth,1,2,-1,False)
  else:plate('Baffle',2,1,hi,0.,0.,w+t,h+t,zone)
 # Shared edge glue. Link adjacent plates only, leaving the joints breakable.
 for j,row in enumerate(boundaries):
  for other in boundaries[:j]:
   x=np.asarray([a.p[i] for i in row]);y=np.asarray([a.p[i] for i in other])
   dist=np.linalg.norm(x[:,None]-y,axis=2)
   for k,l in enumerate(dist.argmin(axis=1)):
    if dist[k,l]>max(t*2.1,.17*min(w,h)):continue
    for left,right in ((row[k],other[l]),(a.inner[row[k]],a.inner[other[l]])):
     if math.dist(a.p[left],a.p[right])<1e-8:right=other[(l+1)%len(other)]
     if math.dist(a.p[left],a.p[right])>1e-8:a.join(left,right,4e5,.11)
 seat,cx,cy,z,_=rims[0]
 for i in a.parts['cabinet']+a.parts['liner']+a.parts.get('duct',[]):a.p[i][2]-=z
 a.mouths=[pos-[0,0,z] for pos in a.mouths]
 r=.0005*b.outer
 a.prefixes=[''];a.centers={0:(cx,cy,r)}
 start=len(a.p)
 a.driver(0,cy,r,seat)
 if b.sides:a.shape_driver(r,cy)
 for i in range(start,len(a.p)):a.p[i]=np.asarray(a.p[i])+[cx,0.,0.]
 if b.pair:
  rear,x,y,at,sign=rims[1]
  head=Head('Second motor',0.,at-z,.113,math.sqrt(a.sd*4/math.pi),r,b.re,b.le*.001,a.bl,a.mms,b.fs,b.qm,.24*a.mms)
  a.heads=[];a.headAxes=[]
  a.opposed=(head,seat,rear,(z-at)/2)
  a.copyTransform=(sign,x-sign*cx)
