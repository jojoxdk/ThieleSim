"""Cycle-synchronous power test. Voltage and current come from the GPU scope."""
import math
import numpy as np

def harmonics(signal,hz):
 # Fit simultaneous sinusoids at the exact drive frequency to avoid FFT-bin leakage.
 phase=np.arange(len(signal))*math.tau*hz/48000
 order=np.arange(1,6)
 matrix=np.column_stack([np.ones(len(phase)),np.sin(phase[:,None]*order),np.cos(phase[:,None]*order)])
 coeff=np.linalg.lstsq(matrix,signal,rcond=None)[0]
 amp=np.linalg.norm(coeff[1:].reshape(2,-1),axis=0)
 ref=max(amp[0],1.e-12)
 return np.linalg.norm(amp[1:])/ref*100,np.std(signal-matrix@coeff)*math.sqrt(2)/ref*100

def samples(v,end,count):
 # The ring contains four adjacent samples of each scope channel per slot.
 slot=np.arange(end-count,end)%1024
 scope=v[74:330].reshape(256,4,4)
 return scope[slot//4,3,slot%4],scope[slot//4,0,slot%4]

class PowerRun:
 def __init__(self,b,cycles=5,fraction=1.15):
  self.target=fraction*b.xmax_watts
  self.hz=b.test_hz
  self.period=48000/self.hz
  self.volts=math.sqrt(self.target*b.re)
  self.resistance=b.re
  # Vented boxes and radiators need time to establish flow. A short
  # step at tuning can excite both resonances on either side of Fb.
  self.ramp=6 if b.area or b.pr_count else 3
  self.has_series_cap=b.capacitor>0
  self.time=0
  self.joules=self.squares=0.
  self.cycle=0
  self.start=0
  self.measured=self.rms=0.
  self.cycles=cycles
  self.history=[]
  self.done=False
  self.passed=False
  self.spectrum=None
  self.flow=[]

 def observe(self,frames,mesh):
  # Retain only the final measurement window plus propagation delay.
  block=np.array(frames,dtype='i4',copy=True)
  self.flow.append(block)
  window=round(self.period*self.cycles)+math.ceil(48000*np.linalg.norm(np.ptp(mesh.mic,axis=0))/343)+4
  while len(self.flow)>1 and sum(map(len,self.flow))-len(self.flow[0])>window:self.flow.pop(0)

 def analyze(self,mesh):
  from recorder import pressure
  if not self.flow:return
  signal=pressure(np.vstack(self.flow)*mesh.flow_unit,np.array([0.,mesh.cy,.25]),mesh.mic)
  count=round(self.period*self.cycles)
  if self.passed and len(signal)>=count and 5*self.hz<24000 and np.std(signal[-count:])>1.e-9:
   self.spectrum=harmonics(signal[-count:],self.hz)
  self.flow.clear()

 def reading(self):
  if self.done and self.history:
   hold=np.asarray(self.history[-self.cycles:])
   return hold[:,0].mean(),np.sqrt(np.mean(hold[:,1]**2))
  return self.measured,self.rms

 def drive(self,params,available=192):
  end=min(self.time+min(192,available),round((self.cycle+1)*self.period))
  # Start at the resistive load voltage with a raised cosine. Update gain
  # at zero crossings after that, keeping the sine phase continuous.
  if self.cycle<self.ramp:
   end=min(end,self.time+max(1,round(self.period/12)))
  f=min(1.,(self.time+end)*.5/(self.ramp*self.period))
  params[0,:2]=self.hz,self.volts*(.5-.5*math.cos(math.pi*f))
  return min(192,end-self.time)

 def capture(self,v,count):
  self.time+=count
  voltage,current=samples(v,self.time,count)
  self.joules+=float(voltage@current)/48000
  self.squares+=float(voltage@voltage)
  if v[67,15] or v[73,4:6].any() or v[73,7] or not np.isfinite(v).all():
   self.done=True
   return
  if self.time<round((self.cycle+1)*self.period):return
  elapsed=self.time-self.start
  self.measured=self.joules*48000/elapsed
  self.rms=math.sqrt(self.squares/elapsed)
  self.cycle+=1
  self.start=self.time
  self.joules=self.squares=0.
  if self.cycle<=self.ramp:return
  self.history.append((self.measured,self.rms))
  if len(self.history)>=self.cycles:
   watts=np.asarray(self.history[-self.cycles:])[:,0]
   # Allow ripple between cycles, but require measured mean power to
   # reach the full target before recording a successful hold.
   self.passed=bool(self.target<=watts.mean()<=1.04*self.target and np.all(abs(watts/self.target-1.)<.10))
  self.done=self.passed or self.cycle>=self.ramp+self.cycles+(84 if self.has_series_cap else 36)
  # A sharp electrical alignment can return energy over several cycles.
  # Reduce loop gain after acquisition to avoid exciting that transient.
  exponent=.22 if self.ramp==6 or len(self.history)<9 else .09
  # A series capacitor stores energy across several cycles. Chasing
  # the instantaneous terminal watts can sustain a slow oscillation.
  if self.has_series_cap and len(self.history)>36:exponent=.03
  gain=(1.02*self.target/max(.1*self.target,self.measured))**exponent
  # Feed forward measured copper heating during the hold.
  resistance=float(v[1,0])
  if resistance>0:
   gain*=math.sqrt(resistance/self.resistance)
   self.resistance=resistance
  self.volts=min(1000.,self.volts*max(.72,min(1.28,gain)))
