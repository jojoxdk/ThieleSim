"""Camera presets. Coordinates are authored in the undeformed cabinet frame."""
from dataclasses import dataclass
import math
import numpy as np
from tracking import fixed,Pose

@dataclass(frozen=True)
class View:
 title:str
 key:int
 follow:str
 description:str
 section:bool=False

catalog=(
 View('Box',8,'Shift','Follow the cabinet center with a steady horizon.'),
 View('Section',9,'Driver','Slice the cabinet through the moving driver axis.',True),
 View('Open',10,'Driver','Lift the enclosure to see all the drivers and their hardware.'),
 View('Rear',17,'Driver','Look past the basket toward the back plate.'),
 View('Basket',18,'Driver','Isolate the rim, spokes and mounting hardware.'),
 View('Window',20,'Driver','Cut the near spokes away to see the cone and spider.',True),
 View('Cone off',21,'Driver','Look down through the rim into the suspension.'),
 View('Half',22,'Driver','Bisect the metalwork, cone, coil and suspension.',True),
 View('Under cone',23,'Driver','Look up under the cone with the motor hidden.'),
 View('Chassis',32,'Driver','Keep the frame, former, leads and spider together.'),
 View('Motor',31,'Motor','Follow the magnet and steel stack independently.'),
 View('Pole cut',24,'Motor','Cut the pole and steel, leaving the winding intact.',True),
 View('Gap',16,'Motor','Slice through the coil, former and magnetic gap.',True),
 View('Winding',11,'Coil','Follow the former and copper as they travel.'),
 View('Former',12,'Coil','Isolate the moving former.'),
 View('Spider',13,'Driver','See the fabric move relative to the basket.'),
 View('Tinsel',14,'Driver','Inspect the braided leads and terminals.'),
 View('Port',19,'Box','Face the vent and inspect its air speed.'),
 View('Panels',15,'Box','Inspect the shell without the drivers.'),
 View('Right',25,'Box','Measure the right wall in profile.'),
 View('Left',26,'Box','Measure the left wall in profile.'),
 View('Top',27,'Box','Look straight down on the cabinet.'),
 View('Base',28,'Box','Inspect the underside and bottom seams.'),
 View('Back',29,'Box','Inspect the rear wall and bracing.'),
 View('Front',30,'Box','Inspect the baffle around every opening.'))
portraits=(
 View('Front 3/4',34,'Shift','Long lens on the complete assembly, including both driver and enclosure.'),
 View('Profile',35,'Shift','Look squarely across the cabinet or check the thickness of a bare driver.'),
 View('Rear 3/4',36,'Shift','Inspect the complete rear housing, vents and terminals.'))
by_key={v.key:v for v in catalog+portraits}
def aperture(section):
 if section==33:return 1.8
 return .195 if 34<=section<=36 else .57
by_key[33]=View('In box',33,'Box','Wide angle from the rear corner toward the driver.')
panels={25:'Right',26:'Left',27:'Top',28:'Bottom',29:'Back',30:'Baffle'}
face_angles={25:(math.pi/2,0),26:(-math.pi/2,0),27:(0,math.pi/2),28:(0,-math.pi/2),29:(math.pi,0),30:(0,0)}
def target(sec):return by_key.get(sec,by_key[8]).follow

angles={
 8:(.33,.17),9:(1.51,.05),10:(.33,.17),11:(.9,.25),12:(.85,.36),13:(.52,.87),
 14:(1.01,.48),15:(.40,.22),16:(1.38,.12),17:(2.34,.28),18:(.91,.39),19:(.16,.07),
 20:(1.09,.33),21:(.35,.25),22:(math.pi/2,0.),23:(2.51,-.32),24:(1.20,.16),
 31:(2.33,.37),32:(.92,.50),**face_angles}

def portrait_angle(design,key):
 angles3=((.74,.055),(0.,0.),(-.77,.11)) if design.family=='opposed' else ((.38,.18),(math.pi/2,0.),(-2.72,.15))
 return angles3[key-34]

def preset(sec,a,mic=None):
 # The framing bounds are physical points on the selected assembly. Use the
 # same bounds for the inspection camera and the small line drawing.
 yaw,pitch=angles.get(sec,(0.,0.))
 portrait=34<=sec<=36
 if portrait:
  yaw,pitch=portrait_angle(a.b,sec)
  ids=slice(0,a.count)
 elif a.b.layout and sec in (8,9,15):
  ids=a.parts['cabinet']+a.parts.get('duct',[])+sum((a.parts[p+'motor'] for p in a.drives),[])
  if sec==9:yaw,pitch=1.43,.13
 elif sec in panels:
  ids=a.parts['cabinet'] if a.b.special else (a.panels[panels[sec]] or a.parts['cabinet'])
 elif sec in (8,15) or sec==10 and a.b.multiway:
  if a.b.special:yaw,pitch=-.89,.105
  if a.b.family=="opposed":yaw,pitch=(.56,.065) if sec==8 else (-.63,.18)
  ids=a.parts['cabinet']
 else:
  names={
   11:('winding','former'),12:('former',),13:('spider','former'),
   14:('lead','terminal','winding'),16:('motor','winding','former','ferrite'),
   18:('basket','rim'),19:('duct',),21:('rim','basket','motor'),
   23:('rim','basket','spider'),24:('motor','former','spider','ferrite'),
   31:('motor','ferrite'),32:('rim','basket','spider','former')
  }.get(sec,('rim','motor','basket','ferrite','cap'))
  ids=np.concatenate([a.parts[t] for t in names if a.parts[t]])
 p=a.p[ids].astype('d')
 if sec==19 and not a.b.layout:
  # The mouth belongs to the baffle. Find its actual nodes using the
  # outermost duct row, which is one segment behind the front surface.
  lip=p[np.isclose(p[:,2],p[:,2].max())].copy()
  lip[:,2]=0.
  front=a.p[a.panels['Baffle']]
  p=front[np.argmin(np.sum((lip[:,None,:]-front[None,:,:])**2,axis=2),axis=1)].astype('d')
 if (a.b.layout and sec==9) or portrait or sec in (8,15) or sec in panels or sec==10 and a.b.multiway:
  center=(p.min(0)+p.max(0))*.5
  if not a.b.moulded and not a.b.layout:center=np.array([0.,0.,-a.D])
 else:
  center=np.array([0.,a.cy,(p[:,2].min()+p[:,2].max())*.5])
  if sec in (14,19):center=(p.min(0)+p.max(0))*.5
 if mic is not None:
  yaw,pitch=.76,.16
  p=np.vstack((p,a.p[a.parts['mic grille'][0]:])) if a.kit else np.vstack((p,mic,mic+[0.,0.,.032]))
  center=(p.min(0)+p.max(0))*.5
 # Exact orthogonal triad even at the top and bottom poles.
 sy,cy=math.sin(yaw),math.cos(yaw);sp,cp=math.sin(pitch),math.cos(pitch)
 basis=np.array([[cy,0.,-sy],[-sy*sp,cp,-cy*sp],[sy*cp,sp,cy*cp]])
 return yaw,pitch,center,basis,(p-center)@basis.T

