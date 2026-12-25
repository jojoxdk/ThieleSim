import sections, microphone
from catalogue import rolls
"""Convert editable Design records to indexed, unprescribed physical parts (SI)."""
from designs import Design,DATA,library,motor,radiators,legacy_cups
from materials import panels,cohesive,fracture,cone_names
from dataclasses import asdict
from pathlib import Path
import json, math
from hardware import binding_post,lead_end,brad,ferrite,socket_head
import numpy as np

limits={k:(lo,hi) for k,lo,hi in [('rated_w',0,100000),('pole_mm',0,410),('V',.005,25000),('outer',25,2600),('wall',2,100),('fs',5,2000),('qm',.2,18),('qe',.1,2),('sd',1,52000),('vas',.002,30000),('re',.3,80),('le',0,5),('ballast',0,200),('xmax',.01,50),('w',0,400),('gap',0,95),('length',0,1600),('pitch',0,900),('depth_mm',0,1600)]}

def validate(b,hz,volts):
 values=asdict(b)
 for key in ('alias','print_file'):
  name=values.pop(key)
  if type(name)!=str or len(name)>120 or any(ord(c)<32 for c in name):raise ValueError('Invalid name')
 if not all(type(x) in (int,float) and math.isfinite(x) for x in (*values.values(),hz,volts)):raise ValueError('Non-numeric design value')
 if type(b.driver)!=int or not 0<=b.driver<len(DATA) or type(b.kind)!=int or not 0<=b.kind<=4:raise ValueError('Unknown design type')
 if b.layout or b.pair:
  import chambers
  issue=chambers.error(b)
  if issue:raise ValueError(issue)
 if b.bare not in (0,1) or b.bare and (b.family!='phones' or b.printed):raise ValueError('Bare mounting requires a headphone driver')
 if type(b.holes)!=int or b.holes not in (0,4,6,8,12) or type(b.clocking)!=int or not 0<=b.clocking<48//b.bolts:raise ValueError('Invalid mounting pattern')
 if b.sides not in (0,4,5) or type(b.trim)!=int or not 0<=b.trim<=8:raise ValueError('Invalid frame or finish')
 if b.capacitor and (b.kind!=0 or not 1<=b.capacitor<=100000):raise ValueError('Series capacitor needs a sealed cabinet')
 if b.pole_mm and not .012*b.outer<=b.pole_mm<=.15*b.outer:raise ValueError('Pole vent must be 1.2 to 15% of the frame diameter or zero for stock')
 if b.resistance and (not b.area or not 0<b.resistance<=2000):raise ValueError('Flow resistance needs a vent')
 if b.cone_mm and not (.01 if b.bare else .04)<=b.cone_mm<=3.:raise ValueError('Cone thickness is outside the material range')
 if not .1<=b.damping<=4 or type(b.feed)!=int or not 0<=b.feed<len(b.feed_names):raise ValueError('Invalid damping or amplifier feed')
 if not b.printed and b.panel>=8:raise ValueError('Filament requires a printed enclosure')
 if b.printed:
  import printmesh
  if type(b.print_id)!=int or not 0<=b.print_id<=len(printmesh.examples) or (b.print_id and b.print_file):raise ValueError('Choose one print')
  if b.print_file:printmesh.source(b.print_file)
  if b.panel<8 or b.kind not in (0,1,2) or b.sides or b.braced or b.special or b.multiway:raise ValueError('Use one round driver and a printed material')
  if b.angle not in ((0,12,24) if b.print_id==11 else (0,)):raise ValueError('Invalid hinge setting')
  if type(b.layer_axis)!=int or b.layer_axis not in range(4):raise ValueError('Invalid print axis')
  if type(b.front)!=int or b.front not in range(6) or type(b.walls)!=int:raise ValueError('Check print orientation and walls')
  for key,lo,hi in [('layer',.04,1.),('line',.1,2.),('walls',1,50),('infill',0,100),('bond',.05,1.25),('moisture',0,1),('coupon',0,200),('seam',-180,180),('ambient',-20,100)]:
   if not lo<=getattr(b,key)<=hi:raise ValueError('Check '+key)
  if b.layer>b.line:raise ValueError('Layer exceeds line width')
 elif b.moulded:
  ref=legacy_cups[b.driver] if b.family=='phones' and not b.bare else next(d for d in library if d.driver==b.driver)
  if b.kind!=ref.kind:raise ValueError('This driver requires its moulded enclosure')
  if any(getattr(b,k)!=getattr(ref,k) for k in ('driver','outer','wall','V','panel','braced','grain','length','gap','w')):raise ValueError('Special mesh dimensions are set by its profile')
 for key,(lo,hi) in limits.items():
  if not lo<=getattr(b,key)<=hi:raise ValueError('Out of range '+key)
 for value,limit in [(b.finish,3),(b.grain,2),(b.panel,len(panels)),(b.braced,2),(b.roll,len(rolls)),(b.cone,len(cone_names))]:
  if type(value)!=int or not 0<=value<limit:raise ValueError('Unknown panel or diaphragm material')
 if type(b.radiator)!=int or not 0<=b.radiator<len(radiators) or type(b.quantity)!=int or b.quantity not in (1,2) or not 0<=b.pitch<=900:raise ValueError('Check radiator profile, count and spacing')
 if b.pr_count==2 and b.spacing<=2*b.wall+10:raise ValueError('Insufficient baffle height')
 if not (8<=hz<=b.max_hz and 0<=volts<=1000):raise ValueError('Drive out of range')
 if b.kind in (1,2) and (b.w<4 or b.length<b.wall or (b.kind==2 and b.gap<2)):raise ValueError('Check bore, gap and wall thickness')
 if not b.fit:raise ValueError('Increase volume or shorten duct for clearance')
 if not .00001<motor(b)[2]<150:raise ValueError('Check moving mass from Fs, Vas and Sd')

def record(b,hz,volts):
 validate(b,hz,volts)
 return dict(version=9 if b.layout else 8,model=DATA[b.driver][0],design=asdict(b),hz=float(hz),volts=float(volts))
def save(path,b,hz,volts):
 validate(b,hz,volts)
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 temp=path.with_suffix('.tmp')
 temp.write_text(json.dumps(record(b,hz,volts),indent=2))
 temp.replace(path)
def load(path):
 return from_record(json.loads(Path(path).read_text()))
def from_record(doc):
 if doc['version'] not in (1,2,3,4,5,6,7,8,9):raise ValueError('Unsupported design version')
 b=Design(**doc['design']);validate(b,doc['hz'],doc['volts'])
 if DATA[b.driver][0]!=doc['model']:raise ValueError('Unknown driver')
 return b,doc['hz'],doc['volts']

