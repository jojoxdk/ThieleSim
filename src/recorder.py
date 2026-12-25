"""Sample signed radiator flows at solver rate. Cache display states separately."""
import numpy as np, time, pathlib, json, zlib, sys, hashlib, struct
import assembly, tempfile, shutil, os, weakref
import engine as e,impact
from player import Player
from monitor_filter import clean_audio,highpass_audio
RATE=48000
MASK=e.CUT_WORDS//8
folder=pathlib.Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'Captures'
def signature(mesh):
 data=hashlib.sha256(mesh.faces.tobytes())
 data.update(np.asarray(list(mesh.damage),'u4').tobytes())
 data.update(np.round(mesh.p.astype('d')*1.e6).astype('i4').tobytes())
 return data.hexdigest()

def takes():
 paths=sorted(folder.glob('*.cltake'),key=lambda path:path.name,reverse=True)
 for name in ('overload.bin','demo.bin'):
  sample=e.root/name
  if sample.is_file():paths.append(sample)
 return paths
def take_label(path):
 if path==e.root/'overload.bin':return 'Burnout   /   400 Hz   22 V   100x heat'
 if path==e.root/'demo.bin':return 'Twin ND90-PR   /   55 Hz   4 V'
 return path.stem

MAX_MS=300_000
RAM_MS=1000
RESERVE=1024**3
FULL=e.S.nbytes+MASK+e.stat.nbytes+96*48*4

def decode_frame(block):
 reader=zlib.decompressobj()
 try:raw=reader.decompress(block,FULL+MASK+impact.SNAPSHOT+1)
 except zlib.error as exc:raise ValueError('Invalid compressed frame') from exc
 if not reader.eof or reader.unused_data or len(raw) not in (FULL,FULL+MASK,FULL+impact.SNAPSHOT,FULL+MASK+impact.SNAPSHOT):raise ValueError('Truncated or invalid frame')
 j=e.S.nbytes;k=j+MASK+(len(raw)-FULL)
 values=np.frombuffer(raw[k:k+e.stat.nbytes],'f').reshape(e.stat.shape)
 if not np.isfinite(values).all() or not np.isfinite(np.frombuffer(raw[:j],'f')).all():raise ValueError('Nonfinite frame')
 if k-j>2*MASK:impact.validate(values,raw[k-impact.SNAPSHOT:k])
 elif values[45,0]:raise ValueError('Missing impact frame')
 return (raw[:j],np.frombuffer(raw[j:k],'u1'),values),np.frombuffer(raw[k+e.stat.nbytes:],'i4').reshape(96,48)

def encode_frame(frame,waveform):
 nodes,flags,meters=frame
 return zlib.compress(nodes+flags.tobytes()+meters.tobytes()+waveform.tobytes(),1)

class FlowBlocks:
 # Keep independently compressed microphone inputs for remixing without
 # reading gigabytes of geometry. Each block has exactly 96 samples.
 def __init__(self):self.blocks=[]
 def __len__(self):return len(self.blocks)
 def append(self,waveform):self.blocks.append(zlib.compress(waveform.tobytes(),1))
 def __getitem__(self,j):
  if isinstance(j,slice):return [self[i] for i in range(*j.indices(len(self)))]
  return np.frombuffer(zlib.decompress(self.blocks[j]),'i4').reshape(96,48)

def discard_cache(handle):
 name=handle.name
 try:handle.close()
 finally:pathlib.Path(name).unlink(missing_ok=True)

