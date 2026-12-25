"""Exercise the badge with the real mesh queue, audio decoder and recorder."""
import sys,time,tempfile,wave
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
def wait_for(done):
 deadline=time.monotonic()+40
 while not done():
  canvas.draw()
  assert time.monotonic()<deadline,activity.jobs
def click(x,y):
 io=im.get_io()
 io.add_mouse_pos_event(x,y);canvas.draw()
 for down in (True,False):
  io.add_mouse_button_event(0,down);canvas.draw()
 return canvas.draw()
canvas.draw()
edit_active();canvas.draw()
boxbench.select(132);canvas.draw()
mesh=draft.job
boxbench.inspection=boxbench.check_print(boxbench.b)
audit=boxbench.inspection[1]
assert activity.state(audit,activity.jobs[audit])=='QUEUED'
pic=click(450,720)
assert activity.expanded
Image.fromarray(np.asarray(pic)).save('../activity-queue.png')
wait_for(lambda: draft.job is None and audit.done())
canvas.draw()
assert audit.result()['center_clear'] and draft.model.b==boxbench.b
assert not any(isinstance(k,activity.Future) for k in activity.jobs)
click(450,650)
assert not activity.expanded
boxbench.opened=False;canvas.draw()
with tempfile.TemporaryDirectory() as folder:
 path=pathlib.Path(folder)/'track.wav'
 with wave.open(str(path),'wb') as wav:
  wav.setparams((1,2,48000,0,'NONE',''));wav.writeframes(bytes(4800))
 load_track(path)
 edit_active()
 wait_for(lambda:not deck.loading)
 assert activity.jobs['music'].status=='READY' and len(deck.song)==2400
 load_track(path.with_suffix('.missing'))
 wait_for(lambda:not deck.loading)
 assert activity.jobs['music'].status=='ERROR'
 boxbench.opened=False;canvas.draw()
for job in activity.jobs.values():job.expires=time.monotonic()-1
canvas.draw();assert not activity.jobs
tape.ms=120
begin_recording(False)
for i in range(25):pic=canvas.draw()
assert activity.jobs['take'].progress==50/120
Image.fromarray(np.asarray(pic)).save('../activity-bake.png')
wait_for(lambda:not tape.active)
assert activity.jobs['take'].status=='READY' and tape.signal is not None
begin_recording(True);canvas.draw();tape.finish();canvas.draw()
assert activity.jobs['take'].status=='STOPPED'
launch('Power');canvas.draw()
assert activity.jobs['power'].status=='TESTING'
running=False;canvas.draw()
assert activity.jobs['power'].status=='PAUSED'
repair_design();canvas.draw()
assert activity.jobs['power'].status=='STOPPED'
canvas.close()
print('PASS')
