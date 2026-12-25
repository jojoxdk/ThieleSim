"""Stereo file monitor and separate 48 kHz mono excitation for the solver."""
import ctypes, pathlib, math, threading, queue
from ctypes import wintypes as wt
import numpy as np
import miniaudio as ma
RATE=48000
def choose_file():
 class OpenFile(ctypes.Structure):
  _fields_=[('size',wt.DWORD),('owner',wt.HWND),('instance',wt.HINSTANCE),('filters',wt.LPCWSTR),('custom',wt.LPWSTR),('maxcustom',wt.DWORD),('idx',wt.DWORD),('file',wt.LPWSTR),('maxfile',wt.DWORD),('title',wt.LPWSTR),('maxtitle',wt.DWORD),('folder',wt.LPCWSTR),('caption',wt.LPCWSTR),('flags',wt.DWORD),('offset',wt.WORD),('ext',wt.WORD),('defext',wt.LPCWSTR),('data',ctypes.c_void_p),('hook',ctypes.c_void_p),('template',wt.LPCWSTR),('reserved',ctypes.c_void_p),('r',wt.DWORD),('extended',wt.DWORD)]
 buf=ctypes.create_unicode_buffer(32768);o=OpenFile()
 o.size=ctypes.sizeof(o);o.file=ctypes.cast(buf,wt.LPWSTR);o.maxfile=len(buf)
 o.filters='Music files\0*.wav;*.mp3;*.ogg;*.flac\0All files\0*.*\0\0'
 o.flags=0x1808;o.caption='Open a track';o.idx=1
 ctypes.windll.user32.GetActiveWindow.restype=wt.HWND
 o.owner=ctypes.windll.user32.GetActiveWindow()
 if ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(o)):return buf.value
def decode(path):
 song=ma.decode_file(str(path),ma.SampleFormat.FLOAT32,2,RATE)
 a=np.frombuffer(song.samples,'f').reshape(-1,2)
 if not len(a):raise ValueError('Empty track')
 return np.clip(np.nan_to_num(a,copy=False),-1,1)
def demo():
 # Four-bar original loop. Bass, electric keys, swept kick and hats.
 rng=np.random.default_rng(37);beat=26400
 a=np.zeros((beat*16,2),'f')
 def voice(at,dur,pan,fn):
  j=int(beat*at);n=min(len(a)-j,int(RATE*dur))
  t=np.arange(n)/RATE
  y=fn(t)*np.minimum(1,t*700)*np.minimum(1,(t[-1]-t)*65)
  a[j:j+n]+=y[:,None]*np.array([1-pan,1+pan])
 for bar,key in enumerate([29,25,32,27]):
  b=4*bar;f=440*2**((key-69)/12)
  for k in [0,1.5,2.75,3.5]:
   voice(b+k,.39,0,lambda t:.47*np.sin(2*math.pi*(53*t+1.5*(1-np.exp(-60*t))))*np.exp(-12*t))
  for k,d,z in [(0,.66,1),(1,.24,2),(1.5,.5,1),(2.75,.36,1.498),(3.5,.25,2)]:
   voice(b+k,d,0,lambda t:.52*np.tanh(1.5*np.sin(2*math.pi*f*z*t))*np.exp(-1.7*t))
  for j,note in enumerate([0,3 if bar%2==0 else 4,7,10,14]):
   hz=f*4*2**(note/12)
   voice(b+.48+.022*j,1.84,(j-2)*.23,lambda t:.073*np.sin(math.tau*hz*t+.6*np.sin(math.tau*hz*2*t)*np.exp(-5*t))*np.exp(-2.4*t))
  for k in [1,3]:
   voice(b+k,.25,0,lambda t:(.13*rng.normal(size=len(t))+.14*np.sin(math.tau*184*t))*np.exp(-19*t))
  for k in range(8):
   voice(b+k*.5,.12,.29*(-1)**k,lambda t:.033*np.diff(rng.normal(size=len(t)+1))*np.exp(-43*t))
 return np.tanh(a)
class Player:
 def __init__(self):
  self.song=None;self.name='No track';self.pos=0;self.live=True;self.playing=False;self.volume=.18;self.loop=True
  self.device=None;self.notice='';self.pending=queue.Queue();self.loading=False;self.load_failed=False
  self.lock=threading.RLock()
 def install(self,name,song):
  with self.lock:
   self.playing=False;self.song=song;self.name=name;self.pos=0;self.notice=''
 def load(self,path):
  self.playing=False;self.loading=True;self.notice='Loading...'
  def work():
   try:self.pending.put((pathlib.Path(path).name,decode(path)))
   except Exception as exc:self.pending.put((str(exc),None))
  threading.Thread(target=work,daemon=True).start()
 def poll(self):
  try:name,song=self.pending.get_nowait()
  except queue.Empty:return
  self.loading=False;self.load_failed=song is None
  if song is None:self.notice='Decode failed. Try WAV, MP3, FLAC or OGG.'
  else:self.install(name,song)
 def start(self):
  if self.song is None:return False
  if self.live and self.device is None:
   try:
    self.device=ma.PlaybackDevice(output_format=ma.SampleFormat.FLOAT32,nchannels=2,sample_rate=RATE,buffersize_msec=60)
    stream=self.stream();next(stream);self.device.start(stream)
   except Exception:
    self.close();self.live=False;self.notice='Audio unavailable. Using silent Inspect.'
  if self.pos>=len(self.song):self.pos=0
  self.playing=True
  return True
 def close(self):
  self.playing=False
  if self.device:self.device.close();self.device=None
 def take(self,n,advance=True):
  out=np.zeros((n,2),'f')
  if self.song is None:return out
  with self.lock:
   pos=self.pos;length=len(self.song);end=pos+n
   if self.loop:out[:]=self.song[np.arange(pos,end)%length]
   elif pos<length:out[:min(length-pos,n)]=self.song[pos:end]
   if advance:
    self.pos=end%length if self.loop else min(length,end)
    if end>=length and not self.loop:self.playing=False
  return out
 def stream(self):
  n=yield b''
  while True:
   with self.lock:
    out=self.take(n)*self.volume if self.playing and self.live else np.zeros((n,2),'f')
   n=yield out.tobytes()
 def drive(self,n):
  return self.take(n,True).mean(1)

