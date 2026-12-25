"""Workbench camera controls, technical drawing browser and measurement overlay."""
import rack
from imgui_bundle import imgui as im
from blueprint import Plates
import views,grabber
import numpy as np
import math
blue=(.09,.30,.25,1)
amber=(.7,.24,.01,1)
white=(1.,1.,1.,1.)
mint=0xffb2ff68
ink=0xffede3c4
def highlight(on):
 if on:im.push_style_color(im.Col_.button,(.68,.82,.71,1.))
def pop(on):
 if on:im.pop_style_color()
def hint(text):
 if im.is_item_hovered():im.set_tooltip(text)
def row(keys,selected,width,drawings,a,inspect):
 count=len(keys)
 for i,k in enumerate(keys):
  if i:im.same_line()
  title=views.by_key[k].title if k!=29 else 'Flex'
  highlighted=k==selected or (k==29 and selected in views.panels)
  if rack.key(title,((width-5*(count-1))/count,34),highlighted):inspect(k)
  if k>=34:hint(views.by_key[k].description)
  elif drawings:drawings.hint(a,k)

class Browser:
 def __init__(self,gui):
  self.art=Plates(gui)
  self.open=False;self.place=False;self.rear=True;self.rearStyle=0;self.wasVisible=False;self.texture=None
 def toggle(self):
  self.open=not self.open;self.place=True
 def palette(self,bottom,a,selected,inspect):
  if not self.open:return
  count=5
  w=im.get_io().display_size.x
  width=min(1420,w-600);height=min(860,bottom-90)
  tw=int((width-40)/count);th=int((height-100)/5)-24
  im.set_next_window_pos(((w-100-width)/2,90+(bottom-90-height)/2))
  im.set_next_window_size((width,height))
  if self.place:im.set_next_window_focus();self.place=False
  flags=im.WindowFlags_
  im.push_style_color(im.Col_.text,(1.,.96,.83,1.))
  visible,self.open=im.begin('Views     /     V or Esc to close',True,flags.no_resize|flags.no_move|flags.no_collapse|flags.no_saved_settings)
  im.pop_style_color()
  if visible:
   presets=views.portraits if a.b.moulded else (*views.portraits,views.by_key[33])
   for j,v in enumerate(presets):
    if j:im.same_line()
    if rack.key(v.title+'##lens',((width-38)/len(presets),27),selected==v.key):
     self.open=False;inspect(v.key)
    hint(v.description)
   for n,v in enumerate(views.catalog):
    if n%count:im.same_line()
    x,y=im.get_cursor_screen_pos()
    unavailable=(v.key==19 and not a.b.area) or (v.key==13 and a.b.bare)
    click=im.invisible_button('##plate'+str(v.key),(tw,th+24))
    hover=im.is_item_hovered() and not unavailable
    d=im.get_window_draw_list()
    chosen=v.key==selected
    d.add_rect_filled((x,y),(x+tw,y+th+24),0xff983409 if chosen else 0xffffe8c4 if hover else 0xfffdfaf6,3)
    if not unavailable:
     d.add_rect_filled((x+1,y+1),(x+tw-1,y+th),0xff302116)
     iw=min(tw-2,(th-1)*16/9)
     self.art.image(a,v.key,x+(tw-iw)/2,y+(th-iw*9/16)/2,iw,iw*9/16)
     d.add_text((x+6,y+5),0xffefd99b,'%02d'%(n+1))
     if v.section:d.add_text((x+tw-27,y+5),0xff65bcff,'CUT')
     if hover:
      im.set_mouse_cursor(im.MouseCursor_.hand)
      im.set_tooltip(v.description if v.follow=='Shift' else v.description+'   /   Follows '+v.follow.lower())
     if click:
      self.open=False;inspect(v.key)
    else:
     d.add_rect_filled((x,y),(x+tw,y+th),0xffd5d3cc)
     d.add_text((x+10,y+th*.42),0xff6b6058,'No spider fitted' if v.key==13 else 'No vent fitted')
    d.add_text((x+6,y+th+4),0xffffffff if chosen else 0xff462d17,v.title)
    lock='ORTHO' if v.key in views.panels or v.key==22 else v.follow.upper()
    if tw>145 and not unavailable:d.add_text((x+tw-im.calc_text_size(lock).x-7,y+th+4),0xffffe3c2 if chosen else 0xff976333,lock)
    d.add_rect((x,y),(x+tw,y+th+24),0xffea8121 if hover else 0xff377016 if chosen else 0xffaa9c91,3,2 if hover or chosen else 1)
  im.end()
 def controls(self,rig,sec,inspect,home,close,panel=True):
  if rack.key('Views     V',(145,32),self.open):self.toggle()
  hint('All inspection angles with line drawings. Keyboard shortcut V.')
  im.same_line()
  if rack.key('Ortho   O',(-1,32),rig.parallel):rig.parallel=not rig.parallel
  hint('Parallel rays keep near and far parts at the same scale. O toggles projection.')
  locks=['Auto','Box','Driver','Motor','Coil','Shift','Fixed']
  names=['Auto  /  '+('Box shift' if views.target(sec)=='Shift' else views.target(sec)),'Box + rotation','Driver rim','Motor','Former','Box shift only','Fixed in world']
  im.set_next_item_width(157)
  changed,idx=im.combo('Follow',locks.index(rig.lock),names)
  if changed:rig.change(sec,locks[idx])
  hint('Follow motion without moving any physics nodes. Select a view to restore automatic tracking.')
  if rack.key('Home',(50 if panel else 63,28)):home()
  im.same_line()
  if im.button('Driver',(53 if panel else 68,28)):close()
  if panel:
   im.same_line()
   if rack.key('In box',(58,28),sec==33):inspect(33)
   hint(views.by_key[33].description)
  im.same_line()
  if im.button('Flex',(-1,28)):inspect(29)
  hint('Inspect cabinet displacement with true orthographic projection.')
 def toolbar(self,w,a,selected,inspect,style):
  keys=[8,9,10,17,18,20,22,24,16,13,14,29]
  if w<1240:keys=[8,9,10,18,20,22,16,13,29]
  if a.b.bare:keys=[35 if k==13 else k for k in keys]
  im.set_cursor_pos_y(4)
  row(keys,selected,w-456,self.art if not self.open else None,a,inspect)
  im.same_line()
  if rack.key('Rear PiP',(105,34),self.rear):self.rear=not self.rear
  hint('Live rear view of the driver')
  im.same_line()
  if rack.key('All views     V',(147,34),self.open):self.toggle()
  hint('Show all camera angles')
  im.same_line();im.set_cursor_pos_y(9)
  return rack.lighting(style,139)
 def inset(self,w,bottom):
  if not self.rear or self.open or self.texture is None:return
  size=min(352,int((w-600)*.27));height=size*9/16
  im.set_next_window_pos((w-350-size-26,bottom-height-54))
  im.set_next_window_size((size+4,height+33))
  flags=im.WindowFlags_
  im.push_style_var(im.StyleVar_.window_padding,(2,2))
  if im.begin('Rear camera',flags=flags.no_title_bar|flags.no_move|flags.no_resize|flags.no_saved_settings)[0]:
   rack.brushed()
   im.set_cursor_pos((8,8))
   im.text_colored(blue,'REAR  /  DRIVER')
   im.same_line(119);im.set_cursor_pos_y(5)
   style=rack.lighting(self.rearStyle,size-149)
   if style!=self.rearStyle:self.rearStyle=style;self.wasVisible=False
   im.same_line(size-29)
   im.set_cursor_pos_y(4)
   if rack.key('X',(30,25)):self.rear=False
   hint('Close rear view')
   x,y=im.get_window_pos();x+=2;y+=31
   im.get_window_draw_list().add_image(self.texture,(x,y),(x+size,y+height),(0.,0.),(1.,1.))
  im.end()
  im.pop_style_var()

