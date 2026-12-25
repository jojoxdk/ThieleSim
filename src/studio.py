"""Vulkan visibility buffer, shadow map and motion-aware studio pass."""
import numpy as np
from engine import dev,q,buf,U,wgpu,source,layout,kernels
class Viewport:
 """Per-camera targets. Mesh, debris, smoke, and shader pipelines are shared."""
 def __init__(self,items,order,extra,sampler,fumes,w,h,shadowSize):
  import fibers
  view,state,faces,stats,normal,frame,adjacent,cuts=[b for t,b in items]
  self.view=view
  self.frame=frame
  self.lens=buf(bytes(160),U.UNIFORM)
  self.w=w;self.h=h;self.shadowSize=shadowSize
  def target(w,h,fmt,read=True):
   usage=wgpu.TextureUsage.RENDER_ATTACHMENT
   if read:usage|=wgpu.TextureUsage.TEXTURE_BINDING
   return dev.create_texture(size=(w,h,1),format=fmt,usage=usage).create_view()
  self.vis=target(w,h,'rgba32float')
  self.opaque=target(w,h,'rgba32float')
  self.depth=target(w,h,'depth32float',False)
  self.shadow=target(shadowSize,shadowSize,'depth32float')
  self.fill=target(shadowSize//2,shadowSize//2,'depth32float')
  self.fillLens=buf(bytes(160),U.UNIFORM)
  bindings=list(zip(['uniform']+['read-only-storage']*5+['uniform','read-only-storage'],[view,state,faces,stats,normal,cuts,self.lens,order]))
  self.geomLayout,self.geomGroup=fibers.layout(bindings,3)
  bindings[6]=('uniform',self.fillLens)
  _,self.fillGroup=fibers.layout(bindings,3)
  self.rawLayout,self.inputs=fibers.surface_layout(items)
  self.aux=dev.create_bind_group(layout=extra,entries=[
    dict(binding=8,resource=self.fill),dict(binding=9,resource=dict(buffer=self.fillLens)),
    dict(binding=0,resource=dict(buffer=self.lens)),dict(binding=1,resource=self.vis),
    dict(binding=2,resource=self.shadow),dict(binding=3,resource=sampler),dict(binding=4,resource=self.opaque)]+[dict(binding=i,resource=v) for i,v in enumerate(fumes.views+[fumes.detail],5)])

class Studio:
 impact=None
 force_simple=False
 @property
 def simple(self):return self.force_simple or self._simple
 @simple.setter
 def simple(self,value):self._simple=value
 def __init__(self,items,code,ordered,history,fumes):
  view,state,faces,stats,normal,frame,adjacent,cuts=[b for t,b in items]
  self.count=0
  self.impactBind,self.impactPass=kernels('impact_normals.wgsl',[('storage',stats)],['smoothImpact'])
  # Triangle ordering followed by at most three remnant records per face.
  self.order=order=buf(bytes((len(ordered)*37+1+2*16384)*4))
  self.scrapArgs=buf(np.array([0,1,1048576,0,0,1,67108864,0],'u4'),U.STORAGE|U.INDIRECT)
  self.scrapBind,self.scrapPass=kernels('remnants.wgsl',list(zip(['read-only-storage']*5+['storage']*2+['read-only-storage'],[state,faces,normal,cuts,adjacent,order,self.scrapArgs,stats])),['reclaim'])
  self.sampler=dev.create_sampler(compare='less-equal',mag_filter='linear',min_filter='linear')
  extra=dev.create_bind_group_layout(entries=[
    dict(binding=8,visibility=4,texture=dict(sample_type='depth')),
    dict(binding=9,visibility=4,buffer=dict(type='uniform')),
    dict(binding=0,visibility=4,buffer=dict(type='uniform')),
    dict(binding=1,visibility=4,texture=dict(sample_type='unfilterable-float')),
    dict(binding=2,visibility=4,texture=dict(sample_type='depth')),
    dict(binding=3,visibility=4,sampler=dict(type='comparison')),
    dict(binding=4,visibility=4,texture=dict(sample_type='unfilterable-float'))]+[dict(binding=i,visibility=4,texture=dict(view_dimension='3d',sample_type='float')) for i in (5,6,7)])
  self.main=Viewport(items,order,extra,self.sampler,fumes,2048,1280,2048)
  self.simple=False
  self.rear=None
  def inset():
   small=items.copy()
   small[0]=('uniform',buf(bytes(view.size),U.UNIFORM))
   small[5]=('storage',buf(bytes(512*288*32)))
   return Viewport(small,order,extra,self.sampler,fumes,512,288,512)
  self.make_inset=inset
  geomLayout=self.main.geomLayout
  rawLayout=self.main.rawLayout
  geom=dev.create_shader_module(code=source('lens.wgsl')+source('geometry.wgsl')+'\nfn smoothRest(i:u32)->vec3f{return vn[32768u+i].xyz;}\n'+source('vertices.wgsl'))
  def pipe(shadow,opaque=False):
   return dev.create_render_pipeline(layout=geomLayout,
     vertex=dict(module=geom,entry_point='light_vs' if shadow else ('opaque_vs' if opaque else 'main_vs')),
     primitive=dict(topology='triangle-list',cull_mode='none'),
     depth_stencil=dict(format='depth32float',depth_write_enabled=True,depth_compare='less' if shadow else 'greater'),
     fragment=dict(module=geom,entry_point='light_fs' if shadow else 'vis_fs',targets=[] if shadow else [dict(format='rgba32float')]))
  self.visibility=pipe(False);self.sun=pipe(True);self.under=pipe(False,True)

  shading=dev.create_shader_module(code=code+source('lens.wgsl')+source('studio.wgsl').replace('// @atmosphere',source('atmosphere.wgsl')))
  self.lighting=dev.create_compute_pipeline(layout=dev.create_pipeline_layout(bind_group_layouts=[rawLayout,extra]),compute=dict(module=shading,entry_point='studio'))
  self.last=None;self.index=0;self.shadowKey=None
  self.prevJitter=np.zeros(2);self.jitter=np.zeros(2)
  self.key=np.array([-.72,.94,.62])
  self.dial=1.
  self.state=state
  self.prev=buf(bytes(state.size))
  self.accum=0
  self.slot=-1
  module=dev.create_shader_module(code=source('lens.wgsl')+source('temporal.wgsl'))
  kinds=['uniform']*2+['read-only-storage']*2+['storage']+['read-only-storage']*3
  self.halo=buf(bytes(512*320*4))
  layoutAA=dev.create_bind_group_layout(entries=[dict(binding=i,visibility=4,buffer=dict(type=t)) for i,t in enumerate(kinds)]+[dict(binding=8,visibility=4,texture=dict(sample_type='unfilterable-float')),dict(binding=9,visibility=4,buffer=dict(type='storage'))])
  self.resolve=dev.create_compute_pipeline(layout=dev.create_pipeline_layout(bind_group_layouts=[layoutAA]),compute=dict(module=module,entry_point='resolve'))
  self.halation=dev.create_compute_pipeline(layout=dev.create_pipeline_layout(bind_group_layouts=[layoutAA]),compute=dict(module=module,entry_point='halation'))
  self.aa=[]
  for slot in range(2):
   buffers=[view,self.main.lens,frame,history[1-slot],history[slot],self.prev,state,faces]
   self.aa.append(dev.create_bind_group(layout=layoutAA,entries=[dict(binding=i,resource=dict(buffer=b)) for i,b in enumerate(buffers)]+[dict(binding=8,resource=self.main.vis),dict(binding=9,resource=dict(buffer=self.halo))]))

 def raster(self,enc,port,shadow,w,h,opaque=False,fill=False):
  attachments=[] if shadow else [dict(view=port.opaque if opaque else port.vis,load_op='clear',clear_value=(0,0,0,0),store_op='store')]
  depth=dict(view=port.fill if fill else port.shadow if shadow else port.depth,depth_clear_value=1. if shadow else 0.,depth_load_op='clear',depth_store_op='store' if shadow else 'discard')
  rp=enc.begin_render_pass(color_attachments=attachments,depth_stencil_attachment=depth)
  rp.set_viewport(0,0,w,h,0,1);rp.set_scissor_rect(0,0,w,h)
  rp.set_pipeline(self.sun if shadow else (self.under if opaque else self.visibility))
  rp.set_bind_group(0,port.fillGroup if fill else port.geomGroup);rp.draw(self.count);rp.draw_indirect(self.scrapArgs,0);rp.draw_indirect(self.scrapArgs,16)
  if self.impact is not None:rp.draw(self.impact.vertices,1,100000000,0)
  rp.end()
 def light(self,enc,port,w,h,cfg,shadow,lens):
  if self.impact is not None:
   cp=enc.begin_compute_pass();cp.set_pipeline(self.impactPass[0])
   cp.set_bind_group(0,self.impactBind)
   cp.dispatch_workgroups((len(self.impact.ranges)+63)//64);cp.end()
  if shadow and cfg[7,3]>=0 and not self.simple:
   self.raster(enc,port,True,port.shadowSize,port.shadowSize)
   # The second panel has its own depth and shares the key's framing.
   fill=lens.copy()
   direction=np.array([.91,.44,.47]) if lens[6,0]<0 else np.array([-.85,.38,.62])
   z=direction/np.linalg.norm(direction)
   x=np.cross([0,1,0],z);x/=np.linalg.norm(x)
   fill[4:7,:3]=[x,np.cross(z,x),z]
   q.write_buffer(port.fillLens,0,fill)
   self.raster(enc,port,True,port.shadowSize//2,port.shadowSize//2,fill=True)
  if (cfg[4,0]==2 or cfg[4,0]>=4) and cfg[4,2]==0:self.raster(enc,port,False,w,h,True)
  self.raster(enc,port,False,w,h)
  cp=enc.begin_compute_pass();cp.set_pipeline(self.lighting)
  cp.set_bind_group(0,port.inputs);cp.set_bind_group(1,port.aux)
  cp.dispatch_workgroups((w+7)//8,(h+7)//8);cp.end()
 @staticmethod
 def axes(style):
  z=np.array([[-.72,.94,.62],[.79,.55,.38],[-.86,.41,.23]][max(0,style)])
  z/=np.linalg.norm(z)
  x=np.cross([0,1,0],z);x/=np.linalg.norm(x)
  return x,np.cross(z,x),z
 def inset(self,enc,cfg):
  # The inset is spatially downsampled, with no temporal history or
  # second physics tick. Keep the main shadow and picking buffers intact.
  port=self.rear
  lens=self.lightData.copy()
  lens[:4]=cfg[:4];lens[8:]=0.;lens[9,0]=self.dial
  lens[4:7,:3]=self.axes(int(cfg[7,3]))
  reach=cfg[7,1]
  lens[4:7,3]=1/np.array([reach,reach,reach*3])
  lens[7,:3]=cfg[12,1:4]
  q.write_buffer(port.view,0,cfg)
  q.write_buffer(port.lens,0,lens)
  self.light(enc,port,port.w,port.h,cfg,True,lens)
 def shade(self,enc,cfg,refit,slot):
  if refit or self.last is None:
   enc.clear_buffer(self.scrapArgs,0,4);enc.clear_buffer(self.scrapArgs,16,4)
   cp=enc.begin_compute_pass();cp.set_bind_group(0,self.scrapBind)
   cp.set_pipeline(self.scrapPass[0]);cp.dispatch_workgroups(512);cp.end()
  w,h=int(cfg[0,3]),int(cfg[1,3])
  prev=cfg if self.last is None else self.last
  axes=self.axes(int(cfg[7,3]))
  self.key=axes[2]
  data=np.zeros((10,4),'f')
  data[:4]=prev[:4];data[4:7,:3]=axes;data[4:7,3]=1/.221,1/.221,1/.64
  data[7,:3]=[0,0,-.038]
  if cfg[4,1]>=8:
   reach=cfg[7,1];data[4:7,3]=1/np.array([reach,reach,reach*3]);data[7,:3]=[0,0,-cfg[7,1]*.45]
  if np.any(cfg[12,1:4]):data[7,:3]=cfg[12,1:4]
  valid=(self.last is not None and self.slot!=slot and cfg[6,0]>2.5 and cfg[4,2]==0 and cfg[12,0]==0 and prev[12,0]==0 and cfg[3,3]*prev[3,3]>0 and
    np.array_equal(cfg[4:6],prev[4:6]) and cfg[6,0]==prev[6,0] and np.array_equal(cfg[7],prev[7]) and
    np.linalg.norm(prev[0,:3]-cfg[0,:3])<.08 and np.dot(cfg[3,:3],prev[3,:3])>.96)
  self.accum=min(self.accum+1,32) if valid else 0
  self.slot=slot
  self.jitter=((.5+(self.index%64)*np.array([.754877666,.569840291]))%1-.5) if valid else np.zeros(2)
  data[9,2:]=valid,self.accum/(self.accum+1)
  data[8]=[*self.jitter,*self.prevJitter];data[9,0]=self.dial;data[9,1]=self.index%64
  data[7,3]=self.simple
  self.lightData=data
  q.write_buffer(self.main.lens,0,data)
  shadowKey=(self.simple,cfg[7,3],tuple(self.key),*cfg[8],*data[7,:3],*cfg[4,:2],*cfg[7,:2])
  self.light(enc,self.main,w,h,cfg,refit or shadowKey!=self.shadowKey,data)
  self.shadowKey=shadowKey
  self.last=cfg.copy();self.index+=1;self.prevJitter=self.jitter


  tw,th=cfg[5,:2]
  factor=min(1.,2048/tw,1280/th)
  if cfg[6,2]>.5:
   enc.clear_buffer(self.halo)
   cp=enc.begin_compute_pass();cp.set_pipeline(self.halation);cp.set_bind_group(0,self.aa[slot])
   cp.dispatch_workgroups((w+7)//8,(h+7)//8);cp.end()
  cp=enc.begin_compute_pass();cp.set_pipeline(self.resolve);cp.set_bind_group(0,self.aa[slot])
  cp.dispatch_workgroups((int(np.ceil(tw*factor))+7)//8,(int(np.ceil(th*factor))+7)//8);cp.end()
  enc.copy_buffer_to_buffer(self.state,0,self.prev,0,self.state.size)
