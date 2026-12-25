from materials import cone_components
"""Generated workbench backend. Share renderer, picking, drive and state buffers."""
from engine import *
import guitar,impact
import render as rt
from assembly import Assembly
from designs import rho,c
from functools import lru_cache

# Divisors of the shared 48 kHz mechanical and audio clock.
profiles=(('Precision',1),('Balanced',2),('Fast',4),('Eco',6),('Minimum',8))

names=['localFrames','insert','circuit','exchange','collide','panelBounds','metalPanel','propIndex','propLinks','probeContact','propContact','propStep','internalBonds','integrate','adhesion','stripTerms','tubeSolve','biasA','biasB','sheetSolve','hoopSolve','weave','weaveReturn','dishBend','membraneSolve','sweepWire','woodA','woodB','woodC','woodD','woodE','sweptBounds','rimSweep','rimFirst','rimSecond','rimLast','propSweep','propReaction','commit','strand']
class Model:
 def __init__(self,b,kit=None,*,defer_gpu=False):
  self.amp=np.array(guitar.settings(b.combo),"f") if b.combo else None
  self.bypass=False
  self.mesh=a=Assembly(b,kit);self.b=b
  self.initial=np.zeros_like(S);self.initial[:a.count,:3]=a.p;self.initial[:,8]=20
  self.initial[:a.count,15]=a.nodes[:,11]
  if b.printed:self.initial[a.parts['cabinet'],8]=b.ambient
  self.adj=np.zeros_like(rt.adjbuf)
  faces=a.faces.astype(int)
  tri=np.zeros((len(faces),8),'u4');tri[:,:4]=faces
  for pos,(i,j,k,m) in enumerate(faces):
   if m==13:
    tri[pos,7]=a.damage[tuple(sorted((i,j)))]
    continue
   for ix,(l,r,t) in enumerate([(i,j,k),(j,k,i),(k,i,j)]):
    tri[pos,4+ix]=a.damage.get(tuple(sorted((l,r))),0)
  sheets=tri[np.isin(tri[:,3],[2,3,4,5,6,10,11,12,30])]
  # Group nearby panel facets by recursively splitting their rest centroids.
  # Only the order is static. Refit all bounds from live vertices each step.
  wood=tri[(a.nodes[tri[:,:3],11]==11).all(1)]
  xyz=a.p[wood[:,:3]].mean(1)
  def partition(ids):
   if len(ids)<=32:return ids
   coord=xyz[ids];k=int(np.ptp(coord,axis=0).argmax())
   half=((len(ids)+31)//64)*32
   order=ids[np.argsort(coord[:,k],kind='stable')]
   return np.r_[partition(order[:half]),partition(order[half:])]
  self.wood=wood[partition(np.arange(len(wood)))].copy()
  coded=a.nodes[:,11]%20
  # The flange is seated flush. Give each vertex a through-thickness
  # neighbour for the ambiguous zero-gap case, and test each skin edge once.
  features=[]
  for prefix in a.prefixes:
   top=np.asarray(a.parts[prefix+'rim'])
   bottom=np.asarray(a.parts[prefix+'flange']).reshape(2,48)[::-1].ravel()
   for i,j in zip(top,bottom):
    features.extend(((i,i,j,0),(j,j,i,0)))
  on_ring=np.isin(coded,[7,10])
  skin=tri[on_ring[tri[:,:3]].all(axis=1)]
  edges={}
  for k in range(3):
   for i,j,key in skin[:,[k,(k+1)%3,4+k]]:
    if key:edges[min(i,j),max(i,j)]=key
  features.extend((i,j,0,key) for (i,j),key in edges.items())
  if len(features)>2500:raise ValueError('Rim exceeds swept contact storage')
  self.rim_features=np.array(features,'u4')
  steel=np.flatnonzero(np.isin(coded,[8,9,13,14,15,16]))
  steel=steel[~np.isin(steel,a.parts.get('duct',[]))]
  radius=np.clip(a.nodes[steel,14],.00045,.0016)
  self.steel=np.column_stack([steel,radius,np.zeros((len(steel),2))]).astype('f')
  self.tiles=(len(wood)+31)//32
  if len(wood)>20000:raise ValueError('Cabinet exceeds face-contact storage')
  self.sheetCount=len(sheets)
  for first,end in getattr(a,'gapCopies',[(a.gapStart,a.gapEnd)]):
   gap=tri[first:end].copy()
   gap[a.stopStart-a.gapStart:,3]=255 # inward face of a solid back plate
   sheets=np.vstack([sheets,gap])
  self.contactCount=len(sheets)
  if a.reveals:tri=np.vstack([tri,np.asarray(a.reveals,"u4")])
  patches=tri[~np.isin(tri[:,3],[15,16,17])]
  self.patchCount=len(patches)
  # Resolve each adjacent turn bond once. Keep the actual damage key,
  # pitch and bonded footprint on the shared model for reset and replay.
  winding=np.asarray(a.parts['winding'])
  lower=winding[:-48];upper=winding[48:]
  keys=[a.damage[(int(i),int(j))] for i,j in zip(lower,upper)]
  pitch=np.linalg.norm(a.p[upper]-a.p[lower],axis=1)
  width=np.linalg.norm(a.p[lower+1]-a.p[lower],axis=1)
  self.turnBonds=np.column_stack((keys,pitch,width,np.zeros_like(width))).astype('f')
  # Eight independent edge colours cover the rim, meridians and
  # both diagonals. Use the same break flag as the physical sheet.
  self.sheets=[]
  for prefix in a.prefixes:
   for key in ('cone','cap'):
    ids=np.asarray(a.parts[prefix+key])
    rows=len(ids)//48
    assert rows in (8,9) and np.all(np.diff(ids)==1)
    table=np.zeros((8,216,4),'f')
    for group,(dr,dc) in enumerate(((0,1),(1,0),(1,1),(1,-1))):
     for row in range(rows-dr):
      for col in range(48):
       r=row*48+col;t=(row+dr)*48+(col+dc)%48
       i,j=ids[r],ids[t]
       color=group*2+((row if dr else col)%2)
       slot=(row//2*48+col if dr else row*24+col//2)
       table[color,slot]=i,j,a.damage[min(i,j),max(i,j)],np.linalg.norm(a.p[i]-a.p[j])
    self.sheets.append(table)
  self.edges=np.vstack([a.links,a.bias,a.hoops,a.bands,a.axial,sheets.astype('f'),patches.astype('f')])
  # Each potential conductor/former and motor triangle pair has an independent
  # friction history. A paused model keeps its history when a draft is edited.
  self.firstContact=a.parts['former'][0]
  self.contactWidth=a.parts['lead'][-1]-self.firstContact+1
  self.smokeFaces=len(tri)
  from skin import build
  if (b.area or a.parts.get('duct')) and not b.printed:
   # Separate the duct from basket steel only in the optical mesh.
   duct=(tri[:,3]==18)&np.isin(tri[:,:3],a.parts['duct']).any(axis=1)
   tri[duct,3]=32
  tri,self.samples,self.rest,self.masks=build(a,tri)
  self.tri=tri
  starts=np.arange(len(tri),dtype='u4')
  # Store the face index with each corner so normals use only
  # surviving triangles, including after a refined strip is torn.
  keep=~np.isin(tri[:,3],[13,15,16,17,31])
  show=tri[keep,:3]
  corners=np.vstack([np.roll(show,-i,axis=1) for i in range(3)])
  corners[:,1]|=np.tile(starts[keep].astype('u4')<<16,3)
  # The former and winding carriers meet the diaphragm at a sharp
  # angle. Their normals must not print a circular dent into the crown.
  tags=tri[corners[:,1]>>16,3]
  moving=np.isin(tags,[3,4,5,30,39])
  crown=np.zeros(32768,bool)
  crown[corners[moving,0]]=True
  corners=corners[~crown[corners[:,0]]|moving]
  corners=corners[np.argsort(corners[:,0],kind='stable')]
  index=corners[:,0]
  rank=np.arange(len(index))-np.repeat(np.flatnonzero(np.diff(index.astype(int),prepend=-1)),np.bincount(index)[np.unique(index)])
  take=rank<48
  self.adj.reshape(-1,48,2)[index[take],rank[take]]=corners[take,1:]
  wire=tri[:,3]==13
  self.order=np.r_[sum(~wire),starts[~wire],starts[wire]].astype('u4')
  # Pair each skin sample with its through-thickness bond. Shared lip
  # and rim nodes taper to zero thickness at the adhesive boundary.
  self.rollPairs=np.zeros((n,2),'u4')
  for prefix in a.prefixes:
   layers=np.array(a.parts[prefix+'surround']).reshape(-1,2,48)
   for front,back in layers.transpose(0,2,1).reshape(-1,2):
    bond=a.damage[front,back]
    self.rollPairs[front]=back,bond
    self.rollPairs[back]=front,bond
  self.drawCount=int(3*sum(~wire)+48*sum(wire))
  if not defer_gpu:self.upload()
 def upload(self):
  self.nb=buf(self.mesh.nodes);self.eb=buf(self.edges)
  del self.edges
  self._new_solver()
 def _new_solver(self):
  self.projectile=None
  self.tracker=None
  self.live=False;self.profile=0
  self.pendingPass=None;self.lastPass=None
  self.telemetry=dev.create_buffer(size=stat.nbytes,usage=U.MAP_READ|U.COPY_DST)
  self.friction=dev.create_buffer(size=(self.contactCount-self.sheetCount)*self.contactWidth*16,usage=U.STORAGE|U.COPY_DST)
  self.bind,self.pipes=kernels('assembly.wgsl',list(zip(['uniform']+['read-only-storage']*2+['storage']*6,[un,self.nb,self.eb,state,tmp,stats,cuts,grid,self.friction])),names+["contactIdle","liveBlock","livePublish"])
  self.idle=self.pipes[-3]
  self.axial=self.pipes[-2:];self.pipes=self.pipes[:-3]
 def enable_tracking(self):
  if self.tracker is not None:return
  from tracking import Tracker
  self.tracker=Tracker(self.mesh)
  self.telemetry=dev.create_buffer(size=stat.nbytes+self.tracker.buffer.size+8,usage=U.MAP_READ|U.COPY_DST)
  self.pendingPass=None;self.lastPass=None
 def preview_copy(self):
  # The assembly and read-only topology buffers describe the same design.
  # The editor saves shared GPU state on entry. Give the draft its own
  # command buffers, timeline, meter readback and contact history.
  from copy import copy
  other=copy(self)
  other.initial=self.initial.copy()
  other._new_solver()
  return other
 def attach(self,hz,volts):
  b=self.b;a=self.mesh
  N.fill(0);N[:a.count,:4]=a.nodes[:,:4]
  for dest,src in [(rt.faces,self.tri),(rt.adjacent,self.adj),(rt.studio.order,self.order)]:q.write_buffer(dest,0,src)
  q.write_buffer(rt.studio.order,rt.studio.order.size-self.rollPairs.nbytes,self.rollPairs)
  q.write_buffer(rt.normal,n*32,self.rest)
  if len(self.samples):q.write_buffer(rt.mapping,0,self.samples)
  rt.studio.count=self.drawCount;rt.studio.last=None
  params[0]=hz,volts,b.re,a.bl
  params[1,0]=b.V
  params[40]=a.cell*.65,b.xmax*.001,b.le*.001,math.tau*(b.tuning or b.fs)/10
  mp=rho*b.effective/b.outlet if b.outlet else 0.
  params[41]=b.V*.001/(rho*c*c),mp,b.vent_loss,0
  params[42]=b.outlet,1,1.e6/(48000*b.capacitor) if b.capacitor else 0.,dict(opposed=1,horn=2).get(b.family,0)
  if b.layout:params[42,3]=3.
  params[43]=1.,0.,0.,0. # mount strength, rim force, motor force, target
  params[44]=1.,0.,0.,0. # thermal time scale, recording, reserved
  params[47]=self.contactCount,a.cell*.28,1,1
  params[48,:3]=a.wall,1.,(1+b.feed if b.multiway else 0)
  params[46]=1.,len(a.links)+len(a.bias)+len(a.hoops)+len(a.bands)+len(a.axial),self.sheetCount,1.
  params[50]=self.firstContact,self.contactWidth,.50,.36
  params[49]=a.parts['winding'][0],a.parts['motor'][48],a.parts['ferrite'][0],len(a.drives)
  params[45]=len(a.parts['winding']),b.outer*.0005,a.movingMass,float(a.sections[0]['cone']==a.sections[0]['cap'])
  wire=a.parts['winding']
  # Full drives share one topology. Store a node base per installed copy.
  self.driveOffsets=[a.parts[p+'winding'][0]-wire[0] for p in a.drives]
  self.driveCount=len(a.drives)
  params[36]=a.parts['lead'][0],a.parts['lead'][48],a.tube[-7,0],len(a.rollers)
  contacts=a.links[a.nodes[wire,12].astype(int)]
  if not np.all(contacts[:,5]==3) or not np.array_equal(contacts[:,0],np.repeat(a.tube[-7:-1],4,axis=0).ravel()):
   raise ValueError('Invalid winding adhesion layout')
  params[37]=1.,1.,1.,len(a.webs)+1 # spider lateral stiffness, tear resistance and hoop stiffness
  params[38]=len(a.links)+len(a.bias),len(a.links),len(a.hoops),len(a.tube)-1
  # Mesh IDs map to component catalog entries shared by every assembly.
  from materials import components
  for code,material in enumerate([0,11,9,2,1,6,8,5,4,5,5,0,11,5,4,13,4]):
   params[19+code]=components[material][:4]
  if b.bare:params[22]=1250.,.21,160.,380.  # Bond coat in place of the kraft sleeve.
  params[39]=a.parts['rim'][0],a.parts.get('PR rim',[0])[0],a.parts['motor'][48],a.parts.get('PR weight',[0])[0]
  params[1,1]=0.
  params[7,2]=b.cone
  params[16]=b.panel,b.braced,b.roll,int(b.pr.metal and b.pr_count>0)
  params[5]=-1,.018,2700,.4
  params[6]=0.
  params[2]=1.,1.,1.,1.
  params[8]=.035,0.,0.,0.
  params[12]=1.,1.,1.,1.
  params[13]=0.
  params[18]=components[10][:4] if b.pr.metal else components[11][:4]
  params[20]=components[cone_components[b.cone]][:4]
  if params[45,3]:params[31]=params[20]
  if b.roll:params[25]=[(1740,.16,125,370),(1360,.14,170,305),(1340,.09,150,233),(1200,.19,110,400)][b.roll-1]
  if b.film_flag:
   params[20]=params[25]=params[31]=(1200.,.21,83.,405.)
   params[26]=params[28]=params[29]=(1450.,.18,105.,425.)
  panel=panels[b.panel]
  params[30]=[1150.,.26,112.,0.] if b.special else [panel.cp,panel.conductivity,panel.soften,panel.ignition]
  params[10,3]=0
  self.reset()
 def spin(self):
  # Initialize a loose assembly in clear space, with no continuing torque.
  a=self.mesh
  blocked={tuple(sorted(e)) for e in a.mounts}
  graph=[[] for _ in a.p]
  for i,j in a.pairs:
   if (i,j) in blocked:continue
   graph[i].append(j);graph[j].append(i)
  frontier=[a.parts['winding'][0]];seen=set(frontier)
  while frontier:
   for other in graph[frontier.pop()]:
    if other not in seen:seen.add(other);frontier.append(other)
  ids=np.array(sorted(seen))
  if set(a.parts['cabinet']).intersection(seen):raise ValueError('Driver still connected')
  pose=self.initial.copy()
  cm=np.average(a.p[ids],axis=0,weights=a.mass[ids])
  radii=a.p[ids]-cm
  pose[ids,:3]=radii+[0.,a.cy,1.22*max(np.linalg.norm(radii,axis=1))]
  pose[ids,4:7]=np.cross([5.,24.,8.],radii)
  q.write_buffer(state,0,pose)
  if self.tracker:self.tracker.update(pose[self.tracker.ids,:3])
  mounts=[a.damage[tuple(sorted((i,j)))] for i,j in a.mounts if i in seen]
  for key in mounts:q.write_buffer(cuts,4*key,np.array([1],'u4'))
  for offset in (30000,30004,30030):q.write_buffer(grid,offset*4,np.array([len(mounts)],'u4'))
  return cm
 def cut_spider(self):
  # Manual cut at the inner seam of every active spider. Only break
  # the actual stitches. The motor and suspension receive no impulse.
  if self.live:raise ValueError('Use Full 3D to cut the spider')
  a=self.mesh
  seams=[{(p+'spider').title(),(p+'former').title()} for p in a.drives]
  ids=np.array([key for (i,j),key in a.damage.items() if {a.labels[i],a.labels[j]} in seams],int)
  if not len(ids):return 0
  start=int(ids.min());length=int(ids.max()+1-start)
  flags=np.frombuffer(q.read_buffer(cuts,start*4,length*4),'u4').copy()
  fresh=ids[flags[ids-start]==0]
  if len(fresh):
   flags[fresh-start]=1
   q.write_buffer(cuts,start*4,flags)
   for slot in (30000,30010):
    value=int.from_bytes(q.read_buffer(grid,slot*4,4),'little')
    q.write_buffer(grid,slot*4,np.array([value+len(fresh)],'u4'))
  return len(fresh)
 def expose_leads(self,wear):
  for row in np.array([self.mesh.parts[p+'lead'] for p in self.mesh.drives]).reshape(-1,48):
   start=int(row[12]);block=np.frombuffer(q.read_buffer(state,start*64,36*64),'f').reshape(36,16).copy()
   block[:,9]=np.maximum(block[:,9],wear)
   q.write_buffer(state,start*64,block)
 def meters(self):
  v=np.zeros_like(stat);v[3,8]=self.mesh.bl
  v[1,0]=self.b.re;v[1,2]=20.;v[1,4:8]=20.;v[2,2]=20.;v[2,6]=20.
  return v
 def reset(self):
  if self.tracker:self.tracker.reset()
  self.lastPass=None;self.pendingPass=None
  self.projectile=rt.studio.impact=None
  params[44,1]=0.
  enc=dev.create_command_encoder();enc.clear_buffer(self.friction);q.submit([enc.finish()])
  reset();q.write_buffer(state,0,self.initial);q.write_buffer(stats,0,bytes(stat.nbytes));q.write_buffer(stats,1325*16,np.array([self.mesh.W,self.mesh.H,self.mesh.D,self.mesh.wireRadius],'f'));self.tick=0
  a=self.mesh
  # Amp controls, filter state, covering and cyclic roll histories.
  q.write_buffer(stats,1640*16,bytes(4*16))
  q.write_buffer(stats,1643*16,np.float32([a.b.combo.finish if a.b.combo else 0]))
  starts=[a.parts[prefix+'surround'][0] for prefix in a.prefixes]
  q.write_buffer(stats,1645*16,np.float32(starts))
  q.write_buffer(stats,1650*16,np.float32([*self.driveOffsets,*([0]*(3-self.driveCount)),a.sections[0]['cone'].t if a.b.film_flag else 0.]))
  q.write_buffer(stats,1644*16,np.float32([a.b.xmax*.001,a.b.xmax*.001 if self.driveCount>1 else a.b.pr.xmax,a.b.pr.xmax,0]))
  q.write_buffer(stats,575064*16,np.array([len(self.wood),self.tiles,len(self.steel),0],'f'))
  q.write_buffer(stats,576000*16,self.wood)
  q.write_buffer(stats,616000*16,self.steel)
  q.write_buffer(stats,635000*16,self.rim_features)
  fast=np.zeros((64,4),'f')
  for n,((head,nut),(_,_,seat,d)) in enumerate(zip(a.mounts,a.boltSeats,strict=True)):
   key=a.damage[head,nut]
   fast[n*2]=head,nut,seat,key
   fast[n*2+1]=a.pairs[head,nut][1],d,a.damage[tuple(sorted((seat,nut)))],0.
  q.write_buffer(stats,575000*16,fast)
  section=np.zeros((144,3,4),'f')
  for unit,prefix in enumerate(a.prefixes):
   outer,rim=np.array(a.parts[prefix+'rim']).reshape(2,48)
   foot,back=np.array(a.parts[prefix+'flange']).reshape(2,48)
   for h,ids in enumerate(zip(outer,rim,foot,back)):
    slot=section[unit*48+h]
    slot[0]=ids
    slot[1]=[a.damage[ids[i],ids[j]] for i,j in ((0,2),(1,3),(0,3),(1,2))]
    slot[2,0]=a.sections[unit]['basket'].EA
  q.write_buffer(stats,575065*16,section)
  if self.b.family=='horn':
   import waveguide
   _,area,dx=waveguide.horn()
   table=np.zeros((24,4),'f')
   table[:,0]=rho*c*c/(48000*dx*.5*(area[1:]+area[:-1]))
   table[:,1]=area[1:]/(48000*rho*dx)
   table[:,2]=1/(1+70*self.b.damping/48000)
   table[-1,2]=1/(1+(70*self.b.damping+c/dx)/48000)
   q.write_buffer(stats,1400*16,table)
  if self.b.special:
   import waveguide
   dist,path,radius=waveguide.scroll(65)
   line=np.column_stack([np.zeros(65),path[:,1],-path[:,0],radius-waveguide.wall])
   q.write_buffer(stats,3400*16,(.5*(line[:-1]+line[1:])).astype('f'))
   cells,inert,loss=waveguide.line()
   table=np.zeros((64,4),'f')
   table[:,0]=rho*c*c/48000/cells
   table[:-1,1]=1/(48000*rho*inert)
   table[:-1,2]=1/(1+loss*self.b.damping/48000)
   q.write_buffer(stats,1400*16,table)
  if self.b.layout:
   import chambers
   network=chambers.table(self.b)
   network[3,0]=a.p[a.parts['cabinet'],2].max()
   q.write_buffer(stats,1400*16,network)
  if self.b.multiway or self.b.pair:
   for j,(head,coil,pole,edge,center) in enumerate(a.heads):
    q.write_buffer(stats,(1385+j)*16,np.array([*a.headAxes[j],0.],'f'))
    full=len(coil)>24
    keys=[] if full else [a.damage[tuple(sorted((i,coil[h-1])))] for h,i in enumerate(coil)]
    cfg=np.array([[coil[0],pole[0],edge[0],center],[head.re,head.le,head.bl,head.diameter],[head.length,head.body,0.,0.]],'f')
    copper=a.mass[coil].sum();mass=a.mass[edge[0]:center+1].sum()+copper;omega=math.tau*head.fs
    if full:mass=a.movingMass
    q.write_buffer(stats,(1382+j)*16,np.array([mass,mass*omega**2,mass*omega/head.qm,copper*385],'f'))
    q.write_buffer(stats,(1350+j*3)*16,cfg)
    if keys:q.write_buffer(stats,(1360+j*6)*16,np.asarray(keys,'f'))
  if len(self.masks):q.write_buffer(stats,468000*16,self.masks)
  # Include the deepest face of the actual motor, even on long throw tubes.
  h=max(self.b.outer*.001/43.,-float(np.min(a.p[a.parts['motor'],2]))/29.)
  # Keep the mouth and the woofer in the same simulation volume.
  if a.b.area:
   mouth=np.array([a.micMouth]) if a.b.printed else a.p[a.parts['duct'][:48]]
   h=max(h,(a.cy-mouth[:,1].min())/25.,abs(mouth[:,0]).max()/25.)
  q.write_buffer(stats,1326*16,np.array([-28*h,a.cy-28*h,-30*h,h],'f'))
  q.write_buffer(stats,1328*16,np.array([a.cy,a.wall,a.b.outer*.0005,a.b.cone],"f"))
  units=np.zeros((4,4),'f')
  for j,prefix in enumerate(a.prefixes):
   units[j]=*a.centers[j],a.parts[prefix+'rim'][0]
   units[3,j]=a.b.bolts if prefix in a.drives else a.b.pr.bolts
  q.write_buffer(stats,1330*16,units)
  q.write_buffer(stats,1565*16,np.array([1/a.flow_unit],'f'))
  q.write_buffer(stats,1566*16,np.asarray(a.baffleSamples,'f'))
  if self.b.printed:
   axes=[]
   for ids,axis in a.printAxes:
    if axes and np.allclose(axes[-1][:3],axis):axes.pop()
    axes.append([*axis,ids[-1]])
   if len(axes)>32:raise ValueError('More than 32 distinct print ranges')
   info=[[self.b.layer*.001,len(axes),self.b.ambient,self.b.moisture],*axes]
   q.write_buffer(stats,1567*16,np.array(info,'f'))
  q.write_buffer(stats,1334*16,np.ones(4,'f'))
  for j,(spans,rows,patches) in enumerate(a.fabrics):
   q.write_buffer(stats,(4920+j*5)*16,np.r_[np.float32(spans),rows])
   q.write_buffer(stats,(510000+j*2592)*16,patches)
  # Condensed end-to-end warp yarns. Every span along a sector must
  # survive for the web to transmit tensile load across the folds.
  for j,web in enumerate(a.webs):
   unit=next(i for i,prefix in enumerate(a.prefixes) if web[1][0] in a.parts.get(prefix+'spider',()))
   section=a.sections[unit]['spider']
   radius=(a.b.pr.outer if unit>=self.driveCount else a.b.outer)*.0005
   width=math.tau*.39*radius/48
   travel=a.b.pr.xmax if unit>=self.driveCount else a.b.xmax*.001
   q.write_buffer(stats,(1710+j)*16,np.array([web[0][0],web[-1][0],width*section.EA,travel],'f'))
  for j,(lip,rim,paths) in enumerate(a.rollers):
   pr=a.b.pr
   if j>=self.driveCount:
    k=(.13 if pr.spider else .91)/pr.cms/48
    d=(.28 if pr.spider else .94)*pr.rms/48
   else:
    # Low-order flexure omitted by a membrane lattice. Part of the
    # compliance stays in the explicit radial and diagonal skin links.
    k=(.16 if a.webs else .91)/a.cms/48
    d=(.21 if a.webs else .94)*a.rms/48
   q.write_buffer(stats,(1700+j)*16,np.array([lip,rim,k,d],'f'))
   q.write_buffer(stats,(1800+j*432)*16,paths)
   # The local seat frame needs both flange diagonals. A torn-off
   # neighbour must not receive the roll's leverage through empty space.
   supports=[[a.damage[rim-48+(h+offset)%48,rim+h] for offset in (-1,1)] for h in range(48)]
   q.write_buffer(stats,(3100+j*24)*16,np.array(supports,'f'))
  order=a.parts['lead'][:48][::-1]+a.parts['winding']+a.parts['lead'][48:]
  lines=np.asarray([(i,j,a.damage[tuple(sorted((i,j)))],np.linalg.norm(a.p[j]-a.p[i])) for i,j in zip(order,order[1:])],"f")
  q.write_buffer(stats,3650*16,lines)
  q.write_buffer(stats,5000*16,self.turnBonds)
  import sections
  pulp=[sec['cap'].stock in (sections.CAP,sections.PAPER) for sec in a.sections]
  q.write_buffer(stats,1619*16,np.float32((pulp+[False]*4)[:4]))
  q.write_buffer(stats,1600*16,np.array([[sec[k].constants() for k in ("cone","cap","former","basket","spider","surround")] for sec in a.sections],"f"))
  q.write_buffer(stats,1620*16,np.array([a.copperArea,a.braidArea,a.strandArea,a.coilR],"f"))
  # Use the built pole, winding, and former clearance. Two parallel air
  # paths connect the dust-cap cavity to the cabinet interior.
  pole=a.p[np.asarray(a.parts['motor']).reshape(-1,48)]
  radius=lambda row:.5*np.linalg.norm(pole[row,0]-pole[row,24])
  bore=radius(10)
  length=np.linalg.norm(pole[10,0]-pole[11,0])
  r=.5*np.linalg.norm(a.p[a.tube[0,0]]-a.p[a.tube[0,24]])
  gap=max(.000025,r-radius(9)-.5*a.sections[0]['former'].t)
  cap=a.parts['cap']
  area=math.pi*r*r
  depth=np.average(a.p[cap,2],weights=a.nodes[cap,4])-pole[10,:,2].mean()
  chamber=area*max(.1*r,depth)
  q.write_buffer(stats,1625*16,np.array([[bore,length,gap,r],[chamber,area/a.nodes[cap,4].sum(),cap[0],area]],'f'))
  braid=np.asarray(a.parts['lead']).reshape(2,48)
  lugs=np.asarray([(i,j,a.damage[min(i,j),max(i,j)],np.linalg.norm(a.p[i]-a.p[j])) for i,j in a.wireEdges if i in (braid[0,-1],braid[1,-1]) and j in a.parts['terminal']],"f")
  assert lugs.shape==(2,4)
  q.write_buffer(stats,1623*16,lugs)
  # Each series path, turn bond and lug has independent cuts and strain.
  for drive,offset in enumerate(self.driveOffsets[1:]):
   base=828000+drive*4000
   for slot,table in ((base,lines),(base+1250,lugs)):
    other=table.copy()
    other[:,:2]+=offset
    other[:,2]=[a.damage[tuple(sorted(row))] for row in other[:,:2].astype(int)]
    q.write_buffer(stats,slot*16,other)
   turns=self.turnBonds.copy()
   turns[:,0]=[a.damage[i+offset,i+offset+48] for i in a.parts['winding'][:-48]]
   q.write_buffer(stats,(base+1260)*16,turns)
  # Both directions use one resistance integral along the electrical path.
  spans=np.linalg.norm(np.diff(a.p[braid],axis=1),axis=2)
  lengths=.5*(np.c_[spans[:,0],spans]+np.c_[spans,spans[:,-1]])
  R=1.724e-8*lengths/a.braidArea
  R[:,:12]*=a.braidArea/a.strandArea
  series=np.r_[R[0,::-1],np.zeros(len(a.parts['winding'])),R[1]]
  q.write_buffer(stats,12750*16,np.column_stack((np.r_[series,0],np.r_[0,np.cumsum(series)],np.zeros((len(series)+1,2)))).astype('f'))
  q.write_buffer(stats,560000*16,np.stack(self.sheets))
  for j,prefix in enumerate(a.prefixes):
   cap=a.parts[prefix+'cap']
   keys=np.zeros((48,4),'f')
   keys[:,0]=[a.damage[i,cap[-1]] for i in cap[-49:-1]]
   q.write_buffer(stats,(571000+48*j)*16,keys)
   if j>=self.driveCount and a.b.pr.metal:
    weights=a.parts[prefix+'weight']
    backing=[]
    for pos,i in enumerate(cap):
     ring=pos//48
     k=weights[(ring//3)*48+pos%48] if pos<384 else weights[-1]
     flag=a.damage[min(i,k),max(i,k)]
     span=np.linalg.norm(a.p[i]-a.p[k])
     # Equivalent compressive stiffness across the developed bond area.
     area=a.mass[i]/a.sections[j]['cap'].areal
     backing.append((k,flag,span,area*2.e8/span))
    q.write_buffer(stats,(574000+385*(j-1))*16,np.array(backing,'f'))
  if 'carrier' in a.parts:
   backing=[]
   for prefix in a.drives:
    for h,j in enumerate(a.parts[prefix+'carrier']):
     i=a.parts[prefix+'cone'][96*(1+h//48)+h%48]
     backing.append([j,a.damage[i,j],a.damage[i-48,j],0])
   q.write_buffer(stats,575500*16,np.array(backing,'f'))
  q.write_buffer(stats,390000*16,np.r_[np.uint32(len(a.subids)),a.subids])
  if a.fractureMeta:q.write_buffer(stats,380000*16,np.asarray(a.fractureMeta,'u4'))
  q.write_buffer(grid,740000*4,a.opposing)
  q.write_buffer(stats,25*16,np.array([a.b.grain,a.b.wall*.001,a.b.panel,4. if a.b.layout else {'opposed':2.,'pa':3.,'horn':1.}.get(a.b.family,float(a.b.trim or a.b.special))],'f'))
  cone=a.parts['cone']
  q.write_buffer(stats,1324*16+12,np.float32([a.metalGauge]))
  q.write_buffer(stats,18*16,np.array([cone[0],a.p[cone[0],0],a.p[cone[-48],0],a.glassGauge],'f'))
  rt.fumes.configure(a);rt.fumes.faceCount=self.smokeFaces
  if self.live:self.init_live()
 def init_live(self):
  a=self.mesh;b=a.b;pr=b.pr
  config=np.zeros((8,4),'f');config[:,0]=a.sd,a.movingMass,1/a.cms,a.rms,b.xmax*.001,a.mass[a.parts['winding']].sum()*385,.62,math.tau*min(2600.,100000/b.outer)
  for j in (1,2):config[:,j]=pr.sd if j<=b.pr_count else 0,pr.mass+b.ballast*.001,1/pr.cms,pr.rms,pr.xmax,0,.57,math.tau*min(2600.,100000/pr.outer)
  q.write_buffer(stats,3350*16,config)
  weights=np.zeros((a.count,4),'f')
  for j,prefix in enumerate(a.prefixes):
   def field(key,x,y=0.):
    ids=a.parts.get(prefix+key,[])
    if ids:weights[ids,0]=x;weights[ids,1]=y;weights[ids,2]=j
   for key in ('winding','former','weight','cap'):field(key,1.)
   r=np.repeat(np.linspace(0,1,9),48)
   field('cone',1.-r,r)
   rows=len(a.parts[prefix+'surround'])//96+1
   field('surround',0.,np.repeat(1.-np.arange(1,rows)/rows,96))
   spans=5 if not j and b.long_stroke else 10
   field('spider',np.tile(np.repeat(1.-np.arange(1,spans)/spans,48),2 if spans==5 else 1))
   field('lead',np.tile(np.minimum(1.,np.arange(48,0,-1)/37),2))
  q.write_buffer(stats,17000*16,weights)
 @property
 def batch(self):
  a=self.mesh;blocks=(a.count+127)//128
  m=self.projectile
  points=(len(m.xyz)+127)//128 if m else 0
  springs=(len(m.bonds)+127)//128 if m else 0
  contact=(max(len(m.xyz),768,len(m.faces)-m.target)+127)//128 if m else 0
  counts=[(a.count+15)//16,blocks,1,(16*self.contactCount+127)//128,(a.count+15)//16,(self.tiles+7)//8,len(self.steel),points,springs,(self.patchCount+127)//128 if m or params[5,0]>=0 else 0,contact,points,(a.count+31)//32,min(128,blocks+6),6*self.driveCount,(len(a.bias)+len(a.hoops)+len(a.bands)+len(a.axial)+127)//128,*([48*self.driveCount]*3),len(a.bands)//16,len(a.hoops)//48,len(a.webs)+self.driveCount,self.driveCount,len(a.prefixes),len(self.sheets), (self.sheetCount+15)//16,*([(len(a.subids)+7)//8]*5),(self.tiles+7)//8,len(self.rim_features),*([(len(self.rim_features)+127)//128]*3),blocks if m else 0,(m.shot+127)//128 if m else 0,128,self.driveCount]
  return [(p,c) for p,c in zip(self.pipes,counts,strict=True) if c]
 def run(self,steps,offset=0,*,precision=False,direct=False):
  if offset<0 or offset>self.tick:raise ValueError("Invalid frame offset")
  if params[44,1] and steps+offset>96:raise ValueError("Record in blocks of at most 96 frames")
  if params[14,2] and steps+offset>len(pcm):raise ValueError("PCM batch exceeds available samples")
  if self.live and (steps>len(pcm) or params[44,1]):raise ValueError('Use Full for recordings, Live runs up to 2048 ticks per call')
  stride=1 if self.live or precision else profiles[self.profile][1]
  # Full uses negative divisors. Live uses this lane for its PCM block length.
  params[44,3]=steps if self.live else (-stride if stride>1 else 0)
  params[41,3]=self.tick-offset
  if self.amp is not None:
   disabled=self.bypass or direct
   q.write_buffer(stats,1640*16,bytes(32) if disabled else self.amp)
  q.write_buffer(un,0,params)
  if params[14,2]:q.write_buffer(un,params.nbytes,pcm)
  batch=[(self.axial[0],1),(self.axial[1],(self.mesh.count+127)//128)] if self.live else self.batch
  repeats=1 if self.live else int(steps)
  # A command buffer records dispatches only. The live uniforms, input,
  # damage and state are read when submitted. Never advance speculatively.
  phase=self.tick%stride
  key=(repeats,tuple(batch),stride,phase)
  ready=self.pendingPass;self.pendingPass=None
  commands=ready if ready is not None and key==self.lastPass else self.encode(batch,repeats,stride,phase)
  q.submit([commands]);self.tick+=steps
  # Overlap CPU recording with this GPU batch during sustained playback.
  # A different tool, mode or batch length discards the unused commands.
  if not self.live and repeats>=8 and key==self.lastPass:
   self.pendingPass=self.encode(batch,repeats,stride,self.tick%stride)
  self.lastPass=(repeats,tuple(batch),stride,self.tick%stride)
  self.telemetry.map_sync(wgpu.MapMode.READ)
  try:
   data=self.telemetry.read_mapped(copy=True)
   if self.tracker:
    self.tracker.update(np.frombuffer(data,'f',offset=stat.nbytes,count=self.tracker.buffer.size//4).reshape(-1,4)[:,:3])
    bursts=int(np.frombuffer(data,'u4',offset=len(data)-4)[0])
    if bursts>self.tracker.bursts:self.tracker.glow_until=self.tick+10500
    self.tracker.bursts=bursts
   return np.frombuffer(data,'f',count=stat.size).reshape(stat.shape)
  finally:self.telemetry.unmap()
 def encode(self,batch,repeats,stride=1,phase=0):
  e=dev.create_command_encoder();cp=e.begin_compute_pass();cp.set_bind_group(0,self.bind)
  inner=batch
  if stride>1:
   # Gap, swept wire, probe, chip and structural passes still run every tick.
   outer={self.pipes[names.index(n)] for n in ('panelBounds','metalPanel')}
   collide=self.pipes[names.index('collide')]
   inner=[(self.idle,max(6,(self.mesh.count+127)//128)) if p is collide else (p,k)
          for p,k in batch if p not in outer]
  for i in range(repeats):
   for pipe,k in (inner if (i+phase)%stride else batch):
    cp.set_pipeline(pipe);cp.dispatch_workgroups(k)
  cp.end()
  e.copy_buffer_to_buffer(stats,0,self.telemetry,0,stat.nbytes)
  if self.tracker:
   self.tracker.encode(e,self.telemetry,stat.nbytes)
   e.copy_buffer_to_buffer(grid,30061*4,self.telemetry,stat.nbytes+self.tracker.buffer.size,8)
  return e.finish()
if __name__=='__main__':
 from designs import library
 for ix in [0,1,2,39,3,38]:
  m=Model(library[ix]);m.attach(m.b.tuning or m.b.fs,2.83)
  print(ix,m.mesh.count,flush=True)
  for _ in range(4):
   v=m.run(192)
   print(v[0,:12],v[73,2:4],flush=True)

