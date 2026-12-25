"""Passive geometry import. All coordinates here are in millimetres."""
from pathlib import Path
from functools import lru_cache
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import json,math,sys,orbit_sketches
import numpy as np

archive=Path(__file__).with_name('enclosures.zip')
folder=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'Prints'
# Acoustic inputs are equivalent ducts. Prototype notes and design studies
# give starting estimates, not measured chamber or impedance data.
# name, net L, nominal vent resonance, effective throat mm², mouth y mm
examples=[
 ('Mochi V1 Bear',.574,107,424,0),('Mochi V2',.515,84,560,0),
 ('Mochi V3',.53,78,570,0),('Mochi Tower',.81,73,480,-72),
 ('Mochi Lite',.72,76,300,-155),('Mochi V4 Thumb',1.027,60,289,-144),
 ('Orbit',.437,88,260,-122),('Sidecar 03',.46,76,260,-105),
 ('Recess 03',.447,72,260,-105),('Arc Fixed',.44,80,247,-93),
 ('Arc Tilt',.44,80,247,-93)]
originals=len(examples)
for n,shape in enumerate(orbit_sketches.sizes,1):
 examples.append((f'Orbit {n:02} {orbit_sketches.names[n-1]} (estimate)',orbit_sketches.volume(shape),0,0,0))

def extend(library,base):
 from dataclasses import replace
 for k,(name,v,hz,area,_) in enumerate(examples,1):
  # Project profiles in the supplied 3MF files. Other designs use the
  # default workshop profile until the user supplies a slicer setting.
  fill=8 if k in (5,6,7) else 6 if k in (8,9,10,11) else base.infill
  radius=math.sqrt(area/math.pi)
  length=area/(v*(math.tau*hz/343.)**2)-1.46*radius if hz else 0.
  for angle in ([0,12,24] if k==11 else [0]):
   library.append(replace(base,print_id=k,angle=angle,alias=name+(' '+str(angle)+'°' if k==11 else ''),
                  V=v,infill=fill,kind=int(area>0),w=2*radius,length=length,outer=50.2/.937,holes=4,clocking=6,wall=3.,panel=8,finish=0))

def source(name):
 if not name or Path(name).name!=name or ':' in name or Path(name).suffix.lower() not in ('.stl','.3mf'):
  raise ValueError('Choose an STL or 3MF in Prints')
 p=(folder/name).resolve()
 if p.parent!=folder.resolve() or not p.is_file():raise ValueError('Missing print '+name)
 if p.stat().st_size>64000000:raise ValueError('Maximum file size is 64 MB')
 return p

def stl(blob):
 if len(blob)>=84 and len(blob)==84+50*int.from_bytes(blob[80:84],'little'):
  v=np.frombuffer(blob,dtype='V12,(3,3)<f4,V2',offset=84)['f1'].reshape(-1,3)
 else:
  v=np.array([row.split()[1:] for row in blob.splitlines() if row.lstrip().startswith(b'vertex ')],float)
 if v.ndim!=2 or v.shape[1]!=3 or len(v)%3:raise ValueError('Malformed STL')
 p,idx=np.unique(v,axis=0,return_inverse=True)
 return p.astype(float),idx.reshape(-1,3).astype('i4')

def profile(name):
 path=source(name)
 if path.suffix.lower()!='.3mf':return {}
 return _profile(path,path.stat().st_mtime_ns)

@lru_cache(maxsize=8)
def _profile(path,stamp):
 # Read only known scalar settings. Never load printer scripts or macros.
 with ZipFile(path) as z:
  key='Metadata/project_settings.config'
  if key not in z.namelist() or z.getinfo(key).file_size>2000000:return {}
  try:data=json.loads(z.read(key))
  except (ValueError,RecursionError):return {}
  if not isinstance(data,dict):return {}
  settings={}
  for source_key,field,lo,hi in (('layer_height','layer',.04,1.),('line_width','line',.1,2.),
             ('wall_loops','walls',1,50),('sparse_infill_density','infill',0.,100.)):
   raw=str(data.get(source_key,'')).strip()
   if field=='infill':raw=raw.removesuffix('%')
   try:value=int(raw) if field=='walls' else float(raw)
   except ValueError:continue
   if lo<=value<=hi:settings[field]=value
  filament=data.get('filament_type',[])
  if isinstance(filament,list) and len(filament)==1 and filament[0] in ('PLA','PETG','ABS'):
   settings['panel']=8+('PLA','PETG','ABS').index(filament[0])
  return settings

