"""Transient Eulerian smoke volume. Stores extinction, heat and flame in the stats buffer tail."""
from engine import *
def smoke_detail():
 # Periodic, divergence-free detail field. Generate once on the CPU and
 # keep it resident. No per-frame readback, and no added solver forces.
 size=64
 rng=np.random.default_rng(1429)
 def octave(n):
  a=rng.normal(size=(n,n,n,3)).astype('f')
  x=np.arange(size,dtype='f')*(n/size)
  i=x.astype(int);w=(x-i).astype('f');w=w*w*(3-2*w)
  for axis in range(3):
   shape=[1]*4;shape[axis]=size
   t=w.reshape(shape)
   a=np.take(a,i,axis)*(1-t)+np.take(a,(i+1)%n,axis)*t
  def diff(i,j):
   v=a[...,i];return np.roll(v,-1,2-j)-np.roll(v,1,2-j)
  curl=np.stack([diff(2,1)-diff(1,2),diff(0,2)-diff(2,0),diff(1,0)-diff(0,1)],axis=-1)
  return curl/curl.std()
 v=octave(5)+.57*octave(11)+.28*octave(21)
 data=np.zeros((size,size,size,4),'u1')
 data[...,:3]=np.clip(127.5+42*v,0,255)
 tex=dev.create_texture(size=(size,)*3,dimension='3d',format='rgba8unorm',usage=wgpu.TextureUsage.TEXTURE_BINDING|wgpu.TextureUsage.COPY_DST)
 q.write_texture(dict(texture=tex),data,dict(bytes_per_row=size*4,rows_per_image=size),(size,)*3)
 return tex.create_view()
class Fumes:
 def __init__(self,faces):
  self.time=None;self.active=False;self.faceCount=0
  count=56*72*48
  self.inputs=buf(bytes(count*32))
  self.air=buf(bytes(count*32))
  self.dt=buf(bytes(48),U.UNIFORM)
  self.size=count*16
  fields=[self.dt,state,faces,cuts,self.inputs,self.air,buf(bytes(count*32)),buf(bytes(count*16)),stats]
  self.group,self.pipes=kernels('smoke.wgsl',list(zip(['uniform']+['read-only-storage']*3+['storage']*5,fields)),['inject','transport','divergence','evenStep','oddStep','projectFlow'])
  self.detail=smoke_detail()
  self.port=(0.,)*6;self.tick=0.
  usage=wgpu.TextureUsage.STORAGE_BINDING|wgpu.TextureUsage.TEXTURE_BINDING
  self.views=[dev.create_texture(size=(56,72,48),dimension='3d',format='rgba16float',usage=usage).create_view() for _ in range(2)]
  self.packPipe=dev.create_compute_pipeline(layout='auto',compute=dict(module=dev.create_shader_module(code=source('volume.wgsl')),entry_point='pack'))
  self.bounds=buf(bytes(32))
  self.packBind=dev.create_bind_group(layout=self.packPipe.get_bind_group_layout(0),entries=[dict(binding=0,resource=dict(buffer=self.air))]+[dict(binding=i,resource=v) for i,v in enumerate(self.views,1)]+[dict(binding=3,resource=dict(buffer=self.bounds))])
 def configure(self,a):
  self.time=None;self.tick=0.;self.port=(0.,)*6
  b=a.b
  if b.area and not b.printed:
   ids=a.parts['duct'];ring=len(ids)//9
   self.port=(ids[0],ring,b.w*.0005,(b.gap if b.kind==2 else b.w)*.0005,b.kind,b.area)
 def pack(self,enc):
  enc.clear_buffer(self.bounds)
  cp=enc.begin_compute_pass();cp.set_pipeline(self.packPipe);cp.set_bind_group(0,self.packBind);cp.dispatch_workgroups(14,18,12);cp.end()
  enc.copy_buffer_to_buffer(self.bounds,0,stats,1321*16,32)
 def step(self,enc,aa,inspect=False):
  now=float(aa[71,2])
  advance=now-(self.time or 0.)
  if self.time is None or advance<0 or now==0:
   enc.clear_buffer(self.air);enc.clear_buffer(stats,40960*16,self.size)
   self.active=False
   if advance<0:advance=.008
  elapsed=max(0.,float(aa[0,15])-self.tick)/48000
  self.tick=float(aa[0,15]);self.time=now
  if aa[2,7]>135 or aa[71,1]>0:self.active=True
  enabled=self.active or inspect
  q.write_buffer(stats,1323*16+8,np.array([self.faceCount,enabled],dtype="f"))
  if advance<=0 or not enabled:return
  duration=min(.08,advance)
  steps=min(6,max(1,int(np.ceil(duration/.007))))
  buoyancy=-params[3,:3]/9.81
  first,count,w,h,kind,area=self.port
  speed=aa[0,5]/area if area else 0.
  q.write_buffer(self.dt,0,np.array([duration/steps,*buoyancy,first,count,w,h,kind,speed,min(1.,elapsed/duration),0.],'f'))
  enc.clear_buffer(self.inputs)
  cp=enc.begin_compute_pass();cp.set_bind_group(0,self.group)
  cp.set_pipeline(self.pipes[0]);cp.dispatch_workgroups((max(n,self.faceCount)+63)//64)
  for _ in range(steps):
   for k in [1,2]+[3,4]*5+[5]:
    cp.set_pipeline(self.pipes[k]);cp.dispatch_workgroups(14,18,12)
  cp.end()
  self.pack(enc)
