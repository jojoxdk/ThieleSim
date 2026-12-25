"""Run the full workbench beyond the old bake and import limits."""
import sys,tempfile
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
load_preset(40);canvas.draw()
with tempfile.TemporaryDirectory(dir='.') as td:
 recorder.folder=pathlib.Path(td)
 tape.ms=1200
 begin_recording(False)
 for j in range(600):
  canvas.draw()
  if j%100==99:print(j+1,active.tick,flush=True)
 assert not tape.active and len(tape.frames)==600 and active.tick==57600
 assert isinstance(tape.frames,recorder.DiskFrames)
 assert tape.frames[-1][0]==bytes(q.read_buffer(state))
 ref=recorder.pressure(np.concatenate(tape.flow)*1e-10,tape.mic,active.mesh.mic)
 assert np.allclose(tape.signal,ref,atol=1e-9,rtol=1e-10)
 print('signal',len(ref),'peak',abs(ref).max(),'difference',np.max(abs(tape.signal-ref)),flush=True)
 wav=tape.save()
 assert np.array_equal(np.fromfile(wav,dtype='<f4',offset=44),ref.astype('f4'))
 picks=[0,499,500,599,105]
 snapshots=[tape.frames[j][0] for j in picks]
 path=tape.export()
 print('file bytes',path.stat().st_size,flush=True)
 load_preset(1);canvas.draw();import_take(path)
 assert len(tape.frames)==600 and np.allclose(ref,tape.signal,atol=1e-9)
 for j,raw in zip(picks,snapshots):
  seek_take(j);canvas.draw()
  assert bytes(q.read_buffer(state))==raw
 tape.mic[2]=1.;tape.mix()
 assert np.allclose(tape.signal,recorder.pressure(np.concatenate(tape.flow)*1e-10,tape.mic,active.mesh.mic),atol=1e-9)
 tape.speed=.1;tape.replay();tape.then-=10.5;canvas.draw()
 assert tape.pos>=525
 tape.stop();load_preset(40)
 tape.ms=300000;begin_recording(False)
 for _ in range(3):canvas.draw()
 tape.finish();running=False
 assert len(tape.frames)==3 and len(tape.signal)>0
 load_preset(40)
canvas.close()
print('PASS')