def model3mf(path):
 # Read only passive mesh objects from the package. No extraction, scripts
 # or printer instructions. Components can point into separate model files.
 with ZipFile(path) as z:
  files={n.lower():n for n in z.namelist() if n.lower().endswith('.model')}
  if sum(z.getinfo(n).file_size for n in files.values())>96000000:raise ValueError('3MF XML exceeds 96 MB')
  docs={}
  def document(key):
   if key not in files:raise ValueError('Missing model in 3MF')
   if key not in docs:
    payload=z.read(files[key])
    if b'<!DOCTYPE' in payload.upper():raise ValueError('Unsupported XML declaration')
    root=ET.fromstring(payload)
    scale={'millimeter':1.,'inch':25.4,'micron':.001,'centimeter':10.,'meter':1000.,'foot':304.8}.get(root.get('unit','millimeter'))
    if not scale:raise ValueError('Unsupported 3MF units')
    docs[key]=root,scale,{o.get('id'):o for o in root.findall('./{*}resources/{*}object')}
   return docs[key]
  output=[];budget=1000000
  def walk(item,key,parent,depth):
   nonlocal budget
   if depth>20 or len(output)>=128:raise ValueError('Too many 3MF components')
   _,unit,_=document(key)
   t=np.eye(4)
   if item.get('transform'):
    t[:,:3]=np.array(item.get('transform').split(),float).reshape(4,3)
    t[3,:3]*=unit
   t=t@parent
   key=next((v.lower().lstrip('/') for k,v in item.attrib.items() if k.endswith('}path')),key)
   _,unit,objects=document(key)
   obj=objects.get(item.get('objectid'))
   if obj is None:raise ValueError('Missing 3MF object')
   mesh=obj.find('{*}mesh')
   if mesh is not None:
    p=np.array([[v.get(a) for a in 'xyz'] for v in mesh.findall('./{*}vertices/{*}vertex')],float)
    f=np.array([[v.get(a) for a in ('v1','v2','v3')] for v in mesh.findall('./{*}triangles/{*}triangle')],'i4')
    budget-=len(f)
    if budget<0:raise ValueError('Too many triangles')
    # The build transform places the object on the printer. Layers are
    # parallel to the bed, even if the source object was rotated onto a side.
    output.append((p@t[:3,:3]*unit+t[3,:3],f,np.array([0.,0.,1.])))
   else:
    for child in obj.findall('./{*}components/{*}component'):walk(child,key,t,depth+1)
  main='3d/3dmodel.model'
  for item in document(main)[0].findall('./{*}build/{*}item'):
   if item.get('printable','1') not in ('0','false'):walk(item,main,np.eye(4),0)
  if not output:raise ValueError('No printable objects')
  return output

def volume(p,f):
 a,b,c=p[f].transpose(1,0,2)
 return np.einsum('ij,ij->',np.cross(b-a,c-a),a)/6.

def inspect(p,f):
 if len(f)<4 or f.min()<0 or f.max()>=len(p) or not np.isfinite(p).all():raise ValueError('Invalid mesh vertices')
 if np.ptp(p,axis=0).max()>3000:raise ValueError('Check scale. Largest dimension is 3000 mm')
 # Check both incidence and opposite directed winding at every edge.
 edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]).astype('i8')
 key=edges.min(1)*len(p)+edges.max(1)
 _,inv,n=np.unique(key,return_inverse=True,return_counts=True)
 bad=np.count_nonzero((n!=2)|(np.bincount(inv,weights=np.sign(edges[:,0]-edges[:,1]))!=0))
 if bad:raise ValueError(f'{bad} open, non-manifold or misoriented edges')
 v=volume(p,f)
 if not np.isfinite(v) or abs(v)<.001:raise ValueError('Empty solid')
 return abs(v),f if v>0 else f[:,::-1].copy()

