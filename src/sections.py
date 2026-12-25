"""SI section catalogue. Engineering estimates, not manufacturer drawings."""
import math
from dataclasses import replace
import numpy as np
from dataclasses import dataclass

@dataclass(frozen=True)
class Stock:
 name:str
 rho:float
 E:float
 yield_at:float
 rupture:float
 nu:float=.3
 def sheet(self,mm):
  return Section(self,mm*.001)

@dataclass(frozen=True)
class Section:
 stock:Stock
 t:float
 @property
 def mm(self):return self.t*1000
 @property
 def areal(self):return self.stock.rho*self.t
 @property
 def EA(self):return self.stock.E*self.t
 @property
 def D(self):return self.EA*self.t**2/(12*(1-self.stock.nu**2))
 @property
 def yield_line(self):return self.EA*self.stock.yield_at
 @property
 def ultimate(self):
  # Bilinear post-yield tangent. Brittle sheets break at first yield.
  a=self.stock
  return self.yield_line+self.EA*(a.rupture-a.yield_at)*(.012 if a.E>20e9 else .11)
 def constants(self):return [self.t,self.EA,self.stock.yield_at,self.stock.rupture]

PP=Stock('PP',910,1.15e9,.019,.38,.41)
CAP=Stock('Dome pulp',550,1.95e9,.018,.042)
PAPER=Stock('Pressed pulp',550,3.9e9,.018,.042)
GLASS=Stock('Soda lime',2500,69e9,.001,.001,.23)
AL=Stock('Formed Al',2700,69e9,.002,.075,.33)
BOND=Stock('Bonding enamel',1180,1.4e9,.04,.19)
KRAFT=Stock('Wound kraft',900,3.2e9,.028,.13)
CLOTH=Stock('Impregnated cloth',590,160e6,.08,.58)
FOAM=Stock('Foam',64,1.5e6,.22,1.25)
RUBBER=Stock('Rubber',1080,3.6e6,.65,3.1,.48)
FRAME=Stock('Frame Al',2700,69e9,.003,.19)
DUCT=Stock('ABS',1050,2.1e9,.026,.18)
COPPER=Stock('Copper',8960,110e9,.002,.32)
# Effective bending and shear moduli of folded, sized suspension stock.
WEAVE=Stock('Coated weave',610,18e6,.09,.53)
PULP=Stock('Pulp hinge',510,32e6,.04,.18)
PET=Stock('PET film',1380,3.1e9,.035,.21,.38)
FILM=Stock('Film hinge',1370,72e6,.035,.27)
CONE=(PP,PAPER,GLASS,AL)

def surround(edge,height,gauge,material):
 # Offset along the local normal of the meridian. Both skins taper into
 # common glue lands. Keep the inner curve inside the local bend radius.
 t=np.linspace(0.,1.,19)
 if material==4:
  # A shallow fluted cantilever is stamped into the diaphragm stock.
  u=t
  rise=.013*np.sin(math.pi*t)**2
 elif material<2:
  u=.5-.5*np.cos(math.pi*t)
  rise=height*np.sin(math.pi*t)
 else:
  u=t
  waves=(3 if material==2 else 2)
  rise=(.044 if material==2 else .032)*np.sin(math.pi*waves*u)**2
 front=np.column_stack((edge+(.873-edge)*u,.07-.018*u+rise))
 direction=np.gradient(front,axis=0)
 unit=direction/np.linalg.norm(direction,axis=1)[:,None]
 normal=unit[:,[1,0]]*[1.,-1.]
 back=front+normal*gauge
 back[[0,-1]]=front[[0,-1]]
 if np.any((np.diff(front,axis=0)*np.diff(back,axis=0)).sum(1)<=0):
  raise ValueError('Surround gauge exceeds the local bend radius')
 return np.stack([front,back],axis=1)

