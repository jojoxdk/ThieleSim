"""Small-signal half-space acoustic network. SI inside solve(), lengths in millimetres on the bench."""
import guitar,chambers
import math,numpy as np
from dataclasses import dataclass, replace
from functools import lru_cache
DATA=[["DMA45-4",151.4,5.23,0.62,0.56,0.085,8.6,3.7,0.3,2,"https://www.daytonaudio.com/images/resources/295-580--dayton-audio-dma45-4-specification-sheet.pdf"],["ND65-4",89.5,5.56,0.68,0.61,0.53,15.6,3.5,0.44,3.5,"https://www.daytonaudio.com/images/resources/290-204-dayton-audio-nd65-4-specifications.pdf"],["ND91-4",74,4.24,0.45,0.41,1.4,30.4,4.3,0.83,4.6,"https://www.daytonaudio.com/images/resources/290-224--dayton-audio-nd91-4-specification-sheet.pdf"],["W3-1876S",55,3.17,0.5,0.43,0.88,27,3.6,0.19,5,"https://www.tb-speaker.com/products/detail/61"],["TCP115-4",53.8,3.14,0.4,0.35,3.1,50.3,3.2,0.97,4,"https://www.daytonaudio.com/images/resources/295-415--dayton-audio-tcp115-4-spec-sheet.pdf"],["DC160-8",35.7,3.46,0.38,0.34,17.9,134.8,6.6,2.26,3.15,"https://www.daytonaudio.com/images/resources/295-305-dayton-audio-dc160-8-specifications-46146.pdf"],["DCS165-4",35.7,6.62,0.36,0.34,12.1,124.7,3.4,1.43,6,"https://www.daytonaudio.com/images/resources/295-198--dcs165-4-spec-sheet.pdf"],["DCS205-4",32.3,6.28,0.4,0.37,27,213.8,3.9,1.78,8.8,"https://www.daytonaudio.com/images/resources/295-200-dayton-audio-dcs205-4-specifications-46584.pdf"],["RSS265HF-4",25.6,3.06,0.53,0.45,54,356.3,3.5,0.96,12.3,"https://www.daytonaudio.com/images/resources/295-460-dayton-audio-rss265hf-4-specifications-46172.pdf"],["RSS315HF-4",24.2,2.83,0.45,0.39,84.1,514.7,3.1,0.96,14.3,"https://www.daytonaudio.com/images/resources/295-464-dayton-audio-rss315hf-4-specifications-46174.pdf"],["RSS390HF-4",19.5,3.02,0.5,0.43,212,829.6,3,0.92,14,"https://www.daytonaudio.com/images/resources/295-468-dayton-audio-rss390hf-4-specifications-46176.pdf"],["DCS255-4",37.7,7.42,0.5,0.46,32.1,346.4,3.45,1.8,8.3,"https://www.daytonaudio.com/images/resources/295-202-dayton-audio-dcs255-4-specifications-46583.pdf"],["DCS305-4",24.2,5.07,0.43,0.4,92.3,498.8,3.3,2.06,9.3,"https://www.daytonaudio.com/images/resources/295-204-dayton-audio-dcs305-4-specifications-46582.pdf"]]
# Frame OD, panel, sealed net litres, round net litres / Hz / bore, slot net litres / Hz / width / gap
TABLE=[
 (50,5,.14,.32,127,10,.36,119,17,5),
 (66,6,.62,1.25,75,17,1.5,71,34,7),
 (94,8,.90,2.2,68,23,2.8,61,44,9),
 (92,8,.62,2.05,58,19,2.35,53,45,7),
 (116,10,1.9,4.65,51,30,5.6,47,70,11),
 (166,15,8,19,39,49,23,36,126,16),
 (171,15,5.5,15,38,42,18,35,100,16),
 (212,18,13,29,34,54,34,31,140,18),
 (266,18,32,62,28,70,78,25,175,25),
 (314,20,44,91,26,83,114,23,215,28),
 (390,22,112,215,21,109,250,19,300,34),
 (258,18,24,47,35,65,57,32,160,22),
 (316,20,53,104,26,84,126,23,224,28)]