def panel_data(a,sec,tracker):
 ids=np.asarray(a.groups['Scroll'] if a.b.special else a.panels[views.panels[sec]],int)
 if not a.b.special:ids=ids[:len(ids)//2]
 delta=tracker.measured(ids)
 mm=1000.*np.linalg.norm(delta,axis=1)
 peak=int(np.argmax(mm))
 return ids,delta,mm,peak

def scale_bar(d,span,x,y):
 # Round to a 1, 2 or 5 interval, maintaining a readable screen length.
 ideal=span*105
 base=10.**math.floor(math.log10(ideal))
 length=base*min([1,2,5,10],key=lambda a:abs(a*base-ideal))
 width=length/span
 d.add_rect_filled((x-7,y-23),(x+width+9,y+10),0xdd291707,4)
 d.add_text((x,y-20),0xffffe9b4,'%g mm'%length)
 d.add_line((x,y),(x+width,y),ink,1.7)
 for i in range(11):
  tick=x+i*.1*width
  d.add_line((tick,y-2),(tick,y+(6 if i%5==0 else 2)),ink,1)

def annotations(w,h,sec,a,rig,last,inspect,tick):
 if last is None:return
 wide=w>=1540 and h>=875
 left=259 if wide else 250
 top=180 if wide else 38
 bottom=h-285 if wide else h-205
 if w-left<345 or bottom-top<150:return
 # The first frame after a toggle still has the previous projection.
 if rig.parallel and rig.ruler and last[3,3]<0:scale_bar(im.get_background_draw_list(),-1000.*last[3,3]/h,left+11,bottom-16)
 if views.by_key[sec].section:
  im.set_next_window_pos((left,top));im.set_next_window_size((315,0))
  im.begin('##cutplane',flags=im.WindowFlags_.no_decoration|im.WindowFlags_.no_saved_settings)
  im.text_colored(blue,'Cut')
  im.same_line();im.set_next_item_width(145)
  changed,f=im.slider_float('##plane',rig.cut,-1.05,1.05,'%+.1f mm'%(rig.cut*a.b.outer*.5),im.SliderFlags_.always_clamp)
  hint('Slice offset from the moving centerline in millimetres.')
  if changed:rig.cut=f
  im.same_line()
  if im.button('Flip'):rig.side*=-1
  hint('Keep the opposite half of the assembly.')
  im.same_line()
  if im.button('Center'):rig.cut=0.;rig.side=1
  im.end()
 if sec not in views.panels:return
 ids,delta,mm,peak=panel_data(a,sec,rig.tracker)
 label='Scroll' if a.b.special else views.panels[sec]
 d=im.get_background_draw_list()
 b=rig.tracker.frame['Box']
 if rig.trace and not a.b.special:
  p=a.p[ids]
  axis=[0,0,1,1,2,2][sec-25]
  u,v=[k for k in range(3) if k!=axis]
  rect=np.tile(p.mean(0),(4,1))
  rect[:,u]=[p[:,u].min(),p[:,u].max(),p[:,u].max(),p[:,u].min()]
  rect[:,v]=[p[:,v].min(),p[:,v].min(),p[:,v].max(),p[:,v].max()]
  xy=grabber.project(b.world(rect),last,w,h)
  if np.all(abs(xy)<5*w):
   for start,end in zip(xy,np.roll(xy,1,axis=0)):
    count=max(1,min(400,int(np.linalg.norm(end-start)/10)))
    for k in range(count):
     step=(end-start)/count
     d.add_line(tuple(start+step*k),tuple(start+step*(k+.50)),0xb8fff3d3,1.)
 if rig.trace and mm[peak]>.0001:
  pt=rig.tracker.points[rig.tracker.lookup[ids[peak]]]
  x,y=grabber.project(pt[None,:],last,w,h)[0]
  if 0<x<w and 0<y<h:
   d.add_circle((x,y),6,0xff60f8ff,20,1.6)
   d.add_line((x+4,y-4),(x+19,y-19),0xff60f8ff,1.25)
   d.add_rect_filled((x+18,y-30),(x+113,y-10),0xe52d1804,3)
   d.add_text((x+22,y-28),0xff60f8ff,'%.4f mm'%mm[peak])
 im.set_next_window_pos((left,top))
 width=min(655,w-left-248)
 im.set_next_window_size((width,0))
 im.begin('##survey',flags=im.WindowFlags_.no_decoration|im.WindowFlags_.no_saved_settings)
 for j,(k,name) in enumerate(views.panels.items()):
  if j:im.same_line()
  highlight(sec==k)
  if im.button(views.by_key[k].title,(max(36,(width-50)/6),20)):inspect(k)
  pop(sec==k)
 _,rig.flex=im.checkbox('Flex map',rig.flex)
 hint('Color shows displacement from the original shape after box translation and rotation are removed. Red reaches the selected scale.')
 im.same_line()
 im.set_next_item_width(max(60,min(170,width-340)))
 _,rig.limit=im.slider_float('##range',rig.limit,.001,10.,'%.3f mm',im.SliderFlags_.logarithmic|im.SliderFlags_.always_clamp)
 hint('Full scale. Changes color only. No displacement amplification.')
 im.same_line();_,rig.trace=im.checkbox('Rest',rig.trace)
 hint('Dashed outline of the panel at rest and location of maximum displacement.')
 if width>460:
  im.same_line()
  im.text_colored(blue,label+'   /   %.4f mm peak'%mm[peak])
  hint('Largest displacement on this outer skin, including any loose pieces. The scroll measures the bass shell.')
 im.end()
 if rig.flex:
  x=left+182;y=bottom-33
  colors=[0xff482504,0xffbcba05,0xff26aeff,0xff053fff]
  d.add_rect_filled((x-7,y-6),(x+212,y+26),0xdd291707,4)
  for j in range(3):
   lo,hi=colors[j:j+2]
   d.add_rect_filled_multi_color((x+32*j,y+4),(x+32*(j+1),y+14),lo,hi,hi,lo)
  d.add_text((x+104,y+1),ink,'0 - %.4g mm'%rig.limit)

 if width>=550:
  gauge(d,w,h,left,bottom,sec,rig,last,tick,ids,delta,mm)

def gauge(d,w,h,left,bottom,sec,rig,last,tick,ids,delta,mm):
 # Sample a particular material point, not whichever surface moves under the cursor.
 io=im.get_io()
 if im.is_key_pressed(im.Key.p,False) and not (io.want_text_input or io.want_capture_mouse):
  xy=grabber.project(rig.tracker.points[rig.tracker.lookup[ids]],last,w,h)
  mouse=np.asarray(tuple(io.mouse_pos))
  nearest=int(np.argmin(np.linalg.norm(xy-mouse,axis=1)))
  if np.linalg.norm(xy[nearest]-mouse)<65 and nearest!=rig.measure:rig.measure=nearest
  else:rig.measure=None
  rig.series=[]
 x=left+415;y=bottom-39
 if rig.measure is None:
  d.add_rect_filled((x,y),(x+224,y+31),0xd02a1b09,4)
  d.add_text((x+9,y+7),ink,'P    Watch point under cursor')
  return
 k=rig.measure
 if k>=len(ids):rig.measure=None;return
 p=rig.tracker.points[rig.tracker.lookup[ids[k]]]
 u,v=grabber.project(p[None,:],last,w,h)[0]
 if 0<u<w and 0<v<h:
  d.add_circle((u,v),10,0xee191107,24,4.)
  d.add_circle((u,v),10,0xfff4fcff,24,1.6)
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   d.add_line((u+dx*5,v+dy*5),(u+dx*15,v+dy*15),0xffffffff,1.8)
 trace=rig.series
 if trace and tick<trace[-1][0]:trace.clear()
 if not trace or tick!=trace[-1][0]:
  trace.append((tick,mm[k]))
  del trace[:-240]
 y-=35
 d.add_rect_filled((x,y),(x+360,y+69),0xf02a1b09,4)
 d.add_text((x+8,y+6),mint,'#%d   %.4f mm'%(ids[k],mm[k]))
 d.add_text((x+190,y+6),ink,'%.2f ms    P   clear'%((tick-trace[0][0])/48))
 d.add_rect_filled((x+8,y+27),(x+352,y+62),0xff1e1304)
 scale=max(.0001,max(val for _,val in trace))
 for i in range(1,6):
  d.add_line((x+8+57*i,y+27),(x+8+57*i,y+62),0x60457975)
 def point(t,value):return (x+8+344*(t-trace[0][0])/max(1,tick-trace[0][0]),y+61-33*value/scale)
 for a,b in zip(trace,trace[1:]):d.add_line(point(*a),point(*b),mint,1.55)
 d.add_circle_filled(point(*trace[-1]),2.5,mint)

def hammer(w,h,rig,disabled,fire):
 if w<875:return
 im.set_next_window_pos((259,180 if w>=1540 and h>=875 else 45))
 im.set_next_window_size((min(584,w-490),0))
 im.begin('##press',flags=im.WindowFlags_.no_decoration|im.WindowFlags_.no_saved_settings)
 im.text_colored(blue,'Spoke')
 im.same_line();im.set_next_item_width(72)
 _,which=im.slider_int('##rib',rig.spoke+1,1,6,'%d',im.SliderFlags_.always_clamp)
 rig.spoke=which-1
 im.same_line();im.set_next_item_width(min(153,w-785))
 _,rig.squeeze=im.slider_float('##crimp',rig.squeeze,5.,500.,'%.0f m/s',im.SliderFlags_.always_clamp)
 hint('Inward velocity impulse on each side of one rib. High settings can destroy the basket.')
 im.same_line()
 im.begin_disabled(disabled)
 if im.button('Strike rib'):fire()
 im.end_disabled()
 hint('Single opposing impact on the applied basket. No reset. Only hard chip collisions can spark.')
 if w>1020:
  im.same_line()
  im.text_colored(amber,'Full 3D only' if disabled else '%d spark bursts'%rig.tracker.bursts)
 im.end()