class DiskFrames:
 def __init__(self,file):
  self.file=file;self.index=[];self.first=None;self.cached=None;self.current=-1;self.size=0
  self.private=False
 @classmethod
 def create(cls):
  # Reserve the take header so the first Save on NTFS can publish the
  # existing data without copying the whole recording or needing twice the space.
  f=tempfile.NamedTemporaryFile(dir=folder,prefix='bake-',suffix='.tmp',delete=False)
  frames=cls(f)
  weakref.finalize(frames,discard_cache,f)
  frames.private=True;frames.size=65548
  f.write(bytes(frames.size));f.flush()
  return frames
 def publish(self,path,header):
  if not self.private or len(header)>65536:return False
  self.file.seek(0)
  self.file.write(b'CLTAPE18'+struct.pack('<I',65536)+header.ljust(65536))
  self.file.truncate(self.size);self.file.flush()
  try:os.link(self.file.name,path)
  except FileExistsError:raise
  except OSError:return False
  self.private=False
  return True
 def __len__(self):return len(self.index)
 def register(self,offset,size,meters):
  if self.first is None and meters[67,15]:self.first=len(self)
  self.index.append((offset,size));self.size+=size+4
 def append(self,frame,wave):
  if len(self)%16==0 and shutil.disk_usage(folder).free<RESERVE:raise OSError('Low disk space')
  block=encode_frame(frame,wave)
  self.file.seek(self.size)
  self.file.write(struct.pack('<I',len(block))+block)
  self.register(self.size+4,len(block),frame[2])
 def block(self,j):
  offset,size=self.index[j]
  self.file.seek(offset)
  data=self.file.read(size)
  if len(data)!=size:raise OSError('Incomplete take')
  return data
 def __getitem__(self,j):
  if isinstance(j,slice):return [self[i] for i in range(*j.indices(len(self)))]
  if j<0:j+=len(self)
  if not 0<=j<len(self):raise IndexError(j)
  if j!=self.current:
   self.cached=decode_frame(self.block(j))[0];self.current=j
  return self.cached

def load_take(path,with_kit=False):
 # Validate the complete recording before replacing any user state.
 with pathlib.Path(path).open('rb') as f:
  if f.read(8)!=b'CLTAPE18':raise ValueError('Incompatible take')
  size=int.from_bytes(f.read(4),'little')
  if not 1<=size<=65536:raise ValueError('Invalid take header')
  desc=json.loads(f.read(size))
  b,hz,volts=assembly.from_record(desc['assembly'])
  n=desc['frames']
  if type(n)!=int or not 1<=n<=MAX_MS//2:raise ValueError('Invalid duration')
  mic=np.array(desc['mic'],dtype='d')
  if mic.shape!=(3,) or not np.all(np.isfinite(mic)) or np.max(abs(mic))>10 or mic[2]<.04:raise ValueError('Invalid microphone position')
  disk=n*2>RAM_MS
  frames=DiskFrames(f) if disk else []
  flow=FlowBlocks() if disk else []
  for _ in range(n):
   size=int.from_bytes(f.read(4),'little')
   if not 0<size<FULL+2*MASK+impact.SNAPSHOT:raise ValueError('Invalid frame size')
   offset=f.tell()
   block=f.read(size)
   if len(block)!=size:raise ValueError('Incomplete take')
   frame,wave=decode_frame(block)
   if disk:frames.register(offset,size,frame[2])
   else:frames.append(frame)
   flow.append(wave)
  if f.read(1):raise ValueError('Unexpected take trailer')
  # Duplicate the validated handle so indexing keeps the same file.
  if disk:
   frames.file=os.fdopen(os.dup(f.fileno()),'rb')
  take=b,hz,volts,mic,frames,flow,desc['topology']
  unit=desc.get('flow_unit',1.e-10)
  if type(unit) not in (float,int) or not 1.e-10<=unit<=1.e-4:raise ValueError('Invalid microphone flow scale')
  return take+(desc.get('kit'),unit) if with_kit else take

def pressure(flow,mic,locations):
 # Eliminate empty channels so they cannot shorten the final common observation interval.
 used=np.any(flow!=0,axis=0)
 if used.any():flow=flow[:,used];locations=locations[used]
 # Rayleigh integral on a rigid infinite baffle. Fractional sample travel times.
 r=np.linalg.norm(locations-mic,axis=1)
 lag=r*(RATE/343.)
 delay=lag.astype(int)
 source=np.zeros(len(flow)+int(lag.max())+2)
 for j,(d,m) in enumerate(zip(delay,lag-delay)):
  q=flow[:,j]*(1.204/(2*np.pi*r[j]))
  source[d:d+len(q)]+=(1-m)*q
  source[d+1:d+1+len(q)]+=m*q
 # Don't differentiate a fabricated zero after the last observation.
 return np.diff(source[:len(flow)+delay.min()])*RATE
