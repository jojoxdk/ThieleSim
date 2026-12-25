"""Immediate-mode equipment faceplates. All dials and patch positions are interactive."""
from imgui_bundle import imgui as ui
import math,random
from functools import lru_cache
@lru_cache(None)
def rgb(h):
 return int(h[0:2],16)+(int(h[2:4],16)<<8)+(int(h[4:6],16)<<16)+0xff000000
def panel(w,h,seed=4):
 global d,x,y
 d=ui.get_window_draw_list();x,y=ui.get_cursor_screen_pos()
 def shade(cx,cy,w,h,a,b):
  d.add_rect_filled_multi_color((x+cx,y+cy),(x+cx+w,y+cy+h),rgb(a),rgb(a),rgb(b),rgb(b))
 rect(-2,-2,w+4,h+4,'26282b',4);shade(0,0,w,h,'f7efdf','bcae95')
 rng=random.Random(seed)
 for j in range(int(h)):
  col=(0xffffff if j%2 else 0x080706)+(rng.randint(3,29)<<24)
  start=rng.randint(-300,int(w))
  d.add_line((x+max(0,start),y+j),(x+min(w,start+rng.randint(300,780)),y+j),col)
 for j in range(int(w*.68)):
  xx=rng.uniform(1,w-4);yy=rng.uniform(1,h-2) if j%3 else rng.choice([2,h-6])+rng.random()*3
  d.add_line((x+xx,y+yy),(x+xx+rng.uniform(.2,4),y+yy-rng.random()),0x49313a41 if j%2 else 0x66ffffff)
 for u in [8,w-8]:
  for v in [8,h-8]:
   disk(u,v+1,4,'e3e4df');disk(u,v,4,'353739');disk(u,v,3,'959799')
   line(u-2,v+2,u+2,v-2,'45473e',1.5)
 ui.dummy((w,h))
def rect(a,b,w,h,c,r=0):d.add_rect_filled((x+a,y+b),(x+a+w,y+b+h),rgb(c),r)
def line(a,b,c,e,k,t=1):d.add_line((x+a,y+b),(x+c,y+e),rgb(k),t)
def disk(a,b,r,c):d.add_circle_filled((x+a,y+b),r,rgb(c),max(12,int(r*1.7)))
def text(a,b,s,c='272d30',center=False):
 if center:a-=ui.calc_text_size(s).x*.5
 d.add_text((x+a,y+b),rgb(c),s)
def hit(a,b,w,h,key,tip=''):
 pos=ui.get_cursor_screen_pos();ui.set_cursor_screen_pos((x+a,y+b))
 clicked=ui.invisible_button(key,(w,h));active=ui.is_item_active()
 if ui.is_item_hovered():
  ui.set_mouse_cursor(ui.MouseCursor_.hand)
  if tip:ui.set_tooltip(tip)
 ui.set_cursor_screen_pos(pos);ui.dummy((0,0))
 return clicked,active
def dial(cx,cy,r,t,key,caption):
 disk(cx+2,cy+5,r+4,'525657');disk(cx,cy,r+4,'292c30')
 for j in range(31):
  a=math.radians(135+9*j);u,v=math.cos(a),math.sin(a)
  z=r+(12 if j%5==0 else 9)
  line(cx+u*(r+5),cy+v*(r+5),cx+u*z,cy+v*z,'903218' if j>=26 else '222426',2 if j%5==0 else 1)
 for j in range(110):
  a=math.tau*j/110;u,v=math.cos(a),math.sin(a)
  line(cx+u*r,cy+v*r,cx+u*(r-6),cy+v*(r-6),'c7cbcb' if j%2 else '636661',2)
 disk(cx,cy,r-4,'f4f5ef')
 for j in range(100):
  a=j*.062832;z=int(186+30*math.sin(a*3)+18*math.cos(a*7))
  d.add_triangle_filled((x+cx,y+cy),(x+cx+(r-5)*math.cos(a),y+cy+(r-5)*math.sin(a)),(x+cx+(r-5)*math.cos(a+.085),y+cy+(r-5)*math.sin(a+.085)),rgb('%02x%02x%02x'%(z,z,z-4)))
 a=math.radians(135+270*t);u,v=math.cos(a),math.sin(a)
 line(cx+u*(r*.44),cy+v*(r*.44),cx+u*(r-2),cy+v*(r-2),'282c31',4)
 line(cx+u*(r*.53),cy+v*(r*.53),cx+u*(r-3),cy+v*(r-3),'ff702c',2)
 text(cx,cy+r+6,caption,center=True)
 _,on=hit(cx-r,cy-r,r*2,r*2,key,'Drag up or down. Hold Shift for fine adjustment.')
 if on:t=max(0,min(1,t-ui.get_io().mouse_delta.y/(1200 if ui.get_io().key_shift else 200)))
 return t
