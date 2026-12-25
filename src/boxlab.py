from materials import cone_names
from sections import gauges
"""Design library with a GPU workbench draft and small-signal graphs."""
from designs import *
import rack,activity,views
from imgui_bundle import imgui as im
from render import view,history,buf,U,kernels,q
import time,sys,assembly
from pathlib import Path
folder=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'Designs'
saveName='My speaker';message='';applyNow=False
filterText=""
def network_controls():
 global b,index
 im.set_next_item_width(-1)
 changed,layout=im.combo('##network',b.layout,chambers.names)
 if changed:
  pair=b.pair
  if layout in (1,11) and pair in (1,2):pair=3
  b=chambers.configure(b,layout,pair)
  index=library_index(b);fields.clear()
 if not b.layout:return
 if b.layout==7:im.text('2 drivers   /   opposed into centre')
 else:
  options=[0,3] if b.layout in (1,11) else range(4)
  im.set_next_item_width(-1)
  change,ix=im.combo('##pair',options.index(b.pair),[chambers.pairs[i] for i in options])
  if change:
   b=chambers.configure(b,b.layout,options[ix]);fields.clear()
 v=chambers.volumes(b)
 if v[1]:param('front_l','Front L',.001,25000,'%.3f',True)
 if v[2]:param('middle_l','Centre L',.001,25000,'%.3f',True)
 for i,j in chambers.ports(b):
  title=['Rear','Front','Centre'][i]
  im.text_colored(blue,title+'  >  '+('Room' if j<0 else ['Rear','Front','Centre'][j]))
  param('bore_'+'abc'[i],'Bore mm##'+title,1,12000,'%.1f',True)
  param('duct_'+'abc'[i],'Length mm##'+title,1,12000,'%.1f',True)
 if b.layout in (8,9,10):
  param('path_mm','Path mm',20,25000,'%.1f',True)
  param('bore_a','Throat mm',1,12000,'%.1f',True)
  if b.layout!=8:param('flare','Area ratio',1,25,'%.2f')
 im.text_wrapped('Full 3D   /   estimated air loading. External ducts. Matching drivers on parallel feeds.')
 if b.layout==1:im.text_wrapped('Finite mounting panel with ideal rear isolation.')
 if chambers.error(b):im.text_colored(red,chambers.error(b))

def change_loading(d,kind):
 d=replace(d,capacitor=0.,resistance=0.,layout=0,pair=0)
 # Carry driver, panel, volume and T/S edits across enclosure changes.
 if kind in (1,2):
  stock=next((x for x in library if x.driver==d.driver and x.kind==kind),None)
  width,gap,length=(stock.w,stock.gap,stock.length) if stock else (round(d.outer*.23,1),7.,max(2*d.wall,35.))
  return replace(d,kind=kind,w=width,gap=gap,length=length)
 return replace(d,kind=kind,w=0.,gap=0.,length=0.)

def recall(file):
 global index,b,hz,volts,message,saveName
 try:
  d,f,v=assembly.load(file)
  index=library_index(d)
  b,hz,volts=d,f,v
  if file.stem!='Last applied':saveName=file.stem
  message='Loaded '+file.stem
 except Exception as exc:message='Load failed  '+str(exc)
def fresh_name(base):
 name=base
 number=1
 while (folder/(name+'.json')).exists():
  number+=1
  name=f'{base} {number}'
 return name

def store_design():
 global message
 try:
  if not saveName.strip() or len(saveName)>48 or any(c not in ' -_.' and not c.isalnum() for c in saveName) or saveName.strip().lower()=='last applied':raise ValueError('Choose a short filename')
  target=folder/(saveName.strip()+'.json')
  warning='Click again to replace '+target.name
  if target.exists() and message!=warning:
   message=warning
   return
  assembly.save(target,b,hz,volts)
  message='Saved in Designs'
 except Exception as exc:message='Save failed  '+str(exc)

dragging=False;motion='';reset=False;buildError=''
opened=False
index=0;b=library[0];hz=58.;volts=2.83;hold=None;mode=0
yaw=.42;pitch=.16;zoom=1.;cut=False;animate=True
blue=(.025,.2,.67,1);red=(.76,.12,.01,1);green=(.01,.38,.18,1)
def select(i):
 global index,b,hz,volts,zoom,message,yaw,pitch
 message=""
 yaw,pitch=(-.91,.105) if library[i].special else views.portrait_angle(library[i],34)
 index=i;b=library[i];hz,volts=b.audition;zoom=1.
def panel(title,x,y,w,h):
 im.set_next_window_pos((x,y));im.set_next_window_size((w,h))
 im.push_style_color(im.Col_.text,(1,1,1,1))
 im.begin(title,flags=im.WindowFlags_.no_move|im.WindowFlags_.no_collapse|im.WindowFlags_.no_resize|im.WindowFlags_.no_saved_settings)
 im.pop_style_color()
def slider(label,v,lo,hi,form='%.2f',log=False):
 im.set_next_item_width(max(88,im.get_content_region_avail().x-110))
 flags=im.SliderFlags_.always_clamp|(im.SliderFlags_.logarithmic if log else 0)
 return max(lo,min(hi,im.slider_float(label,float(v),lo,hi,form,flags)[1]))
def param(attr,*args):
 global b
 value=getattr(b,attr)
 lo,hi=args[1:3]
 # Preserve imported dimensions beyond the normal dial range.
 v=slider(args[0],value,min(lo,value),max(hi,value),*args[3:])
 if abs(v-getattr(b,attr))>1.e-5:b=replace(b,**{attr:v})
