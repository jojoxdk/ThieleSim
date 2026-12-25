import sys,tempfile
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw();canvas.draw()
files=recorder.takes()
if files and files[-1].suffix=='.bin':
 import_take(files[-1]);canvas.draw()
 assert len(tape.frames)==60 and active.b==boxbench.library[boxbench.HOME]
with tempfile.TemporaryDirectory(dir='.') as td:
 path=pathlib.Path(td)/'One.cltake'
 boxbench.select(39);boxbench.b=boxbench.replace(boxbench.b,ballast=53.4)
 apply_design()
 before=active.b;tape.ms=12;tape.start(active);running=True
 for _ in range(6):canvas.draw()
 assert len(tape.frames)==6
 tape.export(path);expectedSignal=tape.signal.copy();end=tape.frames[-1][0]
 load_preset(1);canvas.draw();import_take(path);canvas.draw()
 assert active.b==before and np.array_equal(expectedSignal,tape.signal)
 tape.show(5)
 assert bytes(q.read_buffer(state))==end
 path.write_bytes(path.read_bytes()[:-90])
 try:import_take(path)
 except ValueError:pass
 else:raise AssertionError('truncated file accepted')
 assert active.b==before and bytes(q.read_buffer(state))==end
 print('PASS',before.name,abs(expectedSignal).max(),flush=True)
