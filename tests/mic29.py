"""Use the actual grip and take importer, including physical microphone state."""
import sys,tempfile
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
for index,profile in [(40,'Vocal'),(41,'Pencil'),(39,'Broadcast')]:
 load_preset(index)
 setup=[profile,0,.11,.25]
 mount_mic(setup)
 a=active.mesh
 assert list(a.kit)==setup,kitNotice
 assert np.all(a.mass[a.parts['USB socket']]==0)
 assert np.all(a.mass[a.parts['USB lead']]>0)
 assert np.allclose(a.p[a.tip],[0,.11-a.H,.25])
 for _ in range(8):active.run(96)
 def breaks(part):
  ids=set(a.parts[part])
  broken=np.frombuffer(q.read_buffer(cuts),'u4')
  return sum(int(broken[k]!=0) for (i,j),k in a.damage.items() if i in ids or j in ids)
 for part in ('windscreen','mic PCB','mic shell','USB lead'):
  assert not breaks(part),(index,part)
 for part in ('windscreen','mic PCB','mic shell'):
  i=a.parts[part][-1]
  params[15]=[*list(a.p[i]+[.17,.05,-.2]),i]
  params[14,3]=100000.
  for _ in range(3):active.run(96)
  params[15,3]=-1
  active.run(96)
  print(index,part,breaks(part),flush=True)
  assert breaks(part)>0
with tempfile.TemporaryDirectory() as td:
 path=pathlib.Path(td)/'Kit.cltake'
 mount_mic(setup)
 tape.ms=12
 begin_recording(False)
 for _ in range(8):canvas.draw()
 assert len(tape.frames)==6
 tape.export(path)
 signal=tape.signal.copy()
 load_preset(1)
 import_take(path)
 assert list(active.mesh.kit)==setup and np.array_equal(signal,tape.signal)
 assert np.isfinite(signal).all() and abs(signal).max()>0
print('PASS')
canvas.close()