def chart():
 global hz,mode,hold
 labels=['SPL at 1 m / dB','Impedance / ohm','Cone / mm','Passive / mm' if b.kind==3 else 'Vent / m/s','Pressure / Pa','Phase / deg','Delay / ms']
 if im.get_content_region_avail().x<1000:
  im.set_next_item_width(165)
  _,mode=im.combo('##quantity',mode,labels)
 else:
  for j,title in enumerate(labels):
   if j:im.same_line()
   if im.button(('> ' if mode==j else '')+title):mode=j
 im.same_line()
 if im.button('Pin A'):hold=(b,volts)
 if hold:
  im.same_line()
  if im.button('Clear A'):hold=None
 x,y=im.get_cursor_screen_pos();width,height=im.get_content_region_avail();height=max(96,height)
 im.invisible_button('trace',(width,height))
 d=im.get_window_draw_list();d.add_rect_filled((x,y),(x+width,y+height),0xff211912,4)
 l=x+51;r=x+width-20;t=y+30;bottom=y+height-25
 def fx(f):return l+(r-l)*math.log(f/10)/math.log(b.max_hz/10)
 if im.is_item_active():hz=10*(b.max_hz/10)**min(1,max(0,(im.get_io().mouse_pos.x-l)/max(1,r-l)))
 series=[(b,volts,0xff9bff70)]
 if hold and not (mode==3 and (b.kind==3)!=(hold[0].kind==3)):series.insert(0,(*hold,0xff54bcff))
 top=max(float(curves(des,v,b.max_hz)[mode].max()) for des,v,col in series)
 top=math.ceil(top/5)*5+5 if mode==0 else max(.1,top*1.12)
 low=top-60 if mode==0 else 0
 if mode==5:low,top=-180.,180.
 if mode==6:low=min(0.,1.1*min(float(curves(des,v,b.max_hz)[mode].min()) for des,v,col in series))
 def fy(n):return bottom-(bottom-t)*(n-low)/(top-low)
 for f in [10,15,20,30,40,50,70,100,150,200,300,400,500,750,1000,1500,2000,3000,5000,7500,10000]:
  if f>b.max_hz:continue
  a=fx(f);d.add_line((a,t),(a,bottom),0xff443523);d.add_text((a-8,bottom+4),0xffcec5a9,str(f))
 for val in np.linspace(low,top,6):
  a=fy(val);d.add_line((l,a),(r,a),0xff51422c);d.add_text((x+5,a-7),0xffcec5a9,'%.3g'%val)
 for des,v,col in series:
  pts=[(l+i*(r-l)/(len(freq)-1),float(fy(max(low,n)))) for i,n in enumerate(curves(des,v,b.max_hz)[mode])]
  if mode==5:
   # Wrapped phase jumps are not physical slopes.
   for u,w in zip(pts,pts[1:]):
    if abs(u[1]-w[1])<(bottom-t)*.5:d.add_line(u,w,col,2.)
  else:d.add_polyline(pts,col,2.,0)
  d.add_text((l+(0 if col==0xff9bff70 else (r-l)*.52),y+6),col,'%s   %s   %.2f V    %.2f'%(DATA[des.driver][0],des.alignment,v,response(des,hz,v)[mode]))
 if mode==2 or (mode==3 and b.kind==3):
  limit=b.xmax if mode==2 else b.pr.xmax*1000
  if limit<top:d.add_line((l,fy(limit)),(r,fy(limit)),0xff4945ff,1.5)
 d.add_line((fx(max(10,hz)),t),(fx(max(10,hz)),bottom),0xfff6fffb,1.5)
# Keep incomplete keystrokes out of the shared Design and the preview solver.
guided=False
cooling_focus=False
fields={}
templates=sorted({d.driver:i for i,d in reversed(list(enumerate(library))) if not d.printed}.values(),key=lambda i:library[i].outer)
driver_fields=[
 ('outer','Frame mm','Outside diameter of the mounting flange'),
 ('fs','Fs Hz','Free-air resonance'),('sd','Sd cm²','Effective piston area'),
 ('xmax','Xmax mm','One-way linear travel'),('vas','Vas L','Equivalent compliance volume'),
 ('qm','Qms','Mechanical quality factor'),('qe','Qes','Electrical quality factor'),
 ('rated_w','Rated W','Driver power rating from your data sheet. Zero means unknown.'),
 ('re','Re ohm','DC resistance'),('le','Le mH','Coil inductance')]

def new_speaker():
 global guided,saveName,message,cut,zoom,b
 guided=True;fields.clear();cut=False;zoom=1.;message=''
 if b.moulded and not b.printed:
  message='Using the selected main driver in a standard panel frame.'
  b=chambers.configure(b,2)
 saveName=fresh_name('New speaker')

def field_input(key,label,value,bounds,tip=''):
 lo,hi=bounds
 text=fields.get(key,str(value))
 y=im.get_cursor_screen_pos().y
 im.set_next_item_width(max(70,im.get_content_region_avail().x-133))
 changed,text=im.input_text('##field-'+key,text,im.InputTextFlags_.auto_select_all|im.InputTextFlags_.chars_scientific)
 if changed:fields[key]=text
 try:v=float(text)
 except ValueError:v=math.nan
 valid=lo<=v<=hi
 hovered=im.is_item_hovered()
 im.same_line()
 x=im.get_cursor_screen_pos().x
 rack.bulb(im.get_window_draw_list(),x+7,y+11,'field-'+key,float(not valid))
 im.dummy((15,20));im.same_line()
 im.text_colored(blue if valid else red,label)
 if hovered or im.is_item_hovered():im.set_tooltip((tip+'\n' if tip else '')+'Range %g to %g'%(lo,hi))
 if not valid:im.text_colored(red,'%s needs %g to %g'%(label,lo,hi))
 return v if valid else None

def check_lamp(label,okay):
 x,y=im.get_cursor_screen_pos()
 rack.bulb(im.get_window_draw_list(),x+8,y+9,'check-'+label,float(not okay))
 im.dummy((18,18));im.same_line()
 im.text_colored(green if okay else red,label+('   OK' if okay else '   CHECK'))

# Cabinet sketches are built from the same loading choices as the solver.
def loading_keys(kind):
 draw=im.get_window_draw_list()
 width=(im.get_content_region_avail().x-15)/4
 for j,(title,tip) in enumerate(zip(('Sealed','Round','Slot','Passive'),(
  'No vent. A simple starting point.', 'A circular bass reflex tube.', 'A rectangular bass reflex duct.', 'A second diaphragm driven by air pressure.'))):
  if j:im.same_line()
  x,y=im.get_cursor_screen_pos()
  im.invisible_button('##loadkey'+str(j),(width,76))
  if im.is_item_clicked():kind=j
  over=im.is_item_hovered()
  if over:im.set_tooltip(tip)
  selected=kind==j
  draw.add_rect_filled((x,y),(x+width,y+76),rack.rgb('695c47'),4)
  draw.add_rect_filled((x+1,y+1),(x+width-1,y+74),rack.rgb('15302d' if selected else 'fff4d6' if over else 'eee4d1'),4)
  ink=rack.rgb('abffcc' if selected else '453d32')
  cx=x+width/2
  draw.add_rect((cx-16,y+7),(cx+16,y+50),ink,3,1.5)
  for r in (10,4):draw.add_circle((cx,y+22),r,ink,24,1.5)
  if j==1:draw.add_circle((cx,y+41),5,ink,20,1.7)
  if j==2:draw.add_rect((cx-11,y+39),(cx+11,y+44),ink,0,1.6)
  if j==3:draw.add_circle((cx,y+41),7,ink,20,2.)
  draw.add_text((cx-im.calc_text_size(title).x/2,y+55),ink,title)
 return kind