def meter(cx,cy,v,label):
 rect(cx-76,cy-83,152,87,'e2dfd5',6);rect(cx-76,cy-85,152,87,'242926',6)
 rect(cx-70,cy-79,140,75,'9e7947',4);rect(cx-69,cy-75,138,71,'f3d8a0',4)
 d.add_rect_filled_multi_color((x+cx-68,y+cy-74),(x+cx+68,y+cy-5),rgb('dcad5d'),rgb('e4b86b'),rgb('fff2b0'),rgb('fff4c4'))
 for j in range(41):
  a=-2.42+j*.0425
  def point(r):return cx+r*math.cos(a),cy+r*math.sin(a)
  line(*point(54),*point(61 if j%5==0 else 57),'ab301b' if j>=32 else '332715',1.6)
  if j%10==0:
   i,k=point(45);text(i,k-7,str(j//10),'4c3920',True)
 text(cx,cy-25,label,'43321a',True)
 a=-2.42+1.7*min(1,v)
 line(cx,cy-4,cx+65*math.cos(a),cy+65*math.sin(a),'a6290b',2)
 rect(cx-18,cy-9,36,7,'28221e',3)
def scope(w,h,signals,labels):
 panel(w,h)
 rect(16,12,w-32,h-24,'2d3635',9);rect(20,16,w-40,h-32,'092326',7)
 for j in range(11):
  u=24+j*(w-48)/10;line(u,19,u,h-18,'224749')
 for j in range(9):
  v=20+j*(h-40)/8;line(23,v,w-23,v,'224749')
 for j,values in enumerate(signals):
  c=['70febb','ffbf59','81cdff'][j];span=(h-38)/len(signals)
  ym=19+span*(.5+j)
  pk=max(1e-6,float(abs(values).max()))
  compact=h<100
  text(26,ym-7 if compact else ym-span*.5,labels[j]+'   %.3g'%float(abs(values).max()),c)
  start=124 if compact else 24
  pts=[(x+start+i*(w-start-24)/159,y+ym-.30*span*float(values[int(i*(len(values)-1)/159)])/pk+4) for i in range(160)]
  d.add_polyline(pts,rgb(c),1.35,0)
def amp(w,level,amps,source,plug,power):
 panel(w,170);text(24,11,'T H I E L E S I M     /     PA - 11     •     POWER AMPLIFIER')
 meter(98,126,abs(amps)/4,'A');meter(258,126,abs(source)/40,'V  x10')
 rect(26,137,297,20,'252a2b',3)
 for j in range(36):
  lit=abs(amps)>.02*1.17**j
  rect(33+8*j,141,6,11,('eb5a30' if j>29 else 'ffc54d' if j>23 else '9bf575') if lit else '3b4940')
 t=dial(407,79,45,math.log1p(level)/math.log(1001),'volume','AMP DRIVE')
 rect(362,143,90,19,'211e19',3);text(407,145,'%.2f V'%level,'ffae4e',True)
 rect(483,13,w-497,145,'333737',5);text(497,20,'OUTLET    /    SIM ONLY','e2dfcc')
 for j,label in enumerate(['AMP','120 V','230 V']):
  u=527+j*70
  disk(u,71,26,'171b1b');disk(u,71,23,'b8b5a8');disk(u,71,20,'dedccf')
  if j==1:
   for dx in [-7,7]:rect(u+dx-2,60,4,13,'282824',1)
   disk(u,80,3,'39362e')
  else:
   for dx in [-8,8]:disk(u+dx,71,4,'2d2d29')
  text(u+(18 if j==0 else 0),99,label,'f4f3e9',True)
  if hit(u-30,43,60,72,'port'+str(j),'Patch speaker to '+['amplifier','virtual 60 Hz supply','virtual 50 Hz supply'][j])[0]:plug=j;power=False
 u=527+plug*70
 disk(u,71,20,'101315');disk(u,70,17,'454b4d');disk(u,69,14,'1c2020')
 for color,size,offset in [('0d1010',13,3),('b84217',10,0),('f78045',3,-2)]:
  d.add_bezier_cubic((x+u,y+70+offset),(x+u+4,y+126+offset),(x+505,y+106+offset),(x+504,y+162+offset),rgb(color),size,32)
 rect(w-128,122,103,27,'1c201f',4);bulb(d,x+w-113,y+135,'amp',float(power))
 text(w-64,128,'ON   |   I' if power else 'OFF   |   O','f9f2da',True)
 if hit(w-128,122,103,27,'switch','Switch simulated supply')[0]:power=not power
 return math.expm1(t*math.log(1001)),plug,power

def digits(x0,y0,value,color):
 paths=[(3,0,16,0),(18,2,18,16),(18,20,18,34),(16,36,3,36),(1,34,1,20),(1,16,1,2),(3,18,16,18)]
 for char in value:
  if char=='.':disk(x0-3,y0+35,2,color);x0+=4;continue
  bits=['012345','12','01643','01623','5612','05623','056423','012','0123456','012356'][int(char)] if char.isdigit() else ''
  for j,(a,b,c,e) in enumerate(paths):
   line(x0+a,y0+b,x0+c,y0+e,color if str(j) in bits else '283c34',3)
  x0+=25
def tuner(w,hz,drive,clip,enabled):
 panel(w,139,19)
 rect(16,13,w-32,112,'242a2b',5)
 text(32,22,'S G - 3 0 0     /     LOW FREQUENCY GENERATOR','d5d6cc')
 rect(30,43,182,66,'0b1517',4);digits(42,57,'%05.1f'%hz,'93fac0')
 text(174,76,'Hz','74c895')
 for j in range(11):
  line(305+j*24,56,305+j*24,80 if j%2==0 else 69,'dde0cc',1.5)
  if j%2==0:text(305+j*24,84,str(j*30),'c4c9c1',True)
  for i in range(1,5):
   if j<10:line(305+j*24+i*4.8,56,305+j*24+i*4.8,62,'898d83')
 u=305+hz*.8
 rect(300,45,250,8,'101318');line(u,44,u,84,'ff7742',3);rect(u-4,43,9,9,'ffe1a0',2)
 text(306,21,'TUNING    /    Hz','dbded9')
 t=dial(258,70,29,(hz-8)/292,'tune','')
 _,drag=hit(299,40,258,57,'scale','Drag across the scale to tune')
 if drag:t=max(0,min(1,((ui.get_io().mouse_pos.x-x-305)/.8-8)/292))
 for j in range(14):rect(576+j*9,27,4,30,'121415',2)
 for j,word in enumerate(['DRIVE','LIMIT']):
  u=584+j*64;bulb(d,x+u,y+87,word,float(bool(drive if not j else clip)))
  text(u+10,80,word,'dfded5')
 for j,v in enumerate([20,40,55,80,120,200]):
  u=304+j*41;rect(u,103,37,17,'a6aba6' if abs(hz-v)>.1 else 'ffd17e',2)
  text(u+18,104,str(v),center=True)
  if hit(u,100,36,21,'preset'+str(v))[0]:t=(v-8)/292
 return 8+292*t if enabled else hz


def impact_panel(w,velocity,fractures,debonds,mass,level,current,freq,paused):
 panel(w,128,77)
 # The frequency display is also available in the signal generator.
 compact=w<1046
 shift=220 if compact else 0
 if not compact:
  rect(16,14,200,100,'212827',4)
  text(29,20,'TS   /   EXCITER','b1bdb4')
  rect(28,41,173,58,'09191a',4)
  digits(38,53,'%05.1f'%min(999.9,freq),'a0fad2')
  text(168,68,'Hz','7fe7b7')
 tune=dial(275-shift,63,34,(freq-8.)/492,'freq','TUNE')
 gain=dial(395-shift,63,39,math.log1p(level)/math.log(1001.),'drive','%.2f V'%level)
 meter(543-shift,102,abs(current)/4.,'A')
 line(641-shift,9,641-shift,119,'626569',2)
 rect(656-shift,12,w-674+shift,105,'2c3438',4)
 text(672-shift,18,'IMPACT    /    FERRITE','eff5ee')
 rect(670-shift,39,170,35,'0e1f21',4)
 text(681-shift,48,'%.1f m/s     %.3f N s'%(velocity,velocity*mass),'91f7ba')
 text(672-shift,82,'%d cracks   %d bonds out'%(fractures,debonds),'ffcd8c' if fractures+debonds else 'd8e0d6')
 v=dial(895-shift,62,30,velocity/50,'impact-level','SHOCK')
 for i,(label,color) in enumerate([('VIEW','c6d0ce'),('STRIKE','ee8641')]):
  rect(965-shift,24+i*43,68,34,'12191c',5)
  rect(967-shift,25+i*43,64,29,color,4)
  text(999-shift,32+i*43,label,'212424',True)
 view=hit(965-shift,24,68,34,'focus-post','Inspect terminals and magnet')[0]
 fire=hit(965-shift,67,68,34,'hit-post','Apply a radial impulse to one sector. Does not reset existing damage.')[0]
 return 8+492*tune,math.expm1(gain*math.log(1001)),v*50,view,fire

# Segoe MDL2 Assets ships with Windows. Keep the text label on small keys.
symbols={'Run':0xe768,'Play':0xe768,'Play take':0xe768,'Pause':0xe769,'Step':0xe893,'Stop':0xe71a,'Finish now':0xe71a,
 'Repair':0xe90f,'Design':0xe70f,'Edit design':0xe70f,'Bake / replay':0xe7c8,'Bake fresh':0xe7c8,
 'Record here':0xe7c8,'Hide':0xe73f,'Views':0xe8a9,'All views':0xe8a9,'Home':0xe80f,
 'New speaker':0xe710,'Physical Microphone':0xe720,'Virtual Microphone':0xe722,'Frame mic':0xe722,'Half travel':0xe9d9,'Section view':0xe8b3,'Save PNG':0xe722,'Circle':0xea3a,'Point':0xe8b0,'Orbit':0xe7ad,'Nodes':0xe8a7,
 'Music':0xe8d6,'Replay':0xe8ee,'Damage':0xe7ba,'Meters':0xe9d2,'Tests':0xe8ef,
 'Receiver':0xe7f5,'Amplifier':0xe767,'Advanced':0xe713,'Takes':0xe8b7,'Faults':0xe7ba,
 'Apply to workbench':0xe73e,'Cancel':0xe711,'Restore design':0xe7a7,'Save / update':0xe74e,
 'Cut power':0xe7e8,'Restore power':0xe7e8,'Open file...':0xe8e5,'Inspect coil':0xe721}
def key(label,size=(0,0),selected=False):
 # Use the native button for focus, repeat and disabled state.
 name=label.split('  ')[0]
 glyph=symbols.get(name)
 width=ui.calc_text_size(label).x
 if glyph and size[0]==0:size=(width+34,size[1])
 clicked=ui.button(label,size)
 x,y=ui.get_item_rect_min();r,b=ui.get_item_rect_max()
 if r-x<width+23:glyph=None
 d=ui.get_window_draw_list()
 down=selected or ui.is_item_active()
 top,base=('968b76','e6dac2') if down else ('fff8df','e3b774') if ui.is_item_hovered() else ('fffdf0','c2b59e')
 if name=='Finish now':
  top,base=('f6a345','d67b29') if down else ('fff3a6','ffaf44') if ui.is_item_hovered() else ('ffeab2','efab54')
 d.add_rect_filled((x,y),(r,b),rgb('494236'),4)
 d.add_rect_filled((x+1,y+1),(r-1,b-1),rgb('807567' if down else 'a99e89'),3)
 d.add_rect_filled_multi_color((x+2,y+2),(r-2,b-3),rgb(top),rgb(top),rgb(base),rgb(base))
 d.add_line((x+3,y+2),(r-3,y+2),rgb('655a47' if down else 'ffffff'))
 cy=(b+y)/2+int(down)
 cx=round((x+r-width-(19 if glyph else 0))/2)
 color=ui.get_color_u32(ui.Col_.text)
 if glyph and name in ('Run','Play take','Play'):
  d.add_triangle_filled((cx+2,cy-7),(cx+2,cy+7),(cx+14,cy),rgb('126537'))
  cx+=19
 elif glyph and name in ('Finish now','Stop'):
  d.add_rect_filled((cx,cy-7),(cx+14,cy+7),rgb('a02818'),2)
  cx+=19
 elif glyph and name in ('Bake / replay','Record here','Bake fresh'):
  d.add_circle_filled((cx+7,cy),5,rgb('b32c1a'))
  cx+=19
 elif glyph:
  ui.push_font(icon_font,14)
  d.add_text((cx,cy-7),color,chr(glyph))
  ui.pop_font();cx+=19
 d.add_text((cx,cy-7),color,label)
 if selected:
  d.add_line((x+5,b-3),(r-5,b-3),rgb('105447'),3)
  d.add_line((x+6,b-3),(r-6,b-3),rgb('91ffbf'),1)
 return clicked

def brushed():
 d=ui.get_window_draw_list()
 x,y=ui.get_window_pos();w,h=ui.get_window_size()
 d.add_rect_filled_multi_color((x+1,y+1),(x+w-1,y+h-1),rgb('f0e7d6'),rgb('cabfa9'),rgb('baa88f'),rgb('d7cbb5'))
 d.add_line((x+1,y+1),(x+w-1,y+1),rgb('fff6dd'),2)
 d.add_line((x,y+h-2),(x+w,y+h-2),rgb('766953'),2)
 for i in range(2,int(h)-1):
  shade=(i*137)%22
  d.add_line((x+1,y+i),(x+w-1,y+i),(shade<<24)+(0xffffff if i%2 else 0x061320))

def receiver(w,p,stats,plug,running,limit):
 panel(w,128)
 freq,level=map(float,p[0,:2])
 volts,amps,pressure=stats[0,:3]
 meter(106,106,abs(float(amps))/4,'AMPERES')
 meter(274,106,abs(float(volts))/40,'V  x10')
 text(390,18,'THIELESIM     /     TS - 29')
 text(390,50,'POWER')
 bulb(d,x+463,y+57,'power',float(running and not p[9,1]))
 if hit(381,42,102,32,'power','Cut or restore drive')[0]:p[9,1]=1-p[9,1]
 text(390,89,'OUTLET' if plug else 'AMPLIFIER')

 initial=math.log(max(8,freq)/8)/math.log(limit/8)
 t=dial(580,57,37,initial,'tune','FREQUENCY')
 if t!=initial:p[0,0]=8*(limit/8)**t
 spacing=(w-875)/6
 emf=stats[3,9];watts=volts*amps
 for i,(label,val) in enumerate([('GENERATOR','%.1f Hz'%freq),('DRIVE','%.2f V'%level),('PRESSURE','%+.2f Pa'%pressure),('CONE','%+.3f mm'%(stats[0,6]*1000)),('BACK EMF','%+.2f V'%emf),('INPUT','%+.4g W'%watts)]):
  u=678+spacing*i
  text(u+spacing/2,23,label,center=True)
  rect(u+6,46,spacing-12,50,'4b443a',5);rect(u+8,48,spacing-16,46,'101c17',4)
  d.add_rect_filled_multi_color((x+u+10,y+49),(x+u+spacing-10,y+70),0x393f675d,0x253f675d,0x063f675d,0x063f675d)
  color=('7beeff','ffce70','99ffae','ffab88','bbadff','ffe58a')[i]
  ui.push_font(display_font,min(23,(spacing-28)/(len(val)*.56)));text(u+spacing/2,55,val,color,True);ui.pop_font()
  levelBar=(initial,math.log1p(level)/math.log(1001),abs(pressure)/500,abs(stats[0,6])/.01,abs(emf)/20,math.log1p(abs(watts))/math.log(1001))[i]
  for j in range(28):
   pitch=(spacing-42)/28
   rect(u+21+j*pitch,84,pitch-2,4,('ff735d' if j>=25 else color) if j<28*levelBar else '293c35')
 if ui.is_mouse_hovering_rect((x+678+4*spacing,y+20),(x+678+6*spacing,y+96)):ui.set_tooltip('Bass channel   /   Back EMF and instantaneous input power (V × A). Negative watts indicate returned energy.')
 initial=math.log1p(level)/math.log(1001)
 gain=dial(w-96,58,44,initial,'gain','VOLUME')
 if gain!=initial:p[0,1]=math.expm1(gain*math.log(1001))

def readout(rows):
 d=ui.get_window_draw_list()
 x,y=ui.get_cursor_screen_pos()
 w=ui.get_content_region_avail().x;h=23*len(rows)+16
 d.add_rect_filled((x,y+2),(x+w,y+h+2),rgb('fcf0d8'),5)
 d.add_rect_filled((x,y),(x+w,y+h),rgb('463c32'),5)
 d.add_rect_filled((x+2,y+2),(x+w-2,y+h-2),rgb('0c1917'),4)
 d.add_rect_filled_multi_color((x+4,y+4),(x+w-4,y+h*.56),0x573c645e,0x372a4738,0x002a4738,0x003c645e)
 for i,(name,value,*_) in enumerate(rows):
  top=y+11+i*23
  color=rows[i][2] if len(rows[i])>2 else ('8aefac','ffc867','82e3ff','b2b2ff','ffab88','ffdc8c','91f7cb')[i%7]
  d.add_text((x+12,top),rgb(color),name)
  ui.push_font(display_font,17)
  d.add_text((x+w-12-ui.calc_text_size(value).x,top-1),rgb(color),value)
  ui.pop_font()
 ui.dummy((w,h))

def lighting(style,width):
 d=ui.get_window_draw_list()
 x,y=ui.get_cursor_screen_pos()
 ui.dummy((22,22))
 d.add_circle_filled((x+10,y+8),7,rgb('44372a'))
 d.add_circle_filled((x+10,y+8),5,rgb(('fffbd4','ffd06b','ff9439','9adfff')[style+1]))
 for h in (15,18):d.add_line((x+7,y+h),(x+13,y+h),rgb('483c2e'),2)
 ui.same_line();ui.set_next_item_width(width-27)
 names=['Fullbright','Softbox','Warm','Rim light']
 _,v=ui.slider_int('##lights',style+1,0,3,names[style+1],ui.SliderFlags_.no_input)
 if ui.is_item_hovered():ui.set_tooltip('Lighting   /   '+'   ·   '.join(names))
 return v-1

# Approximate a filament's thermal lag. Light output rises much faster
# than temperature, with an amber afterglow as the filament cools.
filaments={}
def bulb(d,x,y,name,target):
 now=ui.get_time()
 last,t=filaments.get(name,(now,0.))
 t+=(target-t)*(-math.expm1(-(now-last)/(.055 if target>t else .15)))
 filaments[name]=now,t
 v=t**3
 for r,alpha in ((15,30),(10,65)):
  d.add_circle_filled((x,y),r,(int(alpha*v)<<24)|0x003189ff)
 d.add_circle_filled((x,y),7,rgb('372c23'))
 d.add_circle_filled((x,y),5,0xff000000|int(89+166*t)|int(62+134*v)<<8|int(36+45*v)<<16)
 d.add_circle_filled((x-1,y-1),3,(int(235*v)<<24)|0x009be9ff)
 d.add_circle_filled((x-2,y-2),1,0x99ffffff)

def condition(stats):
 if stats[67,15]:return 'OPEN','ff7762'
 if stats[1,8]>0:return 'SHORTED','ff9263'
 if stats[73,6] or stats[67,7] or stats[73,8]:return 'DAMAGED','ffcb61'
 return 'HEALTHY','96ffb6'

def status(stats,live):
 d=ui.get_window_draw_list()
 x,y=ui.get_cursor_screen_pos();w=ui.get_content_region_avail().x
 label,color=('LIVE','90edff') if live else condition(stats)
 d.add_rect_filled((x,y),(x+w,y+25),rgb('0c1917'),4)
 d.add_text((x+9,y+5),rgb(color),label)
 amps='%+.2f A'%stats[0,1]
 d.add_text((x+w-34-ui.calc_text_size(amps).x,y+5),rgb('8eeffa'),amps)
 bulb(d,x+w-16,y+12,'temperature',min(1.,max(0.,(stats[1,4]-23)/75))**.4)
 ui.dummy((w,25))
 if ui.is_item_hovered():ui.set_tooltip('Bass winding   %.1f C   /   %.2f ohm'%(stats[1,4],stats[1,0]))

def immunity(width,p):
 ui.push_font(display_font,14);ui.text('COIL\nIMMUNITY');ui.pop_font()
 mask=int(p[10,3])
 names=['Wire','Heat','Pull','Tube','Coat','Leads']
 tips=['Keep the winding continuous','Protect winding glue against heat','Prevent winding peel under tension','Prevent former ignition','Protect wire enamel','Protect the braided leads']
 d=ui.get_window_draw_list()
 for j,label in enumerate(names):
  ui.same_line();ui.set_cursor_pos_y(5)
  if ui.invisible_button('##protect'+label,((width-101)/6,37)):mask^=1<<j
  x,y=ui.get_item_rect_min();r,b=ui.get_item_rect_max()
  cx=(x+r)/2;cy=y+11
  on=mask&(1<<j)
  d.add_rect_filled((x,y),(r,b),rgb('423934'),4)
  top,base=('254d48','3f7366') if on else ('fff7dd','e8b975' if ui.is_item_hovered() else 'b8ad98')
  d.add_rect_filled_multi_color((x+2,y+2),(r-2,b-2),rgb(top),rgb(top),rgb(base),rgb(base))
  c=rgb('bdffda' if on else '282823')
  def stroke(points):
   for (a,h),(u,v) in zip(points,points[1:]):d.add_line((cx+a,cy+h),(cx+u,cy+v),c,1.6)
  if j==0:
   for i in (-5,0,5):d.add_circle((cx+i,cy),4,c,14,1.5)
  elif j==1:
   for i in (-5,0,5):stroke([(i-1,5),(i+1,1),(i-1,-2),(i+1,-6)])
  elif j==2:
   for i in (-1,1):stroke([(i,0),(i*9,0),(i*5,-4),(i*9,0),(i*5,4)])
  elif j==3:
   for h in (-4,4):d.add_ellipse((cx,cy+h),(6,2),c,0.,16,1.4)
   for i in (-6,6):stroke([(i,-4),(i,4)])
  elif j==4:stroke([(0,-6),(6,-4),(5,2),(0,6),(-5,2),(-6,-4),(0,-6)])
  else:
   for i in (-1,1):stroke([(k*3,3*i*math.sin(k*1.6)) for k in range(-3,4)])
  ui.push_font(display_font,13)
  d.add_text((cx-ui.calc_text_size(label).x/2,y+19),c,label)
  ui.pop_font()
  if ui.is_item_hovered():ui.set_tooltip(tips[j]+'   /   '+('Protected' if on else 'Off'))
 p[10,3]=mask

def spl(source,db):
 w=ui.get_content_region_avail().x
 d=ui.get_window_draw_list()
 x,y=ui.get_cursor_screen_pos()
 d.add_rect_filled((x,y),(x+w,y+104),rgb('554c3b'),6)
 d.add_rect_filled((x+2,y+2),(x+w-2,y+102),rgb('081917'),5)
 d.add_rect_filled_multi_color((x+4,y+4),(x+w-4,y+53),0x443a635f,0x2a396357,0x003c645e,0x003c645e)
 d.add_text((x+14,y+11),rgb('86d5cf'),source)
 d.add_text((x+14,y+33),rgb('ffcf82'),'dB SPL')
 value='--.-' if db is None else '-inf' if not math.isfinite(db) else '%.1f'%db
 ui.push_font(display_font,48)
 d.add_text((x+w-15-ui.calc_text_size(value).x,y+5),rgb('a6ffbf'),value)
 ui.pop_font()
 pitch=(w-30)/48
 for j in range(48):
  tint='73f2ba' if j<32 else 'ffc467' if j<40 else 'ff7453'
  u=x+15+j*pitch
  d.add_rect_filled((u,y+62),(u+pitch-1.5,y+77),rgb(tint if db is not None and db>20+2.5*j else '253a34'),1)
 for j in range(7):
  label=str(20+20*j)
  d.add_text((x+15+j*8*pitch-ui.calc_text_size(label).x/2,y+81),rgb('99b3aa'),label)
 ui.dummy((w,104))
 if ui.is_item_hovered():ui.set_tooltip('Estimated unweighted RMS at the mic, referenced to 20 microPa. Whole take when stopped, up to 125 ms during playback or recording. Listen volume has no effect.')