NAMES=['Pocket','Desktop','Mini monitor','Micro sub','Bookshelf','Classic monitor','Compact sub','Studio sub','Hi-fi 10','Cinema 12','Deep bass 15','Classic 10','Classic 12']
TYPES=['Sealed','Round port','Slot port']
NAMES.append('Overkill 3')
TYPES.append('Passive radiator')
DATA.append(['XL3 / fictional',36.,4.5,.46,.417,.62,23.,3.3,.54,32.,''])
@dataclass(frozen=True)
class Radiator:
 name:str;outer:float;sd:float;mass:float;cms:float;rms:float;xmax:float;bolts:int;metal:bool;spider:bool
# SI except frame diameters. Ballast is specified separately, per piston.
radiators=(
 Radiator("SB16PFCR-00",176,.0124,.038,.0014,1.2,.010,6,False,True),
 Radiator("ND90-PR",93,.00312,.0081,.00109,.44,.009,4,True,False))

rho=1.204;c=343.
freq=np.geomspace(10,500,420)
@dataclass(frozen=True)
class Design:
 driver:int;kind:int;V:float;w:float;gap:float;length:float;outer:float;wall:float
 fs:float;qm:float;qe:float;vas:float;sd:float;re:float;le:float;xmax:float;ballast:float=48.
 radiator:int=0;quantity:int=1;pitch:float=0.
 panel:int=1;braced:int=0;roll:int=0;cone:int=1;grain:int=0
 damping:float=1.;feed:int=0;cone_mm:float=0.
 finish:int=1;sides:int=0;trim:int=0;depth_mm:float=0.
 rated_w:float=0.;pole_mm:float=0.;layer_axis:int=0
 alias:str='';print_id:int=0;print_file:str='';angle:int=0
 layout:int=0;pair:int=0;front_l:float=1.;middle_l:float=1.
 bore_a:float=20.;bore_b:float=20.;bore_c:float=20.
 duct_a:float=40.;duct_b:float=40.;duct_c:float=40.;path_mm:float=1000.;flare:float=5.
 holes:int=0;clocking:int=0
 front:int=0;cx:float=0.;cy:float=0.;cz:float=0.
 layer:float=.2;line:float=.42;walls:int=3;infill:float=15.;bond:float=.56
 moisture:float=0.;coupon:float=0.;seam:float=180.;ambient:float=20.
 @property
 def printed(self):return bool(self.print_id or self.print_file)
 capacitor:float=0.  # series capacitance, microfarads
 bare:int=0
 resistance:float=0. # added specific flow resistance, Pa s/m
 @property
 def family(self):return "standard" if self.layout else families.get(DATA[self.driver][0],'standard')
 @property
 def film_flag(self):return 8 if self.bare and not self.cone and self.roll==4 else 0
 @property
 def profile_depth(self):
  if self.depth_mm:return self.depth_mm/(.5*self.outer*(self.setback-self.backplate))
  if self.bare:return .315
  return {'phones':.64,'radio':.68}.get(self.family,1.)
 @property
 def max_hz(self):return 10000 if self.combo or self.multiway or self.family=='horn' else (2000 if self.family in ('radio','phones') else max(500,math.ceil(self.test_hz)))
 @property
 def vent_loss(self):
  if self.opening:return rho*c*.46/self.outlet
  if not self.area:return 0.
  return (math.tau*self.tuning*rho*self.effective/(18 if self.kind==1 else 12)+self.resistance)/self.area
 @property
 def alignment(self):
  if self.layout:return chambers.names[self.layout]+(" / "+chambers.pairs[self.pair] if self.pair else "")
  if self.bare:return "Bare driver"
  if self.opening:return "Open back"
  if self.printed:return "Printed vent" if self.area else "Printed sealed"
  if self.family=='horn':return 'PA horn'
  if self.family=='opposed':return 'Twin active'
  if self.family=='phones':return 'Closed cup'
  if self.capacitor:return 'Third order'
  if self.resistance:return 'Aperiodic'
  return TYPES[self.kind]
 @property
 def diameter(self):
  return f'{sizes[self.driver]:g}"'
 @property
 def combo(self):return None if self.layout else guitar.by_driver.get(self.driver)
 @property
 def vent_radius(self):return .087  # Relative to the capsule radius
 @property
 def opening(self):
  if self.bare:return 12*math.pi*(.5*self.vent_radius)**2
  return self.combo.rear if self.combo and not self.kind and not self.printed else 0.
 @property
 def outlet(self):return self.opening*self.box()[0]*self.box()[1]*1e-6 if self.opening else self.area
 @property
 def test_hz(self):
  if self.layout:return max(8.,min(2000.,self.tuning or (self.fs if self.layout==1 else self.fs*math.sqrt(1+self.vas/self.V))))
  if self.opening:return self.fs
  return self.tuning or self.fs*math.sqrt(1+(2 if self.family=="opposed" else 1)*self.vas/self.V)
 @property
 def pole_diameter(self):return self.pole_mm or .092*self.outer
 @property
 def xmax_volts(self):return self.xmax/float(solve(self,self.test_hz,1.)[2])
 @property
 def xmax_watts(self):
  # Real power per amplifier channel at the terminals, including back EMF.
  return self.xmax_volts**2*float(solve(self,self.test_hz,1.)[8].real)
 @property
 def bolts(self):return self.holes or (12 if self.outer>=300 else 8 if self.outer>=180 else 6)
 @property
 def pr(self):return radiators[self.radiator]
 @property
 def pr_count(self):return self.quantity if self.kind==3 else 0
 @property
 def spacing(self):return max(self.pitch,self.outer+14,self.pr.outer+14)
 @property
 def area(self):return [0.,math.pi*self.w**2/4,self.w*self.gap,0.,0.][self.kind]*1e-6
 @property
 def effective(self):return (.001*self.wall+.82*math.sqrt(self.outlet/math.pi)) if self.opening else self.length*.001+1.46*math.sqrt(self.area/math.pi)
 @property
 def tuning(self):
  if self.layout:return chambers.tuning(self)
  if self.kind==3:return math.sqrt((1/self.pr.cms+self.quantity*rho*c*c*self.pr.sd**2/(self.V*.001))/(self.pr.mass+self.ballast*.001))/math.tau
  return c/(2*math.pi)*math.sqrt(self.area/(.001*self.V*self.effective)) if self.area else 0.
 @property
 def qt(self):return self.qm*self.qe/(self.qm+self.qe)
 @property
 def name(self):return self.diameter+' '+(self.alias or NAMES[self.driver])+' / '+(f'{self.quantity} x {self.pr.name}' if self.pr_count else self.alignment)
 @property
 def moulded(self):return self.printed or self.special or self.family in ('phones','horn','opposed')
 @property
 def multiway(self):return self.special or self.family=='opposed'
 @property
 def feed_names(self):return ['Active crossover','Bass pair','Opposite bass','Mid direct','Tweeter direct','Main bass only'] if self.family=='opposed' else feeds
 @property
 def special(self):return self.kind==4
 def box(self):
  if self.layout:return chambers.size(self)
  if self.printed:return printmesh.size(self)
  if self.combo and not self.kind:
   w=max(self.combo.width,self.outer+2*self.wall+12)
   h=max(self.combo.height,self.outer+2*self.wall+12)
   return np.array([w,h,2*self.wall+(self.V*1e6+.058*self.outer**3)/((w-2*self.wall)*(h-2*self.wall))])
  # For the opposed cabinet local +Z points out of the right woofer.
  if self.family=='opposed':return np.array([342.,255.,252.])
  if self.family=='horn':return np.array([280.,178.,278.2])
  if self.family=='phones':
   if self.bare:return self.outer*np.array([1.,1.,.5*(.148+max(.268,-self.backplate*self.profile_depth))])
   diameter=1.94*self.outer
   return np.array([diameter,diameter,2*self.wall+self.V*1e6/(math.pi*(.72*self.outer)**2)+.53*self.outer])

  if self.special:
   import waveguide
   return np.array(waveguide.size)
  # Reserve a displacement allowance for the basket, magnet and duct.
  if self.pr_count==2:
   # Three equal bays share the baffle. V specifies the interior air volume.
   W=3*self.spacing-2*self.wall;H=self.spacing-2*self.wall
   return np.array([W,H,self.V*1e6/(W*H)])+2*self.wall
  W=max(self.pr.outer+16 if self.kind==3 else 0,self.outer+16,self.w+22,self.V**(1/3)*83)
  H=max(self.outer+22+([0,self.w+16,self.gap+20,self.pr.outer+20][self.kind]),self.V**(1/3)*111)
  driver=(.54*(self.pr.outer/176)**3 if self.kind==3 else 0)+.058*self.outer**3/1e6
  port=self.area*max(0,self.length-self.wall)
  depth=(self.V+driver+port)*1e6/(W*H)
  # A tall motor needs clearance to the INNER face of the rear skin.
  # Preserve air volume and the two apertures while trimming side margins.
  if self.long_stroke and self.pr_count==1:
   limit=(self.setback-self.backplate)*self.outer*.5+1.5
   if depth<limit:
    W=max(self.pr.outer+8,self.outer+12)
    H=max(self.outer+self.pr.outer+24,min(H,(self.V+driver)*1e6/(W*limit)))
    depth=(self.V+driver)*1e6/(W*H)
  return np.array([W,H,depth])+2*self.wall
 @property
 def long_stroke(self):return self.xmax>=.28*self.outer
 @property
 def audition(self):
  if self.layout:return self.test_hz,min(.5,.25*self.xmax_volts)
  # Full-mode audition levels for the two short-throw families.
  # Only affects a fresh selection. The user drive remains unrestricted.
  if self.combo:return 110.,min(1.,.45*self.xmax_volts)
  if self.bare:return self.test_hz,min(.12,.1*self.xmax_volts)
  if self.family in ('phones','radio','horn'):return self.test_hz,min(.4,.34*self.xmax_volts)
  return self.tuning or self.fs,12. if self.long_stroke else {0:1.,1:1.75}.get(self.driver,2.83)
 @property
 def setback(self):return max(0.,2.16*self.xmax/self.outer+(.279 if self.long_stroke else -.046))
 @property
 def backplate(self):return min(-.88,-.70-4.4*self.xmax/self.outer) if not self.long_stroke else min(-.88,-.64-2.62*self.xmax/self.outer)
 @property
 def fit(self):
  if self.layout:return not chambers.error(self)
  if self.moulded:return True
  depth=self.box()[2]-self.wall
  return (not self.area or self.length+max(self.w if self.kind==1 else self.gap*2,8)<depth) and depth-self.wall>.52*self.outer*self.profile_depth and depth>(self.setback-self.backplate)*self.outer*.5*self.profile_depth+1 and (not self.pr_count or depth>.195*self.pr.outer+1)