favorites=[next(i for i,d in enumerate(library) if DATA[d.driver][0]==name and (d.kind==kind)) for name,kind in (
 ('DMA45-4',0),('W3-1876S',3),('ND91-4',1),('SIG150-4',0),('DC160-8',1),('DCS205-4',0),('RSS265HF-4',1),('12PR320',0),('RSS460HO-4',1))]

banks=[('Popular',favorites),('Subwoofers',[i for i,b in enumerate(library) if b.trim in (4,5,6,7,8) and not b.moulded])]
bank=0
clear_width=.62
def quick_drivers(side,cw):
 global guided,bank
 im.set_next_window_pos((side+15,8));im.set_next_window_size((cw,82))
 im.begin('##driverbank',flags=im.WindowFlags_.no_decoration|im.WindowFlags_.no_move|im.WindowFlags_.no_saved_settings)
 d=im.get_window_draw_list()
 if rack.key('Subs  >' if bank==0 else '<  Popular',(79,63)):bank=1-bank
 if im.is_item_hovered():im.set_tooltip('Switch between popular drivers and high-excursion subs')
 entries=banks[bank][1]
 width=(im.get_content_region_avail().x-84-5*(len(entries)-1))/len(entries)
 for j,i in enumerate(entries):
  im.same_line()
  spec=library[i];x,y=im.get_cursor_screen_pos()
  im.invisible_button('##preset'+str(i),(width,65))
  if im.is_item_clicked():
   select(i);fields.clear()
  over=im.is_item_hovered()
  if over:im.set_tooltip('Start from '+spec.name+'\nReplaces draft values. Apply to change the workbench.')
  chosen=b.driver==spec.driver
  d.add_rect_filled((x,y),(x+width,y+65),rack.rgb('423a30'),5)
  d.add_rect_filled((x+1,y+1),(x+width-1,y+62),rack.rgb('122c28' if chosen else 'fff3d1' if over else 'e6dac4'),4)
  ink=rack.rgb('a5ffcc' if chosen else '312b23')
  name=DATA[spec.driver][0]
  if im.calc_text_size(name).x>width-3:name=name.split()[-1]
  if im.calc_text_size(name).x>width-3:name=name[:max(2,int(width/8)-1)]+'…'
  d.add_text((x+(width-im.calc_text_size(name).x)/2,y+42),ink,name)
  cx=x+width*.29;cy=y+21;r=10+min(7.,spec.outer/46.)
  for size,tint in [(r,'191716'),(.87*r,'4a4a49'),(.7*r,'18191b'),(.59*r,'777771' if spec.cone==3 else '373839'),(.26*r,'121412')]:
   d.add_circle_filled((cx,cy),size,rack.rgb(tint),28)
  d.add_circle((cx,cy),r,rack.rgb('8d887e'),28,1.)
  if width>=68:d.add_text((x+width*.5,y+14),ink,spec.diameter)
  rack.bulb(d,x+width-11,y+10,'driver'+str(i),float(chosen))
 im.end()

def diaphragm_names(design):
 return ['Formed PET',*cone_names[1:]] if design.bare else cone_names

def choose_finish(value):
 width=(im.get_content_region_avail().x-10)/3
 plated=b.family=='opposed'
 options=[('Rose gold','ce9276'),('Pearl','faf9f6'),('Black','22232a')] if plated else [('Raw','bd9768'),('Walnut','7b4025'),('Slate','424b50')]
 for k,(label,color) in enumerate(options):
  if k:im.same_line()
  x,y=im.get_cursor_screen_pos()
  if rack.key(label,(width,32),value==k):value=k
  d=im.get_window_draw_list()
  d.add_rect_filled((x+5,y+7),(x+15,y+24),rack.rgb(color),2)
  if plated:continue
  for t in range(9,23,4):d.add_line((x+5,y+t),(x+15,y+t-1),0x31000000)
 return value


def print_import():
 global b,message,guided,saveName,index,hz,volts
 import os,printmesh
 if rack.key('Prints folder',(112,25)):
  try:
   printmesh.folder.mkdir(exist_ok=True)
   sheet=printmesh.folder/'Orbit-Sketches.png'
   if not sheet.exists():
    with printmesh.ZipFile(printmesh.archive) as z:sheet.write_bytes(z.read(sheet.name))
   os.startfile(printmesh.folder)
  except OSError as exc:message=str(exc)
 im.same_line();im.set_next_item_width(-1)
 if im.begin_combo('##import','STL / 3MF'):
  files=sorted(p.name for p in printmesh.folder.glob('*') if p.suffix.lower() in ('.stl','.3mf'))
  if not files:im.text_wrapped('Put your mesh in Prints. Use mm for STL.')
  for name in files:
   if im.selectable(name,name==b.print_file)[0]:
    try:
     template=b if not b.moulded else next(d for d in library if d.driver==b.driver and not d.moulded)
     candidate=printmesh.custom(chambers.configure(template,0),name)
     b=candidate;index=-1;guided=False;fields.clear()
     hz,volts=b.audition
     saveName=fresh_name('Imported speaker')
     message='Set the mounting face and center below. Enter net air volume.'
    except StopIteration:message='Choose a conventional driver before importing.'
    except Exception as exc:message=str(exc)
  im.end_combo()

from concurrent.futures import ThreadPoolExecutor
# Mesh simplification uses shared native scratch space. Serialize print jobs.
print_jobs=ThreadPoolExecutor(max_workers=1)
inspection=None
def check_print(b):
 import printcheck
 future=print_jobs.submit(printcheck.audit,b)
 activity.start(future,'Air check / '+(b.alias or b.print_file),'CHECKING','Checking mesh and air path')
 return b,future