def frame(sec,a,w,h,parallel,hidden,mic=None):
 if sec==33:
  # Stay inside the rear and side walls, away from the central brace.
  inner=np.array([a.W,a.H,a.D])-a.wall
  eye=np.array([.73,.54,-.84])*inner-[0.,0.,a.D]
  center=np.array([0.,a.cy,-.22*a.b.outer*.001])
  v=eye-center
  return math.atan2(v[0],v[2]),math.atan2(v[1],math.hypot(v[0],v[2])),center,np.linalg.norm(v)/max(1.,1.85*h/w)
 yaw,pitch,center,basis,points=preset(sec,a,mic)
 # Use the unobstructed rectangle between workbench dialogs.
 aspect=w/h
 if hidden:x,y,width,height=.50,.50,.92,.89
 else:
  l=250;r=w-350;t=90;b=h-192
  if sec in panels:t+=81;b-=48
  elif by_key[sec].section:t+=40
  x,y=(l+r)/(2*w),(t+b)/(2*h)
  width,height=max(.31,(r-l)/w)*.91,max(.35,(b-t)/h)*.91
 offset=np.array([(.5-x)*aspect,y-.5])
 z=np.zeros(len(points)) if parallel else points[:,2]
 # At positive Z the available span shrinks and the apparent center
 # shifts. Include both effects when bounding the projected silhouette.
 lens=aperture(sec)
 d=max(np.max(z+np.abs(points[:,0]+z*lens*offset[0])/(width*aspect*lens*.5)),
       np.max(z+np.abs(points[:,1]+z*lens*offset[1])/(height*lens*.5)))
 if not hidden and sec==13:d*=1.12
 center+=offset@basis[:2]*(d*lens)
 return yaw,pitch,center,d/max(1.,1.85/aspect)

class Rig:
 def __init__(self):
  self.tracker=None
  self.lock='Auto';self.frozen=fixed
  self.parallel=False;self.flex=False;self.limit=.1;self.cut=0.
  self.side=1;self.trace=True;self.ruler=True;self.measure=None;self.series=[];self.squeeze=125.;self.spoke=1
  self.correction=fixed
 def attach(self,model):
  model.enable_tracking()
  self.tracker=model.tracker
  self.reset_target()
 def reset_target(self):
  self.measure=None;self.series=[]
  self.lock='Auto';self.frozen=fixed;self.correction=fixed;self.cut=0.;self.side=1
 def base(self,section):
  if self.lock=='Fixed':return self.frozen
  lock=target(section) if self.lock=='Auto' else self.lock
  if lock=='Shift':
   box=self.tracker.frame['Box']
   p=self.tracker.rest[self.tracker.targets['Box']].mean(0)
   return Pose(np.eye(3),box.world(p)-p)
  return self.tracker.frame[lock]
 def pose(self,section):
  base=self.base(section)
  return Pose(base.rotation@self.correction.rotation,base.world(self.correction.shift))
 def change(self,section,lock):
  # Changing target keeps the current world eye unchanged. Subsequent
  # motion follows the selected frame with this relative camera offset.
  before=self.pose(section)
  self.lock=lock
  if lock=='Fixed':self.frozen=before
  after=self.base(section)
  self.correction=Pose(after.rotation.T@before.rotation,after.local(before.shift))
 def uniforms(self,sec,mesh):
  plane=self.tracker.frame['Motor' if sec in (16,24) else 'Driver']
  cut=plane.plane([0.,mesh.cy,0.],self.cut*.0005*mesh.b.outer)*self.side
  box=self.tracker.frame['Box']
  world=np.column_stack([box.rotation.T,-box.rotation.T@box.shift])
  anchor=self.tracker.frame.get(target(sec),box)
  center=anchor.world([0.,mesh.cy,-.22*mesh.b.outer*.001]) if target(sec) not in ('Shift','Box') else box.world([0.,-.123 if mesh.b.special else 0.,-mesh.D])
  return np.array([cut,*world,[.001*self.limit if self.flex else 0.,*center]],'f')