def mix_blocks(blocks,mic,locations,unit=1.e-10):
 # Overlap the delayed source terms before differentiating. A single
 # output buffer keeps pressure continuous across half-second boundaries.
 r=np.linalg.norm(locations-mic,axis=1)
 lag=r*(RATE/343.);delay=lag.astype(int)
 n=len(blocks)*96
 source=np.zeros(n+int(lag.max())+2)
 used=np.zeros(48,bool)
 for start in range(0,len(blocks),250):
  flow=np.concatenate(blocks[start:start+250])*unit
  active=np.any(flow!=0,axis=0);used|=active
  for j in np.flatnonzero(active):
   d=start*96+delay[j];m=lag[j]-delay[j]
   q=flow[:,j]*(1.204/(2*np.pi*r[j]))
   source[d:d+len(q)]+=(1-m)*q
   source[d+1:d+1+len(q)]+=m*q
 return np.diff(source[:n+int(delay[used].min() if used.any() else delay.min())])*RATE

# Unweighted pressure, referenced to 20 microPa. Use the available
# samples during startup and a trailing 125 ms window thereafter.
SPL_WINDOW=RATE//8
def level(signal):
 if signal is None or not len(signal):return None
 rms=float(np.sqrt(np.mean(np.square(signal,dtype=np.float64))))
 return 20*np.log10(rms/2.e-5) if rms else -np.inf