def turn(y,z,degrees):
 c=math.cos(math.radians(degrees));s=math.sin(math.radians(degrees))
 return c*y-s*z,s*y+c*z

def place(k,j,p,angle):
 x,y,z=p.T
 if k<=3:
  if j==2:
   h,d=turn(z-6-190*math.sin(math.radians(12)),x,-12)
   return np.column_stack([y-26,h-64,-d])
  if j==1:
   if k==1:z=z+198
   else:y,z=-y,(185 if k==2 else 201)-z
 elif k==4:
  x=-x
  if j==3:
   h,d=turn(z-6-73*math.sin(math.radians(8)),x,-8)
   return np.column_stack([y-56,h-185,-d])
  if j:y,z=236-y,(28 if j==1 else 73)-z
  y=y-185
 elif k in (5,6,7):
  y,z=turn(z,y,-(0,4,6)[k-5]);y=y-(185,175,158)[k-5]
 elif k in (8,9):
  x,y,z=(79 if k==8 else 74)-z,y-147,x
 elif j==0:
  y,z=z+(20 if k==11 else 0)-140,y-10
 elif k==11 and j==1:
  y,z=turn(z-60,y-51,-angle)
  y,z=y-80,z+41
 else:y,z=-y,z-10
 return np.column_stack([x,y,-z])

@lru_cache(maxsize=3)
def read(k,angle,filename,stamp):
 parts=[]
 if k>originals:parts=orbit_sketches.parts(k-originals)
 elif k:
  with ZipFile(archive) as z:
   for j,part in enumerate(json.loads(z.read('manifest.json'))[k-1]['parts']):
    path=part['path']
    p,f=stl(z.read(path))
    up=np.diff(place(k,j,np.array([[0.,0.,0.],[0.,0.,1.]]),angle),axis=0)[0]
    parts.append((Path(path).stem,place(k,j,p,angle),f,up))
 else:
  path=source(filename)
  items=model3mf(path) if path.suffix.lower()=='.3mf' else [(*stl(path.read_bytes()),np.array([0.,0.,1.]))]
  parts=[(path.stem+' '+str(j+1),*data) for j,data in enumerate(items)]
 return [(name,p,t,up,v) for name,p,f,up in parts for v,t in [inspect(p,f)]]

def geometry(b):
 if b.print_id:
  parts=read(b.print_id,b.angle,'',0)
  if not b.layer_axis:return parts
  axis=np.eye(3)[b.layer_axis-1]
  return [(name,p,f,axis,v) for name,p,f,n,v in parts]
 path=source(b.print_file)
 parts=read(0,0,b.print_file,path.stat().st_mtime_ns)
 # Baffle normal in print coordinates. Preserve the print axis for failure.
 axis=np.array([[0,0,1],[0,0,-1],[0,1,0],[0,-1,0],[1,0,0],[-1,0,0]])[b.front]
 up=np.array([0,1,0] if axis[2] else [0,0,1])
 R=np.array([np.cross(up,axis),up,axis])
 origin=[b.cx,b.cy,b.cz]
 return [(name,(p-origin)@R.T,f,np.eye(3)[b.layer_axis-1] if b.layer_axis else n@R.T,v) for name,p,f,n,v in parts]

def custom(b,filename,front=0):
 from dataclasses import replace
 candidate=replace(b,print_id=0,print_file=filename,angle=0,front=0,cx=0.,cy=0.,cz=0.,
                   panel=b.panel if b.panel>=8 else 8,wall=b.wall if b.print_file else 3.,
                   kind=b.kind if b.kind in (0,1,2) else 0,braced=0,sides=0,quantity=1,
                   capacitor=0.,resistance=0.,alias=Path(filename).stem[:48])
 points=np.vstack([p for _,p,*_ in geometry(candidate)])
 lo=points.min(0);hi=points.max(0);center=(lo+hi)*.5
 idx=2-front//2;center[idx]=(lo if front%2 else hi)[idx]
 return replace(candidate,front=front,cx=float(center[0]),cy=float(center[1]),cz=float(center[2]))

def size(b):
 points=np.vstack([p for _,p,*_ in geometry(b)])
 return np.ptp(points,axis=0)

