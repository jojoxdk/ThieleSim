"""Desktop microphone kit, in metres. The capsule faces the baffle (-Z)."""
import numpy as np

# Barrel radius, length, head radius, case mass. Nominal workshop profiles.
profiles={'Pencil':(.009,.128,.009,.065),'Vocal':(.012,.152,.022,.155),'Broadcast':(.021,.138,.026,.235)}
materials={'mic shell':16,'mic grille':16,'mic stand':16,'USB socket':16,'windscreen':17,'mic PCB':18,'USB lead':19}

def build(a,setup):
 name,x,height,z=setup
 if name not in profiles or not (-2<=x<=2 and .055<=height<=1.6 and .08<=z<=3):
  raise ValueError('Check mic type, offset, height and distance')
 r,L,R,mass=profiles[name]
 origin=np.array([x,height-a.H,z])
 a.capsule=origin
 a.micBands=[]
 def ring(part,center,radius,n,kg,vertical=False):
  t=np.arange(n)*np.pi*2/n
  p=np.stack((np.cos(t),np.sin(t),np.zeros(n)),1)*radius
  if vertical:p=p[:,[0,2,1]]
  return a.add(part,origin+center+p,kg)
 def bridge(row,nxt,mat,k,limit):
  if len(row)!=4:a.micBands.append((len(a.faces),row,nxt))
  for h,i in enumerate(row):
   j,u,v=row[h-1],nxt[h],nxt[h-1]
   for m,n in ((i,j),(u,v),(i,u),(i,v),(j,u)):a.join(m,n,k,limit)
   a.faces.extend(((i,j,v,mat),(v,u,i,mat)))
 def cap(row,hub,mat,k,limit):
  a.micBands.append((len(a.faces),row,None))
  for h,i in enumerate(row):
   a.join(i,hub,k,limit)
   a.faces.append((row[h-1],i,hub,mat))
 def ties(row,nxt,k,limit):
  for i in row:
   for j in sorted(nxt,key=lambda j:np.linalg.norm(a.p[i]-a.p[j]))[:2]:a.join(i,j,k,limit)

 case=[]
 for t,(d,radius) in enumerate([(0,.82*R),(.12,R),(.24,r),(.31,r),(.54,r),(.8,.94*r),(1,.87*r)]):
  row=ring('mic grille' if t<2 else 'mic shell',[0,0,L*d],radius,8,mass/7)
  if t:bridge(case[-1],row,[51,52,50,50,50,53][t-1],195000,.25)
  case.append(row)
  for i in range(4):a.join(row[i],row[i+4],35000,.3)
 a.case=case
 a.tip=a.add('mic grille',[origin],.002)[0]
 cap(case[0],a.tip,51,75000,.24)
 rear=a.add('mic shell',[origin+[0,0,L]],.003)[0]
 cap(case[-1],rear,53,75000,.24)
 # Resin/glass board with brittle longitudinal rails and four pairs of mounts.
 prev=None
 for t,d in enumerate([.29,.42,.55,.68,.81,.94]):
  row=a.add('mic PCB',[origin+[s*r*.64,0,L*d] for s in (-1,1)],.0015)
  a.join(*row,82000,.043)
  if prev:
   for i in prev:
    for j in row:a.join(i,j,82000,.043)
   a.faces.extend(((prev[0],prev[1],row[0],55),(row[0],prev[1],row[1],55)))
  if t in (0,2,4):
   for i,j in zip(row,(case[3+t//2][4],case[3+t//2][0])):a.join(i,j,27000,.16)
  prev=row
 # The sleeve grips the grille at its hem. Peeling releases individual tabs.
 foam=[]
 for d,radius in [(-.69,.54),(-.4,1.04),(.07,1.28),(.78,1.28),(1.,1.13)]:
  row=ring('windscreen',[0,0,d*R if d<0 else d*.21*L],radius*R+.002,8,.0011)
  if foam:bridge(foam[-1],row,54,2250,1.15)
  foam.append(row)
 cap(foam[0],a.add('windscreen',[origin+[0,0,-.83*R]],.00035)[0],54,2250,1.15)
 hem=ring('windscreen',[0,0,.246*L],r+.0007,8,.00084)
 bridge(foam[-1],hem,54,2300,1.0)
 for i,j in zip(hem,case[2]):a.join(i,j,3150,.56)
 # Weighted foot, telescopic post and a breakaway saddle.
 top=height-r+.002
 stand=[]
 for h,radius,kg in [(0,.052,.155),(.006,.049,.11),(.011,.007,.028),(.5*top,.005,.022),(top,.006,.021)]:
  row=ring('mic stand',[0,h-height,.6*L],radius,5,kg,True)
  if stand:bridge(stand[-1],row,53 if len(stand)<3 else 49,390000,.22)
  stand.append(row)
 a.stand=stand
 ties(stand[-1],[case[t][j] for t in (4,5) for j in (5,6,7)],135000,.22)
 # The socket alone is fixed. Route strain relief into a slack service loop.
 # Type A connector. The fixed receptacle and removable plug each
 # have two rectangular sections. The contact detail follows their frames.
 a.usb=[]
 def block(part,low,high,w,d,mass):
  rows=[]
  for h in (low,high):
   row=a.add(part,[origin+[.128+dx*w/2,h-height,L+.094+dz*d/2] for dx,dz in [(-1,-1),(1,-1),(1,1),(-1,1)]],mass/2)
   for i in row:
    for j in row+sum(rows,[]):a.join(i,j,95000,.39)
   rows.append(row)
  a.usb.append(rows)
  return rows
 socket=block('USB socket',0,.016,.026,.021,0.)
 plug=block('USB lead',.007,.035,.015,.008,.007)
 for i,j in zip(plug[0],socket[0]):a.join(i,j,18500,.09)
 # Exit axially, then turn down into the plug without twisting the jacket.
 prev=None
 for t in (0.,.035,.065,.10,.15,.24,.36,.48,.6,.72,.81,.88,.94,.98,1.):
  d=height-.035
  center=[.128*t*t*(3-2*t),-d*t*t,L+.094*t*(2-t)+.12*t*(1-t)**2]
  tangent=np.array([.768*t*(1-t),-2*d*t,.188*(1-t)+.12*(1-t)*(1-3*t)])
  tangent/=np.linalg.norm(tangent)
  side=np.cross(tangent,[1,0,0]);side/=np.linalg.norm(side)
  normal=np.cross(tangent,side)
  radius=.0023 if .10<t<.94 else (.0058 if t<.065 else .0036)
  row=a.add('USB lead',[origin+center+radius*(side*np.cos(phi)+normal*np.sin(phi)) for phi in (0,2*np.pi/3,4*np.pi/3)],.00096)
  if prev:bridge(prev,row,56 if .10<t<=.94 else (50 if t==.035 else 53),6100,.71)
  else:
   for i in row:a.join(i,rear,6800,.52)
   ties(row,case[-1],3500,.55)
  prev=row
 ties(prev,plug[-1],9400,.29)

def connector(mesh,samples,thirds,faces):
 # Millimetres from the floor plate centre. Affine coordinates carried
 # by each connector's own four corners keep trim attached when unplugged.
 for plug,(bottom,top) in enumerate(mesh.usb):
  i,j,k,l=bottom[0],bottom[1],bottom[3],top[0]
  size=(mesh.p[[j,l,k]]-mesh.p[i]).sum(axis=0)*1000
  floor=7 if plug else 0
  ties=[mesh.damage[tuple(sorted((i,v)))] for v in (j,k,l)]
  def point(x,y,z):
   idx=16384+len(samples)
   samples.append((i,j,.5+x/size[0],i))
   thirds.append((k,.5+z/size[2],l,(y-floor)/size[1]))
   return idx
  def box(x,y,z,w,h,d,tag):
   # Duplicate corners across plane breaks for crisp stamped edges.
   for axis in range(3):
    for sign in (-1,1):
     ids=[]
     for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
      a,b,c=((sign,u,v),(v,sign,u),(u,v,sign))[axis]
      ids.append(point(x+a*w*.5,y+b*h*.5,z+c*d*.5))
     a,b,c,e=ids[::sign]
     faces.extend(((a,b,c,tag,*ties,0),(a,c,e,tag,*ties,0)))
  def sleeve(y,h,w,d,t,tag):
   for side in (-1,1):
    box(side*(w-t)/2,y,0,t,h,d,tag)
    box(0,y,side*(d-t)/2,w-2*t,h,t,tag)
  if not plug:
   box(0,2,0,28,4,23,53)
   sleeve(9.8,11.6,27,22,4.6,53)
   sleeve(10,12,18,12.9,1.7,50)
   sleeve(10,12,14.5,7.1,.68,50)
   sleeve(15.8,.55,15.8,8.4,.69,49)
   box(0,5,0,13,2,5.7,53)
   box(0,10.5,1.02,11,9,1.5,53)
   for x in (-3.5,-1,1,3.5):
    box(x,10.8 if abs(x)>2 else 10.3,.19,.78,8 if abs(x)>2 else 7,.24,52)
   for x in (-10.6,10.6):
    for z in (-8.,8.):
     box(x,15.7,z,2.6,.3,2.6,50)
     box(x,15.9,z,1.7,.15,.37,53)
  else:
   sleeve(12.4,10.8,12,4.5,.3,50)
   box(0,12.6,-1.07,11.25,10,1.65,53)
   for x in (-3.5,-1,1,3.5):box(x,12.6,-.14,.95,9,.16,52)
   box(0,18.4,0,14.6,1.6,7.5,50)
   box(0,25.35,0,15,12.3,8,53)
   for y in (21,23,25,27,29):box(0,y,0,15.4,.58,8.48,56)
   box(0,33,0,8,3,6.5,53)
   for y in (31.9,33.3,34.7):box(0,y,0,8.5,.6,7,56)

def trim(mesh,samples,thirds,faces):
 # Turn collars about the physical post and barrel. Each arc is supported
 # by a triangle of the local ring and the adjacent longitudinal bond.
 def lathe(rows,index,profile):
  a,b=rows[index:index+2]
  n=len(a)
  if len(samples)+len(profile)*n*5>16384:return
  angle=2*np.pi/n
  for h,i in enumerate(a):
   prev=a[h-1];following=a[(h+1)%n];end=b[h]
   keys=[mesh.damage[tuple(sorted((i,v)))] for v in (prev,following,end)]
   last=None
   for depth,radius,tag in profile:
    row=[]
    for theta in np.linspace(0,angle,5):
     radial=(1-radius*np.cos(theta))/(1-np.cos(angle))
     tangent=radius*np.sin(theta)/np.sin(angle)
     row.append(16384+len(samples))
     samples.append((i,prev,.5*(radial+tangent),i))
     thirds.append((following,.5*(radial-tangent),end,depth))
    if last:
     for j in range(4):
      x,y=last[j:j+2];u,v=row[j:j+2]
      faces.extend(((x,y,u,tag,*keys,0),(y,v,u,tag,*keys,0)))
    last=row
 lathe(mesh.case,3,[(.02,.98,53),(.04,1.07,53),(.1,1.07,52),(.13,1.07,53),(.17,.99,50)])
 lathe(mesh.case,5,[(.62,.95,53),(.65,1.05,53),(.72,1.05,50),(.76,.96,53)])
 lathe(mesh.stand,0,[(0,1,53),(.18,1.01,53),(.32,1.01,50),(.92,1.,53),(1.1,.935,53)])
 lathe(mesh.stand,2,[(0,1,53),(.03,1.65,53),(.27,1.65,53),(.32,1.55,50),(.38,1.,53)])
 lathe(mesh.stand,3,[(.68,1.1,53),(.74,1.75,53),(.9,1.8,50),(1.,1.65,53)])
