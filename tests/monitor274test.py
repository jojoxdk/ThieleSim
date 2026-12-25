"""Check the actual recorded-take mix, monitor and both file exports."""
import recorder as rec, tempfile, wave
from pathlib import Path
import numpy as np
from assembly import Assembly
from monitor_filter import kernel

gain=np.abs(np.fft.rfft(kernel,48000))
assert np.max(abs(gain[:1500]-1))<.001 and gain[5000:].max()<.0002
with tempfile.TemporaryDirectory() as tmp:
 rec.folder=Path(tmp)
 for name in ('demo.bin','overload.bin'):
  b,h,v,mic,frames,flow,digest=rec.load_take(rec.e.root/name)
  tape=rec.Tape();tape.frames=frames;tape.flow=flow;tape.locations=Assembly(b).mic;tape.mic=mic
  tape.mix()
  raw=tape.signal.copy();clean=tape.monitor.song.copy()
  assert len(clean)==len(raw) and np.any(clean) and np.isfinite(clean).all()
  assert tape.save().read_bytes()[44:]==raw.astype('<f4').tobytes()
  with wave.open(str(tape.save_listen()),'rb') as f:
   assert f.getframerate()==48000 and f.getnframes()==len(raw)
   x=np.frombuffer(f.readframes(len(raw)),'<i2')/32767.
   assert np.max(abs(x-clean[:,0]*tape.monitor.volume))<.00002
  tape.clean=False;tape.update_monitor()
  assert np.array_equal(tape.signal,raw) and not np.array_equal(clean,tape.monitor.song)
  tape.clean=True;tape.update_monitor()
  assert np.array_equal(clean,tape.monitor.song)
  print('PASS',name,len(raw))

from monitor_filter import highpass_audio
assert not len(highpass_audio([]))
assert np.max(abs(highpass_audio(np.ones(48000))[-100:]))<1e-5
for hz in (2,10,55,12000):
 tone=np.sin(np.arange(48000)*2*np.pi*hz/48000)
 out=highpass_audio(tone)
 gain=np.linalg.norm(out[24000:])/np.linalg.norm(tone[24000:])
 assert abs(gain-hz/np.hypot(hz,10))<.002,(hz,gain)
assert tape.highpass and tape.clean
tape.highpass=False
tape.update_monitor()
assert not np.array_equal(clean,tape.monitor.song)
assert np.array_equal(raw,tape.signal)
print('PASS listening filters')