class Tape:
 def __init__(self):
  self.locations=None;self.description=None;self.flow_unit=1.e-10
  self.reset_meter()
  self.ms=5000;self.mic=np.array([0.,0.,.25]);self.monitor=Player();self.monitor.loop=False
  self.clean=True;self.highpass=True
  self.rubber=False;self.monitor.volume=.12;self.frames=[];self.signal=None;self.msg='Bake captures the full solver.'
  self.active=False;self.play=False;self.pos=0;self.speed=1;self.elapsed=0;self.flow=[]
 def reset_meter(self):
  self.pendingMix=False
  self.recent=np.empty((0,48),dtype='i4')
  self.recentPressure=None
  self.liveMic=False
 def feed_meter(self,flow):
  # Keep enough source history to include the longest acoustic path.
  lag=int(np.ceil(np.linalg.norm(self.locations-self.mic,axis=1).max()*RATE/343.))
  self.recent=np.concatenate((self.recent,flow))[-(SPL_WINDOW+lag+2):]
  self.liveMic=True
  self.recentPressure=None
 def meter(self,seek=False):
  if self.liveMic:
   if self.recentPressure is None or not np.array_equal(self.lastPosition,self.mic):
    raw=pressure(self.recent*self.flow_unit,self.mic,self.locations)
    self.recentPressure=raw[:len(self.recent)-1][-SPL_WINDOW:]
    self.lastPosition=self.mic.copy()
   return ('BAKE' if self.active else 'FULL 3D'),level(self.recentPressure)
  if self.signal is None or self.pendingMix:return 'MIC',None
  if self.play or seek:
   end=min(len(self.signal),96*(self.pos+1))
   return 'REPLAY',level(self.signal[max(0,end-SPL_WINDOW):end])
  return 'TAKE',level([self.rms])
 def export(self,path=None):
  if self.active or not self.frames or self.description is None:raise ValueError('Complete a bake first')
  if path is None:
   folder.mkdir(exist_ok=True)
   path=folder/('Take-'+time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns()%1000000)+'.cltake')
  header=json.dumps(dict(**self.description,mic=self.mic.tolist(),frames=len(self.frames))).encode()
  path=pathlib.Path(path)
  disk=isinstance(self.frames,DiskFrames)
  if disk and self.frames.publish(path,header):
   self.msg='Saved '+path.name
   return path
  if disk and shutil.disk_usage(path.parent).free<self.frames.size+RESERVE:raise OSError('Insufficient disk space')
  with path.open('xb') as out:
   out.write(b'CLTAPE18'+struct.pack('<I',len(header))+header)
   for j in range(len(self.frames)):
    block=self.frames.block(j) if disk else encode_frame(self.frames[j],self.flow[j])
    out.write(struct.pack('<I',len(block))+block)
  self.msg='Saved '+pathlib.Path(path).name
  return path
 def prepare(self):
  if not 2<=self.ms<=MAX_MS:raise ValueError('Invalid bake length')
  if self.ms<=RAM_MS:return []
  folder.mkdir(parents=True,exist_ok=True)
  if shutil.disk_usage(folder).free<RESERVE:raise OSError('Low disk space')
  return DiskFrames.create()
 def start(self,model=None,prepared=None):
  frames=self.prepare() if prepared is None else prepared
  if model is not None:
   self.locations=model.mesh.mic.copy();self.flow_unit=model.mesh.flow_unit
   self.description=dict(assembly=assembly.record(model.b,*map(float,e.params[0,:2])),topology=signature(model.mesh),kit=model.mesh.kit,flow_unit=self.flow_unit)
  else:self.description=None
  self.stop();self.frames=frames;self.signal=None;self.flow=FlowBlocks() if isinstance(frames,DiskFrames) else [];self.pos=0
  self.elapsed=0.;self.pendingMix=False
  self.reset_meter()
  self.write_failed=False;self.active=True;self.starttime=time.perf_counter();self.msg='Recording full physics'
 def stop(self):
  self.play=False;self.active=False;self.monitor.playing=False
 def capture(self,a):
  # Take one consistent snapshot of flow, simulation and fracture flags.
  # Only clear accumulated samples after their copy has been recorded.
  flowBytes=96*48*4;cutStart=flowBytes+e.state.size
  if not hasattr(self,'readback'):
   self.readback=e.dev.create_buffer(size=cutStart+e.cuts.size,usage=e.U.MAP_READ|e.U.COPY_DST)
  command=e.dev.create_command_encoder()
  command.copy_buffer_to_buffer(e.grid,126000*4,self.readback,0,flowBytes)
  command.copy_buffer_to_buffer(e.state,0,self.readback,flowBytes,e.state.size)
  command.copy_buffer_to_buffer(e.cuts,0,self.readback,cutStart,e.cuts.size)
  command.clear_buffer(e.grid,126000*4,flowBytes)
  e.q.submit([command.finish()])
  self.readback.map_sync(e.wgpu.MapMode.READ)
  try:
   data=self.readback.read_mapped(copy=False)
   flow=np.frombuffer(data,'i4',96*48).reshape(96,48).copy()
   nodes=bytes(data[flowBytes:cutStart])
   values=np.frombuffer(data,'u4',offset=cutStart)
   mask=np.packbits(values!=0)
   if np.any(values==2):mask=np.r_[mask,np.packbits(values==2)]
   del values,data
  finally:self.readback.unmap()
  if a[45,0]:mask=np.r_[mask,impact.snapshot()]
  frame=(nodes,mask,a.copy())
  if isinstance(self.frames,DiskFrames):
   try:self.frames.append(frame,flow)
   except OSError:
    self.write_failed=True;self.finish();self.msg='Disk full or unavailable. Bake stopped.'
    return
  else:self.frames.append(frame)
  self.flow.append(flow)
  if self.locations is not None:self.feed_meter(flow)
  self.elapsed=time.perf_counter()-self.starttime
  if len(self.frames)*2>=self.ms:self.finish()
 def finish(self):
  self.stop()
  if self.frames:
   self.pos=len(self.frames)-1;self.mix()
 def mix(self):
  if self.active or not self.frames:return
  self.stop();self.reset_meter()
  if isinstance(self.flow,FlowBlocks):
   self.signal=mix_blocks(self.flow,self.mic,self.locations,self.flow_unit)
  else:self.signal=pressure(np.concatenate(self.flow)*self.flow_unit,self.mic,self.locations)
  self.rms=float(np.sqrt(np.mean(self.signal**2)))
  self.scope=self.signal
  if len(self.signal)>3200:
   self.scope=np.array([chunk[np.argmax(np.abs(chunk))] for chunk in np.array_split(self.signal,160)])
  self.update_monitor()
  self.msg='Mic ready   /   %d ms'%(len(self.frames)*2)
 def update_monitor(self):
  if self.signal is None:return
  self.stop()
  # Flow differentiation accentuates high-frequency solver jitter.
  # Remove it before saturation, then suppress newly generated harmonics.
  sound=clean_audio(self.signal) if self.clean else self.signal
  if self.highpass:sound=highpass_audio(sound)
  play=np.tanh(sound/8.).astype('f')
  if self.clean:play=clean_audio(play)
  fade=np.linspace(0,1,min(len(play)//2,180))
  if len(fade):
   play[:len(fade)]*=fade;play[-len(fade):]*=fade[::-1]
  self.monitor.install('Mic',np.repeat(play[:,None],2,axis=1))
 def save_listen(self):
  import wave
  if self.signal is None:raise ValueError('Complete a bake first')
  folder.mkdir(exist_ok=True)
  path=folder/('Listen-'+str(time.time_ns())+'.wav')
  # Use the same level as replay. Block output keeps five-minute saves bounded.
  with wave.open(str(path),'wb') as f:
   f.setparams((1,2,RATE,0,'NONE','not compressed'))
   for start in range(0,len(self.signal),48000):
    x=self.monitor.song[start:start+48000,0]*self.monitor.volume
    f.writeframesraw(np.rint(np.clip(x,-1,1)*32767).astype('<i2').tobytes())
  self.msg=path.name
  return path
 def show(self,j):
  self.liveMic=False
  self.pos=j;nodes,mask,a=self.frames[j]
  e.q.write_buffer(e.state,0,nodes);flags=np.unpackbits(mask[:MASK]).astype('u4')
  if len(mask)>2*MASK:
   impact.restore(a,mask[-impact.SNAPSHOT:]);mask=mask[:-impact.SNAPSHOT]
  else:impact.restore(a,None)
  if len(mask)>MASK:flags[np.unpackbits(mask[MASK:])!=0]=2
  e.q.write_buffer(e.cuts,0,flags);e.q.write_buffer(e.stats,0,a)
  return a
 def first_open(self):
  if isinstance(self.frames,DiskFrames):return self.frames.first
  return next((j for j,frame in enumerate(self.frames) if frame[2][67,15]),None)
 def replay(self):
  self.stop();self.play=True;self.then=time.perf_counter()
  if self.speed==1:
   self.monitor.pos=0;self.monitor.start()
   self.then=time.perf_counter()
 def tick(self):
  j=int((time.perf_counter()-self.then)*self.speed*500)
  if j>=len(self.frames):
   if self.monitor.loop:self.then=time.perf_counter();j=0
   else:self.play=False;j=len(self.frames)-1
  return self.show(j)
 def save(self):
  folder.mkdir(exist_ok=True)
  path=folder/('Mic-'+time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns()%1000000)+'.wav')
  # IEEE float WAV. 1 sample unit = 1 Pa. Keep raw amplitude and headroom.
  import struct
  pcm=self.signal.astype('<f4').tobytes()
  with path.open('xb') as f:
   f.write(struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(pcm),b'WAVE',b'fmt ',16,3,1,RATE,4*RATE,4,32,b'data',len(pcm)))
   f.write(pcm)
  self.msg=path.name+'   (Pa)'
  return path
