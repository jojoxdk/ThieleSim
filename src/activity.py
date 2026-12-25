"""The receiver's activity indicator. Only the UI thread touches the list."""
from dataclasses import dataclass
from concurrent.futures import Future
from time import monotonic
import math
from imgui_bundle import imgui as im
from rack import rgb,bulb

@dataclass
class Job:
 title:str
 status:str
 detail:str=''
 progress:float|None=None
 expires:float=0.

jobs={}
expanded=False

def start(key,title,status,detail=''):
 jobs.pop(title,None)
 jobs[key]=Job(title,status,detail)

def finish(key,status='READY',detail=''):
 job=jobs.get(key)
 if job:
  job.status=status
  job.detail=detail
  job.progress=None
  job.expires=monotonic()+(9 if status=='ERROR' else 3)
  if isinstance(key,Future):
   # Release the future and its mesh once the worker result is consumed.
   jobs[job.title]=jobs.pop(key)

def discard(future):
 # A superseded mesh can still occupy the only build worker.
 if future.cancel() or future.done():jobs.pop(future,None)
 elif future in jobs:
  jobs[future].status='FINISHING'
  jobs[future].detail='Superseded. Result will be discarded.'

def update(deck,tape,power,running):
 for key,job in list(jobs.items()):
  if job.expires:
   if job.expires<=monotonic():del jobs[key]
  elif key=='music':
   if not deck.loading:
    if deck.load_failed:finish(key,'ERROR',deck.notice)
    else:finish(key,'READY',deck.name)
  elif key=='take':
   ms=2*len(tape.frames)
   if tape.active:
    job.progress=min(1.,ms/tape.ms)
    job.detail=f'{ms/1000:.3f} of {tape.ms/1000:g} s'
   elif tape.write_failed:finish(key,'ERROR',tape.msg)
   else:finish(key,'READY' if ms>=tape.ms else 'STOPPED',f'{ms} ms recorded')
  elif key=='power':
   if power is None:finish(key,'STOPPED')
   elif power.done:finish(key,'HELD' if power.passed else 'STOPPED',f'{power.cycle} cycles')
   else:
    job.status='TESTING' if running else 'PAUSED'
    job.detail=f'Cycle {power.cycle+1}'
  elif job.status=='FINISHING':
   if key.done():del jobs[key]
  elif not isinstance(key,Future):continue
  elif key.cancelled():del jobs[key]
  elif key.done():
   error=key.exception()
   if error:finish(key,'ERROR',str(error))
   elif job.status=='CHECKING':finish(key,'READY','Air path report available')
   else:job.status='UPLOADING'

def state(key,job):
 if not job.expires and isinstance(key,Future) and not key.running() and not key.done():return 'QUEUED'
 return job.status

def color(status):
 if status=='ERROR':return 'ff8975'
 if status in ('QUEUED','PAUSED','STOPPED','FINISHING'):return '88d7ff'
 if status in ('READY','HELD'):return '86efba'
 return 'ffc36b'

def draw(left,bottom):
 global expanded
 if not jobs:
  expanded=False
  return
 rows=[(state(k,j),j) for k,j in jobs.items()]
 rows.sort(key=lambda r:(bool(r[1].expires),r[0]!='ERROR',r[0] in ('QUEUED','FINISHING','PAUSED')))
 # Keep the live queue visible even during rapid changes of preset.
 rows=[row for i,row in enumerate(rows) if i<10 or not row[1].expires]
 status,job=rows[0]
 width=350 if expanded else 254
 height=64+(len(rows)*42 if expanded else 0)
 x,y=left,bottom-height
 im.set_next_window_pos((x,y));im.set_next_window_size((width,height))
 flags=im.WindowFlags_
 im.begin('##activity',flags=flags.no_decoration|flags.no_background|flags.no_move|flags.no_saved_settings|flags.no_focus_on_appearing)
 d=im.get_window_draw_list()
 def text(a,b,s,c,limit):
  if im.calc_text_size(s).x>limit:
   s=s[:max(1,int(limit/5))]
   while s and im.calc_text_size(s+'...').x>limit:s=s[:-1]
   s+='...'
  d.add_text((x+a,y+b),rgb(c),s)
 d.add_rect_filled((x,y),(x+width,y+height),rgb('121516'),6)
 d.add_rect_filled((x+1,y+1),(x+width-1,y+height-1),rgb('292c2d'),5)
 d.add_rect_filled_multi_color((x+3,y+2),(x+width-3,y+60),0xff464644,0xff434444,0xff242627,0xff242627)
 d.add_line((x+4,y+2),(x+width-4,y+2),0x66ffffff)
 cx,cy=x+34,y+32
 ink=rgb(color(status))
 d.add_circle_filled((cx,cy),26,rgb('141817'))
 d.add_circle((cx,cy),21,rgb('45534d'),48,4)
 angle=-math.pi/2
 if job.progress is not None:
  arc=math.tau*job.progress
  mark=f'{int(100*job.progress)}%'
 elif job.expires:arc=math.tau;mark='!' if status=='ERROR' else 'OK' if status in ('READY','HELD') else '-'
 elif status in ('QUEUED','PAUSED'):arc=0;mark='II'
 else:
  angle+=im.get_time()*3.8;arc=1.45;mark=''
 if arc>0:
  d.path_arc_to((cx,cy),21,angle,angle+arc,40)
  d.path_stroke(ink,thickness=4)
 if mark:d.add_text((cx-im.calc_text_size(mark).x/2,cy-im.get_font_size()/2),ink,mark)
 else:
  for i in (-1,0,1):d.add_circle_filled((cx+i*8,cy),2.3,ink)
 text(69,11,job.title,'fff3da',width-100)
 text(69,34,status+('   +%d'%(len(rows)-1) if len(rows)>1 else ''),color(status),width-112)
 bulb(d,x+width-23,y+21,'activity',float(not job.expires and status not in ('QUEUED','PAUSED')))
 sign=1 if expanded else -1
 for dx in (-5,5):d.add_line((x+width-23+dx,y+43),(x+width-23,y+43+sign*4),rgb('e0dacc'),1.5)
 im.set_cursor_pos((1,1))
 if im.invisible_button('Toggle activity',(width-2,height-2)):expanded=not expanded
 if height>64:
  for i,(s,item) in enumerate(rows):
   top=64+i*42
   d.add_line((x+8,y+top),(x+width-8,y+top),rgb('595b59'))
   text(12,top+3,item.title,'fff3da',width-126)
   text(width-105,top+3,s,color(s),98)
   text(12,top+21,item.detail,'b7c8c8',width-24)
   clipped=im.calc_text_size(item.title).x>width-126 or im.calc_text_size(item.detail).x>width-24
   if clipped and im.is_mouse_hovering_rect((x,y+top),(x+width,y+top+42)):
    im.set_tooltip(item.title+'  /  '+item.detail)
 im.end()