def print_settings():
 global b,inspection,message
 im.text_colored(blue,'PRINTED    /    '+(b.alias or b.print_file))
 im.set_next_item_width(150)
 changed,stock=im.combo('Filament',b.panel-8,[p.name for p in assembly.panels[8:]])
 if changed:b=replace(b,panel=8+stock)
 if b.print_id==11:
  changed,angle=im.combo('Hinge',b.angle//12,['0 degrees','12 degrees','24 degrees'])
  if changed:b=replace(b,angle=12*angle,alias='Arc Tilt '+str(12*angle)+'°')
 if b.print_file:
  im.text_wrapped(b.print_file)
  if b.print_file.lower().endswith('.3mf'):
   try:profile=printmesh.profile(b.print_file)
   except (ValueError,OSError):profile={}
   if profile:
    im.text_wrapped('3MF   '+', '.join((assembly.panels[v].name if k=='panel' else f'{k} {v:g}') for k,v in profile.items()))
    if rack.key('Use 3MF settings',(-1,24)):b=replace(b,**profile)
   else:im.text_wrapped('No supported 3MF profile. Check print settings.')
  im.set_next_item_width(120)
  changed,front=im.combo('Baffle normal',b.front,['+Z','-Z','+Y','-Y','+X','-X'])
  if changed:b=printmesh.custom(b,b.print_file,front)
  for key in ('cx','cy','cz'):
   im.set_next_item_width(130)
   changed,value=im.input_float('Center '+key[-1].upper()+' mm',getattr(b,key),.1,1.,'%.3f')
   if changed and math.isfinite(value):b=replace(b,**{key:value})
  im.set_next_item_width(142)
  changed,kind=im.combo('Loading',b.kind,['Sealed','Round','Slot'])
  if changed:b=replace(b,kind=kind,w=max(12,b.w),gap=max(4,b.gap),length=max(20,b.length))
 if inspection and inspection[0]!=b:
  activity.discard(inspection[1]);inspection=None
 if inspection and not inspection[1].done():
  im.text_colored(blue,'Checking mesh and air path...')
 elif rack.key('Check mesh & air path',(-1,27)):
  inspection=check_print(b)
 if inspection and inspection[1].done():
  try:info=inspection[1].result()
  except Exception as exc:
   message=str(exc);inspection=None;return
  ok=info['center_clear'] and info['reaches_exterior']==info['expected_vent']
  check_lamp('Air path',ok)
  im.text('Grid %.2f mm    Overlap %.2f mL'%(info['grid_mm'],info['overlap_ml']))
  im.text_wrapped('Open to outside' if info['reaches_exterior'] else 'No open path at this spacing')
  if info['trapped_litres']:im.text('Enclosed %.3f L'%info['trapped_litres'])
  im.text_wrapped('An open path can be a leak or vent. Check narrow gaps in section.')
 param('V','Net air L',.005,500,'%.3f',True)
 if b.area:im.text_wrapped('Equivalent vent. Bore and length affect air response only.')
 im.text('%.2f layer   %.2f line   %d walls   %g%%'%(b.layer,b.line,b.walls,b.infill))
 if im.collapsing_header('Print profile & coupons'):
  im.set_next_item_width(158)
  changed,axis=im.combo('Layer normal',b.layer_axis,['Print bed','Driver X','Driver Y','Driver Z'])
  if changed:b=replace(b,layer_axis=axis)
  if im.is_item_hovered():im.set_tooltip('Print bed follows the source parts. An override uses one direction for every part in speaker coordinates.')
  param('line','Line mm',.1,2.,'%.2f')
  param('layer','Layer mm',.04,b.line,'%.2f')
  im.set_next_item_width(140)
  changed,walls=im.slider_int('Perimeters',b.walls,1,12)
  if changed:b=replace(b,walls=walls)
  param('infill','Infill %',0,100,'%.0f')
  param('seam','Seam deg',-180.,180.,'%.0f')
  param('bond','Z / XY',.05,1.25,'%.2f')
  param('moisture','Wet fraction',0,1,'%.2f')
  param('ambient','Initial C',-20.,100.,'%.1f')
  param('coupon','XY MPa',0.,200.,'%.1f')
  im.text_wrapped('Zero uses estimated strength. Individual beads and service life are unresolved.')


def apply_panel(side,invalid):
 global applyNow
 im.set_next_window_pos((8,8));im.set_next_window_size((side,82))
 im.begin('##workbench_action',flags=im.WindowFlags_.no_decoration|im.WindowFlags_.no_move|im.WindowFlags_.no_saved_settings)
 rack.brushed()
 im.begin_disabled(invalid)
 clicked=im.button('Apply to workbench     Enter',(-1,46))
 x,y,r,bottom=(*im.get_item_rect_min(),*im.get_item_rect_max())
 d=im.get_window_draw_list()
 down=im.is_item_active()
 top,base=('827e73','605d55') if invalid else ('095345','117962') if down else ('18976b','075e4e') if im.is_item_hovered() else ('12795c','064739')
 d.add_rect_filled((x,y),(r,bottom),rack.rgb('252d27'),5)
 d.add_rect_filled_multi_color((x+2,y+2),(r-2,bottom-3),rack.rgb(top),rack.rgb(top),rack.rgb(base),rack.rgb(base))
 d.add_line((x+3,y+2),(r-4,y+2),rack.rgb('abb5ab' if invalid else '74efb7'))
 cy=(y+bottom)/2+int(down)
 white=rack.rgb('fffbee')
 d.add_triangle_filled((x+14,cy-8),(x+14,cy+8),(x+26,cy),rack.rgb('c6c4bc' if invalid else 'b6ffac'))
 im.push_font(bold,17 if r-x>265 else 14)
 d.add_text((x+36,cy-im.get_font_size()/2),white,'Apply to workbench')
 im.pop_font()
 if r-x>245:
  d.add_rect((r-58,cy-12),(r-10,cy+12),rack.rgb('c2dfce'),4)
  d.add_text((r-52,cy-7),white,'Enter')
 im.end_disabled()
 if invalid:im.text_colored(red,'Check the design before applying.')
 else:im.text_colored(blue,'Resets motion and damage.')
 if not invalid and (clicked or (im.is_key_pressed(im.Key.enter,False) and not im.get_io().want_text_input)):
  applyNow=True
 im.end()

def guided_panels(w,h,side):
 global b,index,guided,opened,hz,volts,applyNow,saveName,message,cut,animate,reset
 panel('New speaker',8,96,side,h-104)
 if rack.key('Library',(86,27)):guided=False
 im.same_line()
 if rack.key('Cancel     F4',(-1,27)):opened=False
 im.text_colored(blue,'01    DRIVER')
 im.set_next_item_width(-1)
 chosen,t=im.combo('##starter',next(j for j,i in enumerate(templates) if library[i].driver==b.driver),
                   [library[i].diameter+'  '+DATA[library[i].driver][0] for i in templates])
 if chosen:
  layout,pair=b.layout,b.pair
  select(templates[t]);fields.clear()
  if layout or b.moulded:
   b=chambers.configure(b,layout or 2,pair)
   if families.get(DATA[b.driver][0]) in ('phones','horn','opposed') or library[templates[t]].special:
    message='Main driver data in a conventional panel frame. Special shell and auxiliary units removed.'
 im.set_next_item_width(-1)
 changed,alias=im.input_text_with_hint('##alias','Driver name (optional)',b.alias)
 if changed:b=replace(b,alias=alias[:48])
 updates={}
 errors=[]
 def number(key,label,tip='',show=True):
  lo,hi=assembly.limits[key]
  if show:val=field_input(key,label,getattr(b,key),(lo,hi),tip)
  else:
   try:val=float(fields.get(key,getattr(b,key)))
   except ValueError:val=math.nan
  if val is None or not lo<=val<=hi:errors.append(label)
  else:updates[key]=val
 im.set_next_item_width(171)
 changed,cone=im.combo('Cone',b.cone,diaphragm_names(b))
 if changed:updates.update(cone=cone,cone_mm=0.)
 im.set_next_item_width(171)
 changed,roll=im.combo('Surround',b.roll,assembly.rolls)
 if changed:updates['roll']=roll
 im.separator()
 im.text_colored(blue,'02    CABINET')
 print_import()
 im.set_next_item_width(-1)
 if im.begin_combo('##printExamples',b.alias if b.printed else '3D printed enclosures'):
  for i,d in enumerate(library):
   if d.print_id and im.selectable(d.alias,i==index)[0]:
    select(i);fields.clear();guided=False;updates.clear()
  im.end_combo()
 if b.printed:
  im.text_wrapped('Use All controls for print setup.')
  if rack.key('Back to panel cabinet',(-1,24)):
   select(next(i for i in templates if library[i].driver==b.driver));fields.clear()
 if not b.printed:
  im.text_colored(blue,'Enclosure & drivers')
  network_controls()
 kind=b.kind if b.printed or b.layout else loading_keys(b.kind)
 if kind!=b.kind:
  b=change_loading(b,kind)
  for key in ('w','gap','length'):fields.pop(key,None)
 im.set_next_item_width(171)
 changed,stock=im.combo('Material',b.panel,[p.name.split(' /')[0] for p in assembly.panels[:8]]) if not b.printed else (False,b.panel)
 if changed:
  b=replace(b,panel=stock,wall=assembly.panels[stock].mm);fields.pop('wall',None)
 if b.panel<4:updates['finish']=choose_finish(b.finish)
 number('V','Net litres','Usable air volume inside the box')
 if b.area:
  number('w','Bore mm' if b.kind==1 else 'Width mm')
  if b.kind==2:number('gap','Slot gap mm')
  number('length','Duct mm')
 if b.kind==3:
  im.set_next_item_width(171)
  _,updates['radiator']=im.combo('Radiator',b.radiator,[p.name for p in radiators])
  im.set_next_item_width(171)
  _,count=im.combo('Layout',b.quantity-1,['One radiator','Twin radiators'])
  updates['quantity']=count+1
  number('ballast','Extra g each')
 im.separator()
 im.text_colored(blue,'FINE ADJUSTMENTS')
 driverOpen=im.collapsing_header('Driver data    /    Thiele-Small')
 if driverOpen:
  im.text_wrapped('Use the values from your driver data sheet. Amber lamps mark invalid inputs.')
  if rack.key('Restore driver values',(-1,24)):
   src=library[next(i for i in templates if library[i].driver==b.driver)]
   b=replace(b,**{key:getattr(src,key) for key,_,_ in driver_fields})
   for key,_,_ in driver_fields:fields.pop(key,None)
 for spec in driver_fields:number(*spec,show=driverOpen)
 coolingOpen=im.collapsing_header('Motor cooling    /    pole vent')
 number('pole_mm','Bore mm','Zero uses the stock opening. Set 1.2 to 15% of frame diameter.',coolingOpen)
 if coolingOpen:
  im.text('Current bore    %.2f mm'%b.pole_diameter)
  im.text_wrapped('Compare pole and gap airflow under Damage > Cooling. Changing the bore also changes motor mass.')
 cabinetOpen=im.collapsing_header('Construction    /    walls & bracing')
 number('wall','Panel mm',show=cabinetOpen)
 if cabinetOpen and not b.printed and not b.layout:
  _,brace=im.checkbox('Rear battens',bool(b.braced));updates['braced']=int(brace)
  if b.panel in (0,3):
   _,grain=im.checkbox('Rotate grain',bool(b.grain));updates['grain']=int(grain)
  if b.pr_count==2:number('pitch','Pitch mm')
 if im.collapsing_header('Cone thickness'):
  manual=b.cone_mm>0
  if im.checkbox('Set thickness',manual)[0]:updates['cone_mm']=0. if manual else gauges(b)['cone'].mm
  elif manual:updates['cone_mm']=slider('Gauge mm',b.cone_mm,.01 if b.bare else .04,3.,'%.3f',True)
  else:im.text('Estimated   %.3f mm'%gauges(b)['cone'].mm)
 im.end()

 panel('03    Checks & playback',w-side-8,8,side,h-16)
 candidate=replace(b,**updates)
 issue=''
 if not errors:
  if candidate.sd*100>=math.pi*(candidate.outer*.5)**2:issue='Sd exceeds the frame area. Check cm² and mm.'
  else:
   try:assembly.validate(candidate,55,1.)
   except ValueError as exc:issue=str(exc)
 if not errors and not issue:
  if b!=candidate:message=''
  b=candidate;index=library_index(b)
 check_lamp('Data sheet',not errors)
 check_lamp('Geometry',not issue and not errors and not buildError)
 if errors or issue or buildError:
  im.text_wrapped('Check '+', '.join(errors) if errors else issue or buildError)
  im.text_wrapped('Preview and chart show the last usable values.')
  if not errors and issue and not candidate.fit:
   v=candidate.V
   while v<450 and not replace(candidate,V=v).fit:v=min(450,round(1.05*v+.005,3))
   if replace(candidate,V=v).fit and rack.key('Try %.3g litres'%v,(-1,26)):fields['V']=str(v)
 im.separator()
 im.text_colored(blue,'Calculated from the driver')
 _,cms,mass,_,bl=motor(b)
 rack.readout([('OUTSIDE mm','%.0f x %.0f x %.0f'%tuple(b.box())),('TUNING Fb' if b.tuning else 'CLOSED Fc','%.1f Hz'%b.test_hz),('Qts   /   Mms','%.3f    %.2f g'%(b.qt,mass*1000)),('Bl','%.2f T m'%bl),('Cms','%.3f mm/N'%(1000*cms))])
 im.separator()
 f=field_input('hz','Test Hz',round(hz,3),(8,b.max_hz))
 v=field_input('vrms','Drive V RMS',round(volts,4),(0,1000))
 if f is not None:hz=f
 if v is not None:volts=v
 if rack.key('At tuning',(102,25)):
  hz=min(b.max_hz,max(8.,b.test_hz));fields.pop('hz',None)
 im.same_line()
 if rack.key('Half travel',(-1,25)):
  response=solve(b,hz,1.)
  limit=b.xmax/max(response[2],1.e-9)
  if b.pr_count:limit=min(limit,1000*b.pr.xmax/max(response[3],1.e-9))
  volts=min(1000.,.5*limit);fields.pop('vrms',None)
 invalid=bool(issue or errors or buildError or f is None or v is None)
 spl,z,travel,flow,pressure=solve(b,hz,volts)[:5]
 check_lamp('Cone travel',travel<=b.xmax)
 im.text('Peak %.2f / %.2f mm'%(travel,b.xmax))
 im.progress_bar(min(1.,travel/b.xmax),(-1,14),'%.0f%%'%(100*travel/b.xmax))
 if b.pr_count:
  check_lamp('Passive travel',flow<=b.pr.xmax*1000)
  im.text('Peak %.2f / %.2f mm'%(flow,b.pr.xmax*1000))
 if b.area:im.text('Peak vent speed   %.2f m/s'%flow)
 im.text('%.1f dB at 1 m    %.2f ohm'%(spl,z))
 im.text('Rated %s    Xmax %.3g W'%('%g W'%b.rated_w if b.rated_w else 'unknown',b.xmax_watts))
 im.text_wrapped('Linear estimates. Overtravel is allowed.')
 _,cut=im.checkbox('Section view',cut)
 _,animate=im.checkbox('Run preview',animate)
 im.same_line()
 if im.button('Repair'):reset=True
 im.separator()
 im.set_next_item_width(-1)
 renamed,saveName=im.input_text('##customName',saveName)
 if renamed:message=''
 im.begin_disabled(invalid)
 if rack.key('Save / update',(-1,26)):store_design()
 im.end_disabled()
 if rack.key('All controls',(-1,26)):guided=False
 if message:im.text_wrapped(message)
 im.end()
 return spl,invalid


def ui(w,h):
 global filterText,index,b,dragging,reset,applyNow,saveName,message,opened,hz,volts,yaw,pitch,zoom,cut,animate
 side=min(321,int(.245*w));cw=w-2*side-30
 global clear_width
 clear_width=cw/w
 quick_drivers(side,cw)
 if guided:spl,invalid=guided_panels(w,h,side)
 else:
  panel('Design library    ·    %d enclosures'%len(library),8,96,side,h-104)
  if rack.key('Cancel     F4',(105,22)):opened=False
  im.same_line()
  if rack.key('New speaker',(-1,22)):new_speaker()
  im.begin_child('library settings',(0,0))
  if im.button('Overkill 3    /    32 mm + 6-inch PR',(-1,29)):select(next(i for i,d in enumerate(library) if d.driver==13))
  if im.button('W3-1876S    /    twin ND90-PR',(-1,26)):select(HOME)
  if im.button('Nautilus    /    four-way spiral',(-1,27)):select(next(i for i,d in enumerate(library) if d.special))
  if im.button('Devialet    /    Phantom I 108',(-1,27)):select(next(i for i,d in enumerate(library) if d.family=='opposed'))
  if im.button('All speakers' if filterText=='guitar' else 'Guitar combos    /    20 models',(-1,27)):
   if filterText=='guitar':filterText=''
   else:filterText='guitar';select(next(i for i,d in enumerate(library) if d.combo))
  if rack.key('Chamber designs' if filterText!='network' else 'Show all cabinets',(-1,27)):
   filterText='' if filterText=='network' else 'network'
   if filterText:select(next(i for i,d in enumerate(library) if d.layout==5))
  im.set_next_item_width(-1)
  _,filterText=im.input_text_with_hint('##search','Find size, driver or cabinet',filterText)
  im.begin_child('designs',(0,max(120,h-765)),im.ChildFlags_.borders)
  for i,design in enumerate(library):
   model=design.alias or DATA[design.driver][0]
   label=design.diameter+'  '+model+'  /  '+design.alignment
   # Include the manufacturer's domain without changing saved model names.
   domain=DATA[design.driver][-1].partition('://')[2].partition('/')[0]
   search=f'{design.name} {label} {design.family} {domain}'.lower()
   if design.layout:search+=' network'
   if not all(word in search for word in filterText.lower().split()):continue
   if im.selectable(label+'##'+str(i),i==index)[0]:select(i)
   if im.is_item_hovered():im.set_tooltip('%s    /    %.3g L    /    %.1f Hz'%(design.name,design.V,design.test_hz))
  im.end_child()
  im.separator();im.text_colored(blue,'Thiele-Small    /    '+DATA[b.driver][0])
  if b.combo:
   im.text_wrapped(f'{b.combo.speaker}   /   {b.combo.watts} W amp   /   {b.combo.ohms} ohm')
   im.text_wrapped('Estimated voicing and cabinet. '+('Jensen 8 ohm data.' if b.combo.speaker in ('Jensen C10R','Jensen C12K') else 'Estimated T/S.'))
  im.text('Qts  %.3f     |     frame  %.0f mm'%(b.qt,b.outer))
  for attr,name,lo,hi in [('fs','Fs   Hz',10,2000),('qm','Qms',.2,18),('qe','Qes',.1,2),('vas','Vas   L',.002,500),('sd','Sd   cm²',1,1500),('re','Re   ohm',.3,80),('le','Le   mH',0,5),('xmax','Xmax   mm',.01,50)]:
   param(attr,name,lo,hi,'%.3f' if attr=='vas' else '%.2f',attr in ['vas','sd'])
  im.set_next_item_width(144)
  changed,cone=im.combo('Cone',b.cone,diaphragm_names(b))
  if changed:b=replace(b,cone=cone,cone_mm=0.)
  sec=gauges(b)['cone']
  manual=b.cone_mm>0
  if im.checkbox('Set cone thickness',manual)[0]:
   b=replace(b,cone_mm=0. if manual else sec.mm)
  if b.cone_mm:param('cone_mm','Cone mm',.01 if b.bare else .04,3.,'%.3f',True)
  else:im.text('Estimated gauge   %.3f mm'%sec.mm)
  im.text('%.0f g/m²   /   %.2f N/mm yield'%(sec.areal*1000,sec.yield_line*.001))
  im.set_next_item_width(144)
  changed,roll=im.combo('Surround',b.roll,assembly.rolls)
  if changed:b=replace(b,roll=roll)
  if im.is_item_hovered():im.set_tooltip('The response chart uses catalog values. Playback uses calculated mass.')
  global cooling_focus
  if cooling_focus:
   im.set_next_item_open(True)
   im.set_scroll_here_y(.2)
   cooling_focus=False
  if im.collapsing_header('Power & motor cooling'):
   param('rated_w','Rated W',0,10000,'%.1f',True)
   if im.is_item_hovered():im.set_tooltip('Zero means unknown. Check the driver rating after editing.')
   custom=b.pole_mm>0
   if im.checkbox('Custom pole vent',custom)[0]:b=replace(b,pole_mm=0. if custom else b.pole_diameter)
   if b.pole_mm:param('pole_mm','Bore mm',.012*b.outer,.15*b.outer,'%.2f')
   else:im.text('Stock vent   %.2f mm'%b.pole_diameter)
  if index>=0 and rack.key('Restore design',(-1,24)):select(index)
  im.text('Ctrl + click to type a value.')
  im.end_child()
  im.end()
  panel('Cabinet    /    '+b.name,w-side-8,8,side,h-16)
  im.text_colored(blue,'Saved designs')
  im.set_next_item_width(-1)
  renamed,saveName=im.input_text('##filename',saveName)
  if renamed:message=''
  if rack.key('Save / update'):store_design()
  im.same_line();im.set_next_item_width(-1)
  if im.begin_combo('##load','Load saved...'):
   files=sorted(folder.glob('*.json'))
   if not files:im.text('No saved designs yet')
   for path in files:
    if im.selectable(path.stem,path.stem==saveName)[0]:recall(path)
   im.end_combo()

  print_import()
  if message:im.text_wrapped(message)
  if buildError:im.text_colored(red,buildError)
  im.separator()
  if not b.printed:
   im.text_colored(blue,'Enclosure & drivers')
   if b.moulded:im.text_wrapped('Changing layout uses the bass T/S data in a standard panel driver. Original shell and auxiliary units are removed.')
   network_controls()
  if b.layout:
   param('V','Rear litres',.005,25000,'%.3f',True)
   param('wall','Panel mm',2,100,'%.1f')
   param('damping','Air loss',.1,4.,'%.2fx')
   im.set_next_item_width(168)
   changed,stock=im.combo('Panel',b.panel,[p.name.split(' /')[0] for p in assembly.panels[:8]])
   if changed:b=replace(b,panel=stock)
   im.text('%.1f x %.1f x %.1f mm'%tuple(b.box()))
  elif b.printed:print_settings()
  elif b.moulded and not b.special:
   im.text_colored(blue,b.alignment+'    /    %.3g L'%b.V)
   im.text('%.1f x %.1f x %.1f mm'%tuple(b.box()))
   if b.family=='opposed':
    im.text_wrapped('Two active bass motors and a coaxial front pair. Estimated parameters, simple crossover.')
    im.set_next_item_width(168)
    changed,feed=im.combo('Drive',b.feed,b.feed_names)
    if changed:b=replace(b,feed=feed)
   elif b.family=='horn':
    im.text_wrapped('25.4 mm throat, 216 mm flare and 24 air cells. Estimated diaphragm and motor.')
    param('damping','Horn loss',.1,4.,'%.2fx')
   else:
    im.text_wrapped('Bare driver. Formed PET film, bonded leads and a fabric vent. Motor and damping are estimates.' if b.bare else 'Estimated headphone driver in a closed cup with a foam ear pad.')
  elif b.special:
   im.text_colored(blue,'Moulded spiral   /   430 x 1210 x 1105 mm')
   im.text('%.1f L   /   2.99 m bass line'%b.V)
   im.text_wrapped('10 mm reinforced shell on a granite base. Estimated T/S data. Select another preset for panel boxes.')
   param('damping','Wool loss',.1,4.,'%.2fx')
   im.set_next_item_width(168)
   changed,feed=im.combo('Drive',b.feed,feeds)
   if changed:b=replace(b,feed=feed)
   im.text_wrapped('Direct modes bypass the filters. Charts show the bass driver on direct input. Use the workbench for high frequencies.')
  else:
   im.set_next_item_width(168)
   changed,kind=im.combo('Loading',b.kind,(['Open back']+TYPES[1:4]) if b.combo and b.combo.rear else TYPES[:4])
   if changed:
    b=change_loading(b,kind);index=library_index(b)
   im.text_colored(blue,'External size    /    W x H x D')
   im.text('%.1f   x   %.1f   x   %.1f mm'%tuple(b.box()))
   im.set_next_item_width(168)
   changed,panelIndex=im.combo('Panel',b.panel,[p.name.split(' /')[0] for p in assembly.panels[:8]])
   if changed:b=replace(b,panel=panelIndex,wall=assembly.panels[panelIndex].mm)
   changed,brace=im.checkbox('Rear battens',bool(b.braced))
   if changed:b=replace(b,braced=int(brace))
   if b.panel in (0,3):
    im.same_line()
    changed,turned=im.checkbox('Rotate grain',bool(b.grain))
    if changed:b=replace(b,grain=int(turned))
   param('V','Net litres',.005,450.,'%.3f',True);param('wall','Panel mm',2,32,'%.1f')
  if b.kind==0 and not b.moulded and not b.layout:
   if im.checkbox('Series capacitor',bool(b.capacitor))[0]:
    b=replace(b,capacitor=0. if b.capacitor else max(1,round(1.e6/(math.tau*b.re*b.test_hz))))
   if b.capacitor:param('capacitor','C  uF',1,100000,'%.1f',True)
  if b.area:
   if im.checkbox('Resistive insert',bool(b.resistance))[0]:b=replace(b,resistance=0. if b.resistance else 320.)
   if b.resistance:param('resistance','Pa s/m',1,2000,'%.1f',True)
   param('w','Bore mm' if b.kind==1 else 'Width mm',4,400,'%.1f',True)
   if b.kind==2:param('gap','Gap mm',2,95,'%.1f')
   param('length','Duct mm',4,1000,'%.1f',True)
   im.text('Cross section    %.2f cm²'%(b.area*1e4))
   im.text('Effective length    %.1f mm'%(1000*b.effective))
  elif b.kind==3:
   im.set_next_item_width(154)
   changed,profile=im.combo('Radiator',b.radiator,[p.name for p in radiators])
   if changed:b=replace(b,radiator=profile)
   im.set_next_item_width(154)
   changed,count=im.combo('Layout',b.quantity-1,['One below','Left + right'])
   if changed:b=replace(b,quantity=count+1)
   if b.quantity==2:param('pitch','Pitch mm',0,450,'%.1f')
   im.text('Sd %.1f cm²    Cms %.2f mm/N'%(1e4*b.pr.sd,1e3*b.pr.cms))
   param('ballast','Added g each',0,200,'%.1f')
   im.text('Moving mass each    %.1f g'%(1000*b.pr.mass+b.ballast))
  elif not b.moulded and not b.layout:im.text('Closed box    /    no vent')
  if not b.special:im.text_colored(blue,('Nominal Fb' if b.tuning else 'Nominal Fc')+'    %.1f Hz'%b.test_hz)
  if not b.fit or (b.area and b.length<b.wall):im.text_colored(red,'Check depth / duct clearance')
  im.separator();im.text_colored(blue,'Sine generator    /    small signal')
  hz=slider('Frequency Hz',hz,8,b.max_hz,'%.1f',True);volts=slider('Volts RMS',volts,0,1000,'%.2f',True)
  if im.button('At tuning'):hz=b.test_hz
  im.same_line()
  if im.button('2.83 V'):volts=2.83
  if im.is_item_hovered() and b.audition[1]<2.83:im.set_tooltip('Short-throw driver. 2.83 V can exceed Xmax. Restore design for the starting level.')
  im.same_line()
  if im.button('10 V'):volts=10.
  if im.button('Estimate    /    %.3g W at %.1f Hz'%(1.15*b.xmax_watts,b.test_hz),(-1,24)):
   hz=b.test_hz;volts=min(1000.,math.sqrt(1.15)*b.xmax_volts)
   if b.multiway:b=replace(b,feed=1)
  if im.is_item_hovered():im.set_tooltip('Sets RMS voltage from predicted Xmax power per bass channel. Use Tests > 115% power for measured feedback.')
  if b.kind==3:
   if im.button('Long throw    /    15 Hz',(-1,24)):hz=15.;volts=18.5;yaw=1.08;pitch=.08;cut=False
   if im.button('Push passive    /    Fb',(-1,24)):hz=max(10,min(500,b.tuning));volts=18.
  im.separator();im.text_colored(blue,'Linear estimate    /    %.1f Hz'%hz)
  spl,z,x,u,p=solve(b,hz,volts)[:5]
  im.text('Half-space SPL     %.2f dB at 1 m'%spl)
  im.text('Impedance           %.2f ohm'%z)
  im.text('Box pressure        %.2f Pa RMS'%p)
  for name,n,limit in [('Cone',x,b.xmax)]+([('Passive',u,b.pr.xmax*1000)] if b.kind==3 else []):
   im.text_colored(red if n>limit else green,'%s peak    %.2f / %.1f mm'%(name,n,limit))
   im.push_style_color(im.Col_.plot_histogram,red if n>limit else green)
   im.progress_bar(min(1,n/limit),(-1,17),'%.0f%%'%(100*n/limit));im.pop_style_color()
  if b.area or (b.layout and chambers.net(b)[1]):im.text('Port speed    %.2f m/s peak'%u)
  im.separator();im.text_colored(blue,'Section viewer')
  _,cut=im.checkbox('Cut through centre',cut)
  _,animate=im.checkbox('Run GPU physics',animate)
  im.same_line()
  if im.button('Repair draft'):reset=True
  if im.button('Reset view'):yaw,pitch=(-.91,.105) if b.special else views.portrait_angle(b,34);zoom=1.;cut=False
  im.same_line()
  if im.button('Side section'):yaw=1.33;pitch=.06;cut=True
  if b.bare or b.family=='opposed':
   for pos,shot in enumerate(views.portraits):
    if pos:im.same_line()
    if im.button(shot.title):yaw,pitch=views.portrait_angle(b,shot.key);zoom=1.;cut=False
  im.text('Drag to rotate. Scroll to zoom.')

  im.end()
  invalid=bool(buildError)
 apply_panel(side,invalid)
 panel('Linear response    ·    10–%d Hz    ·    Drag to tune'%b.max_hz,side+15,int(h*.71),cw,int(h*.29)-8)
 before=hz;chart();im.end()
 if guided and before!=hz:fields.pop('hz',None)
 io=im.get_io()
 if not io.want_capture_mouse:
  if im.is_mouse_down(0):yaw+=io.mouse_delta.x*.008;pitch=max(-1.4,min(1.4,pitch+io.mouse_delta.y*.008))
  zoom=max(.55,min(4,zoom*1.12**io.mouse_wheel))
 dragging=im.is_any_item_active() and im.is_mouse_down(0)
 d=im.get_background_draw_list()
 d.add_text((side+32,144),0xffacffac,motion)
 d.add_text((side+32,98),0xfff3f8ff,'%s    /    %s      +      %s'%('%02d'%(index+1) if index>=0 else 'Custom',b.diameter+' '+DATA[b.driver][0],b.alignment))
 d.add_text((side+32,121),0xff94c7ff,'%.1f Hz    /    %.2f V RMS    /    %.1f dB'%(hz,volts,spl))