# Cone stock for the original library. Calipers are engineering estimates
# for pressed pulp and spun aluminium, in millimetres.
stock={'W3-1876S':(1,.35),'DCS205-4':(1,.66),'DCS255-4':(1,.77),
       'RSS265HF-4':(3,0.),'RSS315HF-4':(3,0.),'RSS390HF-4':(3,0.)}
def factory(i,kind):
 od,t,vs,vr,fr,d,vl,fl,w,h=TABLE[i]
 name,fs,qm,qe,qt,vas,sd,re,le,xmax,url=DATA[i]
 area=[0,math.pi*d*d/4,w*h][kind]*1e-6
 v=[vs,vr,vl][kind]
 length=1000*(area/(.001*v*(2*math.pi*[1,fr,fl][kind]/c)**2)-1.46*math.sqrt(area/math.pi))
 cone,gauge=stock.get(name,(1,0.))
 return Design(i,kind,v,w if kind==2 else d,h,round(length,1),od,t,fs,qm,qe,vas,sd,re,le,xmax,cone=cone,cone_mm=gauge)
library=[factory(i,k) for i in [3,0,1,2,4,5,6,7,11,8,12,9,10] for k in (1,2,0)]
# More air compliance reduces the pressure on the single 6-inch passive.
# The lighter ballast maintains the original 38 Hz tuning.
library.append(Design(13,3,8.,0.,0.,0.,80.,12.,36.,4.5,.46,.62,23.,3.3,.54,32.,ballast=22.3,cone_mm=.45))
library.append(replace(factory(3,0),kind=3,V=2.,w=0.,gap=0.,length=0.,radiator=1,quantity=2,pitch=108.,ballast=11.1,braced=1))
HOME=len(library)-1
import waveguide
feeds=['Active crossover','Bass direct','Lower mid direct','Upper mid direct','Tweeter direct']
NAMES.append('Nautilus')
TYPES.append('Spiral line')
DATA.append(['Nautilus LF',25.,4.,.38,.347,142.,505.,5.6,.85,10.,'https://www.bowerswilkins.com/en-gb/blog/products/history-of-nautilus.html'])
_,fs,qm,qe,_,vas,sd,re,le,xmax,_=DATA[-1]
library.append(Design(len(DATA)-1,4,float(waveguide.line()[0].sum()*1000),0.,0.,0.,300.,10.,fs,qm,qe,vas,sd,re,le,xmax,cone=3,roll=1))
sizes=[1.5,2.5,3.5,3,4,6.5,6.5,8,10,12,15,10,12,3,12]
from catalogue import extend,families,rolls
extend(Design,library,DATA,NAMES,sizes)
import subwoofers
subwoofers.extend(Design,library,DATA,NAMES,sizes)
import printmesh
printmesh.extend(library,library[3])
# Published driver power in W, per model. See DATA for the source.
# Keep missing, filtered-only and whole-system ratings unspecified.
ratings={
 'DMA45-4':10,'DMA58-4':15,'DMA70-4':20,'ND65-4':15,'ND90-4':20,'ND91-4':30,
 'ND105-4':30,'W3-1876S':15,'TCP115-4':40,'DC160-8':50,'DCS165-4':100,
 'DCS205-4':150,'DCS255-4':200,'DCS305-4':250,'RSS265HF-4':350,'RSS315HF-4':400,
 'RSS390HF-4':500,'RSS460HO-4':900,'RS125-4':30,'SIG150-4':60,'RS150-4':40,
 'RS180-4':60,'RS225-4':80,'Alpha-6A':100,'Beta-10A':250,'Delta-12A':400,
 'Kappa-15A':450,'8FE200':130,'12PR320':300,'15PR400':400,
 'Sundown Inhuman 18':7500,'JL Audio 12W7AE-3':1000,'MTX JackHammer T9922-22':4000,
 'MTX JackHammer TS9924-22':4000,'Sony Xplod XS-L101P5':300,'Sony Xplod XS-L121P5':350}