K=48
theta=np.arange(K)*math.tau/K
unit=np.column_stack([np.cos(theta),np.sin(theta),np.zeros(K)])
square=unit/np.max(abs(unit),axis=1)[:,None]
class Assembly:
 def __init__(self,b,kit=None):
  validate(b,55,1)
  # Signed microphone accumulators cover 0.215 m³/s at native precision.
  # Reserve headroom per diaphragm sector and for the entire port channel.
  peak=max(b.sd*1.e-4*40/16,b.outlet*65)
  self.flow_unit=1.e-10*max(1,math.ceil(peak/.2))
  self.b=b;self.p=[];self.mass=[];self.load=[];self.faces=[];self.pairs={};self.parts={}
  self.W,self.H,self.D=b.box()*.0005
  self.wall=b.wall*.001
  self.cell=min(.009,b.outer*.000051)
  self.boltSeats=[];self.inserts={};self.wireEdges=[];self.mounts=[];self.moving=[];self.cy=self.H-self.wall-b.outer*.0005-.008 if b.kind and b.pr_count<2 else 0.
  self.sd,self.cms,self.mms,self.rms,self.bl=motor(b)
  self.centers={};self.prefixes=[]
  self.sections=[sections.gauges(b,i>0) for i in range(1+b.pr_count)]
  self.roots=[];self.webs=[];self.gussets=[]
  if b.layout:
   import chambers
   chambers.build(self)
  elif b.moulded:
   from shell import construct
   construct(self)
  else:
   self.cabinet()
   if b.family in ('hifi','radio','pa','guitar'):
    import trim
    trim.fit(self)
  if b.profile_depth!=1.:
   for name in ('basket','cone','cap','former','winding','lead','terminal','motor','spider','ferrite'):
    for i in self.parts.get(name,[]):
     if self.p[i][2]<0:self.p[i][2]*=b.profile_depth
  self.drives=['']
  self.throughBolts()
  self.materials()
  if hasattr(self,'opposed'):self.opposing_driver()
  if b.special:
   from shell import calibrate
   calibrate(self)
  self.kit=kit
  if kit:microphone.build(self,kit)
  self.finish()
 def opposing_driver(self):
  # Rotate a complete mounted driver, including its insert and circuit.
  # Only the seat belongs to the cabinet. No moving points are shared.
  head,front,rear,span=self.opposed
  label='Opposite '
  self.drives.append(label)
  self.prefixes.append(label);self.sections.append(self.sections[0])
  sign,shift=getattr(self,'copyTransform',(-1,0.))
  cx,cy,r=self.centers[0]
  self.centers[1]=(sign*cx+shift,cy,r)
  ids=sorted(i for k,v in self.parts.items() if k not in ('cabinet','liner','duct','nail') for i in v)
  mirror=dict(zip(front,rear if sign>0 else [rear[(24-j)%48] for j in range(48)]))
  for i in front:
   if i in self.inner:mirror[self.inner[i]]=self.inner[mirror[i]]
  for i in ids:
   mirror[i]=len(self.p)
   self.p.append(np.asarray(self.p[i])*[sign,1,sign]+[shift,0,-2*span])
   self.mass.append(self.mass[i])
   load=list(self.load[i]);load[1]=0.
   load[0]*=sign;load[4]*=sign;load[6]*=sign
   self.load.append(load)
  def copy(row):return [mirror[i] for i in row]
  for k,v in list(self.parts.items()):
   if k not in ('cabinet','liner','duct','nail') and v:self.parts[label+k]=copy(v)
  copied=set(ids)
  for (i,j),args in list(self.pairs.items()):
   if i in mirror and j in mirror and (i in copied or j in copied):
    self.pairs[tuple(sorted(copy([i,j])))]=args
  self.gapCopies=[(self.gapStart,self.gapEnd)]
  start=len(self.faces)+sum(i in mirror and j in mirror and k in mirror and i not in front for i,j,k,_ in self.faces[:self.gapStart])
  self.gapCopies.append((start,start+self.gapEnd-self.gapStart))
  self.faces.extend([(mirror[i],mirror[j],mirror[k],tag) for i,j,k,tag in self.faces if i in mirror and j in mirror and k in mirror and i not in front])
  for edges in (self.wireEdges,self.roots,self.mounts):edges.extend([tuple(copy(e)) for e in edges])
  self.boltSeats.extend([(label,copy(row),mirror[seat],d) for _,row,seat,d in self.boltSeats])
  self.webs.extend([[copy(row) for row in web] for web in self.webs])
  self.otherTube=np.array([copy(row) for row in self.tube])
  coil=self.parts[label+'winding'];pole=self.parts[label+'motor'][48:96]
  edge=self.parts[label+'cone'];center=self.parts[label+'cap'][-1]
  self.heads.insert(0,(head,coil,pole,edge,center))
  self.headAxes.insert(0,(0.,0.,float(sign)))
  self.sectionID=np.r_[self.sectionID,self.sectionID[ids]]
  for table in (self.cracks,self.modulus):
   table.update({tuple(sorted(copy(e))):v for e,v in table.items() if all(i in mirror for i in e)})
 def add(self,part,pts,mass):
  start=len(self.p);n=len(pts)
  self.p.extend(pts);self.mass.extend([mass/n]*n);self.load.extend([[0.]*8 for j in pts])
  ids=list(range(start,start+n));self.parts.setdefault(part,[]).extend(ids)
  return ids
 def join(self,i,j,k,limit,damp=0.,axis=1.):
  if i==j:return
  self.pairs.setdefault(tuple(sorted((i,j))),(k,limit,damp,axis))
 def band(self,a,b,mat,k,limit=.3,skip=False):
  for h in range(K):
   i,j,x,y=a[h-1],a[h],b[h-1],b[h]
   if skip and (h%8 not in (0,1,2)):continue
   for l,r in [(i,j),(x,y),(i,x),(j,y),(j,x),(i,y)]:self.join(l,r,k,limit)
   if mat>=0:
    self.faces.extend([(i,x,j,mat),(x,y,j,mat)])
 def ring(self,name,cy,r,z,m):
  return self.add(name,unit*r+[0.,cy,z],m)
 def driver(self,unit_id,cy,r,anchor):
  if unit_id==0:self.baffleSamples=anchor[::12]
  passive=unit_id>0
  prefix=self.prefixes[unit_id]
  pr=self.b.pr
  M=pr.mass if passive else self.mms
  X=pr.xmax if passive else .001*self.b.xmax
  sd=pr.sd if passive else self.sd
  xl=not passive and self.b.long_stroke
  rounded=not passive and self.b.family in ('opposed','horn','phones')
  edge=.45 if xl else (.72 if rounded else .64)
  if self.b.family=="opposed":edge=math.sqrt(self.sd/math.pi)/r
  def ring(name,u,z,m):return self.ring(prefix+name,cy,u*r,z*r,m)
  frame=.095*(r/.045)**2
  outer=ring('rim',1.,.052,frame*.10)
  rim=ring('rim',.873,.052,frame*.16)
  self.band(outer,rim,18,6e5,.25)
  # The annulus between the measured piston and the actual baffle
  # cutout carries pressure too. Otherwise uniform pressure accelerates
  # a sealed box even when the fluid has no external momentum flux.
  annulus=.5*K*math.sin(math.tau/K)*(.84*r)**2-sd
  for i in rim:self.load[i][6]=annulus/K
  foot=ring('flange',.849,.008,frame*.10)
  # Four physical corners of the mounting flange. Split the outer
  # mass between the front and rear. Retain the diagonal as an internal tie.
  back=ring('flange',1.,.0,frame*.06)
  self.band(foot,outer,-1,6e5,.25)
  self.band(foot,back,18,6e5,.25)
  self.band(back,outer,18,6e5,.25)
  self.band(rim,foot,18,6e5,.25)
  for i,j in zip(rim,back):self.join(i,j,6e5,.25)
  # Independent fasteners sized to the frame. No triangles tether the frame to MDF.
  for h in range(0 if passive else self.b.clocking,K,K//(pr.bolts if passive else self.b.bolts)):
   center=unit[h]*.937*r+[0,cy,.052*r]
   # Scale the threaded shank and insert to the driver and panel. The seat
   # has the real fastener mass in the stiffness bound, including the shank.
   # Heavy baskets accept the next stock shank size and a flanged
   # steel insert. Include the sleeve and backing washer in seat inertia.
   diameter=next(d for d in (.0025,.003,.004,.005,.006,.008,.01,.012,.016,.02,.024,.03,.036,.042) if d>=min(.042,max(.004 if xl else .0025,.035*r)))
   # Steel crush sleeve supports the drilled baffle through its thickness.
   if self.b.bare:
    # Heat-staked pegs secure the film clamp to the moulded frame.
    diameter=.075*r
    head=self.add('bolt',[center],1050*math.pi*(.5*diameter)**2*diameter)
    for land in (rim,outer,foot,back):
     for delta in (-1,0,1):self.join(head[0],land[(h+delta)%K],4.e5,.45)
    self.boltSeats.append((prefix,head,anchor[h],diameter))
    continue
   self.inserts[anchor[h]]=7850*math.pi*((.78*diameter)**2-(.52*diameter)**2)*self.wall
   pts,faces,bonds=socket_head(center,min(.059*r,.88*diameter))
   head=self.add(prefix+'bolt',pts,max(.00052,7850*math.pi*(.82*diameter)**2*.47*diameter))

   for i,j in bonds:self.join(head[i],head[j],3.e5,.62)
   for i,j,k,tag in faces:self.faces.append((head[i],head[j],head[k],tag))
   for l in range(6):
    for land in (rim,outer):
     # Seat the lip over the annulus. Do not weld a near-coincident
     # hex corner to the very edge of its hole with a sub-mm truss.
     if np.linalg.norm(self.p[head[l]]-self.p[land[h]])>.55*diameter:
      self.join(head[l],land[h],4.e5,.45)
   # The clamped annulus carries load into the shank. A bolt supported
   # only by the light hex lip flexes like a thin sheet under motor thrust.
   for land in (rim,outer):
    self.join(head[-1],land[h],6.e5,.32)
   self.join(head[-1],foot[h],1.e6,.59)
   self.boltSeats.append((prefix,head,anchor[h],diameter))
  # Cone, cap and moving assembly share Mms. The passive ballast rides at the hub.
  # Size the moving dome by surface area and coated stock basis weight.
  # Remaining Mms at the collar includes the joint and neck reinforcement.
  capMass=min(.081*M,2*math.pi*(.244*r)**2*.26+.032*M)
  collar=M*(.12 if not passive else .351)+(.081*M-capMass)
  glass=not passive  # optical shell available regardless of the mechanical material
  metal=passive and pr.metal
  coneTag=3 if metal else (30 if passive else 5)
  neck=.245 if passive else .237
  hub=ring('cone',neck,-.17,collar)
  last=hub;moving=[hub];startCone=len(self.faces)
  for j in range(1,9):
   u=j/8
   row=ring('cone',neck+u*(edge-neck),-.17+.24*u,M*.34/8)
   self.band(last,row,coneTag,2e5,.23)
   if j>=2:
    for h in range(K):self.join(hub[h],row[h],5e4,.28)
   moving.append(row);last=row
  lip=last
  if glass:
   # Optical boundary of the shell. All three surfaces follow the same
   # mechanical midsurface, with identical cut IDs on front and rear.
   self.faces.extend((a,c,b,15) for a,b,c,m in self.faces[startCone:])
   for row in (hub,lip):
    for i,j in zip(row,np.roll(row,-1)):
     self.faces.extend([(i,j,j,16),(i,j,i,17)])
  if metal:
   # Integral black anodized dish. Smooth shallow taper to the center.
   for j,row in enumerate(moving):
    for i in row:self.p[i][2]=r*(-.078+.148*((.245+(edge-.245)*j/8)/edge)**2)

  # Equal angular steps shrink in circumference toward the apex.
  # Lump each shell strip by surface area, keeping total dome mass.
  latitude=np.arange(1,9)*math.pi/18
  areas=np.cos(latitude)*np.hypot(.244*np.sin(latitude),.21*np.cos(latitude))
  for j in range(1,9):
   t=math.pi*.5*j/9
   row=ring('cap',neck*((9-j)/9 if metal or rounded else math.cos(t)),-.166+.21*math.sin(t),capMass*(80/81)*areas[j-1]/areas.sum())
   if metal:
    for i in row:self.p[i][2]=r*(-.078+.148*(neck*(9-j)/9/edge)**2)
   self.band(hub if j==1 else last,row,3 if metal else 4,42000,.31)
   if metal or rounded:self.faces[-2*K:]=[(i,k,l,tag) for i,l,k,tag in self.faces[-2*K:]]
   last=row;moving.append(row)
  center=self.add(prefix+'cap',[[0,cy,(-.078 if metal else .044)*r]],capMass/81)[0]
  for h in range(K):
   self.faces.append((last[h-1],last[h],center,3) if metal else (last[h-1],last[h],center,4) if rounded else (last[h],last[h-1],center,4));self.join(center,last[h],3000,.8)
  if rounded:
   # A formed diaphragm spans the crown. The cylindrical neck continues
   # from the underside at its actual attachment latitude.
   height=.15353 if self.b.family!='phones' else .095
   for row in moving+[[center]]:
    radius=np.linalg.norm(self.p[row[0]][:2]-[0,cy])/r if row!=[center] else 0.
    z=r*(.07+height*(1.-(radius/edge)**2))
    if self.b.bare:
     # Pressed film with a raised central dome and a low winding land.
     t=max(0.,(radius-neck)/(edge-neck))
     z=r*(.088-.018*t+.034*math.sin(math.pi*t)**2+.060*max(0.,1.-(radius/neck)**2))
     # Shallow oblique flutes run from the coil land into the free edge.
     if len(row)==K and self.b.film_flag:
      for h,i in enumerate(row):
       self.p[i][2]=z+.008*r*math.sin(math.pi*t)**2*math.sin(12*theta[h]+3*t)
      continue
    if self.b.family=='opposed':
     # Spherical aluminium cap. The neck is bonded underneath the crown.
     R=(.945**2+.183**2)/.366
     z=r*(.288-R+math.sqrt(R**2-radius**2))
    for i in row:self.p[i][2]=z
  if self.b.family=='opposed':
   # The spun diaphragm overhangs the re-entrant suspension. Keep the
   # pressure boundary at the bead and carry the skirt mass on the cone.
   last=lip
   for inner,width in ((edge,.87),(.87,.945)):
    area=math.pi*r*r*(width**2-inner**2)
    row=ring('skirt',width,.288-R+math.sqrt(R*R-width*width),area*self.sections[0]['cone'].areal)
    self.band(last,row,coneTag,2e5,.23)
    for i,j in zip(moving[7],row):self.join(i,j,8e4,.24)
    last=row
  # Bending resistance across adjacent meridian hinges. Neighboring
  # rows share a two-pitch span as in the original formed cap. These
  # paths tear individually and do not connect the cap to a fixed point.
  dome=[hub]+moving[9:]
  # The glue fillet laps onto the first cone strip. The dome can
  # still separate along the bead or buckle above it.
  for i,j in zip(moving[1],dome[1]):self.join(i,j,28000,.42)
  for j in range(2,len(dome)):
   for a,b in zip(dome[j-2],dome[j]):
    self.join(a,b,7000 if metal else 2400,.28,axis=1)
  # Projected areas for the pressure integral. Each meridian owns an
  # annular strip, including the pole of the cap. Sum weights to catalog Sd.
  bands=moving[9:][::-1]+moving[:9]
  radii=np.array([np.linalg.norm(self.p[row[0]][:2]-[0,cy]) for row in bands])
  bounds=np.r_[radii[0]*.5,.5*(radii[1:]+radii[:-1]),radii[-1]]
  self.load[center][0]=sd*(bounds[0]/radii[-1])**2
  for row,fraction in zip(bands,np.diff((bounds/radii[-1])**2)):
   for i in row:self.load[i][0]=sd*fraction/K
  # Corrugations carry local shear. Distributed axial compliance links provide
  # the measured small-signal restoring force between the hub and basket.
  # Three axial paths per angular sector per row (radial plus diagonals).
  # Split the nominal compliance across roll, spider and hub support.
  # A single connected roll with two skins and through-thickness struts.
  # Spread the suspended mass across both skins. Keep the inner and outer
  # tangents continuous at the crown. End rows share the actual cone and rim.
  previous=[lip,lip];cms=pr.cms if passive else self.cms
  height=.78 if xl else (.11 if rounded else .145)
  if self.b.bare:height=.042
  gauge=self.sections[unit_id]['surround'].t
  if self.b.family=="opposed":height=-.118
  profile=sections.surround(edge,height,gauge/r,self.b.roll)
  rows=range(1,18,2 if self.b.family=='opposed' else 1)
  for j in rows:
   surface=[]
   for skin in range(2):
    width,z=profile[j,skin]
    row=ring('surround',width,z,M*.04/len(rows)*(1.42 if self.b.roll else 1.))
    if self.b.film_flag:
     for h,i in enumerate(row):
      self.p[i][2]+=.004*r*math.sin(math.pi*j/18)**2*math.sin(12*theta[h]+3+j/12)
    before=len(self.faces)
    self.band(previous[skin],row,11 if xl else (10 if skin else 2),.625/cms/K,2.2 if xl else 1.25)
    if skin:
     self.faces[before:]=[(a,c,b,m) for a,b,c,m in self.faces[before:]]
    previous[skin]=row;surface.append(row)
   for h,(i,k) in enumerate(zip(*surface)):
    self.join(i,k,1800.,.94,axis=15)
    self.join(i,surface[1][h-1],270.,1.18,axis=15)
    if j>1:
     self.join(i,prior[1][h],180.,1.4,axis=15)
     self.join(k,prior[0][h],180.,1.4,axis=15)
   prior=surface
  for skin,last in enumerate(previous):
   self.band(last,rim,11 if xl else (10 if skin else 2),.625/cms/K,1.2)
   # The clamped flange grips two plies across the last two rows.
   # Transfer peel and shear through the whole width of the bond.
   for h,i in enumerate(last):
    prev=self.parts[prefix+'surround'][(-4+skin)*K+h]
    self.join(prev,rim[h],1600.,1.25,axis=15)
    for off in (-1,0,1):
     pair=tuple(sorted((i,rim[(h+off)%K])))
     self.pairs[pair]=(1300.,1.45,0.,15.)
  if passive or not xl:
   # The molded inner bead grips two plies at the cone shoulder too.
   for skin in range(2):
    for h,i in enumerate(lip):
     for off in (-1,0,1):
      v=self.parts[prefix+'surround'][skin*K+(h+off)%K]
      self.pairs[tuple(sorted((i,v)))]=(1300.,1.45,0.,15.)
     self.join(i,self.parts[prefix+'surround'][(2+skin)*K+h],1600.,1.25,axis=15)
  for i in hub:self.load[i][2 if passive else 1]=1/K
  if passive:
   disk=ring('weight',.195,-.33 if pr.spider else -.14,M*(.069 if pr.spider else .148)+.001*self.b.ballast)
   self.band(hub,disk,8,8e4)
   spiderhub=disk
  else:
   # Leave room between the moving spider/lead exit and stationary plate
   # for the declared inward stroke. Extend the tube down to the new gap.
   recess=self.b.setback
   # Respect the spider bond lands and six winding bands while
   # subdividing long free spans according to circumferential pitch.
   # These rows carry mass, collision, heat and plastic rest vectors.
   neck=[self.p[hub[0]][2]/r]+[(-.17-.214*j/5 if not xl else (-.417 if j==1 else -.563-(recess-.147)*(j-2)/4)) for j in range(1,6)]
   lands=[-.416-recess-.034*j for j in range(6)]
   if self.b.bare:
    # Six adhesive bands represent the inner enamel of the winding.
    # The top turn sits directly under the diaphragm's glue line.
    neck=neck[:1]
    # Space turns uniformly in the finished shallow motor. Scaling
    # only the rear half otherwise crowds turns below the film plane.
    def unscale(z):return np.where(z<0.,z/self.b.profile_depth,z)
    end=-.55*self.b.profile_depth
    lands=unscale(np.linspace(neck[0]-.035,end,6)).tolist()
   span=abs(np.diff(neck+lands[:1]))
   counts=np.maximum(1,np.ceil(span/(.237*math.tau/K*1.42)).astype(int))
   # Reserve room for three solid flanges in twin spider-backed PR builds.
   capacity=40 if self.b.pr_count<2 else (13 if self.b.pr.spider else 32)
   # Paired long-stroke motors share the strip scratch budget. Keep
   # every spider land and turn, coarsening the clear span only.
   if self.b.pair:capacity=24
   if self.b.family=='opposed':capacity=12
   while counts.sum()+5>capacity:
    counts[np.argmax(np.where(counts>1,counts/span,0.))]-=1
   plies=[hub];landings=[hub];last=hub
   for j,(u,v,nrows) in enumerate(zip(neck,neck[1:]+lands[:1],counts)):
    for z in np.linspace(u,v,nrows+1)[1:]:
     row=ring('former',.237,z,M*.06/11/nrows)
     self.band(last,row,6,9e4,.23 if j<5 else .35);last=row;plies.append(row)
    landings.append(last)
   # Leave room for the inward-facing fold and the winding runout.
   spiderhub=None if self.b.bare else landings[2] if xl else landings[4]
   carrier=[last]
   for z in lands[1:]:
    row=ring('former',.237,z,M*.06/11)
    self.band(last,row,6,9e4,.35);carrier.append(row);last=row
    plies.append(row)
   lip=ring('former',.237,-.616-recess,M*.06/11)
   self.band(last,lip,6,9e4,.35);plies.append(lip)
   if spiderhub is not None:
    self.collarRows=plies[plies.index(spiderhub)-1:plies.index(spiderhub)+2]
    for h,i in enumerate(self.collarRows[0]):
     self.join(i,self.collarRows[2][h],1.1e5,.35)
   # Folded end band with extra resin under the bottom winding.
   self.tube=np.asarray(plies)
   if self.b.family=='opposed':
    # Bond a shallow annular web between neck and skirt. Motor force
    # spreads across the back of the dome instead of loading one ring.
    # The spun return and each of its glue lands fail independently.
    last=plies[1]
    for j in range(2,9,2):
     radius=np.linalg.norm(self.p[moving[j][0]][:2]-[0,cy])/r
     z=self.p[moving[j][0]][2]/r
     depth=.11-.06*j/8
     width=radius-np.linalg.norm(self.p[moving[j-2][0]][:2]-[0,cy])/r
     row=ring('carrier',radius,z-depth,math.tau*radius*width*r*r*.00014*2700)
     self.band(last,row,46,5e5,.16)
     for h,i in enumerate(row):
      self.join(i,moving[j][h],2.8e5,.21)
      self.join(i,moving[j-1][h],1.8e5,.22)
     last=row
   # One continuous helical conductor, with independent adhesive and wire links.
   turns=24;size=K*turns
   self.wireRadius=.0041*r
   points=np.tile(unit,(turns,1))*(.244*r)+[0.,cy,0.]
   points[:,2]=-r*(.4+recess+.204*np.arange(size)/size)
   if self.b.bare:
    points[:,2]=unscale(np.linspace(neck[0]-.008,end,size))*r
   wire=self.add('winding',points,M*.232)
   for j,h in enumerate(wire):
    self.load[h][3]=1/size
    self.join(h,carrier[j//(4*K)][j%K],62000,1.6,axis=3)
    if j>=K:self.join(h,wire[j-K],11000,.85,axis=7)
    elif self.b.film_flag:
     # The first turn sits in the diaphragm adhesive, independently
     # of the enamel joining neighbouring turns on the cylindrical pack.
     for v in (hub[j],hub[j-1],hub[(j+1)%K]):self.join(h,v,22000,.86,axis=7)
   leads=[];self.terminals=[]
   for side,h in enumerate([wire[0],wire[-1]]):
    if self.b.bare:
     leads.append(self.film_lead(h,side,moving[:9],r,M))
     continue
    slot=(-7 if side else 1)
    center=lead_end(theta[slot],.753*r,cy,(-.363 if xl else -.214)*r)
    pts,tris,bonds=binding_post(center,min(.006,r*.075),side)
    post=self.add('terminal',pts,max(.00065,.008*frame))
    for i,j,k,tag in tris:self.faces.append((post[i],post[j],post[k],tag))
    for i,j in bonds:self.join(post[i],post[j],1.2e5,.35)
    self.terminals.append((post,slot))
    target=post[24]
    path=np.zeros((48,3))
    # Exit through the bore before flaring out to the basket.
    eye=self.p[h].copy();eye[2]=(-.315 if xl else -.28)*r
    path[:12]=self.p[h]+(eye-self.p[h])*np.arange(1,13)[:,None]/12
    t=np.linspace(0.,1.,241)[:,None]
    if not xl:
     # Sweep away from the other crimp, perpendicular to the direct
     # path, then sample by arc length so the braid can pay out.
     vec=self.p[target]-eye
     lateral=np.array([-vec[1],vec[0],0.])
     lateral*=(-1 if side else 1)/np.linalg.norm(lateral)
     # Let the return braid exit radially before sweeping past the tube.
     # Blend into the service loop smoothly so it still has enough
     # length to pay out on a deep inward stroke.
     sweep=1.-.45*(1.-t)**5 if side else 1.
     bow=(.185+min(.07,X/r*.25))*sweep*lateral+[0,0,-.036]
     arc=eye+t*vec+r*np.sin(math.pi*t)*bow
    else:
     # Opposing swept service loops. Sample by arc length to avoid tiny
     # highly strained sections at the eye and lug.
     local=np.array([0.,cy,0.])
     end=self.p[target]-local
     phase0=math.atan2(eye[1]-cy,eye[0])
     phase1=math.atan2(end[1],end[0])
     phase=phase0+t*(phase1-phase0)+(-1.55 if side else 1.79)*np.sin(math.pi*t)
     rr=.244*r*(1-t)+np.linalg.norm(end[:2])*t
     z=eye[2]*(1-t)+end[2]*t-.012*r*np.sin(math.pi*t)
     arc=local+np.hstack([rr*np.cos(phase),rr*np.sin(phase),z])
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))]
    path[12:]=np.array([np.interp(length[-1]*np.arange(1,37)/37,length,p) for p in arc.T]).T
    ids=self.add('lead',path,M*.004)
    # Lightweight tinsel loop. Keep winding runout and the two
    # terminal crimp samples at their original mass. The free braid has
    # less inertia and thermal capacity. Do not raise the tensile limit.
    for node in ids[12:-2]:self.mass[node]*=.40
    # Varnished runout is bonded to the tube until it clears the top plate.
    # Adhesive may fail thermally or mechanically, independent of copper.
    for node in ids[:12]:
     sector=-1 if side else 0
     band=min(landings[1:]+carrier[1:],key=lambda row:np.linalg.norm(self.p[node]-self.p[row[sector]]))
     # Resolve strain over the two sides of the varnish footprint.
     for offset in (-1,1):
      self.join(node,band[(sector+offset)%len(band)],12500,1.1,axis=7)
    # Mechanical crimp spreads tensile load across the brass eye. The
    # electrical joint still opens when the last braid segment fails.
    for h in (-1,-2):
     near=sorted(post[:8],key=lambda j:np.linalg.norm(self.p[ids[h]]-self.p[j]))
     for lug in near[2:5]:
      if np.linalg.norm(self.p[ids[h]]-self.p[lug])>1.2*self.wireRadius:
       self.join(ids[h],lug,17500.,1.06,axis=19)
    self.join(ids[-1],target,34000,1.,axis=4)
    self.wireEdges.append((ids[-1],target))
    leads.append(ids)
   path=leads[0][::-1]+wire+leads[1]
   for i,j in zip(path,path[1:]):
    self.join(i,j,32000,.525,axis=2 if i in wire and j in wire else 4)
    self.wireEdges.append((i,j))
  base=ring('basket',.62,-.752 if xl else (-.39 if passive else -.34),frame*.27)
  # The spokes form open channels. Their two flanges and the crown are
  # distinct mass-carrying strips. A return around the spider seat joins
  # all six spokes, including on an unmotorized passive frame.
  seatZ=self.p[base[0]][2]/r
  # Fold the basket behind the last corrugation before turning inward.
  # A straight line from the cloth seat to the top plate cuts through it.
  lipDepth=.046 if passive or xl else .078
  edgeRow=ring('basket',.672,seatZ-lipDepth,frame*.07)
  self.band(base,edgeRow,18,5.e5,.20)
  self.band(rim,base,-1,4e5,.20,True)
  for h in range(0,K,8):
   def bunch(row):return [row[(h+l)%K] for l in (-1,0,1,2)]
   def cross(t):
    if self.b.bare:
     # Injection moulded radial webs, cut away between the vents.
     return [unit[k%K]*r*(.873-.253*t)+[0.,0.,r*(.052*(1.-t)+seatZ*t)] for k in range(h-1,h+3)]
    # Continuous fillet from the wide flange to a narrow, raised crown.
    f=math.sin(math.pi*t)
    width=.3927*(1.-.38*f)
    mid=math.tau*(h+.5)/K
    points=[]
    for off in (-.5,-.34,.34,.5):
     phi=mid+width*off
     radius=.873*(1-t)+.62*t+(.07 if abs(off)<.4 else .015)*f
     # Neck in below the 0.84 R cutout. Keep the stamped crown
     # inside the baffle opening even on the deep motor frame.
     radius-=.098*min(1.,8*t)*(1.-t)**2
     z=(.052*(1-t)+seatZ*t+.022*f)
     points.append([r*radius*math.cos(phi),cy+r*radius*math.sin(phi),r*z])
    return points
   prev=bunch(rim)
   steps=8 if xl else 5
   for j in range(1,steps+1):
    row=bunch(base) if j==steps else self.add(prefix+'basket',cross(j/steps),frame*.115/(6*(steps-1)))
    for l in range(3):
     i,k=prev[l:l+2];x,y=row[l:l+2]
     self.faces.extend([(i,x,k,18),(k,x,y,18)])
     for a,b in ((i,k),(x,y),(i,x),(k,y),(i,y),(k,x)):self.join(a,b,440000,.24)
    if j==1:self.roots.extend(zip(prev,row))
    for l in (0,3):
     if j==1:self.join(row[l],bunch(foot)[l],4.e5,.24)
     if j==steps:self.join(prev[l],bunch(edgeRow)[l],4.e5,.24)
    prev=row
  if xl:
   # Paired ribs on a deep basket support the larger overhung motor.
   for j in range(0,K,8):
    for edge in (-1,2):
     self.join(foot[j+edge],base[j+edge],5e5,.20)
     self.join(outer[j+edge],base[j+1-edge],4e5,.20)
  for i in range(K):self.join(base[i],base[i-1],3e5,.2)
  if not passive and not self.b.bare:
   for post,slot in self.terminals:
    for h in range(0,8,2):
     self.join(post[h],base[slot+(1 if h==2 else 0)],2.8e5,.24)
     self.join(post[h+8],rim[slot-(1 if h==6 else 0)],2.8e5,.24)
  # Two spaced spiders for high stroke motors, each attached to its
  # own band of the tube. Split the measured compliance between them.
  compliance=pr.cms if passive else self.cms
  if self.b.bare:self.parts['spider']=[]
  packs=[] if self.b.bare or passive and not pr.spider else [(spiderhub,base,10,.031)]
  if xl:
   # Two distinct basket shelves keep the moving folds apart and
   # transmit rocking moments through the depth of the frame.
   lower=ring('basket',.62,-.93,frame*.10)
   self.band(base,lower,18,4e5,.20,True)
   for h in range(K):self.join(lower[h],lower[h-1],3e5,.20)
   packs=[(landings[1],base,5,.078),(landings[3],lower,5,.078)]
  for mount,seat,spans,pleat in packs:
   web=[mount];self.webs.append(web)
   last=mount
   z0=self.p[mount[0]][2]/r
   for j in range(1,spans+1):
    u=j/spans
    row=seat if j==spans else ring('spider',(.195 if passive else .237)*(1-u)+.62*u,z0*(1-u)+u*self.p[seat[0]][2]/r+pleat*(-1)**j,M*.079/(8 if xl else 9))
    web.append(row)
    startFace=len(self.faces)
    self.band(last,row,12,.66/compliance/K,2.8 if xl else 1.45)
    if j==1 and not passive:
     # Pierced feed-through at the two winding ends. Keep load-bearing
     # stitches around this small exit, leaving an actual hole in the sheet.
     self.faces[startFace:]=[face for k,face in enumerate(self.faces[startFace:]) if k//2 not in (47,0,1)]
    if j!=spans:
     for h in range(K):
      self.pairs[tuple(sorted((row[h],row[h-1])))]=(16000,.57,0.,14.)
    scale=spans/(len(packs)*3*K)
    for h in range(K):
     for off in (-1,0,1):
      pair=tuple(sorted((last[h],row[(h+off)%K])))
      self.pairs[pair]=(.795*scale/compliance,2.8 if xl else 1.45,scale*(pr.rms if passive else self.rms),-X/spans)
    last=row
  if passive:
   # Flat rear ballast face, supported by its own annular mass.
   wmass=sum(self.mass[i] for i in disk)
   for i in disk:self.mass[i]*=.46 if metal else .85
   last=disk
   if metal:
    # Distribute the puck inertia over its face. The central boss
    # supports the dish with local bonds, avoiding a high-valence star.
    back=ring('weight',.118,-.14,.34*wmass)
    boss=ring('weight',.052,-.14,.16*wmass)
    self.band(disk,back,8,80000,.37);self.band(back,boss,8,80000,.37)
    last=boss
    for j in range(1,9):
     support=disk if j<=3 else back if j<=6 else boss
     for h,v in enumerate(moving[8+j]):
      for off in (-1,0,1):
       self.join(support[(h+off)%K],v,28000,.42)
   pole=self.add(prefix+'weight',[[0,cy,self.p[disk[0]][2]]],wmass*(.04 if metal else .15))[0]
   for h in range(K):
    self.join(last[h],pole,8e4,.37)
    self.faces.append((last[h],last[h-1],pole,8))
   if metal:self.join(pole,center,36000,.42)
   return
  if xl:
   edgeRow=ring('basket',.672,-1.055,frame*.07)
   self.band(lower,edgeRow,18,5.e5,.20)
  last=edgeRow
  bottom=self.b.backplate
  # Top plate bore, undercut, back plate and center pole.
  # The load between the plates passes through the brittle ferrite annulus.
  # Allocate clearance for rocking and lead runout on deep motors.
  clearance=min(.041,max(0.,.03*X/r-.002)+.04*max(0.,X/r-.32))
  vent=self.b.pole_diameter/self.b.outer
  profile=[(.49,-.44),(.256+clearance,-.44),(.256+clearance,-.575),(.49,-.575),(.284,bottom+.07),(.49,bottom+.07),(.49,bottom),(.226-clearance,bottom+.07),(.226-clearance,-.605),(.226-clearance,-.44),(vent,-.44),(vent,bottom)]
  self.gapStart=len(self.faces)+K*2
  steel=[]
  for h,(u,z) in enumerate(profile):
   # The bored-out cylinder changes the mass of the pole and back iron.
   kg=frame*.46*5/len(profile)
   if h in (7,8,9,10,11):
    radius=.226-clearance
    kg*=(radius**2-vent**2)/(radius**2-.092**2)
   row=ring('motor',u,z-recess,kg)
   if h==0:
    # The stamped annulus belongs to the basket. Its seams share the
    # actual motor and flange nodes, including their breakable joints.
    self.band(last,row,18,8e5,.16)
   elif h not in (4,7):self.band(last,row,8,8e5,.16)
   last=row;steel.append(row)
   for i in row:self.load[i][3]=-1/(len(profile)*K)
  # Flat underside and separate interior stop. The two radial braces
  # inside the plate carry force but are not impact surfaces.
  self.band(steel[6],steel[7],-1,8e5,.16)
  self.band(steel[-1],steel[7],-1,8e5,.16)
  # The inner bore is supported by the return iron through its depth.
  # Cross-brace the annulus against bending under motor reaction.
  self.band(steel[-1],steel[4],-1,8e5,.16)
  self.band(steel[-1],steel[8],-1,8e5,.16)
  self.band(steel[10],steel[8],-1,8e5,.16)
  self.band(steel[6],steel[-1],8,8e5,.16)
  self.stopStart=len(self.faces)
  self.band(steel[4],steel[7],8,8.e5,.16)
  self.gapEnd=len(self.faces)
  # The front pole shoe has a cylindrical outside face. Close the return
  # from the back-plate land to the root of the pole, behind the coil.
  self.band(steel[3],steel[0],8,8.e5,.16)
  # Six flared metal gussets triangulate the basket in depth. Each face
  # shares the mechanical links of the rib and fails with its own bonds.
  for h in range(0,K,8):
   a0,a1=outer[h-1],outer[(h+2)%K]
   b0,b1=base[h-1],base[(h+2)%K]
   c0,c1=steel[0][h-1],steel[0][(h+2)%K]
   for i,j,k in [(a0,b0,c0),(a1,c1,b1),(a0,c0,c1),(a0,c1,a1)]:
    # Internal diagonal ties carry the outer rib reaction.
    for l,t in [(i,j),(j,k),(k,i)]:self.join(l,t,7e5,.14)
   for off in (-1,0,1,2):
    self.join(foot[h+off],steel[0][(h+1-off)%K],6.e5,.18)
    self.join(rim[h+off],steel[3][(h+off)%K],6.e5,.18)
   # Include sheet metal volume in the tributary mass of the rib.
   volume=self.sections[0]['basket'].t*np.linalg.norm(self.p[a0]-self.p[c0])*np.linalg.norm(self.p[a0]-self.p[a1])
   self.gussets.append(([a0,a1],[b0,b1],[c0,c1],volume))
  pts,faces,bonds,interfaces=ferrite(.481*r,.301*r,(-.576-recess)*r,(bottom+.071-recess)*r,cy)
  ceramic=self.add('ferrite',pts,math.pi*(.481**2-.301**2)*r**3*(-bottom-.647)*4900)
  for i,j,k,tag in faces:self.faces.append((ceramic[i],ceramic[j],ceramic[k],tag))
  for i,j in bonds:self.join(ceramic[i],ceramic[j],8.e5,.29)
  for i,j in interfaces:self.join(ceramic[i],ceramic[j],7.5e5,.0038*r,axis=12)
  for k,i in enumerate(ceramic):
   edge=2*(k//8+int(k%4 in (1,2)))%K
   layer=(3 if k%4<2 else 2) if k%8<4 else (5 if k%4<2 else 4)
   # The glue layer has a finite opening tolerance even on small motors.
   self.join(i,steel[layer][edge],4.8e5,max(.00030,.005*r),axis=13)
 def film_lead(self,end,side,rows,r,mass):
  # A lacquered tail follows the underside of the film. The return end
  # climbs the coil first. A short compliant bend wraps over the frame.
  slot=-2 if side else 1
  axis=unit[slot];tangent=np.cross([0,0,1],axis)
  xyz=[r*(axis*x+tangent*y+[0,0,z]) for z in (-.234/self.b.profile_depth,-.246/self.b.profile_depth)
       for x,y in ((.796,-.075),(.945,-.075),(.945,.075),(.796,.075))]
  pad=self.add('terminal',xyz,.149*.15*.012*r**3*8300)
  for a,b,c,d in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):
   self.faces.extend([(pad[a],pad[b],pad[c],43),(pad[a],pad[c],pad[d],43)])
  for j,i in enumerate(pad):
   for other in pad[:j]:self.join(i,other,1.2e5,.32)
  self.terminals.append((pad,slot))
  anchors=[row[slot] for row in rows]
  anchors+=np.array(self.parts['surround']).reshape(-1,2,K)[:,1,slot].tolist()
  anchors.append(self.parts['rim'][K+slot])
  curve=[self.p[end]]+[self.p[i]-[0,0,.008*r] for i in anchors]
  curve.extend([r*(axis*.912+[0,0,-.06]),r*(axis*.91+[0,0,-.69]),self.p[pad[0]]])
  arc=np.array(curve)
  length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))]
  path=np.array([np.interp(length[-1]*np.arange(1,49)/49,length,q) for q in arc.T]).T
  ids=self.add('lead',path,mass*.004)
  # Two flexible adhesive legs per station, with no prescribed motion.
  for k,i in enumerate(anchors):
   j=int(np.argmin(np.linalg.norm(path-self.p[i],axis=1)))
   self.join(ids[j],i,3200 if k<9 else 800,1.65,axis=7)
  self.join(ids[-1],pad[0],34000,1.,axis=4)
  self.wireEdges.append((ids[-1],pad[0]))
  return ids
 def contour(self,xy,r):
  half=math.pi/self.b.sides
  radial=1/np.cos((np.arctan2(xy[:,1],xy[:,0])+half)%(2*half)-half)
  ratio=1+.84*(radial-1) if self.b.sides==4 else .965*math.cos(half)*radial+.035
  blend=np.clip((np.linalg.norm(xy[:,:2],axis=1)/r-.36)/.34,0.,1.)
  return xy*(1+(ratio-1)*blend)[:,None]

 def shape_driver(self,r,cy):
  # Profile the active cone only. The circular piston neck and all
  # motor parts retain the measured gap and bolt heads keep their shape.
  center=[0.,cy]
  for key in ('cone','surround','rim','flange','basket'):
   ids=self.parts[key]
   points=np.asarray([self.p[i] for i in ids])
   shaped=center+self.contour(points[:,:2]-center,r)
   if key=='basket':
    # Blend the polygonal flange into the circular spider seat. Scaling
    # the seat with the rim can put the last pleat outside the stamping.
    seat=points[0,2]
    t=np.clip((points[:,2]-seat)/(.052*r-seat),0.,1.)
    shaped=points[:,:2]+t[:,None]*(shaped-points[:,:2])
   points[:,:2]=shaped
   if key=='surround':
    skins=points.reshape(-1,2,K,3)
    depth=skins[:,0]-skins[:,1]
    normal=depth/np.linalg.norm(depth,axis=2,keepdims=True)
    middle=skins.mean(1)
    offset=.5*self.sections[0]['surround'].t*normal
    skins[:,0]=middle+offset;skins[:,1]=middle-offset
   for i,q in zip(ids,points):self.p[i]=q
  for prefix,head,seat,_ in self.boltSeats:
   if prefix:continue
   shift=np.asarray(self.p[seat])[:2]-np.asarray(self.p[head[-1]])[:2]
   for i in head:self.p[i][:2]+=shift

 def cabinet(self):
  W,H,D=self.W,self.H,self.D;b=self.b
  # The baffle and back each span both apertures.
  points={};boundary=[];inset={};duct=set()
  def panel(p):
   key=tuple(np.round(p,8))
   if key not in points:
    points[key]=self.add('cabinet',[p],.001)[0]
   return points[key]
  def rect(x0,x1,low,high,z):
   return [panel(p) for p in square*[(x1-x0)/2,(high-low)/2,0]+[(x0+x1)/2,(high+low)/2,z]]
  vent=[0,b.w*.0005,b.gap*.0005,b.pr.outer*.0005][b.kind]
  vy=-H+self.wall+vent+.008
  split=(self.cy-b.outer*.0005+vy+vent)/2 if b.kind else -H
  bays=[(-W,W,split,H,0.,self.cy)]
  if b.pr_count==2:
   pitch=b.spacing*.001
   bays=[((j-.5)*pitch,(j+.5)*pitch,-H,H,j*pitch,0.) for j in (0,-1,1)]
  elif b.kind:bays.append((-W,W,-H,split,0.,vy))
  # Twin spider-backed radiators add two fabric webs and baskets.
  # Coarsen only the flat panel interiors on these three-bay builds.
  # All holes, bolts, seams and the two pressure skins retain their samples.
  compact=b.pr_count==2 and b.pr.spider
  for ix,(x0,x1,low,high,cx,cy) in enumerate(bays):
   outer=rect(x0,x1,low,high,0.)
   isport=ix and b.area
   r=vent if ix else b.outer*.0005
   xy=square*[b.w*.0005,vent,0] if isport and b.kind==2 else unit*r*(1 if isport else .84)
   if ix==0 and b.sides:xy=self.contour(xy,r)
   hole=xy+[cx,cy,0]
   row=[panel(p) for p in hole]
   for i in row:inset[i]=self.p[i][:2]
   if isport:
    duct.update(row);last=row
    for h in range(1,10):
     tube=self.add('duct',hole-[0,0,b.length*.001*h/9],.002*b.length/100)
     self.band(last,tube,18,1.6e5,.24);last=tube
   else:
    # Drill the baffle on the same pitch circle as the bolt heads. The
    # threaded seats are actual vertices in both skins of the annulus.
    pitchCircle=unit*(.937*r)
    if ix==0 and b.sides:pitchCircle=self.contour(pitchCircle,r)
    hole=pitchCircle+[cx,cy,0]
    seats=[panel(p) for p in hole]
    self.band(row,seats,0,7e5,.16)
    for i in seats:inset[i]=self.p[i][:2]
    self.prefixes.append(('','PR ','PR2 ')[ix])
    self.centers[ix]=(cx,cy,r)
    start=len(self.p)
    self.driver(ix,cy,r,seats)
    if ix==0 and b.sides:
     self.shape_driver(r,cy)
     x,y=xy[:,:2].T
     annulus=.5*np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))-self.sd
     for i in self.parts['rim'][K:]:self.load[i][6]=annulus/K
    if cx:
     for j in range(start,len(self.p)):self.p[j]=np.asarray(self.p[j])+[cx,0.,0.]
    row=seats
   for t in ([.25,.5,.75,1] if isport else ([.5,1] if compact else [1/3,2/3,1])):
    nxt=[panel(p) for p in hole*(1-t)+np.array([self.p[i] for i in outer])*t]
    self.band(row,nxt,0,7e5,.16);row=nxt
   # Skip interior partition at the shared baffle seam.
   for h in range(K):
    i,j=outer[h-1],outer[h]
    if not any(abs(abs(self.p[i][axis])-extent)<1e-8 and abs(self.p[i][axis]-self.p[j][axis])<1e-8 for axis,extent in enumerate((W,H))):continue
    boundary.append((i,j))
   back=rect(x0,x1,low,high,-D*2)
   row=back
   if b.opening:
    # Join the inner and outer rear skins at a rectangular aperture.
    for f in (.5,1.):
     sx=1-f*(1-.84)
     sy=1-f*(1-b.opening/.84)
     nxt=rect(-W*sx,W*sx,-H*sy,H*sy,-2*D)
     self.band(row,nxt,0,7e5,.16);row=nxt
    continue
   for t in ([.4] if compact else [.72,.44,.16]):
    nxt=[panel((self.p[i]-[(x0+x1)/2,(low+high)/2,-2*D])*t+[(x0+x1)/2,(low+high)/2,-2*D]) for i in back]
    self.band(row,nxt,0,7e5,.16);row=nxt
   center=panel(np.array([(x0+x1)/2,(low+high)/2,-2*D]))
   for h in range(K):
    self.join(row[h],center,6e5,.2);self.faces.append((row[h-1],center,row[h],0))
  # Independent rails. The outer and inner skins of each panel have distinct
  # nodes on both sides of every butt joint. Keep the hairline glue thickness.
  ends=list(self.parts['cabinet'])
  plates={};g=.000075
  for axis in (0,1):
   for sign in (-1,1):
    extent=(W,H)[axis]
    breadth=(H-self.wall-g,W)[axis]
    plate=[]
    for z in np.linspace(-self.wall-g,-2*D+self.wall+g,6):
     row=[]
     for t in np.linspace(-breadth,breadth,7):
      pos=np.array([sign*extent,t,z] if axis==0 else [t,sign*extent,z])
      row.append(self.add('cabinet',[pos],.001)[0])
     plate.append(row)
    plates[axis,sign]=plate
    for h in range(1,len(plate)):
     for l in range(1,len(plate[h])):
      i,j,x,y=plate[h-1][l-1],plate[h-1][l],plate[h][l-1],plate[h][l]
      self.faces.extend([(i,j,x,0),(j,y,x,0)])
      for u,v in [(i,j),(i,x),(j,y),(x,y),(j,x),(i,y)]:self.join(u,v,7e5,.16)

  # Tributary areas give MDF panel mass and the pressure force vector.
  for j in self.parts['cabinet']:self.mass[j]=0.
  for i,j,k,m in self.faces:
   if m:continue
   a,b2,d=[self.p[t] for t in (i,j,k)]
   area=np.cross(b2-a,d-a)/6
   if area@(a+[0,0,D])<0:area=-area
   for t in (i,j,k):
    self.mass[t]+=np.linalg.norm(area)*self.wall*panels[b.panel].rho
    self.load[t][4:7]+=area
  inner={}
  railAxis={i:axis for (axis,sg),plate in plates.items() for row in plate for i in row}
  for i in self.parts['cabinet']:
   x,y,z=self.p[i];v=np.array([x,y,z])
   if i in railAxis:
    ax=railAxis[i]
    v[ax]-=np.sign(v[ax])*self.wall
   else:v[2]+=self.wall*(-1 if z==0 else 1)
   self.mass[i]*=.5
   ii=self.add('liner',[v],self.mass[i])[0];inner[i]=ii
   self.join(i,ii,6e5,.16)
  self.inner=inner
  from collections import Counter
  contour=Counter()
  for i,j,k,mat in self.faces.copy():
   if mat:continue
   self.faces.append((inner[i],inner[k],inner[j],0))
   for l,t in [(i,j),(j,k),(k,i)]:
    self.join(inner[l],inner[t],7e5,.16)
    self.join(l,inner[t],4e5,.22)
    contour[tuple(sorted((l,t)))]+=1
  for (i,j),count in contour.items():
   if count==1 and i not in duct:self.faces.extend([(i,j,inner[j],0),(i,inner[j],inner[i],0)])
  # Vectorize nearest-seat searches. np.argmin keeps the first candidate
  # on ties, matching the panel order used when the joint was authored.
  def distances(points,target):
   delta=points-target
   return np.sqrt((delta[:,None,:]@delta[:,:,None]).ravel())
  if b.braced:
   back=[inner[t] for t in ends if self.p[t][2]<0]
   backPoints=np.array([self.p[t] for t in back])
   # Rectangular wooden battens across the rear lining, between the two
   # side panels. Four shear-carrying rails per span with staggered ties.
   width=min(.011,self.wall,.075*min(W,H))
   z=-2*D+self.wall+.5*width
   if min(self.p[i][2] for i in self.parts['motor'])<z+width:raise ValueError('Increase depth for rear bracing')
   nspan=16
   for y in (-.52*H,.52*H):
    if b.area and abs(y-vy)<vent+width and b.length*.001>=-z-width:raise ValueError('Brace intersects vent')
    last=None
    for xi,x in enumerate(np.linspace(-W+self.wall,W-self.wall,nspan+1)):
     pts=[np.array([x,y+u*width,z+v*width]) for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
     row=self.add('brace',pts,panels[b.panel].rho*width**2*2*(W-self.wall)/nspan*(.5 if xi in (0,nspan) else 1.))
     for j,i in enumerate(row):
      self.join(i,row[j-1],3e5,.15);self.join(i,row[j-2],3e5,.15)
      if last:
       self.join(i,last[j],6e5,.12);self.join(i,last[j-1],3e5,.15)
       self.faces.extend([(last[j-1],i,last[j],0),(last[j-1],row[j-1],i,0)])
      if j<2 or xi in (0,nspan):
       surface=back if j<2 else [inner[t] for r in plates[0,int(np.sign(x))] for t in r]
       points=backPoints if j<2 else np.array([self.p[t] for t in surface])
       target=surface[distances(points,self.p[i]).argmin()]
       if np.linalg.norm(self.p[target]-self.p[i])>1e-8:self.join(i,target,4.e5,.18)
     last=row
  for seat,sleeve in self.inserts.items():
   self.mass[inner[seat]]+=sleeve*.5
   self.mass[seat]+=sleeve*.5
  # Attach edge nodes via an adhesive layer with a measured opening computed
  # per bond. Spacing is the tributary length contributing to acoustic leaks.
  self.panels={'Baffle':[i for i in ends if self.p[i][2]==0.],
               'Back':[i for i in ends if self.p[i][2]!=0.]}
  self.seams={};self.fasteners=[]
  names={(0,1):'Right',(0,-1):'Left',(1,1):'Top',(1,-1):'Bottom'}
  def glue(i,j,axis,width):
   key=tuple(sorted((i,j)))
   # Wider, thicker bonded edges carry more peel force.
   areaScale=max(.75,width*self.wall/(.028*.012))
   self.join(i,j,5.2e5*areaScale**.5,.00063*max(1.,min(2.5,areaScale)**.5),axis=8)
   direction=1 if self.p[key[1]][axis]>self.p[key[0]][axis] else -1
   self.seams[key]=(axis,direction,width)
  for (axis,sign),plate in plates.items():
   self.panels[names[axis,sign]]=sum(plate,[])
   for end,label in [(0,'Baffle'),(-1,'Back')]:
    wall=self.panels[label]
    insidePoints=np.array([self.p[inner[j]] for j in wall])
    outsidePoints=np.array([self.p[j] for j in wall])
    span=np.linalg.norm(self.p[plate[end][0]]-self.p[plate[end][-1]])
    for k,i in enumerate(plate[end]):
     seat=wall[distances(insidePoints,self.p[i]).argmin()]
     glue(i,inner[seat],2,span/(12 if k in (0,6) else 6))
    # Ring-shank brads. A steel head and a buried point connect the two pieces.
    for k in (1,3,5):
     i=plate[end][k]
     head=self.p[i].copy();head[axis]-=sign*self.wall*.5
     head[2]=0. if end==0 else -2*D
     plane=1. if end==0 else -1.
     shaft=min(2.45*self.wall,self.wall+.38*(2*D-2*self.wall))
     radius=min(.0022,self.wall*.24)
     pts,tris,bonds=brad(head,plane,radius,shaft)
     nail=self.add('nail',pts,max(.00036,7850*math.pi*(radius*.38)**2*shaft))
     for l,r in bonds:self.join(nail[l],nail[r],6e5,.29)
     for l,r,t in tris:self.faces.append((nail[l],nail[r],nail[t],26))
     seat=wall[distances(outsidePoints,head).argmin()]
     self.join(nail[0],seat,3e5,.0012,axis=9)
     self.join(nail[-1],i,3.2e5,.0017,axis=10)
     self.fasteners.append((nail,seat,i))
  for side in (-1,1):
   for top in (-1,1):
    for h,row in enumerate(plates[0,side]):
     i=row[0 if top<0 else -1]
     j=plates[1,top][h][0 if side<0 else -1]
     glue(i,inner[j],1,(2*D-2*self.wall)/(10 if h in (0,5) else 5))
  for label,indices in self.panels.items():
   indices.extend([inner[i] for i in indices])


 def materials(self):
  b=self.b
  frame=panels[b.panel]
  wall=set(self.parts['cabinet']+self.parts['liner'])
  cone=set(self.parts['cone'])
  # Calibrate the fracture opening to the actual two-skin section.
  # A constant strain limit alone makes the shortest meridian links
  # cost almost no energy to sever. Interior links must also supply
  # local crack-opening work. Lip and rim adhesive can peel separately.
  roll={};points=np.asarray(self.p)
  for prefix in self.prefixes:
   outer,inner=np.asarray(self.parts[prefix+'surround']).reshape(-1,2,K).transpose(1,0,2)
   gauge=np.linalg.norm(points[outer]-points[inner],axis=2)
   for skin in (outer,inner):roll.update(zip(skin.flat,gauge.flat))
  self.glassGauge=self.sections[0]['cone'].t if b.cone==2 else sections.gauges(sections.replace(b,cone=2,cone_mm=0.))['cone'].t
  self.metalGauge=self.sections[0]['cone'].t if b.cone==3 else .0001
  sections.allocate(self)
  self.cracks={};self.modulus={}
  for edge,(modulus,end) in getattr(self,'printBonds',{}).items():
   self.cracks[edge]=end;self.modulus[edge]=modulus
  axes={}
  for label,indices in self.panels.items():
   plane={'Baffle':(0,1),'Back':(0,1),'Right':(2,1),'Left':(2,1),'Top':(0,2),'Bottom':(0,2)}[label]
   for i in indices:axes[i]=plane[b.grain]
  inner=set(self.inner.values())
  sectionsByID=[v[0] for v in self.sheetData.values()]
  for edge,(k,lim,d,axis) in self.pairs.items():
   i,j=edge
   if i in wall and j in wall and axis==1:
    span=np.array(self.p[i])-self.p[j]
    along=span[axes[i]]**2/max(1.e-14,np.dot(span,span))
    gain=frame.E*b.wall*(frame.cross+(1.-frame.cross)*along)/21.6
    if b.panel in fracture:
     peel=(i in inner)!=(j in inner)
     modulus,onset,end=cohesive(b.panel,along,peel,np.linalg.norm(span))
     self.cracks[edge]=end;self.modulus[edge]=modulus*1.e9
     # Ductile glue, brads and panel material keep independent histories.
     axis=17 if peel else (18 if i in inner else 16)
     lim=onset
     gain=modulus*b.wall/21.6
    else:lim*=frame.tear/.027
    k*=np.clip(gain**.64,.025,3.0)
   elif i in roll or j in roll:
    sheet=sectionsByID[self.sectionID[i if i in roll else j]]
    k*=sheet.EA/1800.
    if b.roll==1:lim*=1.72
    elif b.roll>=2:lim*=.7
    if i in roll and j in roll:
     length=max(1e-8,math.dist(points[i],points[j]))
     opening=(2.6 if b.roll==1 else 1.65)*.5*(roll[i]+roll[j])
     if sheet.stock==sections.PULP:
      # The pleat unfolds geometrically. Fibre extension and the opening
      # at a torn edge are much smaller than for a cellular foam.
      # The two faces sample one sheet. Through-thickness ties span
      # the fibre pullout zone, not a second separable foam layer.
      lim=sheet.stock.rupture
      opening=(3. if axis==15 else 1.5)*(roll[i]+roll[j])
     lim=math.hypot(lim,opening/length)
   elif axis==1 and self.sectionID[i]>=0 and self.sectionID[i]==self.sectionID[j]:
    sheet=sectionsByID[self.sectionID[i]]
    # A link spans a strip of width proportional to node pitch.
    # Section force is stress times width times gauge. Strain at
    # rupture is intensive, so never multiply it by gauge again.
    if sheet.stock in sections.CONE or sheet.stock==sections.CAP:
     k=sheet.EA*.7
     lim=sheet.stock.rupture
    elif sheet.stock==sections.KRAFT:
     k=sheet.EA*.24
    elif sheet.stock==sections.FRAME:
     k=sheet.EA*.006
    elif sheet.stock==sections.DUCT:
     k=sheet.EA*.05;lim=sheet.stock.rupture
   self.pairs[edge]=(k,lim,d,axis)
  self.movingMass=sum(self.mass[i] for k in ('carrier','skirt') for i in self.parts.get(k,[]))+sum(self.mass[i] for key in ('cone','cap','former','winding','surround','spider') for i in self.parts[key])
 def throughBolts(self):
  from hardware import captive_nut
  for prefix,head,seat,d in self.boltSeats:
   rear=self.inner.get(seat,seat)
   center=np.array(self.p[seat])-[0,0,self.wall]
   if self.b.bare:
    thread=self.add('nut',[center],1050*math.pi*(.5*d)**2*self.wall)[0]
    collar=self.groups['Collar']
    at=collar.index(seat)-K
    for delta in (-1,0,1):
     self.join(thread,collar[K+(at+delta)%K],4.e5,.45)
    self.join(thread,collar[at],4.e5,.45)
    area=math.pi*(.5*d)**2
    self.join(head[0],thread,200.e9*area/self.wall,min(240.e6*area,18.e6*math.pi*d*d),axis=5)
   else:thread=captive_nut(self,prefix,center,head,seat,rear,d)
   self.mounts.append((head[-1],thread))
 def finish(self):
  self.faces.extend((i,j,j,13) for i,j in self.wireEdges)
  self.p=np.array(self.p,'f');self.count=len(self.p)
  self.faces=np.array(self.faces,'u4');self.load=np.array(self.load,'f')
  self.mass=np.array(self.mass);self.inv=np.divide(1,self.mass,out=np.zeros_like(self.mass),where=self.mass>0)
  # Expand both directions once. A stable owner sort preserves the
  # insertion order within each adjacency list and the damage identifiers.
  pairs=list(self.pairs)
  self.damage={pair:k for k,pair in enumerate(pairs,1)}
  endpoints=np.asarray(pairs,dtype=np.intp)
  delta=self.p[endpoints[:,0]]-self.p[endpoints[:,1]]
  rest=np.sqrt((delta[:,None,:]@delta[:,:,None]).ravel())
  if np.any(rest<1e-9):raise ValueError('Coincident structural nodes')
  owners=endpoints.ravel()
  sizes=np.bincount(owners,minlength=self.count)
  order=owners.argsort(kind='stable')
  bond=order//2
  self.links=np.empty((len(order),8),'f')
  self.links[:,0]=owners[order^1]
  self.links[:,1]=bond+1
  self.links[:,2:6]=np.asarray(list(self.pairs.values()),'f')[bond]
  self.links[:,6]=rest[bond]
  self.links[:,7]=np.fromiter((self.cracks.get(pair,0) for pair in pairs),'f',len(pairs))[bond]
  self.reveals=[];self.fractureMeta=[]
  if self.cracks:
   # Create only the shared boundaries of adjacent face prisms. A side
   # becomes visible when exactly one adjacent surface has separated.
   from collections import defaultdict
   def key(i,j):return self.damage[tuple(sorted((i,j)))]
   adj=defaultdict(list)
   for i,j,k,mat in self.faces:
    if mat or not all(v in self.inner for v in (i,j,k)):continue
    for a,t,r in ((i,j,k),(j,k,i),(k,i,j)):
     adj[tuple(sorted((a,t)))].append((key(a,r),key(t,r)))
   for (i,j),owners in adj.items():
    if len(owners)!=2:continue
    l,r=self.inner[i],self.inner[j]
    # Map the paired face bonds for air leakage through a split wall.
    self.fractureMeta.append((*owners[0],*owners[1]))
    tags=(31,key(i,j),key(i,l),key(j,r),len(self.fractureMeta)-1)
    self.reveals.extend(((i,j,r,*tags),(i,r,l,*tags)))
  self.labels=['']*self.count
  for label,ids in self.parts.items():
   for i in ids:self.labels[i]=label.title()
  for label,ids in getattr(self,'groups',{}).items():
   for i in ids:self.labels[i]=label
  self.nodes=np.zeros((self.count,16),'f')
  self.nodes[:,:3]=self.p;self.nodes[:,3]=self.inv
  self.nodes[:,4:12]=self.load
  # Symmetric stability bound on each pair from both endpoint masses.
  owner=np.repeat(np.arange(self.count),sizes)
  peer=self.links[:,0].astype(int)
  local=np.maximum(1e-10,self.inv*sizes)
  bound=np.maximum(local[owner],local[peer])
  mask=self.links[:,5]>0
  k=np.minimum(self.links[:,2],1.12e9/bound)
  # Integrate the steel fasteners and both wood skins together at 288 kHz.
  # A light shank end no longer limits the stiffness of the whole brad.
  # A short edge around a vented pole has a much
  # higher natural frequency than the basket. Integrate internal steel
  # bonds on the cabinet clock. The thread still uses the beam solve.
  steel=np.zeros(self.count,bool)
  for name,ids in self.parts.items():
   if name.split()[-1]=='motor':steel[ids]=True
  # Solder, pads and terminal strip are a stiff bonded stack. Advance
  # both ends of the joint on the same substeps as the moulded frame.
  if self.b.bare:steel[self.parts['terminal']]=True
  frame=np.zeros(self.count,bool)
  for prefix in self.prefixes:
   for part in ('rim','flange','basket'):frame[self.parts[prefix+part]]=True
   frame[self.parts.get(prefix+'carrier',[])]=True
   frame[self.parts.get(prefix+'skirt',[])]=True
  stamped=frame[owner]&frame[peer]&(self.links[:,5]==1)
  solid=steel[owner]&steel[peer]&(self.links[:,5]==1)
  self.links[solid,5]=20
  self.subids=np.asarray(sorted(self.parts['nail']+self.parts['cabinet']+self.parts['liner']+np.flatnonzero(steel|frame).tolist()),'u4')
  internal=np.isin(self.links[:,5],[8,9,10,16,17,18,20])| (np.isin(owner,self.parts['nail'])&np.isin(peer,self.parts['nail']))
  k[internal]=np.minimum(self.links[internal,2],36*1.05e9/bound[internal])
  k[stamped]=np.minimum(self.links[stamped,2],12.*1.05e9/bound[stamped])
  self.links[mask,2]=k[mask]
  self.links[mask,4]=(.51*np.sqrt(k/bound))[mask]
  # Match the work of separation to the stiffness actually integrated.
  # Partition the control volume between incident bonds. An edge owns
  # volume A*L. Convert stress-based openings to the effective modulus
  # so the triangular traction law still dissipates G*A, even where
  # explicit stability bounds reduce the stiffness of a light element.
  core=np.isin(self.links[:,5],[16,17,18])
  if core.any():
   woodDegree=np.maximum(1,np.bincount(owner[core],minlength=self.count))
   volume=self.mass/(panels[self.b.panel].rho*woodDegree)
   area=(volume[owner[core]]+volume[peer[core]])/self.links[core,6]
   E=np.zeros(len(self.damage)+1)
   for pair,modulus in self.modulus.items():E[self.damage[pair]]=modulus
   ideal=E[self.links[core,1].astype(int)]*area/self.links[core,6]
   self.links[core,2]=np.minimum(ideal,36*1.05e9/bound[core])
   self.links[core,4]=.38*np.sqrt(self.links[core,2]/bound[core])
   stretch=np.sqrt(ideal/self.links[core,2])
   self.links[core,3]*=stretch;self.links[core,7]*=stretch

  self.links[core,4]*=min(1.35,panels[self.b.panel].loss)
  self.opposing=np.zeros(len(self.damage)+1,'u4')
  for pair in self.cracks:
   if self.b.printed:self.opposing[self.damage[pair]]=self.damage[pair]
   i,j=pair
   if i in self.inner and j in self.inner:
    self.opposing[self.damage[pair]]=self.damage.get(tuple(sorted((self.inner[i],self.inner[j]))),0)

  self.nodes[:,12]=np.cumsum(sizes)-sizes;self.nodes[:,13]=sizes
  # Condense the through-roll shear and bending response of each
  # meridian onto its two ends. A severed skin loses its share locally.
  # Each woven cell owns its two circumferential and two radial
  # edges and both bias stitches. No shear across a missing stitch.
  self.fabrics=[]
  skins=[]
  for prefix in self.drives:
   lips=self.parts[prefix+'cone'][-K:]
   roll=np.array(self.parts[prefix+'surround']).reshape(-1,2,K)
   skins.append([[lips,*roll[:,side],self.parts[prefix+'rim'][K:]] for side in range(2)])
  for sheet,web in enumerate(self.webs+[layer for pair in zip(*skins) for layer in pair]):
   spans=len(web)-1
   data=np.zeros((K*spans,12),'f')
   for j,(inner,outer) in enumerate(zip(web,web[1:])):
    for h in range(K):
     a,b,c,d=inner[h],inner[(h+1)%K],outer[h],outer[(h+1)%K]
     t=data[j*K+h];t[:2]=a,c
     t[2:8]=[self.damage[tuple(sorted(pair))] for pair in [(a,b),(c,d),(a,c),(b,d),(a,d),(b,c)]]
     across=.5*((self.p[b]-self.p[a])+(self.p[d]-self.p[c]))
     along=.5*((self.p[c]-self.p[a])+(self.p[d]-self.p[b]))
     width=np.linalg.norm(across)
     # Effective shear rigidity of coated cloth, per developed span.
     # Material estimates scale by ply gauge on heavier suspensions.
     unit=next((n for n,prefix in enumerate(self.prefixes) if web[1][0] in self.parts.get(prefix+'spider',[])),0)
     gauge=self.sections[unit]['spider'].t
     rigidity=32.e6*gauge
     if sheet>=len(self.webs):
      # Each skin carries half of the active roll's through-gauge shear.
      foamGauge=self.sections[0]['surround'].t
      rigidity=.5*foamGauge*self.sections[0]['surround'].stock.E/2.88
     t[8]=rigidity*width/np.linalg.norm(along)
     t[9]=np.dot(across,along)/width
     if not j and a in self.parts.get(self.prefixes[unit]+"former",()) and h in (46,47,0):t[8]=0
   self.fabrics.append((spans,np.array([r[0] for r in web],'f'),data))
  self.rollers=[]
  for prefix in self.prefixes:
   surround=np.array(self.parts[prefix+'surround']).reshape(-1,2,K)
   lip=self.parts[prefix+'cone'][-K:]
   rim=self.parts[prefix+'rim'][K:]
   paths=np.concatenate([np.tile(lip,(1,2,1)),surround,np.tile(rim,(1,2,1))])
   spans=[[self.damage[tuple(sorted((u,v)))] for side in range(2) for u,v in zip(paths[:-1,side,h],paths[1:,side,h])] for h in range(K)]
   paths=np.array(spans,'f').reshape(K,2,-1)
   # Pad unused lanes with a real edge so a tear only counts once.
   self.rollers.append((lip[0],rim[0],np.pad(paths,((0,0),(0,0),(0,18-paths.shape[2])),mode='edge').reshape(K,36)))
  self.nodes[:,14]=self.cell*.28
  # Material IDs, microphone groups and patch centroids belong to the assembly.
  mats={'skirt':9,'carrier':9,'brace':11,'cone':1,'cap':12,'spider':2,'former':3,'winding':4,'lead':5,'surround':6,'rim':7,'motor':8,'basket':9,'flange':10,'cabinet':11,'liner':11,'duct':9,'weight':8,'terminal':13,'nail':14,'ferrite':15,'bolt':16,'nut':16,'shank':16}
  mats.update(microphone.materials)
  self.mic=np.zeros((48,3));self.mic[:,2]=0
  self.nodes[:,15]=-1
  for _,head,seat,_ in self.boltSeats:self.nodes[head[-1],15]=-2-seat
  for part,ids in self.parts.items():
   prefix=next((p for p in self.prefixes[1:] if part.startswith(p)),'')
   pr=self.prefixes.index(prefix);code=mats[part.removeprefix(prefix)]
   self.nodes[ids,11]=code+20*pr
   if code==16:self.nodes[ids,14]=min(.00036,self.cell*.08)
   if code in (1,12):
    cx,cy,r=self.centers[pr]
    x,y=(self.p[ids,:2]-[cx,cy]).T
    sector=(np.floor(np.arctan2(y,x)*4/math.pi).astype(int)%8)
    self.nodes[ids,15]=sector+8*(np.hypot(x,y)>r*.32)+16*pr
  for label,ids in self.panels.items():
   for i in ids:self.labels[i]=label
  for j,(_,coil,pole,edge,center) in enumerate(getattr(self,'heads',[])):
   self.nodes[edge[0]:center+1,15]=16+j
  for j in range(48):
   group=self.nodes[:,15]==j
   if group.any():self.mic[j]=self.p[group].mean(0)
  if self.b.layout:
   for i,(rear,front) in self.zones.items():self.nodes[i,15]=-1.-(rear*4+front+1)/16
   for i,pos in enumerate(self.mouths):self.mic[32+i]=pos
  if hasattr(self,"micMouth"):self.mic[32]=self.micMouth
  if self.b.opening:self.mic[32]=[0,0,-2*self.D]
  if self.b.area and not self.b.printed:self.mic[32]=[0,-self.H+self.wall+.008+.0005*(self.b.w if self.b.kind==1 else self.b.gap),0]

  for part,ids in self.parts.items():
   if part.endswith(('surround','spider','cap','winding','former','cone','motor')):self.nodes[ids,14]=self.cell*.12
  for prefix in self.drives:
   self.nodes[self.parts[prefix+'winding'],14]=self.wireRadius
   self.nodes[self.parts[prefix+'lead'],14]=self.wireRadius*(1. if self.b.bare else 1.6)
   self.nodes[np.array(self.parts[prefix+'lead']).reshape(2,48)[:,:12],14]=self.wireRadius
   self.nodes[self.parts[prefix+'terminal'],14]=self.cell*.18
   self.nodes[self.parts[prefix+"ferrite"],14]=self.cell*.25
  self.nodes[self.parts['nail'],14]=min(self.cell*.11,.00055)
  for ix in np.flatnonzero(self.links[:,5]==8):
   i=owner[ix];j=peer[ix];pair=tuple(sorted((i,j)))
   axis,sign,width=self.seams[pair]
   self.links[ix,7]=(1 if i<j else -1)*sign*(axis+1+width*.1)
  # Independently store directed paper rest vectors. GRID below 126000 is
  # solver scratch. Recording and brush offsets have separate ranges.
  paper=np.isin(self.nodes[:,11]%20,[1,3,12])
  crease=paper[owner]&paper[peer]&(self.links[:,5]==1)
  if self.b.roll==3:
   # Only meridians traverse the pressed folds. Hoop fibres remain elastic.
   pulp=self.nodes[:,11]%20==6
   crease|=pulp[owner]&pulp[peer]&(np.abs(owner-peer)==96)&(self.links[:,5]==1)
  # Only structural frame sections are ductile here. Duct walls share
  # an aluminum tag with spokes but have no formed basket geometry.
  sheet=stamped.copy()
  if self.kit:
   barrel=np.isin(np.arange(self.count),self.parts['mic shell'])
   sheet|=barrel[owner]&barrel[peer]
   for name in microphone.materials:
    self.nodes[self.parts[name],14]=min(self.cell*.28,.0021 if name=='USB lead' else .0035)
  # Subcycle the internal frame trusses while retaining their plastic
  # history and failure law. Flexible attachments stay at the base rate.
  self.links[stamped,5]=24
  # The flange has a solid section. Only its circumferential fibers
  # and spoke joints bend. A through-thickness tie resists separation.
  rimBlock=np.isin(self.nodes[:,11]%20,[7,10])
  through=rimBlock[owner]&rimBlock[peer]&(np.abs(self.p[owner,2]-self.p[peer,2])>1e-7)
  sheet&=~through
  crease|=sheet
  offsets=200000+4*np.arange(crease.sum())
  # Local cylinder meridians in row-major order, including their actual
  # cut flags and directed permanent rest vectors. SI tangent stiffness.
  self.links[crease,7]=offsets
  # Negative offsets identify directed aluminum histories.
  self.links[sheet,7]*=-1
  bypair={(owner[i],peer[i]):i for i in np.flatnonzero(crease)}
  gauge=self.sections[0]['former'].t
  # Effective in-plane moduli of a resin-bonded wound paper tube.
  # The bonded wrap resists axial buckling and ovalisation. Keep the
  # conductor and its adhesive independent of this laminate.
  axialE,hoopE,shearG=(1.4e9,1.4e9,.5e9) if self.b.bare else (3.2e9,4.0e9,1.1e9)
  self.axial=[]
  tubes=[self.tube]+([self.otherTube] if hasattr(self,'otherTube') else [])
  for a,b in (pair for tube in tubes for pair in zip(tube,tube[1:])):
   for i,j in zip(a,b):
    link=self.links[bypair[i,j]]
    width=math.tau*self.b.outer*.0005*.237/K
    k=axialE*gauge*width/link[6]
    self.axial.append([i,j,link[1],link[7],k,0,0,0])
  # The cone and dome share the same implicit meridian integrator as
  # the tube. Work from actual, directed sheet links so tears isolate rows.
  self.bias=[]
  for step in (1,-1):
   for h,(a,b) in enumerate(pair for tube in tubes for pair in zip(tube,tube[1:])):
    for i,j in zip(np.roll(a,step*h),np.roll(b,step*(h+1))):
     link=self.links[bypair[i,j]]
     self.bias.append([i,j,link[1],link[7],shearG*gauge*width/link[6],0,0,0])
  self.bias=np.array(self.bias,'f')
  def membrane(prefix,key):
   return self.sections[self.prefixes.index(prefix)][key].EA
  self.bands=[]
  for prefix in self.prefixes:
   if prefix+'cone' not in self.parts:continue
   cone=np.array(self.parts[prefix+'cone']).reshape(9,K)
   cap=np.array(self.parts[prefix+'cap'][:-1]).reshape(8,K)
   strip=np.vstack([cap[::-1],cone])
   for rownum,(a,b) in enumerate(zip(strip,strip[1:])):
    for h,(i,j) in enumerate(zip(a,b)):
     link=self.links[bypair[i,j]]
     width=np.linalg.norm(self.p[i]-self.p[a[(h+1)%K]])
     self.bands.append([i,j,link[1],link[7],membrane(prefix,"cap" if rownum<8 else "cone")*width/link[6],0,0,0])
  # A free service loop needs bending continuity through both adjacent
  # conductors. A break removes all three-point moments spanning that cut.
  leads=np.asarray([self.parts[p+'lead'] for p in self.drives]).reshape(-1,K)
  for row in leads:
   for i,j in zip(row,row[1:]):self.nodes[i,7]=self.damage[i,j]
  self.hoops=[]
  for key in [p+'former' for p in self.drives]+[p+k for p in self.prefixes for k in ('cone','cap')]:
   if key not in self.parts:continue
   rings=np.array(self.parts[key][:len(self.parts[key])//K*K]).reshape(-1,K)
   for h,row in enumerate(rings):
    for l,i in enumerate(row):
     j=row[(l+1)%K]
     link=self.links[bypair[i,j]]
     width=np.linalg.norm(self.p[i]-self.p[rings[h-1 if h else 1,l]])
     self.hoops.append([i,j,link[1],link[7],(hoopE*gauge if key.endswith("former") else membrane(key[:-len(key.split()[-1])],key.split()[-1]))*width/link[6],0,0,0])
  # Continuous weft hoops. They resist local indentation even when
  # the corrugations can unfold freely in the axial direction.
  woven={(owner[i],peer[i]):i for i in np.flatnonzero(self.links[:,5]==14)}
  for key in (p+'spider' for p in self.prefixes):
   if key not in self.parts:continue
   for row in np.asarray(self.parts[key]).reshape(-1,K):
    for i,j in zip(row,np.roll(row,-1)):
     link=self.links[woven[i,j]]
     unit=self.prefixes.index(key[:-6])
     self.hoops.append([i,j,link[1],0,1.6*self.sections[unit]['spider'].EA,0,0,0])
  # The two tinsel braids use the same simultaneous tension solve as a
  # hoop, with a free boundary at each end. The continuous runout spans and terminal
  # lug have their own springs. EA is an effective value for a woven braid.
  for row in leads:
   for h,i in enumerate(row):
    j=row[(h+1)%K]
    if h<K-1:
     stiffness=1.25e9*self.braidArea/np.linalg.norm(self.p[j]-self.p[i])
     self.hoops.append([i,j,self.damage[i,j],0,stiffness,1.,0,0])
    else:self.hoops.append([i,j,0,0,1.,2.,0,0])
  # Six stamped spokes, four longitudinal fibres at each flange.
  # Pair the 24 disjoint roots with their reverse entries for a full group.
  # Deep-frame assemblies already have paired load ribs spanning
  # the full basket. Use the flange reinforcement on shallow frames.
  for n,sec in enumerate(self.sections):
   if self.b.long_stroke:continue
   roots=self.roots[24*n:24*(n+1)]
   assert len(roots)==24
   for i,j in roots+[(j,i) for i,j in roots]:
    link=self.links[bypair[min(i,j),max(i,j)]]
    width=self.centers[n][2]*.873*math.tau/K
    self.hoops.append([i,j,link[1],-link[7],sec['basket'].EA*width/link[6],3.,0,0])
  self.hoops=np.array(self.hoops,'f')
  self.bands=np.array(self.bands,'f')
  self.axial=np.array(self.axial,'f')
  if 301000+4*sum(map(len,(self.axial,self.bias,self.bands,self.hoops)))>=360000:
   raise ValueError('Too many layers for the strip solver')
  assert offsets[-1]+4<=480000
  if not np.all(sizes) or self.count>16384 or len(self.faces)+len(self.reveals)>49152 or len(self.damage)>=130000:raise ValueError(f'Invalid topology or renderer capacity exceeded ({self.count} nodes, {len(self.faces)+len(self.reveals)} faces, {len(self.damage)} bonds)')


