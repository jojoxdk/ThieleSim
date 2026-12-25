"""Measure full 1080p workbench with meters and offscreen presentation."""
import os,sys
sys.path.insert(0,os.getcwd())
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
assert filmSize==(1920,1080)
autoBatch=False

import subprocess
from PIL import Image
heat_test();steps=2;hide=True;inspect_part(22);dist*=.86;pivot[1]+=.014
autoBatch=False;running=True
proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-framerate','30','-i','-','-vf','scale=1280:720','-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','../smoke26.mp4'],stdin=subprocess.PIPE)
for j in range(180):
 pic=np.asarray(canvas.draw())
 if j in (35,75,155):Image.fromarray(pic).save('../fire26_%d.png'%j)
 proc.stdin.write(pic.tobytes())
proc.stdin.close();assert proc.wait()==0
canvas.close()