library[:]=[replace(b,rated_w=ratings.get(DATA[b.driver][0],0.)) for b in library]

guitar.extend(Design,library,DATA,NAMES,sizes,families)

# Keep the original cup dimensions for loading existing projects and takes.
legacy_cups={b.driver:b for b in library if b.family=='phones'}
# Rear air estimate excludes the space occupied by the motor.
library[:]=[replace(b,bare=1,V=max(.005,.15*b.outer**3/1e6)) if b.family=='phones' else b for b in library]

# Published net volumes. Dimensions and circular port equivalents are estimates.
# Dayton DCS205-4 (0.19 ft³) and JL Audio W7AE manual p.11 (51.54 L, 36.7 Hz).
def network_examples():
 def driver(key):return next(b for b in library if DATA[b.driver][0]==key and not b.printed)
 yield replace(chambers.configure(driver('DCS205-4'),2),V=5.38,alias='DCS205-4 compact reference')
 jl=chambers.configure(driver('JL Audio 12W7AE-3'),3)
 bore=100.
 length=(c/(math.tau*36.7))**2*math.pi*bore**2/(4*51.54)-.73*bore
 yield replace(jl,V=51.54,bore_a=bore,duct_a=length,alias='12W7AE round-port study')
 for layout,pair,key in [
  (5,0,'DCS205-4'),(6,0,'DCS205-4'),(7,2,'DCS205-4'),
  (1,0,'RSS390HF-4'),(1,3,'RSS315HF-4'),(2,1,'DCS165-4'),(2,2,'DCS205-4'),
  (3,1,'TCP115-4'),(3,2,'DCS255-4'),(4,0,'W3-1876S'),(4,1,'DC160-8'),(4,2,'DCS305-4'),
  (5,2,'RSS265HF-4'),(5,1,'TCP115-4'),(5,3,'ND91-4'),(6,3,'DC160-8'),
  (8,0,'ND91-4'),(9,0,'Delta-12A'),(10,0,'Beta-10A'),(11,0,'DCS255-4')]:
  yield replace(chambers.configure(driver(key),layout,pair),alias=key)
