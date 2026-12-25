import sys,tempfile
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
io=im.get_io()
def tick(n=1):
 for _ in range(n):pix=canvas.draw()
 return pix
def click(x,y):
 io.add_mouse_pos_event(x,y);tick()
 for down in [True,False]:
  io.add_mouse_button_event(0,down);tick()
 tick()
tick(3)
with tempfile.TemporaryDirectory(dir='.') as td:
 recorder.folder=pathlib.Path(td)
 click(1624,450)
 print('ms',tape.ms,flush=True)
 Image.fromarray(np.asarray(tick())).save('../length253.png')
 assert tape.ms==300000
 click(1416,419);tick(2)
 assert tape.active and isinstance(tape.frames,recorder.DiskFrames)
 click(1416,419)
 assert not tape.active and len(tape.frames)>1
 dest=tape.export()
 assert not tape.frames.private
 first=dest.read_bytes()
 tape.mic[2]=.82;tape.mix();other=tape.export()
 assert dest.read_bytes()==first and recorder.load_take(other)[3][2]==.82
 load_preset(40)
 assert not list(recorder.folder.glob('*.tmp'))
 assert dest.read_bytes()==first
 print('saved and released',len(first),flush=True)
canvas.close()
print('PASS')
