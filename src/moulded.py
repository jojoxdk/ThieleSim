"""Closed cups, compression horn and opposed cabinet. Dimensions in metres."""
import math
import numpy as np
from shell import circle,attach_head
from waveguide import Head,horn

PEARL,ABS,PAD,TRIM,ALLOY=42,44,45,46,49

def build(a,seats,add,tie,bridge,cap,weld):
 b=a.b;r=b.outer*.0005
 u=circle(48)
 def ring(radius,z):return u*radius+[0,0,z]
 def strip(name,previous,points,tag,thickness,density=1150,omit=(),cutout=False):
  # Give the strip its developed shell mass, including the rolled return.
  p=np.asarray(points);q=np.asarray([a.p[i] for i in previous])
  length=np.linalg.norm(p-q,axis=1)
  pitch=np.linalg.norm(np.roll(p,1,axis=0)-p,axis=1)
  active=np.ones(len(p),bool)
  if cutout:active[[-2,-1,0,1,2]]=False
  ids=add(name,p[active],max(1e-6,(length*pitch)[active].sum()*thickness*density))
  row=np.zeros(len(p),int);row[active]=ids;row=row.tolist()
  bridge(previous,row,tag,omit)
  return row
 def pressure(tags):
  for i,j,k,tag in a.faces:
   if tag not in tags:continue
   area=np.cross(a.p[j]-a.p[i],a.p[k]-a.p[i])/6.
   for node in (i,j,k):a.load[node][4:7]+=area

 if b.bare:
  # The driver OD includes the retaining lip. There is no ear cup.
  last=seats
  for radius,z in ((.996,-.012),(1.,-.026),(1.,-.072),(.982,-.078),(.982,-.148),(.968,-.18),(.932,-.19),(.89,-.19)):
   last=strip('Frame',last,ring(radius*r,z*r),ABS,.036*r,1050)
  land=last
  # Each fourth sector is a solid radial land. Join its two adjacent
  # perforations to the same three nodes along the radial boundary.
  gauge=.027*r
  stock=gauge*1050
  inner=add('Frame',ring(.56*r,-.19*r),math.tau*.56*.049*r*r*stock)
  radial=[]
  for h in range(0,48,4):
   pts=np.array([u[h]*r*v+[0,0,-.19*r] for v in (.815,.725,.635)])
   radial.append(add('Frame',pts,.018*r*r*stock))
  for j in range(12):
   h=4*j
   rim=[land[k%48] for k in range(h,h+5)]+radial[(j+1)%12]+[inner[k%48] for k in range(h+4,h-1,-1)]+radial[j][::-1]
   center=.736*r*u[h+2]
   # Sample a circle in the plate, with a short return into the bore.
   dirs=np.array([a.p[i][:2]-center[:2] for i in rim])
   dirs/=np.linalg.norm(dirs,axis=1)[:,None]
   mouth=np.column_stack((center[:2]+b.vent_radius*r*dirs,np.full(16,-.19*r)))
   row=strip('Frame',rim,mouth,ABS,gauge,1050)
   strip('Vent',row,mouth+[0,0,gauge],ABS,gauge,1050)
  last=inner
  inner=strip('Frame',last,ring(.50*r,-.19*r),ABS,.04*r,1050)
  inner=strip('Motor seat',inner,ring(.495*r,-.153*r),ABS,.047*r,1050)
  steel=a.parts['motor']
  for i,node in enumerate(inner):
   for h in (-1,0,1):tie(node,steel[144+(i+h)%48],2.8e5,.28)
  # A porous nonwoven ring covers the vents. Separate glue lines at
  # the lands allow a peeled patch to stay attached on the other side.
  cloth=None
  for radius in (.56,.64,.72,.80,.91):
   pts=ring(radius*r,-.199*r)
   row=add('Acoustic felt',pts,math.tau*radius*.0875*r*r*.092)
   if cloth:bridge(cloth,row,PAD,k=7200.,limit=.48)
   if radius in (.56,.91):
    support=last if radius==.56 else land
    for i,node in enumerate(row):
     for h in (0,1):tie(node,support[(i+h)%48],14000.,.46)
   cloth=row
  # The copper pads sit on a small phenolic terminal strip, supported
  # by the perimeter moulding. Both enamel tails terminate here.
  boards=[]
  for z in (-.207,-.234):
   rails=[]
   for radius in (.74,.998):
    rail=add('Terminal strip',ring(radius*r,z*r)[np.arange(-3,3)],.000025*(r/.02)**2)
    rails.append(rail)
   bridge(*rails,48,(0,))
   boards.append(rails)
  for lower,upper in zip(*boards):bridge(lower,upper,48,(0,))
  for j,node in enumerate(boards[0][1]):
   for k in (-1,0):tie(node,land[j-3+k],2.5e5,.30)
  for pad,slot in a.terminals:
   for i,node in enumerate(pad[:4]):
    for h in (0,1):tie(node,boards[1][h][slot+3],1.6e5,.32)
   solder=None
   for rad,z in ((.061,-.246),(.049,-.255),(.024,-.267)):
    pts=circle(12)*rad*r+r*.873*u[slot]+[0,0,z*r]
    row=add('Solder',pts,.000006*(r/.02)**3)
    if solder:bridge(solder,row,49)
    else:
     for j,node in enumerate(row):
      for k in (0,1):tie(node,pad[4+(j//3+k)%4],1.8e5,.35)
    solder=row
   cap('Solder',solder,r*.873*u[slot]+[0,0,-.268*r],49,.000003)
  pressure((37,ABS))
  # The vent impedance accounts for the open area. Return the integrated
  # annular load to the motor land to avoid a net thrust at rest.
  residual=np.sum(np.asarray(a.load)[:,4:7],axis=0)
  residual[2]+=sum(v[0] for v in a.load)
  for i in inner:a.load[i][4:7]-=residual/len(inner)
 elif b.family=='phones':
  depth=.001*b.box()[2]-.53*b.outer*.001
  last=seats
  for radial,z in [(1.18,0),(1.45,0),(1.52,-.09), (1.52,-.46),(1.45,-.75),
                   (1.32,-.9),(1.18,-.96),(.97,-1.),(.9,-.97),(.5,-.97),(.23,-.97)]:
   last=strip('Cup',last,ring(radial*r,z*depth),ABS,a.wall)
   if radial==1.52:
    # Rear support under the cup keeps the test piece from tipping
    # onto its side when only the soft pad reaches the bench.
    mount=last[32:41]
    points=np.array([a.p[i] for i in mount])
    points[:,1]=-1.94*r
    shoe=add('Yoke',points,.0015*(r/.02)**2)
    bridge(mount,shoe,TRIM,(0,))
    if z==-.09:front=shoe
    else:bridge(front,shoe,TRIM,(0,))
  cap('Cup',last,np.array([0.,0.,-.97*depth]),ABS,.0005)
  pressure((37,ABS))
  # Closed annulus of upholstered foam on the ear side of the baffle.
  base=add('Cushion',ring(1.44*r,.01*r),.001)
  weld(base,a.groups['Cup'],.28*r)
  last=base
  for angle in np.linspace(-math.pi/2,math.pi*1.5,17)[1:-1]:
   pts=ring((1.50+.44*math.cos(angle))*r,(.535+.525*math.sin(angle))*r)
   row=add('Cushion',pts,math.tau**2*1.5*.44*.525*r**3*62/32)
   bridge(last,row,PAD,k=13000.,limit=.8)
   last=row
  bridge(last,base,PAD,k=13000.,limit=.8)
 elif b.family=='horn':
  last=seats
  for radial,z in [(.034,0),(.043,-.002),(.04445,-.008),(.04445,-.042),(.039,-.0482),(.021,-.0482),(.009,-.0482)]:
   last=strip('Back chamber',last,ring(radial,z),ABS,.004,2650)
  cap('Back chamber',last,np.array([0.,0.,-.0482]),ABS,.004)
  pressure((37,ABS))
  points,area,dx=horn()
  last=seats
  for k,row in enumerate(points):
   pts=np.column_stack([row,np.full(48,.014+k*dx)])
   last=strip('Flare',last,pts,TRIM if k<2 else ABS,.004)
  last=strip('Flare',last,pts*[.14/.134,.089/.083,1.],TRIM,.004)
  strip('Flare',last,pts*[.14/.134,.089/.083,1.]-[0,0,.009],ABS,.004)
  # A mounting shoe carries the back chamber above the floor.
  mount=None
  for y,scale in ((-.089,1.),(-.082,1.),(-.059,.72),(-.038,.58)):
   pts=u[:,[0,2,1]]*[.049,0.,.026]*scale+[0.,y,-.022]
   if mount is None:
    mount=add('Stand',pts,.06)
    cap('Stand',mount,np.array([0.,y,-.022]),ABS,.051)
   else:mount=strip('Stand',mount,pts,ABS,.004)
  weld(mount,a.groups['Back chamber'],.015)
  a.micMouth=[0.,0.,.23]
 else:
  # Two curved halves meet at the centre seam. Leave a real opening
  # through six by six cells for the forward-facing coaxial module.
  seat=.937*r
  span=.126-.288*r;tube=[];last=seats
  # The head is pitched up in the rounded front of the shell. The
  # tail grows behind the bass seats and narrows towards the heat sink.
  tilt=math.radians(11)
  axis=np.array([math.cos(tilt),math.sin(tilt),0.])
  up=np.array([-axis[1],axis[0],0.])
  a.shellBands=[]
  a.noseEdges=(46,47,0,1,2,3)
  for j in range(1,25):
   t=math.pi*j/24;w=math.sin(t)
   y=math.hypot(seat*math.cos(t),.1275*w)
   x=math.hypot(seat*math.cos(t),.138*w)
   pts=u*[x,y,0]+[0,0,span*(math.cos(t)-1)]
   # Sweep a smaller, lower half-ellipsoid out behind the front lobe.
   # A common tangent across the two lobes gives the long capsule roof.
   for h in range(13,36):
    angle=1.-abs(h-24)/12
    arc=max(0.,(angle-.34)/.66)*math.pi/2
    along=min(1.,angle/.34)
    sign=1 if h<24 else -1
    tail_x=-.095*along-.099*math.sin(arc)
    tail_y=-.011*along**1.45+sign*(.1275-.011*along**1.45)*math.cos(arc)
    pts[h,0]+=w**.56*(tail_x-.138*u[h,0])
    pts[h,1]+=w**.94*(tail_y-.1275*u[h,1])
    # Flatten the cheeks behind the moving domes. Keep the centre seam
    # and the edge of the inserts fixed while spreading the shoulder.
    pts[h,2]+=.050*math.cos(t)*w*w*along
   pts[:,1]=np.maximum(-.123,pts[:,1])
   omit=a.noseEdges if 9<j<=15 else ()
   name='Waist' if j in (12,13) else 'Shell'
   for h in range(-10,11):
    c=12-j
    band=max(abs(h),abs(c))
    if not 3<=band<10:continue
    theta=(math.atan2(c,h) if band!=3 else math.pi/12*(
     c if h==3 else 6-h if c==3 else 12-c if h==-3 else 18+h))
    radius=.054+.014*(band-3)
    blend=max(0.,(7-band)/4)
    dy,dz=pts[h,1:]+[0,span]
    dy+=blend*(radius*math.cos(theta)-dy)
    dz+=blend*(radius*math.sin(theta)-dz)
    nose=math.sqrt(max(0.,.138**2-dy*dy-dz*dz))*axis+dy*up+[0,0,dz-span]
    weight=min(1.,(10-band)/6)
    pts[h]+=weight**2*(3-2*weight)*(nose-pts[h])
   row=strip(name,last,pts,PEARL,.006,1650,omit,cutout=9<j<15)
   a.shellBands.append((len(a.faces)-2*(48-len(omit)),last,row,omit))
   tube.append(row);last=row
  # Connect the pressure path to the opposed driver's seat.
  # The opposite bolt circle has the same cast insert as the first.
  # The final loft row carries its share of shell mass as well.
  for i,j in zip(last,seats):a.mass[i]+=a.mass[j]
  lip=a.groups['Collar'][:48]
  end=add('Collar',ring(.84*r,-2*span),sum(a.mass[i] for i in lip))
  bridge(last,end,PEARL)
  pressure((37,PEARL))
  # A stiff cradle beneath the centre seam.
  foot=None
  for y,scale in [(-.1275,.9),(-.126,1.),(-.122,1.),(-.108,.85)]:
   pts=u[:,[0,2,1]]*[.078,0,.057]*scale+[-.035,y,-span]
   if foot is None:
    foot=add('Foot',pts,.10)
    cap('Foot',foot,np.array([-.035,y,-span]),ABS,.095)
   else:foot=strip('Foot',foot,pts,ABS,.005)
  weld(foot,a.groups['Shell'],.036)
  # Central aluminium web, with a bore for the returns of both motors.
  # The amplifier boards sit above the bore, beneath the curved cover.
  previous=None
  for radius in (.058,.077,.096):
   web=add('Spine',ring(radius,-span),.072)
   if previous:bridge(previous,web,TRIM)
   previous=web
  weld(web,a.groups['Shell'],.048,3)
  for sign in (-1,1):
   rows=[]
   for j in range(4):
    t=j/3
    points=[]
    for h in range(13):
     x=(h-6)*.012
     y=(.081+.020*t)*math.sqrt(1.-(x/.134)**2)
     points.append([x,y,-span+sign*.024])
    row=add('Amplifier',np.asarray(points),.0105)
    if rows:bridge(rows[-1],row,48,(0,))
    rows.append(row)
   weld(rows[0],web,.030,2)
   weld(rows[-1],a.groups['Shell'],.026,3)
   # Aluminium cans on the power supply, bonded to the board.
   for h in (2,4,8,10):
    anchor=rows[1][h]
    lastCan=None
    for z,rad in ((.001,.005),(.011,.005),(.012,.0044)):
     pts=circle(8)*rad+a.p[anchor]+[0.,0.,sign*z]
     can=add('Power supply',pts,.001)
     if lastCan:bridge(lastCan,can,ABS)
     else:weld(can,sum(rows,[]),.013,2)
     lastCan=can
    cap('Power supply',can,a.p[anchor]+[0.,0.,sign*.012],TRIM,.00045)
  # Central cast frame between the opposed motors.
  last=None
  lands=[]
  for z in (-.168,-.156,-.125,-.099,-.068,-.056):
   pts=ring(.083,z)
   if last is None:last=add('Chassis',pts,.31)
   else:last=strip('Chassis',last,pts,ALLOY,.004,2700)
   if z in (-.168,-.056):
    lands.append(last)
    weld(last,a.groups['Shell'],.06,2)
   if z==-.099:weld(last,web,.021,2)
  # Both drivers bring their own steel returns and six-spoke frames.
  for flange,land in ((seats,lands[1]),(tube[-1],lands[0])):
   bridge(flange,land,ALLOY,tuple(i for i in range(48) if 3<=i%8<=6))
  # Raised shell lips cover the two elastomer seals, leaving room
  # for the mobile skirt to recede into the opening (EP3078211B1).
  for side,flange in ((1,seats),(-1,tube[-1])):
   start=flange
   for radius,z,tag in ((.090,.0001,PEARL),
                        (.086,.006,PEARL),(.0818,.007,PEARL),(.0818,-.003,ABS)):
    start=strip('Bezel',start,ring(radius,-span+side*(span+z)),tag,.002)
  other=Head('Opposed bass',0.,2*span,.113,math.sqrt(a.sd*4/math.pi),r,b.re,b.le*.001,a.bl,a.mms,b.fs,b.qm,.24*a.mms)
  a.opposed=(other,seats,tube[-1],span)
  def forward(radius,depth):
   ring24=circle(24)
   return (.138-depth)*axis+radius*(ring24[:,:1]*up+ring24[:,1:2]*[0,0,1])+[0,0,-span]
  border=[tube[8][i] for i in range(-3,3)]+[tube[k][3] for k in range(8,14)]+[tube[14][i] for i in range(3,-3,-1)]+[tube[k][-3] for k in range(14,8,-1)]
  # Cycle the square perimeter into the same angular order as the socket.
  border=border[::-1]
  start=np.argmax([a.p[i][1] for i in border])
  border=list(np.roll(border,-start))
  collar=add('Nose',forward(.044,.00725),.095)
  # The coaxial module closes the pressure chamber at the cutout.
  for i,j in zip(border,np.roll(border,-1)):
   area=np.cross(a.p[i]-.13*axis+[0,0,span],a.p[j]-.13*axis+[0,0,span])/4
   for x in (i,j):a.load[x][4:7]+=area
  shoulder=add('Nose',forward(.048,.0086),.027)
  bridge(border,shoulder,PEARL)
  bridge(shoulder,collar,PEARL)
  rear=add('Nose',forward(.042,.036),.071)
  bridge(collar,rear,ABS)
  cap('Nose',rear,forward(0.,.031)[0],ABS,.06)
  mid=Head('Midrange',0.,0.,.045,.074,.044,4.5,.00015,4.3,.004,170.,3.8,.0008)
  def midface(radius,depth):
   # A shallow spherical annulus brings the diaphragm flush to the shell.
   if depth<=0.:depth=.138-math.sqrt(.138**2-radius**2)
   return forward(radius,depth)
  def treble(radius,depth):return forward(radius,depth+.0037)
  holder=add('Grille',treble(.014,.005),.012)
  seat=add('Grille',treble(.014,.013),.012)
  bridge(holder,seat,TRIM)
  attach_head(a,mid,[collar,rear],midface,add,bridge,cap,tie,tuple(axis),True,(.014,holder))
  # A central post supports the tweeter through the midrange opening.
  # No spokes cross the face of the diaphragm.
  for h in range(0,24,2):
   tie(seat[h],rear[h]);tie(seat[h],rear[h-1])
  grille=add('Grille',treble(.014,-.003),.003)
  bridge(holder,grille,PEARL)
  inner=add('Grille',treble(.0115,-.004),.002)
  bridge(grille,inner,PEARL)
  # Four large apertures, four smaller outer ports and a centre collar.
  # The pierced webs touch at their tangents and carry load into the rim.
  web=[]
  def aperture(angle,offset,width,height):
   radial=math.cos(angle)*up+[0.,0.,math.sin(angle)]
   tangent=-math.sin(angle)*up+[0.,0.,math.cos(angle)]
   origin=treble(0.,-.0044)[0]+offset*radial
   unit=circle(16)
   def loop(inset):
    pts=origin+unit[:,0:1]*(width-inset)*radial+unit[:,1:2]*(height-inset)*tangent
    return add('Grille',pts,.00012*(width+height)/.008)
   outer=loop(0.)
   bridge(outer,loop(.00088),PEARL)
   weld(outer,inner,.0022,2)
   if web:weld(outer,web,.0016,2)
   web.extend(outer)
  for j in range(4):aperture(math.pi*(.25+.5*j),.0066,.005,.00435)
  for j in range(4):aperture(math.pi*.5*j,.00955,.00205,.0029)
  aperture(0.,0.,.0018,.0018)
  tweeter=Head('Tweeter',0.,0.,.019,.023,.014,5.1,.000024,1.87,.00023,1360.,2.5,.000082)
  attach_head(a,tweeter,[holder,seat],treble,add,bridge,cap,tie,tuple(axis),True)
  tail=max(a.p[i][0] for i in a.groups['Grille'])-.001*b.box()[0]
  # Extruded rear heat sink. Fins share a back plate and carry their
  # own aluminium mass. Keep the mounting plane inside the shell.
  # Each extrusion follows the actual rear shell meridian. The roots
  # straddle the skin. The centre ribs end above the connector recess.
  a.finStrips=[]
  meridians={h:np.array([a.p[ring[h]] for ring in tube])[::-1] for h in range(16,33)}
  for k in range(-6,7):
   ribs=[]
   first=len(a.faces)
   for h in (16,17,18,20,22,23,24,25,26,28,30,31,32):
    if abs(k)<=2 and h>26:break
    # Sample the shell at the extrusion pitch, independent of the
    # spacing of the structural rings at the two shoulders.
    meridian=meridians[h]
    z=-span-k*.0101
    p=np.array([np.interp(z,meridian[:,2],coord) for coord in meridian.T])
    tangent=a.p[tube[11+k][h+1]]-a.p[tube[11+k][h-1]]
    normal=np.array([tangent[1],-tangent[0],0.])
    normal/=np.linalg.norm(normal)
    depth=(abs(tail)-.194)*(1.-.018*k*k)*min(1.,.19+.28*min(h-16,32-h))
    foot=p-.002*normal
    tip=p+depth*normal
    tip[1]=max(tip[1],-.1235)
    section=np.array([foot-[0,0,.0018],foot+[0,0,.0018],tip+[0,0,.00115],tip-[0,0,.00115]])
    ids=add('Fins',section,.0029*(depth+.002)*.026*2700)
    if ribs:bridge(ribs[-1],ids,TRIM)
    nearest=min(range(23),key=lambda l:abs(a.p[tube[l][h]][2]-z))
    for i in ids[:2]:
     for anchor in (tube[nearest][h],tube[nearest][h-1],tube[nearest+1][h]):tie(i,anchor)
    ribs.append(ids)
   a.finStrips.append((first,ribs))
   for end in (ribs[0],ribs[-1]):
    i,j,l,m=end
    a.faces.extend([(i,j,l,TRIM),(l,m,i,TRIM)])
  # A recessed terminal plate follows the tail between the short ribs.
  previous=None
  for h in (26,27,28,29,30):
   coords=meridians[h]
   row=[]
   for z in np.linspace(-.029,.029,7):
    pos=np.array([np.interp(z-span,coords[:,2],c) for c in coords.T])
    row.append(pos+[-.004,-.002,0.])
   ids=add('Rear sockets',row,.006)
   if previous:bridge(previous,ids,48,(0,))
   for i in ids:
    weld([i],[ring[h] for ring in tube[7:16]],.033)
   previous=ids
 # Use real shell vertices for the six inspection views and tracking.
 ids=np.asarray(a.parts['cabinet'])
 p=np.asarray(a.p)[ids];lo=p.min(0);hi=p.max(0)
 for j,(left,right) in enumerate([('Left','Right'),('Bottom','Top'),('Back','Baffle')]):
  t=(p[:,j]-lo[j])/(hi[j]-lo[j])
  a.panels[left]=ids[t<.22].tolist();a.panels[right]=ids[t>.78].tolist()