library.extend(list(network_examples()))

def library_index(d):
 if d in library:return library.index(d)
 if d.printed:return next((i for i,x in enumerate(library) if x.print_id==d.print_id and x.angle==d.angle and x.print_file==d.print_file),-1)
 return next((i for i,x in enumerate(library) if x.driver==d.driver and x.kind==d.kind and x.alignment==d.alignment),-1)
def motor(b):
 sd=b.sd*1e-4;ws=math.tau*b.fs
 cms=b.vas*.001/(rho*c*c*sd*sd)
 mass=1/(ws**2*cms);rms=ws*mass/b.qm
 bl=math.sqrt(ws*mass*b.re/b.qe)
 return sd,cms,mass,rms,bl
def solve(b,f,volts):
 if b.layout:return chambers.solve(b,f,volts,motor)
 w=2*math.pi*np.asarray(f);s=1j*w
 sd,cms,mass,rms,bl=motor(b)
 cb=b.V*.001/(rho*c*c)
 y=0.
 if b.outlet:
  mp=rho*b.effective/b.outlet
  rp=b.vent_loss
  y=1/(rp+s*mp)
 if b.kind==3:y=b.quantity*b.pr.sd**2/(b.pr.rms+s*(b.pr.mass+.001*b.ballast)+1/(s*b.pr.cms))
 # Finite cabinet leakage. Positive cone motion points out of the box.
 loss=math.tau*(b.tuning or b.fs)*cb/10
 za=1/(s*cb+loss+y)
 if b.special:za=waveguide.impedance(s,rho,c,b.damping)
 if b.family=='opposed':za*=2
 if b.family=='horn':
  front,transmission=waveguide.horn_load(s,rho,c,b.damping)
  za+=front
 mech=rms+s*mass+1/(s*cms)+sd**2*za
 zin=b.re+s*b.le*.001+bl**2/mech
 if b.capacitor:zin+=1/(s*b.capacitor*1.e-6)
 v=volts*bl/(zin*mech);ud=sd*v
 boxp=-ud*za;up=boxp*y
 radiation=ud+up
 if b.family=='opposed':radiation*=2
 if b.family=='horn':radiation*=transmission
 mic=rho*s*radiation/(2*math.pi)
 return 20*np.log10(np.maximum(abs(mic),1e-12)/.00002),abs(zin),1000*math.sqrt(2)*abs(v/s),math.sqrt(2)*abs(up)*(1000/(w*b.pr.sd*b.quantity) if b.kind==3 else 1/max(b.outlet,1e-9)),abs(boxp),v/s,up,mic,1/zin
def response(b,f,volts):
 # Transfer phase at the baffle, excluding the free-space flight time.
 # Differentiate locally so group delay does not depend on chart spacing.
 f=np.asarray(f)
 result=solve(b,f,volts)
 mic=result[7] if volts else solve(b,f,1.)[7]
 df=f*.0001
 plus=solve(b,f+df,1.)[7]
 minus=solve(b,f-df,1.)[7]
 delay=-1000*np.angle(plus*minus.conjugate())/(2*math.tau*df)
 return (*result[:5],np.angle(mic,deg=True),delay)

@lru_cache(maxsize=64)
def curves(b,v,limit=500):return response(b,np.geomspace(10,limit,len(freq)),v)
if __name__=='__main__':
 for i,b in enumerate(library):
  assert np.all(np.isfinite(solve(b,freq,2.83)))
  if b.area:assert b.tuning>0 and b.length>=b.wall
  elif b.kind==3:assert np.max(solve(b,freq,2.83)[3])>0
  else:assert not np.any(solve(b,freq,2.83)[3])
  if not b.fit:print(i,b.name,b.length,b.box())
 print(len(library),'checked')