def gauges(b,passive=False):
 d=b.pr.outer if passive else b.outer
 xl=not passive and b.long_stroke
 mat=(3 if b.pr.metal else 1) if passive else b.cone
 scale=(d/92)**.5
 # Caliper of formed sheet. A larger woofer needs more section depth.
 mm=(min(.75,.23*scale),min(1.25,.25*(d/92)**.79)*(1.65 if xl else 1.),
     min(1.4,max(.36,.007*d)),min(.25,max(.065,.00105*d)))[mat]
 if not passive and b.cone_mm:mm=b.cone_mm
 cone=CONE[mat].sheet(max(mm,.16) if passive and mat==3 else mm)
 cap=cone if passive and mat==3 else CAP.sheet(.26*scale)
 if not passive and b.family=='horn' and mat==3:
  if not b.cone_mm:cone=AL.sheet(.04)
  cap=cone
 if not passive and b.family=='opposed':cap=cone
 if not passive and b.family=='phones':
  if mat==0:cone=PET.sheet(b.cone_mm or (.016 if d<36 else .019 if d<46 else .023))
  cap=cone
 if not passive and b.family=='radio' and mat==1 and not b.cone_mm:cone=PAPER.sheet(.12)
 roll=(FOAM,RUBBER,WEAVE,PULP,FILM)[b.roll].sheet((min(1.5,.013*d),min(.525,.00455*d),.21*scale,.11*scale,.018)[b.roll])
 spider=CLOTH.sheet(.24*min(2.,max(.7,scale))*(1.65 if xl else 1.))
 former=KRAFT.sheet(.38 if xl else min(.26,.12*scale))
 if not passive and b.family=='phones':
  spider=CLOTH.sheet(.038);former=BOND.sheet(.018) if b.bare else KRAFT.sheet(.035)
 frame=FRAME.sheet(min(2.6,max(2.1 if xl else .75,.0105*d)))
 if b.bare:
  frame=DUCT.sheet(.036*d*.5)
  if b.film_flag:roll=cone
 return dict(cone=cone,cap=cap,surround=roll,spider=spider,former=former,basket=frame)

def areas(p,f):
 x=p[f]
 return np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1)*.5

