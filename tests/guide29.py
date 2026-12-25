"""Follow the welcome screen through a draft, validation, Apply and reload."""
import sys,tempfile
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
io=im.get_io()
def click(x,y):
 io.add_mouse_pos_event(x,y)
 canvas.draw()
 for down in (True,False):
  io.add_mouse_button_event(0,down)
  canvas.draw()
 canvas.draw()
with tempfile.TemporaryDirectory() as tmp:
 boxbench.folder=pathlib.Path(tmp)
 startFile=boxbench.folder/'Start mode.txt'
 load_preset(40)
 welcome=True
 canvas.draw()
 click(1170,942)
 assert not welcome and page==3
 welcome=True
 canvas.draw()
 click(640,936)
 assert boxbench.opened and boxbench.guided
 boxbench.fields['fs']='0'
 click(1730,347)
 assert boxbench.opened and active.b==boxbench.library[40]
 boxbench.fields.update(fs='48',V='2.1')
 canvas.draw()
 click(1730,654)
 saved=boxbench.folder/'New speaker.json'
 assert saved.exists(),boxbench.message
 assert boxbench.fresh_name('New speaker')=='New speaker 2'
 unchanged=saved.read_bytes()
 boxbench.fields['fs']='49'
 canvas.draw()
 click(1730,654)
 assert saved.read_bytes()==unchanged and 'replace' in boxbench.message
 click(1730,654)
 assert saved.read_bytes()!=unchanged
 boxbench.fields['fs']='48'
 canvas.draw()
 click(1730,654)
 click(1730,654)
 wait_for_preview()
 click(1730,347)
 assert not boxbench.opened and active.b.fs==48 and active.b.V==2.1
 original=active.b
 assert active.run(96)[0,2]!=0
 edit_active()
 boxbench.new_speaker()
 click(375,42)
 assert boxbench.bank==1
 click(1510,42)
 assert boxbench.b.sides==5,boxbench.b.name
 canvas.draw()
 wait_for_preview()
 click(1730,347)
 assert not boxbench.opened and active.b.sides==5,boxbench.message
 assert active.run(96)[0,2]!=0
 edit_active()
 boxbench.guided=False
 boxbench.recall(saved)
 canvas.draw()
 wait_for_preview()
 click(150,43)
 assert active.b==original
 assert active.run(96)[0,2]!=0
 print('PASS',active.b.name,active.b.fs,active.b.V)
canvas.close()
