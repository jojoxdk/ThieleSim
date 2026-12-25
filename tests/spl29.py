import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])

assert np.isclose(recorder.level(np.ones(48000)),93.9794001)
assert np.isclose(recorder.level(np.full(48,2e-5)),0,atol=1e-5)
assert np.isneginf(recorder.level(np.zeros(48)))
load_preset(40)
page=2;dock=7;running=False;autoBatch=False;steps=64
for _ in range(4):canvas.draw()
im.get_io().add_mouse_pos_event(1810,520)
canvas.draw()
for down in (True,False):
 im.get_io().add_mouse_button_event(0,down)
 canvas.draw()
canvas.draw()
assert rig.lock=='Box' and lastMic[0,3]
running=True
for _ in range(12):canvas.draw()
assert not lastMic[0,3] and tape.meter()[0]=='FULL 3D' and tape.meter()[1]>0
running=False
canvas.draw()
assert lastMic[0,3]
tape.ms=40
begin_recording(False)
canvas.draw()
assert tape.active and not lastMic[0,3]
for _ in range(24):canvas.draw()
near=tape.meter()[1]
assert not tape.active and abs(near-recorder.level(tape.signal))<1e-5
tape.mic[2]=.5
tape.mix()
assert 4<near-tape.meter()[1]<8
tape.speed=.1
tape.replay()
canvas.draw()
assert not lastMic[0,3]
canvas.close()