def allocate(a):
 p=np.asarray(a.p);mass=np.array(a.mass);faces=np.array(a.faces,dtype=int)
 tri=faces[:,:3];tag=faces[:,3];area=areas(p,tri)
 a.sheetData={};a.sectionID=np.full(len(p),-1,int)
 def surface(name,ids,section,tags,factor=1.):
  # Ignore optical backfaces. Partition boundary triangles among the
  # participating sheet nodes only. A seam never adds mass to its neighbor.
  ids=np.asarray(ids)
  belongs=np.zeros(len(p),bool);belongs[ids]=True
  sel=np.isin(tag,tags)&belongs[tri].any(1)
  f=tri[sel];mask=belongs[f]
  w=area[sel]*factor
  shares=np.bincount(f.ravel(),(mask*(w/mask.sum(1))[:,None]).ravel(),minlength=len(p))
  if name.endswith('basket') and np.any(shares[ids]<=0):
   # Unskinned stretches of the spider seat are circumferential bars.
   rows=ids[-48:];gaps=rows[shares[rows]==0]
   shares[gaps]=np.linalg.norm(p[gaps]-p[rows[(gaps-rows[0]+1)%48]],axis=1)*.004
  if np.any(shares[ids]<=0):raise ValueError('No developed area for '+name)
  mass[ids]=section.areal*shares[ids]
  a.sectionID[ids]=len(a.sheetData)
  a.sheetData[name]=(section,float(shares[ids].sum()))
 for n,prefix in enumerate(a.prefixes):
  sec=a.sections[n];part=lambda key:a.parts.get(prefix+key,[])
  # Tags 3 and 4 can meet the hub. Select by all three endpoints.
  ids=np.array(part('cone'));cap=np.array(part('cap'))
  both=np.isin(tri,ids).all(1)&np.isin(tag,[3,5,30])
  saved=tag.copy();tag[both]=-81
  surface(prefix+'cone',ids,sec['cone'],[-81])
  tag[:]=saved
  surface(prefix+'cap',cap,sec['cap'],[3,4])
  surface(prefix+'surround',part('surround'),sec['surround'],[2,10,11],.5)
  if part('spider'):surface(prefix+'spider',part('spider'),sec['spider'],[12])
  surface(prefix+'basket',part('basket'),sec['basket'],[18])
  # Closed flange is a solid annulus. Integrate the revolved trapezoid.
  r=a.centers[n][2]
  flange=part('rim')+part('flange')
  vol=math.pi*r**3*(1.-.861**2)*.048
  mass[flange]=vol*sec['basket'].stock.rho/len(flange)
  if n:
   # Measured PR moving mass includes the rigid tuning disk. Do not
   # rescale the suspension when ballast changes.
   diaphragm=sum(mass[part(k)].sum() for k in ('cone','cap','surround','spider'))
   disk=a.b.pr.mass+a.b.ballast*.001-diaphragm
   if disk<=0:raise ValueError('Radiator stock exceeds rated mass. Increase ballast or use foam.')
   weights=part('weight');mass[weights]*=disk/mass[weights].sum()
  else:
   surface('former',part('former'),sec['former'],[6])
   # A rolled and bonded return at the free edge doubles the local ply.
   if not a.b.bare:mass[a.tube[-2:].ravel()]*=2.
   # Two-sided adhesive fillet at the spider landing. Each leg extends
   # over an adjacent ply, spreading the load on shallow formers.
   if not a.b.bare:
    collar=np.asarray(a.collarRows)
    fillet=min(.0012,.034*r)
    mass[collar]+=math.tau*.237*r*fillet**2*1130/collar.size
   # Pole, yoke and annular top plate, assigned to their own profile rings.
   depth=-a.b.backplate
   steel=np.array(part('motor')).reshape(12,48)
   bore=.256+min(.041,max(0.,.03*a.b.xmax/a.b.outer*2-.002)+.04*max(0.,2*a.b.xmax/a.b.outer-.32))
   for rows,v in [([0,1,2,3],(.49**2-bore**2)*.135),([4,5,6,7,11],(.49**2-.092**2)*.07),([8,9,10],((.482-bore)**2-.092**2)*(depth-.51))]:
    mass[steel[rows]]=a.b.profile_depth*7850*math.pi*r**3*v/(48*len(rows))
   # Formed gussets span the cone basket and motor profile.
   for i,j,k,volume in a.gussets:
    for row in (i,j,k):
     mass[row]+=volume*sec['basket'].stock.rho/6
   # Conductor developed lengths. Each end owns half its adjacent span.
   wire=part('winding')
   radius=a.wireRadius
   # Invert m=rho*L*A and Re=rho_e*L/A for round wire. The
   # mechanical mesh resolves 24 bundles, not each individual strand.
   # Calibrate once against reference stock. Swapping sheet or roll must
   # never secretly change the winding to compensate for the new mass.
   from designs import library
   ref=next(b for b in library if b.driver==a.b.driver)
   stock=gauges(replace(a.b,cone=ref.cone,cone_mm=ref.cone_mm,roll=ref.roll))
   fixed=sum(stock[k].areal*a.sheetData[k][1] for k in ('cone','cap','spider') if k in a.sheetData)
   # Developed area of the mid-surface changes slightly with roll thickness.
   rings=p[part('surround')].reshape(-1,2,48,3)[:,0]
   path=np.concatenate([p[part('cone')[-48:]][None],rings,p[part('rim')[48:]][None]])
   fixed+=stock['surround'].areal*(np.linalg.norm(np.diff(path,axis=0),axis=2)*np.linalg.norm(np.roll(path,1,axis=1)-path,axis=2)[:-1]).sum()
   fixed+=mass[part('former')].sum()+sum(mass[i] for k in ('carrier','skirt') for i in a.parts.get(k,[]))
   # One-sided air load and the narrow adhesive beads at the neck.
   air=8./3.*1.204*(a.sd/math.pi)**1.5
   perimeter=math.tau*.237*r
   adhesive=perimeter*min(.002,.03*r)**2*1120
   mass[np.asarray(part('cone')[:48])]+=adhesive/48
   a.airMass=air
   resistivity=1.724e-8
   circumference=math.tau*.244*r
   height=np.ptp(p[wire,2]) if a.b.bare else .204*r*a.b.profile_depth
   room=(.09 if a.b.long_stroke else .052)*r
   maxVol=max(.00008,room*.82)*height*circumference*.76
   target=min(maxVol,max(.12*a.mms,a.mms-fixed-air-adhesive)/(COPPER.rho+130))
   for _ in range(5):
    turns=max(1,int(math.sqrt(target*a.b.re/resistivity)/circumference))
    cross=resistivity*turns*circumference/a.b.re
    depth=turns*cross/(height*.76)
    a.coilR=.237*r+.5*(sec['former'].t+depth)
    circumference=math.tau*a.coilR
   # Seat the equivalent bundles against the former. Retain clearance
   # for the varnish and the return braid in the real plate geometry.
   shift=a.coilR-.244*r
   for ring in np.asarray(wire).reshape(-1,48):
    p[ring,:2]+=shift*(p[ring,:2]-a.centers[n][:2])/(.244*r)
   for row in np.array(part('lead')).reshape(2,48):
    radial=(p[row[0],:2]-a.centers[n][:2])/(.244*r)
    p[row[:12],:2]+=shift*radial
    p[row[12:20],:2]+=shift*np.linspace(.89,.11,8)[:,None]*radial
   newBore=max(bore,(a.coilR+.5*depth)/r+bore-.244)
   for row in steel[1:3]:
    p[row,:2]=a.centers[n][:2]+(p[row,:2]-a.centers[n][:2])*(newBore/bore)
   mass[steel[:4]]*=(.49**2-newBore**2)/(.49**2-bore**2)
   a.turns=turns
   a.strandArea=resistivity*turns*circumference/a.b.re
   a.copperArea=a.strandArea*turns/24
   a.packDepth=turns*a.strandArea/(height*.76)
   # A bundle must fit both its axial pitch and the radial pack. A fixed
   # fraction of frame OD preloads thin coils against the former at rest.
   a.wireRadius=.48*min(height/24,a.packDepth)
   a.braidArea=a.strandArea if a.b.bare else max(3.e-8,a.strandArea*1.4)
   def cable(ids,density):
    length=np.linalg.norm(np.diff(p[ids],axis=0),axis=1)
    span=.5*(np.r_[length[0],length]+np.r_[length,length[-1]])
    mass[ids]=density*span
   cable(wire,a.copperArea*(COPPER.rho+130))
   for lead in np.array(part('lead')).reshape(2,48):
    # Route after seating the pack. A narrow coil can put the thicker
    # exposed braid inside the former even with a clear bare runout.
    exposed=lead[12:]
    radial=p[exposed,:2]-a.centers[n][:2]
    radius=np.linalg.norm(radial,axis=1)
    minimum=.237*r+.5*sec['former'].t+1.6*a.wireRadius
    if radius.min()<minimum:
     clearance=np.maximum(0.,minimum+.0002*r-radius)
     p[exposed,:2]+=radial*(clearance/radius)[:,None]
    cable(lead[:12],a.strandArea*COPPER.rho)
    cable(lead[12:],a.braidArea*COPPER.rho*(1. if a.b.bare else 1.18))
 if 'duct' in a.parts:surface('duct',a.parts['duct'],DUCT.sheet(min(3.,max(1.,a.b.w*.035))),[18])
 a.mass=mass.tolist()
 a.p=list(p)
