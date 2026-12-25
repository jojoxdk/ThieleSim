import sys
mcp_mode='--mcp' in sys.argv
if mcp_mode:
 # Keep GPU diagnostics off the MCP stream.
 if sys.stdin is None or sys.stdout is None:
  # A windowed PyInstaller executable has no Python console streams.
  # MCP launchers still pass anonymous pipes via STARTUPINFO.
  import ctypes,msvcrt,os
  def inherited_pipe(slot,mode):
   get=ctypes.windll.kernel32.GetStdHandle
   get.restype=ctypes.c_void_p
   h=get(slot)
   if h in (None,ctypes.c_void_p(-1).value):raise SystemExit('Launch --mcp with redirected input and output')
   flags=os.O_BINARY|(os.O_RDONLY if mode=='rb' else os.O_WRONLY)
   return os.fdopen(msvcrt.open_osfhandle(h,flags),mode)
  protocol_in=inherited_pipe(-10,'rb')
  protocol_out=inherited_pipe(-11,'wb')
  if sys.stderr is None:sys.stderr=open(os.devnull,'w')
 else:
  protocol_in=sys.stdin.buffer
  protocol_out=sys.stdout.buffer
 sys.stdout=sys.stderr
import math
from materials import cone_names
from camera import *
import views
from strike25 import strike
rig=views.Rig()
from experiments import FIRE_RATE,fire_fixture,soak_fixture,overload_volts
import boxlab as boxbench, microphone
from imgui_bundle import imgui as im
from wgpu.utils.imgui import ImguiRenderer
test=mcp_mode or '--test' in sys.argv
if test:
 from rendercanvas.offscreen import RenderCanvas
else:
 from rendercanvas.glfw import RenderCanvas,loop
canvas=RenderCanvas(size=(1920,1080),title='ThieleSim 29.6.0   -   Speaker workbench',update_mode='continuous',max_fps=60)
ctx=canvas.get_wgpu_context()
fmt=ctx.get_preferred_format(adapter);ctx.configure(device=dev,format=fmt)
def ui_scale(w,h):
 # Reflow first, then scale the full instrument face and its hit targets together.
 return min(w/1720,h/960,max(1.,min(w/1920,h/1080)))

def ui_size():
 w,h=canvas.get_logical_size()
 factor=ui_scale(w,h)
 return (w/factor,h/factor) if factor else (1920,1080)

class BenchGui(ImguiRenderer):
 def _on_mouse_move(self,event):
  factor=ui_scale(*canvas.get_logical_size())
  if factor>0:
   self.backend.io.add_mouse_pos_event(event['x']/factor,event['y']/factor)
   if self.backend.io.want_capture_mouse:event['stop_propagation']=True

 def draw(self,rp):
  im.set_current_context(self.imgui_context)
  io=self.backend.io
  io.display_size=ui_size()
  pw,ph=canvas.get_physical_size()
  io.display_framebuffer_scale=(pw/io.display_size.x,ph/io.display_size.y)
  im.new_frame()
  try:ui()
  finally:im.render()
  self.backend.render(im.get_draw_data(),rp)

gui=BenchGui(dev,canvas)
import viewui
browser=viewui.Browser(gui)
screen=dev.create_shader_module(code=source('screen.wgsl'))
sl,sg0=layout([('uniform',view),('read-only-storage',history[0])],2)
_,sg1=layout([('uniform',view),('read-only-storage',history[1])],2)
present=dev.create_render_pipeline(layout=sl,vertex=dict(module=screen,entry_point='vs'),primitive=dict(topology='triangle-list'),fragment=dict(module=screen,entry_point='fs',targets=[dict(format=fmt)]))
style=im.get_style();style.font_size_base=15;style.frame_rounding=4;style.window_padding=(15,14);style.frame_padding=(8,5);style.item_spacing=(7,7)
im.get_io().set_ini_filename(None)
initial=params.copy()
performance=0
running=False;pending=0;section=0;mode=0;steps=8;sample=0;last=None;dirty=True
pivot=np.array([0.,0.,-.022]);yaw=.32;pitch=.24;dist=.92
gun=False;depth=.435;power=3.;grab=False;speed=0;exposure=.77;scale=1.;aa=stat.copy()
controls=0
freeze=False;triggered=False
slot=0;reconstruction=True;portTint=False;glassCone=False;glassRoll=False;veneer=1;lightStyle=0;insideLight=0.
focusProtection=False;photoRequest=False;photoResult='';photoTip='';filmSize=(0,0)
def save_photo():
 # Save the resolved linear scene without copying any desktop or tool windows.
 import zlib,struct,datetime
 global photoResult,photoTip
 try:
  w,h=filmSize
  rgb=np.frombuffer(q.read_buffer(history[slot],0,w*h*32),'f').reshape(h,w,8)[:,:,:3]
  c=np.maximum(rgb*last[5,2],0.)
  mapped=np.clip(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0,1)
  data=np.zeros((h,w*3+1),'u1')
  data[:,1:]=(np.power(mapped,1/2.2)*255+.5).astype('u1').reshape(h,w*3)
  def chunk(name,payload):return struct.pack('>I',len(payload))+name+payload+struct.pack('>I',zlib.crc32(name+payload))
  path=pathlib.Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'Captures'
  path.mkdir(exist_ok=True)
  out=path/(datetime.datetime.now().strftime('ThieleSim-%Y%m%d-%H%M%S-%f')+'.png')
  with out.open('xb') as f:
   f.write(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data.tobytes(),2))+chunk(b'IEND',b''))
  photoTip=str(out);photoResult='Saved to Captures'
 except Exception as exc:
  photoResult='Save failed';photoTip=str(exc)
import recorder,rack,activity
tape=recorder.Tape()
plug=0;lasttick=0.;replaying=False;bench=[]
showMic=True;showAmp=True;scopeOpen=True
def section_title(t):im.spacing();im.text_colored(amber,t);im.separator()
def row(items,w=78,h=28):
 ans=''
 for i,label in enumerate(items):
  if i:im.same_line()
  if rack.key(label,(w,h)):ans=label
 return ans
def slider(name,i,j,l,h,text='%.2f',factor=1):
 im.set_next_item_width(122)
 change,value=im.slider_float(name,float(params[i,j]*factor),l,h,text,im.SliderFlags_.always_clamp)
 if change:params[i,j]=value/factor
MAX_GRIP=1_000_000.
def grip_slider():
 im.set_next_item_width(122)
 params[14,3]=im.slider_float('Grip',float(params[14,3]),50.,MAX_GRIP,'%.0f N/m',im.SliderFlags_.logarithmic|im.SliderFlags_.always_clamp)[1]
 if im.is_item_hovered():im.set_tooltip('Log scale. 10 kN total pull limit. Light nodes have an impulse limit. H heats the surface under the cursor.')
def check(name,x):return im.checkbox(name,bool(x))[1]
def cameraZoom(x,y,w,h,wheel):
 global pivot,dist
 if not wheel:return
 fac=max(1,1.85*h/w)
 m=camera(pivot,yaw,pitch,dist*fac,w,h,0,section)
 new=float(np.clip(dist*math.exp(-.115*np.clip(wheel,-10,10)),.012,6.0))
 tangent=((x-w*.5)*m[1,:3]-(y-h*.5)*m[2,:3])*(m[3,3]/h)
 pivot+=tangent*((dist-new)*fac)
 dist=new
def navigate(w,h,inside):
 global pivot,dist,yaw,pitch
 io=im.get_io()
 if not inside:return False
 x,y=io.mouse_pos;dx,dy=io.mouse_delta
 if im.is_key_pressed(im.Key.c,False) or (tool==0 and im.is_mouse_double_clicked(0)):
  if last is not None:
   rw,rh=map(int,last[:2,3]);k=min(rw-1,int(x*rw/w))+min(rh-1,int(y*rh/h))*rw
   pix=np.frombuffer(q.read_buffer(frame,k*32,32),'f')
   if int(pix[3])%128<80 and 0<pix[7]<16:
    origin,direction=pixel_ray(last,x,y,w,h)
    pivot=rig.pose(section).local(origin+direction*float(pix[7]))
    dist=max(.012,min(dist*.58,float(pix[7])/max(1,1.85*h/w)))
  return True
 if not io.key_alt and not (io.key_shift and im.is_mouse_down(2)):return False
 m=camera(pivot,yaw,pitch,dist,w,h,0,section)
 if im.is_mouse_down(1):
  cameraZoom(w/2,h/2,w,h,-dy*.065)
 elif im.is_mouse_down(0) or im.is_mouse_down(2):
  pivot+=(-dx*m[1,:3]+dy*m[2,:3])*(m[3,3]*dist*max(1,1.85*h/w)/h)
 cameraZoom(x,y,w,h,io.mouse_wheel)
 im.set_mouse_cursor(im.MouseCursor_.resize_all)
 return True
import impact
launcher=0
floorStyle=0
showWinding=False
shotSpeed=42.
shotSpin=0.
steelTarget=False

def plate_center():
 return np.array([0.,.15-active.mesh.H,.16+np.max(active.mesh.p[:,2])])

def input3d(w,h):
 global yaw,pitch,pivot,dist,running,gun,depth,grab,timeline
 io=im.get_io();x,y=io.mouse_pos;dx,dy=io.mouse_delta

 if x<0 or y<0 or x>w or y>h:return
 wheel=io.mouse_wheel
 if im.is_mouse_down(2) or (im.is_mouse_down(0) and not gun):
  yaw-=dx*.007;pitch=np.clip(pitch+dy*.007,-1.56,1.56)
 m=camera(pivot,yaw,pitch,dist*max(1,1.85*h/w),w,h,0);right,up,forward=m[1,:3],m[2,:3],m[3,:3]
 if not gun:cameraZoom(x,y,w,h,wheel)
 for key,vec in [(im.Key.w,forward),(im.Key.s,-forward),(im.Key.a,-right),(im.Key.d,right),(im.Key.e,up),(im.Key.q,-up)]:
  if im.is_key_down(key):pivot+=vec*min(.04,io.delta_time)*dist*.48
 if not gun or replaying or tape.play:return
 pose=rig.pose(section)
 m=optical(pivot,yaw,pitch,dist*max(1,1.85*h/w),w,h,section,mode,pose,rig.parallel,max(active.mesh.W,active.mesh.H,active.mesh.D))
 origin,ray=pixel_ray(m,x,y,w,h)
 if gun:
  d=im.get_foreground_draw_list();d.add_circle((x,y),11,im.get_color_u32(mint),32,2)
  im.set_mouse_cursor(im.MouseCursor_.none)
  d.add_circle_filled((x,y),2,im.get_color_u32(mint))
 axis=rig.tracker.frame['Driver'].rotation[:,2]
 center=rig.tracker.frame['Driver'].world([0.,active.mesh.cy,0.])
 plane=(center-origin)@axis/(ray@axis) if abs(ray@axis)>.1 else -1
 aim=plane if .01<plane<10 else float(np.linalg.norm(m[0,:3]-pose.world(pivot)))
 if launcher:
  if im.is_mouse_clicked(0) or im.is_key_pressed(im.Key.f,False):
   target=plate_center() if steelTarget else None
   distance=aim
   if steelTarget and abs(ray[2])>.01:distance=(target[2]-origin[2])/ray[2]
   start=origin+ray*max(.015,distance-.145)
   impact.launch(active,launcher-1,start,ray*shotSpeed,shotSpin,target)
   running=True;timeline="";grab=False
  return
 if im.is_mouse_clicked(0):
  if timeline=="Cap":timeline=""
  depth=max(.01,aim-max(.038,params[4,3]*2));grab=True;running=True
  if params[5,0]<0:params[6,3]+=1;params[6,:3]=0
  params[5,0]=0
 if grab:
  depth=np.clip(depth+wheel*(.0005 if io.key_shift else .003),.008,10.)
  params[4,:3]=origin+ray*depth
  if im.is_mouse_released(0):grab=False;params[5,0]=1
 if im.is_mouse_clicked(1):
  grab=False;params[5,0]=1 if params[5,0]>=0 else -1
 if im.is_key_pressed(im.Key.f,False):
  params[5,0]=1;params[6,:3]=ray*power;params[6,3]+=1
  params[4,:3]=origin+ray*max(.01,aim-max(.018,params[4,3]*3,active.b.outer*.00055));running=True;grab=False
import random
fonts=im.get_io().fonts
im.get_io().font_default=fonts.add_font_from_file_ttf('C:/Windows/Fonts/tahoma.ttf',14)
rack.icon_font=fonts.add_font_from_file_ttf('C:/Windows/Fonts/segmdl2.ttf',14)
rack.display_font=fonts.add_font_from_file_ttf('C:/Windows/Fonts/consolab.ttf',24)
boxbench.bold=bold=fonts.add_font_from_file_ttf('C:/Windows/Fonts/tahomabd.ttf',14)
style.font_size_base=14;style.window_rounding=5;style.frame_rounding=3
style.window_padding=(9,8);style.item_spacing=(5,5);style.frame_padding=(5,4)
style.window_border_size=2;style.frame_border_size=1;style.scrollbar_size=13

blue=(.09,.30,.25,1);ink=(.13,.11,.08,1);white=(1,1,1,1);mint=(.3,1,.56,1)
amber=(.58,.19,.035,1);aqua=blue;muted=(.32,.28,.23,1)
style.window_rounding=0;style.window_border_size=1
for key,hexcode in dict(text='272118',text_disabled='706757',title_bg='554b3e',title_bg_active='41372f',
 window_bg='d7cbb6',child_bg='e2d9c6',popup_bg='f4eddd',border='796e5b',border_shadow='fff7df',
 button='eee6d5',button_hovered='fff5cf',button_active='eab16b',frame_bg='f6f2e7',
 frame_bg_hovered='fff8df',frame_bg_active='ffebbd',slider_grab='8f6940',slider_grab_active='ae511c',
 check_mark='236448',header='b4d2bc',header_hovered='fff5cf',header_active='efbc7a',
 separator='a49780',text_selected_bg='b4d2bc',scrollbar_bg='c8bba4',scrollbar_grab='847860',plot_lines='23534b').items():
 style.set_color_(getattr(im.Col_,key),tuple(v/255 for v in bytes.fromhex(hexcode))+(1.,))
im.get_io().config_windows_move_from_title_bar_only=True
prevSize=None;tool=0;diagnostics=True;hide=False;held=-1;pinned=False;offset=np.zeros(3)
timeline=''
powerRun=None
import grabber
brushMode=0;brushRadius=42.
picked=np.empty(0,int)
def release():
 global held,pinned,picked
 held=-1;pinned=False;params[15,3]=-1;picked=np.empty(0,int)
def pick(x,y,w,h):
 rw,rh=int(last[0,3]),int(last[1,3])
 i=min(rw-1,int(x*rw/w))+rw*min(rh-1,int(y*rh/h))
 pixel=np.frombuffer(q.read_buffer(frame,i*32,32),'f')
 tag=int(pixel[3])%128;j=int(pixel[3])//128
 return j if tag<80 and j<n and N[j,3]>0 else -1
def position(j):
 return np.frombuffer(q.read_buffer(state,j*64,16),'f')[:3].copy()
def nodes_input(w,h):
 global depth,held,offset,pinned,running,hint,dist,yaw,pitch,pivot,picked,brushRadius,grab
 io=im.get_io();x,y=io.mouse_pos
 if held>=0 and not pinned and not im.is_mouse_down(0):release()
 if grab and not im.is_mouse_down(0):grab=False;params[5,0]=1
 if im.is_key_pressed(im.Key.escape):release()
 inside=not io.want_capture_mouse and 0<=x<w and 0<=y<h
 if inside and im.is_key_down(im.Key.h) and not io.want_text_input:
  if active.live:switch_mode(False);return
  if replaying or tape.play:
   im.set_tooltip('Stop playback to use the heat probe.')
   return
  hit=pick(x,y,w,h) if last is not None else -1
  if hit>=0:
   params[17,0]=-hit-1;running=True
   node=np.frombuffer(q.read_buffer(state,64*hit+32,32),'f')
   temp=node[0]
   label=active.mesh.labels[hit]
   spent='   /   spent' if node[2]>=.999 else ''
   im.get_foreground_draw_list().add_circle((x,y),13,0xff2694ff,24,2)
   im.set_tooltip('Heat probe   |   %s   %.0f C%s'%(label,temp,spent))
  else:im.set_tooltip('Heat probe   |   no movable surface')
  return
 if navigate(w,h,inside):return
 if tool!=1:
  if inside:input3d(w,h)
  return
 if replaying or last is None or (not inside and held<0):return
 m=last;eye=m[0,:3];right,up,forward=m[1,:3],m[2,:3],m[3,:3]
 eye,ray=pixel_ray(m,x,y,w,h)
 if inside and im.is_mouse_down(2):
  yaw-=io.mouse_delta.x*.007;pitch=np.clip(pitch+io.mouse_delta.y*.007,-1.56,1.56)
 if inside:
  for k,vec in [(im.Key.w,forward),(im.Key.s,-forward),(im.Key.a,-right),(im.Key.d,right),(im.Key.e,up),(im.Key.q,-up)]:
   if im.is_key_down(k):pivot+=(vec@rig.pose(section).rotation)*min(.04,io.delta_time)*dist*.48
  wheel=np.clip(io.mouse_wheel,-12,12)
  if wheel:
   if io.key_ctrl and brushMode and held<0:brushRadius=float(np.clip(brushRadius*1.14**wheel,6,220))
   elif io.key_shift or io.key_alt:
    if held>=0 and not pinned and not io.key_alt:depth=float(np.clip(depth-(.0001 if io.key_ctrl else .003)*wheel,.002,6.))
    else:dist=float(np.clip(dist*math.exp(-wheel*.095),.012,6.))
   else:params[14,3]=np.clip(params[14,3]*1.28**wheel,50,MAX_GRIP)
  if im.is_mouse_clicked(0):release()
 d=im.get_foreground_draw_list()
 color=im.get_color_u32(mint if not pinned else (1,.68,.09,1))
 if held<0 and inside:
  if brushMode:
   ids,pts,screenXY=grabber.select(x,y,brushRadius,m,w,h)
   d.add_circle_filled((x,y),brushRadius,im.get_color_u32((.2,1.,.72,.065)),64)
   d.add_circle((x,y),brushRadius,color,64,1.6)
   for p in screenXY:d.add_circle_filled(tuple(p),2.2,color,8)
  else:
   j=pick(x,y,w,h) if im.is_mouse_clicked(0) else -1
   ids=np.array([j],int) if j>=0 else np.empty(0,int)
   if not hide:d.add_circle((x,y),7,color,16,1.5)
  if im.is_mouse_clicked(0) and len(ids):
   picked=ids;held=int(ids[0])
   point=grabber.bind(picked,pts) if brushMode else position(held)
   depth=float(np.dot(point-eye,ray));offset=point-eye-depth*ray;running=True
  shown=len(ids)
 else:shown=len(picked)
 if inside and im.is_mouse_clicked(1) and held>=0:
  if pinned:release();return
  pinned=True
 if held>=0:
  if inside and not pinned:
   params[15,:3]=eye+ray*depth+offset;params[15,3]=-2 if brushMode else held
  points=grabber.positions()[picked] if brushMode else position(held)[None,:]
  xy=grabber.project(np.vstack([points,points.mean(0),params[15,:3]]),m,w,h)
  a,b=map(tuple,xy[-2:])
  for p in xy[:-2]:d.add_circle_filled(tuple(p),2.45,color,8)
  d.add_line(a,b,color,2);d.add_circle(a,7,color,20,2);d.add_circle_filled(b,3,color)
  if brushMode:d.add_circle(b,brushRadius,color,64,1.3)
  tx,ty=b
 else:tx,ty=x,y
 if inside and not hide:
  desc=('Pinned   ' if pinned else '')+('%d nodes'%shown if brushMode else ('Node %d'%held if held>=0 else 'Point'))
  text=desc+'    %.0f N/m'%params[14,3]
  width=im.calc_text_size(text).x
  lx=float(np.clip(tx+14,4,w-width-20));ly=float(np.clip(ty+18,4,h-28))
  d.add_rect_filled((lx,ly),(lx+width+14,ly+23),im.get_color_u32((.018,.05,.08,.93)),4)
  d.add_text((lx+7,ly+4),color,text)

def group(t):im.text_colored(blue,t);im.separator()
def choose(names,v):
 width=(im.get_content_region_avail().x-5*(len(names)-1))/len(names)
 for i,t in enumerate(names):
  if i:im.same_line()
  clicked=rack.key(t,(width,28),i==v)
  if clicked:v=i
 return v
def dial(t,value,a,b,fmt):
 im.set_next_item_width(94 if t=='Scale' else 122);return im.slider_float(t,value,a,b,fmt,im.SliderFlags_.always_clamp)[1]
page=0
fieldMode=0
fieldGain=1.
fieldThrough=True
def field_ui(w,top,height):
 global fieldMode,fieldGain,fieldThrough,sample,dirty
 b=active.b
 before=(fieldMode,fieldGain,fieldThrough)
 if faceplate('Volume inspection',w-350,top,350,height):
  modes=['Off','Pressure','Port flow','Travel','Gas heat','Air speed','Smoke']
  for row,items in enumerate((modes[:3],modes[3:5],modes[5:])):
   start=(0,3,5)[row]
   pick=choose(items,fieldMode-start)
   if pick>=0 and pick<len(items):fieldMode=start+pick
  if fieldMode:
   fieldGain=dial('Sensitivity',fieldGain,.1,12.,'%.2fx')
   _,fieldThrough=im.checkbox('See through cabinet',fieldThrough)
   if rack.key('Section view',(144,23)):inspect_part(9)
   im.same_line()
   if rack.key('Full cabinet',(144,23)):frame_design()
   im.separator()
   level=['','Pa','m/s','mm','K rise','m/s','1/m'][fieldMode]
   scale=[1,500,15,b.xmax,600,3,25][fieldMode]/fieldGain
   im.text('Colour scale    /    %.3g %s'%(scale,level))
   if fieldMode<=3:
    im.text_colored((.07,.30,.75,1),'Negative    /    inward')
    im.text_colored((.74,.19,.025,1),'Positive    /    outward')
   else:im.text('Blue   /   cyan   /   amber   /   white')
   if fieldMode==1:
    im.text('Chamber    %+.2f Pa'%aa[0,2])
    im.text_wrapped('64 pressure cells along the spiral.' if b.special else 'Mean acoustic pressure inside the estimated air volume.')
   elif fieldMode==2:
    if b.area:im.text('Mean duct velocity    %+.2f m/s'%(aa[0,5]/b.area))
    elif b.family=='horn':im.text('24 cells from throat to mouth')
    else:im.text_wrapped('Select a vented box or the PA horn to see flow.')
   elif fieldMode==3:
    im.text('Cone    %+.3f mm'%(aa[0,6]*1000))
    im.text_wrapped('Swept volume estimated from piston area and measured displacement.')
   else:
    im.text_wrapped('56 x 72 x 48 gas cells around the motor. Run the solver to update. Gas history is not recorded in bakes.')
    if fieldMode in (4,6) and rack.key('Fire test + reset',(-1,24)):heat_test()
 if before!=(fieldMode,fieldGain,fieldThrough):sample=0;dirty=True
 im.end()

def field_config():
 a=active.mesh;b=a.b
 frame=rig.tracker.frame['Driver' if fieldMode==3 else 'Box']
 # Independent of the camera lock. Transform rays into the tracked frame.
 R=frame.rotation.T
 center=a.mic[32] if b.area else [0.,a.cy,0.]
 shape=1 if b.special else {'horn':2,'opposed':3,'phones':4}.get(b.family,0)
 return np.array([[fieldMode,fieldGain,fieldThrough,shape],
   [a.W,a.H,a.D,a.wall],[*center,b.length*.001],
   [b.w*.0005,b.gap*.0005,b.area,b.kind],
   [math.sqrt(a.sd/math.pi),a.cy,b.xmax*.001,a.b.outer*.0005],
   *np.column_stack([R,-R@frame.shift]),[aa[0,2],aa[0,5],aa[0,6],aa[0,15]/48000]],'f')
def faceplate(title,x,y,width,height,heading=True):
 im.set_next_window_pos((x,y))
 im.set_next_window_size((width,height))
 flags=im.WindowFlags_
 visible=im.begin(title,flags=flags.no_saved_settings|flags.no_resize|flags.no_move|flags.no_title_bar|(flags.no_scrollbar if not heading else 0))[0]
 if visible:
  rack.brushed()
  if heading:
   im.push_font(bold,14);im.text(title.upper());im.pop_font()
   im.separator()
 return visible
import player
deck=player.Player();deck.live=False
audition=player.Player()
music=False
def expo(t):
 return 1000. if t>=1 else math.expm1(math.log(1001.)*t)
def duration(t):
 return '%d:%05.2f'%(t//60,t%60)
def select_feed(index):
 if not active.b.multiway:return
 active.b=active.mesh.b=boxbench.replace(active.b,feed=index)
 params[48,2]=index+1
def mic_top():
 # Music and the multi-way crossover need the extra generator rows.
 return (386 if music or active.b.multiway or plug or params[11,0] else 278)+(104 if active.b.combo else 0)

def load_track(path):
 deck.load(path)
 activity.start('music','Load / '+pathlib.Path(path).name,'DECODING','Opening audio file')

def amp_drive(width):
 level=float(params[0,1])
 im.set_next_item_width(width-74)
 changed,t=im.slider_float('Amp drive',math.log1p(level)/math.log(1001),0.,1.,'%.2f V RMS'%level,im.SliderFlags_.no_input|im.SliderFlags_.no_round_to_format)
 if changed:params[0,1]=expo(t)
 if im.is_item_hovered():im.set_tooltip('Exponential 0 to 1,000 V. Music uses full-scale sine RMS. Listening volume is independent.')

def frequency_slider(width):
 im.set_next_item_width(width-67)
 cf,hz=im.slider_float('Frequency',float(params[0,0]),8,active.b.max_hz,'%.1f Hz',im.SliderFlags_.always_clamp | (im.SliderFlags_.logarithmic if active.b.max_hz>500 else 0))
 if cf:params[0,0]=hz

def signal(w):
 global running,music
 if audition.song is not deck.song and deck.song is not None:
  audition.install(deck.name,deck.song)
 if running or not music:audition.playing=False
 if faceplate('Signal generator',w-350,48,350,mic_top()):
  im.push_id('signal')
  if active.b.combo:
   m=active.b.combo
   im.text_colored(blue,f'{m.name}   /   {m.watts} W')
   im.text(f'{m.speaker}   /   {m.ohms} ohm')
   _,active.bypass=im.checkbox('Direct',active.bypass)
   if im.is_item_hovered():im.set_tooltip('Bypass the estimated EQ, clipping and supply sag for unrestricted drive.')
   im.same_line()
   if im.button('Rated input'):params[0,1]=math.sqrt(m.watts*m.ohms)
   im.same_line()
   if im.button('Reset amp'):active.amp[:]=boxbench.guitar.settings(m)
   im.begin_disabled(active.bypass)
   for j,label in enumerate(('Gain','Bass','Treble'),1):
    if j>1:im.same_line()
    im.set_next_item_width(59)
    active.amp[0,j]=im.slider_float(label,float(active.amp[0,j]),0.,8. if j==1 else 2.,'%.2f')[1]
   im.end_disabled()
  if active.b.multiway:
   im.set_next_item_width(im.get_content_region_avail().x-78)
   change,feed=im.combo('Amplifier',active.b.feed,active.b.feed_names)
   if change:select_feed(feed)
   if im.is_item_hovered():im.set_tooltip('Direct feeds bypass the crossover. The main meters show the primary bass channel.')
   for j,(head,*_) in enumerate(active.mesh.heads):
    amps,voltage,temp,failed=aa[335,4*j:4*j+4]
    im.text_colored((.8,.1,.02,1) if failed or temp>200 else blue,'%-10s  %s  %4.0f C'%(head.name,'   OPEN' if failed else '%+6.2f A'%amps,max(20,temp)))
  if plug:im.text_colored((.65,.07,.01,1),'Outlet selected. Amplifier bypassed.')
  im.begin_disabled(bool(plug))
  if params[48,3]:
   im.text_colored(blue,'1 ms impulse    %d V    %.1f A peak'%(params[48,3],aa[4,13]))
   if im.button('Return to generator'):params[48,3]=0;params[0,1]=4;running=False
   im.end_disabled();im.pop_id();im.end();return
  selection=choose(['Steady','Sweep','Beat','Music'],3 if music else int(params[11,0]))
  if selection!=3:
   if music:deck.playing=False;running=False
   music=False
   if selection!=params[11,0]:params[11,:2]=selection,aa[0,15]
  elif not music:
   music=True;running=False
  width=im.get_content_region_avail().x
  if music:
   if rack.key('Open file...') and not deck.loading:
    running=False;deck.playing=False
    path=player.choose_file()
    if path:
     load_track(path)
   im.same_line()
   if im.button('Demo') and not deck.loading:
    running=False;deck.install('After Hours',player.demo())
   im.same_line()
   if im.button('Stop listen' if audition.playing else 'Listen only') and deck.song is not None:
    if audition.playing:audition.playing=False
    else:
     running=False;deck.playing=False;audition.pos=deck.pos
     audition.start()
   if im.is_item_hovered():im.set_tooltip('Audition the original file at normal speed. Play and Bake feed every sample to the speaker solver.')
   if deck.song is not None:
    if rack.key('Pause' if running else 'Play',(60,23)):running=not running
    im.same_line()
    im.set_next_item_width(-1)
    s=deck.pos/48000;end=len(deck.song)/48000
    seek,timepoint=im.slider_float('##position',s,0.,end,duration(s)+'  /  '+duration(end),im.SliderFlags_.no_input)
    if seek:
     with deck.lock:deck.pos=min(len(deck.song)-1,int(timepoint*48000))
     if audition.playing:audition.pos=deck.pos
    im.set_next_item_width(118)
    changed,level=im.slider_float('Listen',deck.volume*100,0.,100.,'%.0f%%',im.SliderFlags_.always_clamp)
    if changed:deck.volume=level*.01
    audition.volume=deck.volume;audition.loop=deck.loop
    im.same_line();deck.loop=check('Loop',deck.loop)
    im.same_line();im.text_colored(blue,deck.name[:19])
    if im.is_item_hovered():im.set_tooltip(deck.name)
    buf=deck.take(2880,False).mean(1)[::6].copy()
   else:
    im.text_wrapped('Choose an MP3, FLAC, OGG or WAV file, or try the built-in bass loop.')
    buf=np.zeros(480,'f')
   im.text_colored(blue,deck.notice or audition.notice or ('Source monitor only' if audition.playing else 'Every sample  /  Bake to hear speaker'))
  else:
   params[9,0]=choose(['Sine','Square','Triangle','Saw'],int(params[9,0]))
   frequency_slider(width)
   if selection:
    im.set_next_item_width(102 if selection==2 else width-45)
    params[11,3]=im.slider_float('Step',float(params[11,3]),15.,160.,'%.0f ms',im.SliderFlags_.always_clamp)[1]
   if selection==2:
    mask=int(params[11,2])
    for j in range(8):
     im.same_line()
     if mask&(1<<j):im.push_style_color(im.Col_.button,(.63,.86,.65,1))
     clicked=im.button(str(j+1),((width-181)/8,22))
     if mask&(1<<j):im.pop_style_color()
     if clicked:mask^=1<<j
    params[11,2]=mask
   t=np.arange(480)/480*(.008*params[11,3] if selection else .04)
   bt=t*1000/params[11,3]
   hz=params[0,0]*(2**(1-2*abs(2*bt/8-1)) if selection==1 else np.ones_like(t))
   ph=(np.cumsum(hz)*(t[1]-t[0]))%1
   buf=[np.sin(math.tau*ph),np.sign(.5-ph),1-4*abs(ph-.5),2*ph-1][int(params[9,0])]
   if selection==2:buf*=((mask>>bt.astype(int))&1)*np.exp(-3*(bt%1))
  im.push_style_color(im.Col_.frame_bg,(.025,.068,.12,1));im.push_style_color(im.Col_.plot_lines,(.26,.95,.71,1))
  im.plot_lines('##wave',np.asarray(buf,dtype='f'),scale_min=-1.08,scale_max=1.08,graph_size=(width,40 if music else 52))
  im.pop_style_color(2)
  amp_drive(width)
  params[9,1]=check('Cut power',params[9,1]);im.same_line()
  rack.status(aa,active.live)
  if not music and selection==0:
   b=active.b
   if im.button('Fs  %.1f Hz'%b.fs,(112,22)):params[0,0]=b.fs
   if im.is_item_hovered():im.set_tooltip('Set the free-air resonance frequency. The box and suspension still determine motion.')
   im.same_line()
   if b.max_hz>=5000:
    if im.button('5 kHz'):params[0,0]=5000.
    im.same_line()
   if b.tuning:
    if im.button('Fb  %.1f Hz'%b.tuning,(112,22)):params[0,0]=b.tuning
    im.same_line()
   if im.button('2.83 V'):params[0,1]=2.83
  im.end_disabled();im.pop_id()
 im.end()
def musicStep(count):
 global running
 params[14,2]=0
 if params[17,0]<0 and (not music or deck.song is None or (not deck.loop and deck.pos>=len(deck.song))):
  deck.playing=False;return count
 if not music or deck.song is None:
  deck.playing=False
  if music:running=False;return 0
  return count
 if not running:deck.playing=False
 if running and not deck.playing:
  if not deck.loop and deck.pos>=len(deck.song):running=False;deck.pos=0;return 0
  deck.start()
 if count:
  if not deck.loop:count=min(count,len(deck.song)-deck.pos)
  if count:
   pcm[:count]=deck.drive(count);params[14,2]=1
 return count


def stroke_meter():
 lo,hi=aa[334,2:4]*1000
 im.text_colored(blue,'Last cycle   %+.2f / %+.2f mm'%(lo,hi) if hi>lo else 'Waiting for one complete cycle')
 if im.is_item_hovered():im.set_tooltip('Extremes of axial travel sampled at 48 kHz over the last generator period. Includes startup transients.')

def scope_samples():
  return np.roll(aa[74:330].reshape(256,4,4).transpose(1,0,2).reshape(4,1024),-int(aa[0,15])%1024,axis=1)
def electrical_scope(height=198):
  traces=scope_samples()
  rack.scope(298,height,[traces[k] for k in [3,0,1]],['DRIVE  V','COIL  A','BACK EMF  V'])
  im.text_colored(blue,'21.33 ms   /   peak   /   independent scales')
  if im.is_item_hovered():im.set_tooltip('Back EMF follows coil velocity in the magnetic field. Each trace scales to its own peak. Inductive voltage is L × change in current per second.')

def begin_recording(here):
 global running
 if here and active.live:
  tape.msg='Record here needs Full 3D. Use Bake for a fresh Full run.';return
 if here and (replaying or tape.play):
  tape.msg='Return to live physics first.';return
 if music and deck.song is None:
  tape.msg='Load a track first.';return
 if here and active.mesh.kit and not sample_capsule():
  tape.msg='Move the capsule at least 40 mm in front of the baffle.';return
 try:prepared=tape.prepare()
 except (OSError,ValueError):
  tape.msg='Check Captures access and free 1 GiB.';return
 if active.live:switch_mode(False)
 if not here:
  repair_design();params[11,1]=0
 if active.mesh.kit and not here:
  # Landing a fresh take also resets the physical capsule. The camera
  # tracker still holds the preceding frame until the next draw.
  tape.mic=active.mesh.p[active.mesh.tip].astype(float)
 tape.start(active,prepared);running=True
 activity.start('take','Record mic' if here else 'Bake mic','RECORDING')

pendingMic=None
kitType=1
kitHeight=.11
kitDistance=.25
kitX=0.
kitNotice=''
def frame_mic(close=False,port=False):
 global yaw,pitch,pivot,dist,dirty
 frame_design();dirty=True
 a=active.mesh
 if close and a.kit:
  rig.lock='Fixed'
  pivot=position(a.tip)+[0.,0.,.055]
  yaw,pitch,dist=1.12,.24,.39
  if port:
   pivot=a.p[a.usb[0][1]].mean(axis=0)+[0.,.005,0.]
   yaw,pitch,dist=.6,.66,.112
 else:
  rig.lock='Box'
  yaw,pitch,pivot,dist=views.frame(8,a,*ui_size(),False,False,tape.mic)

micBuild=None
def queue_mic(setup):
 global micBuild,kitNotice
 kitNotice=''
 job=boxbench.print_jobs.submit(workmodel.Model,active.b,setup,defer_gpu=True)
 micBuild=(job,active,setup)
 activity.start(job,'Microphone','BUILDING','Mounting microphone' if setup else 'Removing microphone')

def poll_mic():
 global micBuild,kitNotice
 if micBuild is None:return
 job,source,setup=micBuild
 if active is not source or boxbench.opened or tape.active or tape.play:
  activity.discard(job);micBuild=None;kitNotice='Microphone change cancelled'
 elif job.done():
  micBuild=None
  try:
   candidate=job.result()
   candidate.upload()
   mount_mic(setup,candidate)
   activity.finish(job,'READY','Mounted' if setup else 'Removed')
  except Exception as exc:
   kitNotice=str(exc) or 'Mic exceeds model capacity'
   activity.finish(job,'ERROR',kitNotice)

def mount_mic(setup,candidate=None):
 global kitNotice
 try:candidate=candidate or workmodel.Model(active.b,setup)
 except (ValueError,AssertionError) as exc:
  kitNotice=str(exc) or 'Mic exceeds model capacity';return
 edit_active()
 apply_design(False,candidate)
 if active is candidate:frame_mic(bool(setup))

def mic_selector():
 global pendingMic
 physical=bool(active.mesh.kit)
 busy=tape.active or tape.play or micBuild is not None
 im.begin_disabled(busy)
 if rack.key('Physical Microphone',(153,35),physical):
  if physical:frame_mic(True)
  else:pendingMic=True
 im.same_line()
 if rack.key('Virtual Microphone',(-1,35),not physical):
  if physical:pendingMic=False
  else:frame_mic()
 im.text_colored(blue,'Building microphone scene...' if micBuild else 'Switching resets motion.' if not busy else 'Stop playback or recording to switch.')
 if physical:
  kit_controls()
 else:
  im.same_line()
  if rack.key('Frame mic',(-1,24)):frame_mic()
 if pendingMic is not None and not busy:
  confirmed=not tape.frames
  if not confirmed:
   im.text_wrapped('Switching clears the current take. Save it first to keep it.')
   confirmed=rack.key('Clear take and switch',(180,30))
   im.same_line()
   if rack.key('Cancel##mic',(-1,30)):pendingMic=None
  if confirmed and not busy:
   setup=[list(microphone.profiles)[kitType],round(kitX,3),round(kitHeight,3),round(kitDistance,3)]
   queue_mic(setup if pendingMic else None)
   pendingMic=None
 im.end_disabled()
 if kitNotice:im.text_wrapped(kitNotice)

def kit_controls():
 global kitHeight,kitDistance,kitType,kitX,pendingMic
 a=active.mesh
 im.set_next_item_width(175)
 _,kitType=im.combo('Mic type',kitType,list(microphone.profiles))
 _,kitHeight=im.slider_float('Height',kitHeight,.055,1.6,'%.3f m',im.SliderFlags_.logarithmic|im.SliderFlags_.always_clamp)
 _,kitDistance=im.slider_float('Stand distance',kitDistance,.08,3.,'%.3f m',im.SliderFlags_.logarithmic|im.SliderFlags_.always_clamp)
 _,kitX=im.slider_float('Offset',kitX,-min(2.,a.W),min(2.,a.W),'%+.3f m')
 if rack.key('On axis',(85,25)):
  kitX=0.;kitHeight=min(1.6,max(.055,a.H+a.cy))
 im.same_line()
 if rack.key('1 metre',(83,25)):kitDistance=1.
 im.same_line()
 if rack.key('Close-up',(-1,25)):frame_mic(True)
 if rack.key('USB port',(106,29)):frame_mic(True,True)
 im.same_line()
 if rack.key('Apply mic settings',(-1,29)):pendingMic=True

def mic_ui(w,top,height):
 global running,dirty,aa,replaying,music,yaw,pitch,pivot,dist
 if faceplate('Microphone & replay',w-350,top,350,height):
  source,db=tape.meter(replaying)
  rack.spl(source,db)
  mic_selector()
  im.begin_disabled(bool(active.mesh.kit) and not tape.frames)
  rack.panel(298,103,8)
  rack.rect(13,14,272,76,'192829',4)
  for j in range(11):rack.line(19+j*26,15,19+j*26,88,'334445')
  for j in range(6):rack.line(14,18+j*13,283,18+j*13,'334445')
  a=active.mesh;b=active.b;spacing=min(120/a.W,35/a.H)
  def speaker(x,y,r):
   cx=149+x*spacing
   rack.disk(cx,52-y*spacing,r*spacing,'818984');rack.disk(cx,52-y*spacing,r*spacing*.8,'303734')
  for center in a.centers.values():speaker(*center)
  if b.kind==1:speaker(0,a.mic[32,1],.0005*b.w)
  if b.kind==2:rack.rect(149-b.w*.0005*spacing,52-(a.mic[32,1]+.0005*b.gap)*spacing,b.w*.001*spacing,max(2,b.gap*.001*spacing),'9e9890',1)
  mx,my,mz=tape.mic
  cx=149+mx*spacing;cy=52-my*spacing
  rack.line(cx-10,cy,cx+10,cy,'ffac4a',2);rack.line(cx,cy-10,cx,cy+10,'ffac4a',2)
  rack.text(20,17,'MIC','f8c381')
  _,heldMic=rack.hit(13,14,272,76,'mic','Drag the crosshair to place the microphone')
  if heldMic:
   xx,yy=im.get_io().mouse_pos
   tape.mic[:2]=np.clip([(xx-rack.x-149)/spacing,(rack.y+52-yy)/spacing],[-130/spacing,-36/spacing],[130/spacing,36/spacing])
  im.set_next_item_width(178)
  moved,z=im.slider_float('Distance',float(mz),.04,3.,'%.3f m',im.SliderFlags_.logarithmic)
  tape.mic[2]=z
  im.end_disabled()
  if (heldMic or moved) and tape.frames and not tape.active:
   if len(tape.frames)>500:tape.pendingMix=True
   else:tape.mix()
  if getattr(tape,'pendingMix',False) and not im.is_mouse_down(0):
   tape.pendingMix=False;tape.mix()
  im.text('X %+.0f   Y %+.0f mm       Delay %.2f ms'%(1000*mx,1000*my,1000*np.linalg.norm(tape.mic)/343))
  im.set_next_item_width(182)
  im.begin_disabled(tape.active)
  changed,seconds=im.slider_float('Bake length',tape.ms/1000.,.002,recorder.MAX_MS/1000.,'%.3f s',im.SliderFlags_.logarithmic|im.SliderFlags_.always_clamp)
  if changed:tape.ms=max(2,min(recorder.MAX_MS,2*round(seconds*500)))
  if im.is_item_hovered():
   im.set_tooltip('Ctrl + click for exact seconds. 2 ms steps. Long takes use temporary disk space until saved.')
  im.end_disabled()
  if not tape.active:
   if rack.key('Bake fresh',(96,36)):begin_recording(False)
   if im.is_item_hovered():im.set_tooltip('Starts fresh with current settings. Simulates all contacts. Keep this window open for progress.')
   im.same_line()
   im.begin_disabled(replaying or tape.play)
   if rack.key('Record here',(104,36)):begin_recording(True)
   if im.is_item_hovered():im.set_tooltip('Start from current heat, damage, probe and motion. Replaces the previous take.')
   im.end_disabled();im.same_line()
   if rack.key('Play take',(94,36)) and tape.frames:
    deck.playing=False;running=False;replaying=True;tape.replay()

  im.begin_disabled(tape.active)
  clean=check('Low-pass 2.8 kHz',tape.clean)
  if im.is_item_hovered():im.set_tooltip('Reduces high-frequency noise in playback and Listen WAV. Switching filters stops replay. Pa WAV stays raw.')
  im.same_line()
  rumble=check('High-pass 10 Hz',tape.highpass)
  if im.is_item_hovered():im.set_tooltip('Reduces rumble and DC in playback and Listen WAV. Pressure measurements stay raw.')
  im.end_disabled()
  if (clean,rumble)!=(tape.clean,tape.highpass):
   tape.clean,tape.highpass=clean,rumble
   tape.update_monitor()
  if not clean:
   im.text_colored((.76,.13,.025,1.),'May contain loud high frequencies.')
  if not tape.active:
   for j,(title,ms) in enumerate([('120 ms',120),('1 s',1000),('5 s',5000),('30 s',30000),('1 min',60000),('5 min',recorder.MAX_MS)]):
    if j:im.same_line()
    if im.button(title,(52 if j==0 else 44,27)):tape.ms=ms
  if tape.ms>recorder.RAM_MS:
   blocks=getattr(tape.frames,'size',0)
   if tape.active and blocks and len(tape.frames):
    im.text('Disk   %.2f GiB   /   ~%.2f GiB total'%(blocks/2**30,blocks*tape.ms/(2*len(tape.frames)*2**30)))
   else:im.text('Disk cache   /   up to %.2f GiB'%((recorder.FULL+recorder.MASK*2)*tape.ms/2**31))
   if im.is_item_hovered():im.set_tooltip('Compressed in Captures. Keeps 1 GiB free. First save reuses the cache on NTFS. Other copies need extra space.')
  if not tape.active:im.progress_bar((tape.pos+1)/max(1,len(tape.frames)),(292,22),'%d ms recorded'%(len(tape.frames)*2))
  im.text_colored(blue,tape.monitor.notice or tape.msg)
  if tape.frames and not tape.active:
   im.set_next_item_width(207)
   seek,j=im.slider_int('Frame',tape.pos,0,len(tape.frames)-1,'%d')
   if seek:
    tape.stop();replaying=True;running=False;aa=tape.show(j);dirty=True
   if rack.key('Stop',(86,32)):tape.stop()
   im.same_line();tape.monitor.loop=check('Loop',tape.monitor.loop)
   im.same_line();tape.speed=.1 if check('0.1x silent',tape.speed<1) else 1.
   if rack.key('Listen WAV',(144,32)):
    try:tape.save_listen()
    except OSError:tape.msg='Cannot write WAV here.'
   if im.is_item_hovered():im.set_tooltip('Save replay audio at the current listening level.')
   im.same_line()
   if rack.key('Pa WAV',(144,32)):
    try:tape.save()
    except OSError:tape.msg='Cannot write WAV here.'
   if im.is_item_hovered():im.set_tooltip('Raw pressure for measurement. May be loud in an audio player.')
   im.set_next_item_width(194);tape.monitor.volume=im.slider_float('Listen',tape.monitor.volume,0,1,'%.2f')[1]
  sig=tape.recentPressure if tape.liveMic else tape.scope if tape.signal is not None else None
  if sig is None or len(sig)<2:sig=np.zeros(160)
  rack.scope(298,99,[sig],['Pa  peak'])
  im.text_colored(blue,'Take   %.4f Pa RMS'%tape.rms if tape.signal is not None else 'Full 3D or bake to measure pressure')
  if im.is_item_hovered():im.set_tooltip('Estimated baffled pressure. Move the mic to remix this take.')
  electrical_scope(max(122,min(198,int(im.get_content_region_avail().y)-53)))
  stroke_meter()
 im.end()

import workmodel,preview
draft=None
def close_draft():
 global draft,dirty,last
 if draft is not None:draft.close();draft=None;dirty=True;last=None
active=None
designNotice=''
def edit_active():
 boxbench.guided=False
 boxbench.b=active.b
 boxbench.index=boxbench.library_index(active.b)
 boxbench.hz,boxbench.volts=map(float,params[0,:2]);boxbench.opened=True;boxbench.message=''
def focus_head(index):
 global pivot,dist,yaw,pitch,section,last,dirty
 a=active.mesh
 head,_,_,edge,_=a.heads[index]
 rig.reset_target();rig.parallel=False;rig.flex=False
 section=8;last=None;dirty=True
 axis=a.headAxes[index]
 rig.lock='Box'
 yaw,pitch=math.atan2(axis[0],axis[2])-.42,.13
 pivot=a.p[edge].mean(0).astype(float);dist=5*head.body
def frame_design(close=False):
 global section,yaw,pitch,pivot,dist,last
 a=active.mesh;section=8;last=None
 rig.reset_target();rig.parallel=False;rig.flex=False
 yaw,pitch,pivot,dist=views.frame(10 if close else 8,a,*ui_size(),False,hide)
 if close:rig.lock='Driver'
def apply_design(persist=True,candidate=None):
 global selectedCase,powerRun
 global active,running,tool,gun,grab,steps,plug,music,aa,mode,dirty,sample,timeline,replaying,pending,designNotice
 boxbench.applyNow=False
 try:
  b=boxbench.b
  boxbench.assembly.validate(b,boxbench.hz,boxbench.volts)
  # A completed preview already owns the assembled topology and GPU
  # buffers. Only reuse an exact record, never an older slider preview.
  # attach() below resets the dynamic state and applies the current drive.
  if candidate is None and draft is not None and draft.model is not None:
   if draft.model.b==b and not draft.model.live:candidate=draft.model
  if candidate is None:candidate=workmodel.Model(b)
  if candidate.b!=b:raise ValueError("Design and model differ")
 except Exception as exc:
  boxbench.message='Cannot apply. '+str(exc);return
 close_draft()
 selectedCase='';powerRun=None
 tape.stop();tape.reset_meter();tape.frames=[];tape.flow=[];tape.signal=None;tape.pos=0;tape.msg='Bake the applied physics model'
 tape.locations=candidate.mesh.mic.copy();tape.flow_unit=candidate.mesh.flow_unit
 global pendingMic,kitType,kitX,kitHeight,kitDistance,kitNotice,veneer
 veneer=b.finish
 kitNotice='';pendingMic=None
 tape.mic=np.array([0.,candidate.mesh.cy,.25])
 kitX=0.;kitHeight=min(1.6,max(.055,candidate.mesh.H+candidate.mesh.cy));kitDistance=.25
 if candidate.mesh.kit:
  name,kitX,kitHeight,kitDistance=candidate.mesh.kit
  kitType=list(microphone.profiles).index(name)
  tape.mic=candidate.mesh.capsule.copy()
 release();grab=False;gun=False;running=False;music=False;deck.playing=False;tape.stop();replaying=False
 timeline='';plug=0;pending=0;mode=0;tool=1
 params[:]=initial;params[7,2]=1;params[9,1]=0
 active=candidate;active.profile=performance;active.attach(boxbench.hz,boxbench.volts)
 rig.attach(active)
 aa=active.meters();steps=32;dirty=True;sample=0
 frame_design()
 boxbench.opened=False;designNotice=''
 if persist and not test:
  try:boxbench.assembly.save(boxbench.folder/'Last applied.json',b,boxbench.hz,boxbench.volts)
  except OSError as exc:designNotice='Could not save last design. '+str(exc)
def load_preset(index):
 boxbench.select(index)
 apply_design()
def startup():
 lastFile=boxbench.folder/'Last applied.json'
 boxbench.select(boxbench.HOME)
 notice=''
 if not test and lastFile.exists():
  boxbench.recall(lastFile)
  if boxbench.message.startswith('Load failed'):
   notice=boxbench.message
   boxbench.select(boxbench.HOME)
 apply_design(persist=False)
 if active is None:
  if not lastFile.exists():raise RuntimeError(boxbench.message)
  notice=boxbench.message
  boxbench.select(boxbench.HOME)
  apply_design(persist=False)
  if active is None:raise RuntimeError(boxbench.message)
 if notice:
  global designNotice
  designNotice=notice+' • Opened factory design. File preserved.'
def switch_mode(live):
 global tool,gun,plug,designNotice,selectedCase
 if live and active.b.layout:
  tape.msg='Chamber networks require Full 3D'
  return
 if active.live==live:return
 active.live=live
 tool=0 if live else 1;gun=False;plug=0
 selectedCase=''
 params[43,1:3]=0;params[44,2:]=0;params[48,3]=0;params[13,1]=0
 params[17,0]=0
 repair_design()
 designNotice='Axial preview enabled. Damage tools reset to Full.' if live else 'Full 3D enabled. Mechanics reset.'
def repair_design():
 global triggered,powerRun,selectedCase,timeline
 triggered=False
 if timeline=='Cooling':params[44,0]=1.
 if selectedCase in ('Power','Cooling'):selectedCase=''
 powerRun=None
 global aa,sample,pending,dirty,running,grab,replaying
 timeline=""
 tape.stop();tape.reset_meter();replaying=False
 release();grab=False;running=False;deck.playing=False;pending=0
 params[5,0]=-1
 active.reset();aa=active.meters();sample=0;dirty=True
def heat_test():
 global running,music,steps,plug,selectedCase
 switch_mode(False);repair_design();music=False;plug=0;params[48,3]=0;params[1,1]=0.;selectedCase='Ignite'
 fire_fixture(active.mesh,params)
 running=True;steps=12
damageTab=0
coolingRef=None
coolingDrive=None
coolingTicks=4800
def failure_ui(w,top,height):
 global running,yaw,pitch,section,dist,pivot,sample,dirty
 a=active.mesh
 global damageTab,coolingRef
 if not faceplate('Damage',w-350,top,350,height):
  im.end();return
 damageTab=choose(['Coil & fire','Faults','Mounts','Cooling'],damageTab)
 if damageTab==3:
  if active.live:im.text_wrapped('Use Full 3D to measure motor cooling.')
  else:
   rack.readout([('POLE BORE','%.2f mm'%a.b.pole_diameter),('POLE AIR','%+.2f m/s'%aa[7,8]),('GAP AIR','%+.2f m/s'%aa[7,9]),
                 ('CAP PRESSURE','%+.1f Pa'%aa[7,4]),('GAP COOLING','%.3g W'%aa[7,10]),('HEAT OUT','%.3g J'%aa[7,11]),('COPPER','%.1f C'%aa[1,4])])
   im.text_wrapped('Estimated gap cooling. Positive flow leaves the space under the dust cap. Heat out uses the thermal clock.')
   if rack.key('Inspect motor',(-1,28)):inspect_part(13)
   if rack.key('Edit bore in designer',(-1,28)):
    edit_active();boxbench.cooling_focus=True
   im.separator()
   im.text('VENT TEST    /    100 ms    /    60x heat')
   im.text_wrapped('Reset and drive a sine at the current Hz and volts. Keep both settings fixed for comparison.')
   if rack.key('Reset + test',(156,28)):
    launch('Cooling')
   im.same_line()
   ready=selectedCase=='Cooling' and active.tick==coolingTicks and not running
   im.begin_disabled(not ready)
   if rack.key('Pin A',(75,28)):
    coolingRef=(a.b,coolingDrive,float(aa[7,11]),float(aa[1,4]))
   im.end_disabled()
   im.same_line()
   if rack.key('Clear',(-1,28)):coolingRef=None
   if coolingRef:
    ref,signal,joules,temp=coolingRef
    im.text('A    %.2f mm    %.2f Hz    %.2f V'%(ref.pole_diameter,*signal))
    im.text('A    %.4g J    %.3f C'%(joules,temp))
    if boxbench.replace(ref,pole_mm=a.b.pole_mm)!=a.b or not np.allclose(signal,coolingDrive if ready else params[0,:2]):
     im.text_wrapped('Check comparison. Other settings differ.')
    elif ready:
     im.text('B - A    %+.4g J    %+.3f C'%(aa[7,11]-joules,aa[1,4]-temp))
 elif damageTab==2:
  if active.b.kind==3:params[43,3]=choose(['Driver','Left','Right'] if active.b.pr_count==2 else ['Driver','Passive'],int(params[43,3]))
  slider('Fasteners',43,0,.015,3.,'%.3fx')
  if im.is_item_hovered():im.set_tooltip('Through-bolts and captive rear nuts. Below 0.25x, reduced thread engagement also weakens the joint.')
  slider('Rim pull',43,1,-500,500,'%.0f N')
  if not params[43,3]:slider('Motor pull',43,2,-500,500,'%.0f N')
  if im.button('Pull free',(102,24)):
   switch_mode(False)
   params[43,:3]=.055,260.,0.;running=True
  if im.is_item_hovered():im.set_tooltip('Weaken the selected mounts and pull on the rim. Release the load with Unload.')
  im.same_line()
  if im.button('Unload',(102,24)):params[43,1:3]=0
  im.text_colored(blue,'Fasteners out   %d / %d'%(aa[333,12+int(params[43,3])],active.b.pr.bolts if params[43,3] else active.b.bolts))
 elif damageTab==1:
  if not active.live:
   history=aa[8:44].reshape(3,48,4)[:len(a.rollers)]
   roll,peel=history[:,:,1:3].max(axis=(0,1))
   im.text_colored(blue,'Roll wear  %.2f%%     Glue fatigue  %.2f%%'%(100*roll,100*peel))
   if im.is_item_hovered():im.set_tooltip('Peak estimated wear across active and passive rolls. Repeated overtravel weakens the glue. Repair resets both.')
  im.text('Copper   %.0f C   /   %.2f ohm'%(aa[1,4],aa[1,0]))
  reason=int(np.clip(aa[6,12],0,4))
  if reason:
   label=['','Winding tension','Lead tension','Legacy reflow','Copper melt'][reason]
   im.text_colored((.74,.08,.04,1),'%s    %.0f C'%(label,aa[6,13]))
   if im.is_item_hovered():im.set_tooltip('First break after %.3f s of motion / %.2f s of thermal time. Hottest end of the link shown.'%tuple(aa[6,15:13:-1]))
  else:
   im.text('Coil %.1f W     Heat %.2f s'%(aa[6,8],aa[71,2]))
  if im.is_item_hovered() and not reason:im.set_tooltip('25 ms average winding loss, adjusted for bypassed turns. Total %.1f J on the thermal clock.'%aa[6,10])
  im.text('Peak %.0f C    Cone peak %.0f C'%(aa[6,9],aa[2,2]))
  im.text('Gap load  %.2f N   Max %.2f'%(aa[2,12],aa[2,13]))
  im.text('Sliding %d    Sticking %d'%tuple(aa[3,6:8]))
  im.text('Wire / sheet hits   %d'%aa[3,10])
  im.text('Spider breaks  %d'%aa[2,14])
  if aa[7,1] or aa[7,2]:
   im.text_colored(blue,'End contacts %d    %.3f ohm'%(aa[7,1],aa[7,0]))
  im.text('Glue lost   Former %d   Turns %d'%(aa[67,7],aa[73,8]))
  if im.is_item_hovered():im.set_tooltip('Failed bonds to the former and between neighboring turns. Other intact turns can still hold the coil together.')
  im.text('Lip work   %.1f J/kg peak'%(14000*aa[73,9]))
  if im.is_item_hovered():im.set_tooltip('Peak cumulative impact energy per mass at the former lip. The paper weakens gradually around 14,000 J/kg.')
  im.text('Wire breaks   %d'%aa[73,6])
  if im.is_item_hovered():im.set_tooltip('Electrical breaks in winding or leads. See the first failure cause above.')
  im.same_line();im.text('Bypass %.1f%%'%(aa[1,8]*100))
 else:
  state,color=rack.condition(aa)
  rows=[('BASS WINDING',state,color),('COPPER','%.0f C    %.1f W'%(aa[1,4],aa[6,8]),'ffb463'),
        ('TINSEL','%.0f C'%aa[2,6],'89ddff'),('BURNING NODES','NOW / PEAK','bdd0ca')]
  for label,temp,cur,high in [('FORMER',5,4,8),('SPIDER',6,5,9),('CONE',7,0,1)]:
   tint='ff7357' if aa[2,cur] else 'ffca61' if aa[1,temp]>100 else '8cecb9'
   rows.append((label,'%.0f C    %d / %d'%(aa[1,temp],aa[2,cur],aa[2,high]),tint))
  rack.readout(rows)
  if im.is_item_hovered():im.set_tooltip('Hold H over a surface to heat it. Dark fabric can be charred even after the flame goes out.')
  if rack.key('Inspect coil',(152,30)):
   inspect_part(16)
  im.same_line()
  if rack.key('Fire test',(152,30)):heat_test()
  if im.is_item_hovered():im.set_tooltip(f'Repairs and applies a brake, 260 Hz square at {overload_volts(a):.1f} V and {FIRE_RATE}x heat. Keeps your immunity settings.')
  if replaying:
   im.text('Recorded heat %.3f s'%aa[71,2])
  else:
   slider('Heat rate',44,0,1,FIRE_RATE,'%.0fx')
   if im.is_item_hovered():im.set_tooltip('Heat and combustion time only. Motion and AC cycles stay at 48 kHz.')
  slider('Brake',44,2,0,5500,'%.0f /s')
  if im.is_item_hovered():im.set_tooltip('Magnetic damping relative to the motor. Fades outside the gap.')
  if im.button('Normal loads & heat',(-1,24)):
   params[43]=1,0,0,0;params[44]=1,0,0,0;params[9,:2]=0,0;params[0,:2]=active.b.tuning or active.b.fs,2.83

 im.end()


def inspect_part(sec):
 global section,yaw,pitch,dist,pivot,dirty,last,sample
 a=active.mesh
 if (sec==19 and not a.b.area and not a.parts.get("duct")) or (sec==33 and a.b.moulded):return
 if sec==13 and a.b.bare:sec=11
 rig.reset_target()
 rig.flex=sec in views.panels
 rig.parallel=sec==22 or sec in views.panels
 yaw,pitch,pivot,dist=views.frame(sec,a,*ui_size(),rig.parallel,hide)
 section=sec;dirty=True;last=None;sample=0
def alignment_meter(clearance):
 offset,peak,tilt,worst=aa[334,8:12]
 points=np.nan_to_num(aa[334,12:16].astype(float)).reshape(2,2)
 x,y=im.get_cursor_screen_pos();d=im.get_window_draw_list()
 d.add_rect_filled((x,y),(x+265,y+130),0xff22201a,4)
 x+=64;y+=65
 for r in (15,30,45,54):d.add_circle((x,y),r,0xff504c35,64,1.)
 for k in range(36):
  a=k*math.pi/18;dx,dy=math.cos(a),math.sin(a)
  r=50 if k%3 else 47
  d.add_line((x+r*dx,y+r*dy),(x+54*dx,y+54*dy),0xff887e5d)
 d.add_line((x-53,y),(x+53,y),0xff735a34)
 d.add_line((x,y-53),(x,y+53),0xff735a34)
 r=max(1.e-6,clearance)
 ends=[(x+dx*48/max(r,math.hypot(dx,dy)),y-dy*48/max(r,math.hypot(dx,dy))) for dx,dy in points]
 d.add_line(*ends,0xffddceac,2.)
 d.add_circle_filled(ends[1],4.,0xff59b7ff)
 d.add_circle(ends[0],6.,0xffaefb76,24,2.)
 for j,(val,col) in enumerate([('BORE   /   mm',0xffe2dfb7),('Now   %.3f'%(offset*1000),0xffaefb76),('Peak  %.3f'%(peak*1000),0xffe2dfb7),('Tilt  %.2f deg'%math.degrees(tilt),0xffe2dfb7),('Max   %.2f deg'%math.degrees(worst),0xffe2dfb7),('Scale  %.3f'%(r*1000),0xff59b7ff)]):
  d.add_text((x+64,y-58+j*20),col,val)
 im.dummy((265,130))
 if im.is_item_hovered():im.set_tooltip('Green ring = front of coil. Amber dot = rear. The dial follows the bore. Full scale is nominal outer wire clearance. Markers stop at the edge. Four samples per end estimate tilt and offset. Detached turns affect this reading. See gap force for actual contact.')
def impact_spoke():
 global running,steps,dirty,pivot,dist,yaw,pitch
 # Single external impulse to four real basket nodes. Do not touch debris or cuts.
 if active.live or tape.active or replaying or tape.play:return
 ids=strike(active.mesh,rig.squeeze,rig.spoke)
 center=grabber.positions()[ids].mean(0)
 inspect_part(18)
 pivot=rig.pose(section).local(center)
 radial=pivot-[0.,active.mesh.cy,0.]
 yaw=math.atan2(radial[0],.012*active.b.outer*.001)
 pitch=math.atan2(radial[1],math.hypot(radial[0],.012*active.b.outer*.001))
 dist=active.b.outer*.001*.88
 steps=8;running=True;dirty=True
def inspection_toolbar(w,h,bottom):
 global dirty,pending,lightStyle,sample
 width=w-600
 if faceplate('Inspection',250,48,width,42,False):
  im.push_id('inspection')
  style=browser.toolbar(width,active.mesh,section,inspect_part,lightStyle)
  if style!=lightStyle:lightStyle=style;sample=0
  im.pop_id()
 im.end()
 if section==13:
  a=active.mesh
  if faceplate('Spider',0,573,250,bottom-573):
   gapRadius=a.p[a.parts['motor'][48],0]-a.p[a.parts['winding'][0],0]-a.wireRadius
   if active.live:
    im.text_wrapped('Switch to Full 3D to measure offset, pull the cloth or cut an inner seam.')
    if im.button('Full 3D + reset'):switch_mode(False)
    im.end();return
   alignment_meter(float(gapRadius))
   im.separator()
   slider('Lateral stiffness',37,0,.05,2.5,'%.2fx')
   if im.is_item_hovered():im.set_tooltip('Resistance to sideways shear across each corrugation. Torn connections carry no load.')
   slider('Hoop stiffness',37,2,.10,3.,'%.2fx')
   slider('Tear strength',37,1,.1,3.,'%.2fx')
   if im.button('Stock weave'):params[37,:3]=1
   im.same_line();im.text('Broken  %d'%aa[2,14])
   im.separator()
   im.text('Gap %.3f N   Peak %.3f N'%tuple(aa[2,12:14]))
   im.text('Sliding %d    Sticking %d'%tuple(aa[3,6:8]))
   slider('Side load N',1,1,-2.,2.,'%.3f')
   if im.button('Side test + reset',(126,24)):launch('Side')
   if im.is_item_hovered():im.set_tooltip('Fresh assembly at Fs, 24 mV RMS and 0.4 N lateral load. Clears the current take. Compare with Cut seam.')
   im.same_line()
   im.begin_disabled(replaying or tape.active or tape.play)
   if im.button('Cut seam',(123,24)):
    active.cut_spider();dirty=True
    if not running:pending=1
   if im.is_item_hovered():im.set_tooltip('Sever the inner attachments of all active spiders. Repair restores them. Paused runs advance one step.')
   im.end_disabled()
   if im.button('Remove side load',(-1,22)):params[1,1]=0
  im.end()
from experiments import cards
dock=7
selectedCase=''
def cap_probe(a):
 # Scale a rounded probe with the formed height, using a light handle
 # so the contact patch can spread before the sheet snaps through.
 tip=a.p[a.parts['cap'][-1],2]
 height=tip-a.p[a.parts['cone'][0],2]
 params[4,3]=.8*height
 params[5,1:3]=.003,525.*(height/.01)**.6

def launch(key,fraction=1.15):
 global powerRun,coolingDrive,launcher
 launcher=0
 if key=='Cooling':coolingDrive=params[0,:2].copy()
 global running,mode,gun,grab,tool,music,plug,steps,aa,timeline,selectedCase,dock,section,pivot,yaw,pitch,dist
 b=active.b
 if key=='Glass':
  boxbench.b=boxbench.replace(b,cone=2,cone_mm=0.)
  boxbench.hz,boxbench.volts=b.fs,2.83
  apply_design(persist=False)
  if active.b!=boxbench.b:return
 switch_mode(False)
 protection=params[10,3]
 repair_design()
 params[:]=initial;active.attach(b.fs,2.83);params[10,3]=protection
 aa=active.meters();running=True;gun=False;grab=False;tool=1;music=False;plug=0;steps=32;mode=0
 timeline='';selectedCase=key;dock=7;powerRun=None
 tape.frames=[];tape.flow=[];tape.signal=None;tape.pos=0;tape.msg='Bake the applied model'
 a=active.mesh;r=b.outer*.0005
 frame_design(True)
 if key=='Cooling':
  params[0,:2]=coolingDrive
  timeline=key
  params[44,0]=60.
  if b.multiway:select_feed(1)
 if key=='Power':
  from power import PowerRun
  powerRun=PowerRun(b,fraction=fraction);timeline=key
  activity.start('power','Power test','TESTING')
  if b.multiway:select_feed(1)
  powerRun.drive(params)
  frame_design()
 if key in ('Beat','Sweep'):
  params[11,0]=2 if key=='Beat' else 1
  params[0,1]=5 if key=='Beat' else 4
 if key in ('Cannon','Moon','Float','Cap','Punch','Dent','Peel','Rip'):
  gun=True;tool=2;dock=2;params[0,1]=0.
  radius=np.clip(r*.108,.002,.014);params[4,3]=radius
  params[5]=1,.015,2700.,.4
  params[6]=0,0,-power,1
  params[4,:3]=0,a.cy,.06*r+radius+.006
  if key=='Moon':params[3,1]=-1.62;params[4,3]=1.65*radius;params[4,2]+=radius
  if key=='Float':params[3,:3]=0;params[6,:3]=.25,.08,-.3
  if key=='Rip':
   params[2,1]=.20;mode=2
   row=a.parts['surround'][16*48]
   params[4,:3]=a.p[row]+[0,0,radius+.001];params[6,2]=-6.
  if key in ('Cap','Punch','Dent','Peel'):
   if key=='Punch':params[2,2]=.10;params[4,3]=radius*.48
   if key=='Peel':params[2,0]=.065
   i=a.parts['cap'][-1] if key=='Cap' else a.parts['cone'][0 if key=='Peel' else 4*48]
   params[4,:3]=a.p[i]+[0.,0.,params[4,3]+.0004]
   params[5,:3]=0,.003,650.
   if key=='Cap':
    cap_probe(a)
    params[4,2]=a.p[i,2]+params[4,3]+.0004
   params[6,:3]=0.
   timeline=key
 if key=='Rub':params[1,1]=8;params[0,1]=6;inspect_part(16);dock=3
 if key in ('Chafe','Scorch'):
  active.expose_leads(.88 if key=='Chafe' else 1.)
  params[13,0]=3.;params[8,2]=1;params[0,:2]=100,7 if key=='Chafe' else 30
  params[44,0]=5 if key=='Chafe' else 10;params[9,0]=1
  inspect_part(14);dock=3;mode=3
 if key=='Ignite':heat_test();inspect_part(10)
 if key=='Heat':soak_fixture(params);mode=3;inspect_part(16)
 if key=='Bottom':params[0,:2]=max(8,b.fs*.5),18;inspect_part(16)
 if key=='Pulse':params[0,:2]=80,10;params[9,0]=1
 if key=='Eject':params[43,:3]=.055,260.,0.;timeline=key;frame_design()
 if key=='Crush':params[2,3]=.15;params[43,2]=-170;timeline=key;inspect_part(10)
 if key=='Tinsel':inspect_part(14);dock=3
 if key=='Launch':params[48,3]=1000;timeline=key;inspect_part(9);steps=8
 if key=='Side':params[1,1]=.4;params[0,1]=.024;inspect_part(13);dock=3
 if key=='Web':params[37,1]=.15;inspect_part(13)
 if key=='Spin':
  params[3,:3]=0.;active.spin()
  inspect_part(20)
def load_schedule(available=384):
 global timeline,running
 t=active.tick
 if timeline=='Cooling':
  params[0,:2]=coolingDrive
  params[44,0]=60.
  return min(available,coolingTicks-t)
 if timeline=='Power':return powerRun.drive(params,available)
 if timeline=='Cap':
  if t>=2400:running=False;timeline='';return 0
  a=active.mesh
  tip=a.p[a.parts['cap'][-1],2]
  height=tip-a.p[a.parts['cone'][0],2]
  # Ramp the spring handle. Only the sphere contacts the sheet.
  at=t-t%24
  depth=min(1.,at/720.,(1680-at)/480.)
  # Allow a little extra travel for suspension compliance, capped
  # for small domes. Update the handle on the solver clock.
  travel=.86*height+min(.24*height,.0023)
  params[4,2]=tip+params[4,3]+.0004-travel*depth
  return min(24-t%24,2400-t)
 if timeline in ('Dent','Punch','Peel'):
  # Move the handle once after spawning. The ball and sheets are free masses.
  if t==0:return 1
  if t<1200:
   if t==1:params[4,2]-=min(.014,.23*active.b.outer*.0005)
   return 1200-t
  if t==1200:params[4,2]+=min(.035,.5*active.b.outer*.0005)
  if t>=2400:running=False;timeline='';return 0
  return 2400-t
 if timeline in ('Eject','Crush'):
  if t<768:return 768-t
  params[43,1:3]=0;timeline=''
 if timeline=='Launch':
  if t<144:return 144-t
  timeline='';running=False;return 0
 return 384
testWatts=1.
def case_ui(w,top,height):
 global selectedCase,testWatts
 if faceplate('Experiments   /   resets the run',w-350,top,350,height):
  rating=active.b.rated_w
  im.text('Xmax power   /   %.1f Hz'%active.b.test_hz)
  for j,fraction in enumerate((1.,1.15)):
   if j:im.same_line()
   if rack.key('%d%%    /    %.3g W'%(round(fraction*100),fraction*active.b.xmax_watts),(156,27)):launch('Power',fraction)
   if im.is_item_hovered():im.set_tooltip('Measured input power at %.1f Hz for five cycles.\n100%% uses the linear Xmax calculation. Thermal limits may be lower.'%active.b.test_hz)
  if rating:
   if rack.key('Rated    /    %g W'%rating,(156,27)):launch('Power',rating/active.b.xmax_watts)
   if im.is_item_hovered():im.set_tooltip('Driver input rating. A continuous sine can still cause overtravel or burn the coil.')
   im.same_line()
   if rack.key('Lower limit',(156,27)):launch('Power',min(1.,rating/active.b.xmax_watts))
   if im.is_item_hovered():im.set_tooltip('Test at the lower of the driver rating and calculated Xmax power.')
  else:im.text('Rated power unknown')
  im.set_next_item_width(156)
  _,testWatts=im.input_float('##test_watts',testWatts,0.,0.,'%.4g')
  if im.is_item_hovered():im.set_tooltip('Custom input watts at tuning. The 100% and 115% tests use Xmax, regardless of thermal rating.')
  im.same_line()
  im.begin_disabled(not .0001<=testWatts<=1.e6)
  if rack.key('Test watts',(156,27)):launch('Power',testWatts/active.b.xmax_watts)
  im.end_disabled()
  if selectedCase=='Power' and powerRun is not None:
   status='Held' if powerRun.passed else ('Stopped' if powerRun.done else 'Measuring')
   watts,volts=powerRun.reading()
   im.text('%s   %.3g W   /   %.2f V   /   %d cycles'%(status,watts,volts,powerRun.cycle))
   travel=1000*aa[334,5]
   damaged=aa[73,2]>0 or aa[67,15]>0
   ink=(.73,.08,.03,1) if damaged else (.65,.30,.02,1) if travel>active.b.xmax else (.04,.35,.17,1)
   im.text_colored(ink,'%.2f / %g mm    %d broken links'%(travel,active.b.xmax,aa[73,2]))
   if powerRun.done and not powerRun.passed:im.text('Target not held')
   if powerRun.spectrum:
    im.text('THD 2-5   %.2f%%     Residual   %.2f%%'%powerRun.spectrum)
    if im.is_item_hovered():im.set_tooltip('Five cycles at a fixed baffled mic 25 cm from the driver. Residual includes noise and transients.')
  im.push_id('cases')
  for j,(name,key,tip) in enumerate(cards):
   if j%3:im.same_line()
   selected=key==selectedCase
   if selected:im.push_style_color(im.Col_.button,(1.,.78,.39,1.))
   if rack.key(name,(101,28),selected):launch(key)
   if im.is_item_hovered():
    im.begin_tooltip();im.push_text_wrap_pos(310)
    im.text_colored(blue,name);im.text_wrapped(tip)
    im.text_colored(muted,'Resets damage and clears the current bake.')
    im.pop_text_wrap_pos();im.end_tooltip()
   if selected:im.pop_style_color()
  im.pop_id()
 im.end()
shockSpeed=15.
takePath=None
def import_take(path):
 global aa,replaying,running,dirty
 b,hz,volts,mic,frames,flow,digest,kit,unit=recorder.load_take(path,True)
 candidate=workmodel.Model(b,kit)
 if recorder.signature(candidate.mesh)!=digest:raise ValueError('Different speaker topology')
 boxbench.b=b;boxbench.hz=hz;boxbench.volts=volts
 apply_design(False,candidate)
 tape.frames=frames;tape.flow=flow;tape.mic=mic;tape.ms=len(frames)*2
 tape.description=dict(assembly=boxbench.assembly.record(b,hz,volts),topology=digest,kit=kit,flow_unit=unit)
 tape.flow_unit=unit
 tape.mix();aa=tape.show(0)
 replaying=True;running=False;dirty=True
 tape.msg='Loaded take. Press Play take.'
def seek_take(j):
 global aa,dirty,running,replaying
 tape.stop();running=False;replaying=True;aa=tape.show(j);dirty=True

def take_ui():
 global takePath
 im.text_colored(blue,'Recorded physics    /    Load replaces the bench and clears unsaved damage')
 paths=recorder.takes()
 if takePath not in paths:takePath=paths[0] if paths else None
 if paths:
  im.set_next_item_width(330)
  changed,index=im.combo('##takes',paths.index(takePath),[recorder.take_label(p) for p in paths])
  if changed:takePath=paths[index]
  im.same_line()
  if im.button('Load take + reset'):
   try:import_take(takePath)
   except Exception as exc:tape.msg='Load failed. '+str(exc)
  im.same_line()
 if im.button('Save current take'):
  try:takePath=tape.export()
  except (ValueError,OSError) as exc:tape.msg=str(exc)
 im.text_wrapped(tape.msg)
 im.text_wrapped('Loading a take replaces the current design. Run starts a fresh simulation.')
 if tape.frames:
  if im.button('Show last frame'):seek_take(len(tape.frames)-1)
  first=tape.first_open()
  if first is not None:
   im.same_line()
   if im.button('First open circuit'):
    seek_take(first);inspect_part(11)
   im.same_line()
   im.text('Heated %.2f s'%tape.frames[first][2][6,14])
  im.same_line();im.text('%d ms   /   %d physics steps'%(len(tape.frames)*2,len(tape.frames)*96))

def strike_panel():
 global running,dirty,pivot,dist,section,yaw,pitch,tool,gun,grab,selectedCase,timeline,replaying
 switch_mode(False)
 if replaying:repair_design()
 tape.stop();release();deck.playing=False
 selectedCase='Panel';timeline='';gun=False;tool=1;grab=False
 a=active.mesh
 radius=min(.022,.22*min(a.W,a.H))
 params[4]=0.,0.,-2*a.D-radius-.001,radius
 params[5]=1,.08,3500.,.35
 params[6]=0.,0.,shockSpeed,params[6,3]+1
 params[9,1]=1
 section=8;dist=4.7*min(a.W,a.H);pivot=np.array([0.,0.,-2*a.D])
 yaw=math.pi-.34;pitch=.17
 running=True;dirty=True
def launch_controls():
 global shotSpeed,shotSpin,steelTarget,showWinding,sample,pivot,yaw,pitch,dist,dirty
 im.text_colored(blue,impact.KINDS[launcher-1]+'   /   Click in the scene or press F to launch. Each launch replaces the previous shot and plate.')
 shotSpeed=dial('Speed',shotSpeed,1.,120.,'%.1f m/s')
 im.same_line();shotSpin=dial('Spin',shotSpin,-3000.,3000.,'%.0f rpm')
 im.same_line();steelTarget=check('Steel plate',steelTarget)
 im.same_line()
 if im.button('Frame plate'):
  steelTarget=True;rig.lock='Fixed';pivot=plate_center();yaw=.32;pitch=.12;dist=.68;dirty=True
 im.same_line()
 if im.button('Clear shot'):impact.clear(active);dirty=True
 if active.projectile is not None and aa[45,0]:
  im.text('Estimated peak   %.1f C     Plate   %s     Broken links   %d     Torn stitch legs   %d'%(aa[45,8],'%.1f C'%aa[45,9] if aa[45,7] else '--',aa[45,10],aa[45,11]))
 if launcher==1:
  old=showWinding;showWinding=check('Show yarn under leather',showWinding)
  if old!=showWinding:dirty=True;sample=0

def impact_ui(w,h):
 global freeze,launcher
 global running,section,pivot,yaw,pitch,dist,dirty,shockSpeed,plug,music,dock,tool,gun,power,lightStyle,reconstruction
 width=w
 height=192 if dock in (0,7) else 258
 if faceplate('Bench instruments',0,h-height,width,height,False):
  im.push_id('dock')
  dock=(choose(['Receiver','Impact','Amplifier','Probe','Faults','Materials','Advanced','Takes'],(dock+1)%8)-1)%8
  a=active.mesh;b=active.b
  if dock==7:
   rack.receiver(width-20,params,aa,plug,running,b.max_hz)
  elif dock==0:
   mass=float(a.mass[a.parts['ferrite'][:8]].sum())
   hz,voltage,shockSpeed,view,fire=rack.impact_panel(width-20,shockSpeed,aa[3,4],aa[3,5],mass,params[0,1],aa[0,1],params[0,0],not running)
   params[0,:2]=hz,voltage
   if view:
    section=10;yaw=2.20;pitch=.21;dist=active.b.outer*.00272
    viewAxes=camera(np.zeros(3),yaw,pitch,dist,w,h,0)
    pivot=np.array([0.,a.cy,-.28*active.b.outer*.001])+dist*(viewAxes[1,:3]*.085-viewAxes[2,:3]*.048)
    dirty=True
   if fire:tape.stop();switch_mode(False);hit_ferrite(shockSpeed,a);running=True
  elif dock==1:
   if width>=755:
    level,port,on=rack.amp(width-20,float(params[0,1]),aa[0,1],aa[0,0],plug,not bool(params[9,1]))
    params[0,1]=min(1000,level)
   else:
    port=choose(['Amp','120 V 60 Hz','230 V 50 Hz'],plug)
    on=check('Power',not params[9,1])
   if port!=plug:
    switch_mode(False);plug=port;running=False;params[9,1]=1;deck.playing=False;music=False;params[48,3]=0.
   elif on!=bool(1-params[9,1]):
    params[9,1]=not on
    if on:running=True
  elif dock==2 and launcher:
   launch_controls()
   im.text('Middle drag to orbit. Use Orbit to zoom. Repair resets the scene.')
  elif dock==2:
   if im.button('Use probe   G'):tool=2;gun=True;release()
   im.same_line()
   if rack.key('Fingertip',(108,28)):
    switch_mode(False);tool=2;gun=True;release();cap_probe(active.mesh)
   if im.is_item_hovered():im.set_tooltip('Match the ball to the dome. Hold left mouse and scroll toward the speaker. Shift for fine depth.')
   im.same_line()
   if im.button('Remove ball'):params[5,0]=-1;dirty=True;tool=1;gun=False
   im.same_line();im.text('F fires   /   left drag to grab   /   wheel sets depth   /   right click releases')
   slider('Radius mm',4,3,1,40,'%.1f',1000);im.same_line()
   slider('Mass g',5,1,1,200,'%.1f',1000);im.same_line()
   power=dial('Launch speed',power,.1,45.,'%.1f m/s')
   slider('Spring N/m',5,2,50,30000,'%.0f');im.same_line()
   slider('Friction',5,3,0.,1.,'%.2f')
   im.text('Ball speed %.3f m/s     Contact %.2f N     Peak %.2f N'%(np.linalg.norm(aa[4,4:7]),aa[4,7],aa[4,12]))
   cap_readout(a)
   slider('Bl T m',0,3,.1,max(20.,a.bl*2),'%.2f');im.same_line()
   slider('Re ohm',0,2,.3,16.,'%.2f');im.same_line()
   slider('Le mH',40,2,0.,5.,'%.3f',1000);im.same_line()
   if im.button('Stock motor'):params[0,2:]=b.re,a.bl;params[40,2]=b.le*.001
   for name,vec in [('Upright',(0,-9.81,0)),('Face up',(0,0,-9.81)),('Face down',(0,0,9.81)),('Zero g',(0,0,0))]:
    if im.button(name):params[3,:3]=vec
    im.same_line()
   freeze=check('Pause on open circuit or fire',freeze)
  elif dock==3:
   slider('Contact ohms',8,0,.005,.5,'%.3f');im.same_line()
   slider('Lead tug N',13,0,-30,30,'%.2f');im.same_line()
   slider('Coil side N',1,1,-35.,35.,'%.2f')
   params[8,2]=check('Ground basket',params[8,2]);im.same_line()
   if im.button('Strip lead insulation'):active.expose_leads(1.)
   im.same_line()
   if im.button('Remove loads'):params[13,0]=0;params[1,1]=0
   im.text('Shunt %.3f A   /   Contact %.3f W    /    Section %.3f A   /   Arc %.3f W'%(aa[5,7],aa[5,5],aa[5,6],aa[5,9]))
   im.text('Peak %.2f A   /   dI/dt %+.1f A/ms   /   Peak %.1f A/ms'%(aa[4,13],aa[4,14]*.001,aa[4,15]*.001))
   im.text_wrapped('A short needs a return path through exposed wire or the grounded frame.')
  elif dock==4:
   im.text_colored(blue,'Build materials    /    changing these rebuilds the assembly and resets damage')
   im.set_next_item_width(184)
   changed,cone=im.combo('Cone',b.cone,boxbench.diaphragm_names(b))
   im.same_line();im.set_next_item_width(128)
   c2,roll=im.combo('Roll',b.roll,boxbench.assembly.rolls)
   c3=c4=False;panel=b.panel;braced=b.braced
   if not b.moulded:
    im.same_line();im.set_next_item_width(198)
    c3,panel=im.combo('Wall',b.panel,[v.name for v in panels[:8]])
    im.same_line();c4,braced=im.checkbox('Rear battens',bool(b.braced))
   if changed or c2 or c3 or c4:
    edit_active();boxbench.opened=False
    boxbench.b=boxbench.replace(b,cone=cone,cone_mm=0. if changed else b.cone_mm,roll=roll,panel=panel,wall=panels[panel].mm if c3 else b.wall,braced=int(braced))
    apply_design()
    if active.b!=boxbench.b:boxbench.opened=True
   stock=a.sections[0]['cone']
   im.text('Cone %.3f mm   /   %.2f g   /   %.2f N/mm yield     Moving %.2f g    Catalog Mms %.2f g'%(stock.mm,a.sheetData['cone'][1]*stock.areal*1000,stock.yield_line*.001,a.movingMass*1000,a.mms*1000))
   if im.is_item_hovered():
    im.begin_tooltip()
    im.text('Estimated stock    /    F4 to set cone thickness')
    for part,(layer,area) in a.sheetData.items():
     im.text('%-16s %6.3f mm   %5.1f g/m²   %6.3f g'%(part,layer.mm,layer.areal*1000,area*layer.areal*1000))
    im.text('Copper   %.3f mm wire   %d turns in 24 simulated rows'%(2000*math.sqrt(a.strandArea/math.pi),a.turns))
    im.text('Moving mass is the sum of the main moving parts. Catalog Mms includes an air load.')
    im.end_tooltip()
   if b.special:
    im.text('Reinforced shell  /  10 mm      Granite  /  42 kg      Total  /  %.2f kg'%a.mass.sum())
    im.text_wrapped('Spiral line: 64 air cells. Adjust damping in the designer (F4).')
   elif b.printed:
    im.text_colored(blue,'%s     %.2f mm layers     %d walls     %.0f%% infill'%(panels[b.panel].name,b.layer,b.walls,b.infill))
    im.text('In-layer breaks %d    Across layers %d    Open %.2f mm²'%(aa[6,0],aa[6,1],aa[6,2]))
    im.text('Peak cohesive damage   %.1f%%'%(100*aa[6,3]))
    im.text_wrapped('Estimated layer response. Cuts also open leaks. No lifetime prediction.')
    slider('Static load Pa',13,1,-10000,10000,'%.0f')
   elif b.moulded:
    im.text('%s    /    %.3f kg    /    estimated sections'%(b.alignment,a.mass.sum()))
   else:
    im.text_wrapped(panels[b.panel].desc)
    im.text('Actual gauge %.1f mm    Density %.0f kg/m³   Modulus %.2f GPa   Cabinet %.3f kg'%(b.wall,panels[b.panel].rho,panels[b.panel].E,a.mass[a.nodes[:,11]==11].sum()))
    slider('Static panel load Pa',13,1,-10000,10000,'%.0f')
    im.same_line()
    if im.button('Unload panels'):params[13,1]=0
    im.same_line()
    if im.button('Strike back panel'):strike_panel()
    if im.is_item_hovered():im.set_tooltip('Launch an 80 g sphere from behind the box. Cuts power and keeps existing damage.')
    im.same_line()
    shockSpeed=dial('m/s',shockSpeed,.5,50.,'%.1f')
    if b.panel in (0,3):
     im.same_line()
     if im.button('Rotate grain + reset'):
      edit_active();boxbench.b=boxbench.replace(b,grain=1-b.grain);apply_design()
    im.text('Face splits %d     Core breaks %d     Through openings %.2f mm²     Peak damage %.1f%%'%(*aa[6,:3],100*aa[6,3]))
    if b.panel<4:
     slider('Wood strength',12,0,.05,3,'%.2fx');im.same_line()
     slider('Separation',12,1,.1,3,'%.2fx');im.same_line()
     slider('Core bond',12,3,.05,3,'%.2fx')
  elif dock==6:take_ui()
  else:
   slider('Cap glue',2,0,.02,3.,'%.2fx');im.same_line()
   slider('Roll tear',2,1,.02,3.,'%.2fx');im.same_line()
   slider('Cone tear',2,2,.02,3.,'%.2fx');im.same_line()
   slider('Struts',2,3,.02,3.,'%.2fx')
   slider('Static friction',50,2,0,1.2,'%.2f');im.same_line()
   slider('Sliding',50,3,0,1.2,'%.2f');im.same_line()
   slider('Magnet bond',48,1,.01,3.,'%.2fx')
   slider('Gravity X',3,0,-20,20,'%.2f');im.same_line()
   slider('Gravity Z',3,2,-20,20,'%.2f');im.same_line()
   reconstruction=check('Temporal reconstruction',reconstruction)
   cap_readout(a)
   slider('Bl T m',0,3,.1,max(20.,a.bl*2),'%.2f');im.same_line()
   slider('Re ohm',0,2,.3,16.,'%.2f');im.same_line()
   slider('Le mH',40,2,0.,5.,'%.3f',1000);im.same_line()
   if im.button('Stock motor'):params[0,2:]=b.re,a.bl;params[40,2]=b.le*.001
   for name,vec in [('Upright',(0,-9.81,0)),('Face up',(0,0,-9.81)),('Face down',(0,0,9.81)),('Zero g',(0,0,0))]:
    if im.button(name):params[3,:3]=vec
    im.same_line()
   freeze=check('Pause on open circuit or fire',freeze)
  im.pop_id()
 im.end()

def cap_readout(a):
 ids=a.parts['cone'][:48]
 edge=np.frombuffer(q.read_buffer(state,64*int(ids[0]),64*48),'f').reshape(-1,16)[:,:3]
 axis=np.cross(edge[0]-edge[24],edge[12]-edge[36]);axis/=max(1e-12,np.linalg.norm(axis))
 tip=position(a.parts['cap'][-1])
 height=float((tip-edge.mean(0))@axis)
 rest=a.p[a.parts['cap'][-1],2]-a.p[ids[0],2]
 im.text('Dome height %.3f mm    Change %+.3f mm    Relative to moving glue ring'%(height*1000,(height-rest)*1000))

autoBatch=True
batchTime=0.
batchCount=0
def batch_control(elapsed):
 global steps,batchTime,batchCount
 # Update from measured end-to-end frame time. Every dispatch is still 1/48000 s.
 if not (not active.live and autoBatch and running and not replaying and not tape.play and not tape.active and not boxbench.opened):
  batchCount=0;batchTime=0.;return
 if params[44,0]>10 or held>=0 or params[17,0]<0:
  batchCount=0;batchTime=0.;return
 if elapsed>.16 or elapsed<.001:return
 batchCount+=1;batchTime+=elapsed
 if batchCount>=6:
  cost=batchTime/batchCount
  if cost<.028 or cost>.034:
   factor=max(.73,min(1.25,(.031/cost)**.75))
   steps=max(4,min(384,int(round(steps*factor))))
  batchCount=0;batchTime=0.
def set_performance(index):
 global performance,batchCount,batchTime,sample,dirty
 performance=active.profile=index
 batchCount=0;batchTime=0.
 sample=0;dirty=True;browser.wasVisible=False

def performance_menu():
 presets=workmodel.profiles
 name,divisor=presets[performance]
 locked=timeline in ('Power','Cooling')
 caption='Axial   48 kHz' if active.live else 'Test   48 kHz' if locked else f'{name}   {48//divisor} kHz'
 im.set_cursor_pos_y(13)
 im.set_next_item_width(151)
 im.set_next_window_size_constraints((276,0),(350,360))
 if im.begin_combo('##performance',caption,im.ComboFlags_.height_large):
  im.text_colored(blue,'FULL 3D    /    General contact rate')
  for i,(title,step) in enumerate(presets):
   if im.selectable(title,i==performance,0,(0,22))[0]:set_performance(i)
   im.same_line(184);im.text_colored(blue,f'{48//step} kHz')
  im.separator()
  im.text('Lower rates can miss fast impacts.')
  im.text('Eco limits render scale to 70%.')
  im.text('Minimum uses Simple at up to 45%.')
  im.text('Structure and audio stay at 48 kHz.')
  im.text('Bakes and power tests use Precision.')
  im.end_combo()
 elif im.is_item_hovered():
  im.set_tooltip('Full 3D performance. Changes general contacts and solver iterations without resetting.\nMotor gap, wire sweeps and structural substeps stay at full rate.')

def tool_panels(b):
 global launcher,shotSpeed,steelTarget,floorStyle,dock,grab,tool,gun,brushMode,brushRadius
 global mode,scale,sample,exposure,insideLight,veneer,glassCone,glassRoll,dirty,photoRequest
 if faceplate('Mouse tools',0,48,250,175):
  change=choose(['Orbit','Nodes','Ball'],tool)
  if change!=tool:
   if change:switch_mode(False)
   tool=change;gun=tool==2;release()
  if tool==2:
   choice=choose(['Probe','Baseball','.50','Marble'],launcher)
   if choice!=launcher:
    launcher=choice;grab=False;params[5,0]=-1;dock=2
    shotSpeed=(0.,42.,110.,12.)[choice];steelTarget=choice==2
   if launcher:
    if tape.active:im.text('Adjust launch below')
    elif rack.key('Launch controls',(-1,27),dock==2):dock=2
    im.text('Click to fire   /   Middle drag to orbit')
   else:
    if rack.key('Fingertip',(-1,27)):cap_probe(active.mesh)
    im.text('Drag to push   /   Wheel sets depth')
  if tool==1:
   choice=choose(['Point','Circle'],brushMode)
   if choice!=brushMode:brushMode=choice;release()
   grip_slider()
   if brushMode:brushRadius=dial('Radius',brushRadius,6,220,'%.0f px')
   im.text('Wheel for grip · Shift for depth')
   if im.is_item_hovered():im.set_tooltip('Ctrl + Shift for fine depth. Right-click to pin. Esc releases.')
  if tool==0:
   im.text('Alt + drag to pan     C to focus')
   current,emf,_,voltage=scope_samples()
   rack.scope(230,84,[emf,current*voltage],['EMF V','INPUT W'])
   if im.is_item_hovered():im.set_tooltip('Back EMF and input watts. Peak magnitudes over the latest 21.33 ms, independently scaled.')
 im.end()
 if faceplate('Camera & display',0,223,250,350):
  browser.controls(rig,section,inspect_part,frame_design,lambda:frame_design(True),not b.moulded)
  mode=choose(['Real','Mesh','Strain','Heat'],mode)
  scale=dial('Scale',scale,.3,1.,'%.2f')
  im.same_line()
  im.begin_disabled(studio.force_simple)
  changed,simple=im.checkbox('Simple',studio.simple)
  if changed:studio.simple=simple;sample=0;browser.wasVisible=False
  im.end_disabled()
  if im.is_item_hovered():im.set_tooltip('Reduced resolution without shadows, ambient occlusion or temporal reconstruction. Physics stays unchanged.')
  exposure=dial('Exposure',exposure,.2,2.,'%.2f')
  lamp=dial('Box lamp',insideLight,0.,1.,'%.2f')
  if lamp!=insideLight:insideLight=lamp;sample=0
  new=choose(['Rose gold','Pearl','Black'] if b.family=='opposed' else ['Raw','Walnut','Slate'],veneer)
  if new!=veneer:veneer=new;sample=0
  im.text('Glass look')
  im.same_line()
  _,glassCone=im.checkbox('Cone',glassCone)
  if im.is_item_hovered():im.set_tooltip('Glass appearance only. Use Real shading. The Glass swap experiment changes the physical material.')
  im.same_line()
  _,glassRoll=im.checkbox('Roll',glassRoll)
  if im.is_item_hovered():im.set_tooltip('Glass surrounds on all units. Visual only. Use Real shading.')
  im.set_next_item_width(121)
  changed,floorStyle=im.combo('##floor',floorStyle,['Workshop','Oak floor','Studio'])
  if changed:sample=0;dirty=True
  im.same_line()
  if rack.key('PNG   F3',(-1,26)):photoRequest=True
 im.end()

def recording_ui(w,h):
 global running
 # Keep the same live controls, excluding operations that rebuild the model.
 if faceplate('Recording',0,0,w-350,48,False):
  duration=len(tape.frames)*.002
  im.text_colored((.75,.08,.03,1.),'REC   %.3f s   %.3fx'%(duration,duration/max(.001,tape.elapsed)))
  if im.is_item_hovered():im.set_tooltip('Simulated time and average recording speed. Each frame advances 2 ms.')
  im.same_line()
  if not plug and timeline not in ('Power','Cooling'):
   if not music:
    frequency_slider(250);im.same_line()
   amp_drive(260);im.same_line()
  params[9,1]=check('Cut power',params[9,1])

 im.end()
 tool_panels(active.b)
 if tool==2 and launcher:
  if faceplate('Launch controls',0,h-164,w-350,164):
   launch_controls()
  im.end()
 browser.palette(h,active.mesh,section,inspect_part)
 if faceplate('Finish recording',w-350,0,350,120,False):
  recorded=2*len(tape.frames)
  remaining=tape.elapsed*(tape.ms/max(2,recorded)-1)
  im.push_font(bold,18)
  finish=rack.key('Finish now',(-1,50))
  im.pop_font()
  if im.is_item_hovered():im.set_tooltip('Keep the take up to this frame. Shortcut: Space.')
  im.progress_bar(recorded/tape.ms,(-1,20),'%.3f / %.3f s'%(recorded*.001,tape.ms*.001))
  im.text('Space to finish')
  im.same_line(163)
  im.text('~%.0f s remaining'%remaining if recorded else 'Starting...')
  if finish:tape.finish();running=False
 im.end()
 mic_ui(w,120,h-120)

def workbench_ui(w,h):
 global page,dock,autoBatch,portTint,grab
 global running,pending,steps,tool,section,mode,hide,photoRequest,sample,dirty,gun
 io=im.get_io()
 if not io.want_text_input:
  if im.is_key_pressed(im.Key.g,False):
   switch_mode(False)
   tool=1 if tool==2 else 2;gun=tool==2;release()
  if im.is_key_pressed(im.Key.space,False):
   if tape.active:tape.finish();running=False
   elif tape.play:tape.stop()
   else:running=not running
  if im.is_key_pressed(im.Key.home,False):frame_design()
  if im.is_key_pressed(im.Key.v,False):
   hide=False;browser.toggle()
  if im.is_key_pressed(im.Key.escape,False):browser.open=False
  if im.is_key_pressed(im.Key.o,False):rig.parallel=not rig.parallel
  if im.is_key_pressed(im.Key.f1,False):
   hide=not hide;browser.open=False
   if active.b.multiway and section==8 and dist>2:frame_design()
  if im.is_key_pressed(im.Key.f2,False):page=0;dock=7;hide=False;browser.open=False
  if im.is_key_pressed(im.Key.f3,False):photoRequest=True
 if browser.open and not im.is_mouse_down(0):
  if held>=0 and not pinned:release()
  if grab:grab=False;params[5,0]=1
 if not browser.open:nodes_input(w,h)
 if hide:return
 if tape.active:
  recording_ui(w,h);return
 b=active.b;a=active.mesh
 bottom=h-(192 if dock in (0,7) else 258)
 if faceplate('Transport',0,0,w,48,False):
  im.push_font(bold,20);im.text(' ThieleSim ');im.pop_font()
  global welcome
  if im.is_item_hovered():im.set_tooltip('Choose Design or Break')
  if im.is_item_clicked():
   running=False;tape.stop();deck.playing=False;release();welcome=True
  im.same_line();performance_menu();im.same_line(273);im.set_cursor_pos_y(8)
  action=row(['Pause' if running else 'Run','Step','Repair'],68,32)
  if action in ['Run','Pause']:running=not running
  if action=='Step':running=False;pending=48
  if action=='Repair':repair_design()
  if im.is_item_hovered():im.set_tooltip('Clear damage and restart this mode. Switching Full / Live also resets the speaker.')
  for i,label in enumerate(['Full 3D','Axial 1x']):
   im.same_line()
   im.begin_disabled(bool(i and active.b.layout))
   clicked=rack.key(label,(85,32),i==active.live)
   im.end_disabled()
   if clicked and i!=active.live:switch_mode(bool(i))
   if im.is_item_hovered():im.set_tooltip('Switching resets the speaker. Axial is a reduced preview. Use Full 3D for free motion and damage.')
  im.same_line()
  if rack.key('Design   F4',(104,32)):edit_active()
  im.same_line()
  if rack.key('Bake / replay',(110,32)):page=2
  im.same_line()
  if rack.key('Hide   F1',(85,32)):hide=True
  im.same_line(1002)
  if active.live:im.text('Axial / 48 kHz   No damage')
  else:
   im.set_next_item_width(118)
   changed,steps=im.slider_int('##steps',steps,1,384,'%d steps / frame')[0:2]
   if changed:autoBatch=False
   if im.is_item_hovered():im.set_tooltip('Structural ticks per frame. The contact preset is beside ThieleSim.')
   im.same_line()
   autoBatch=check('Auto 30',autoBatch)
   if im.is_item_hovered():im.set_tooltip('Adjust steps per frame to target 30 fps. Accelerated heat and grabs keep the current setting.')
  im.same_line(1210);rack.immunity(w-1410,params)
  im.same_line(w-198);im.text_colored(blue,'%.1f ms     %.0f fps     %.3fx'%(aa[0,15]/48,io.framerate,speed))
 im.end()
 tool_panels(b)
 if section!=13:
  if faceplate('Current design',0,573,250,bottom-573):
   if rack.key('Edit     F4',(99,29)):edit_active()
   im.same_line()
   if rack.key('New speaker',(-1,29)):edit_active();boxbench.new_speaker()
   im.text_colored(blue,boxbench.DATA[b.driver][0]);im.text(b.name)
   im.text('%.2f L   /   %.0f x %.0f x %.0f mm'%(b.V,*b.box()))
   if b.special:im.text('Scroll    2.99 m   /   64 cells')
   if b.layout:
    im.text_colored(blue,'Pressure   /   Pa')
    for region,vol,p in zip(('Rear','Front','Centre'),boxbench.chambers.volumes(b),aa[7,12:15]):
     if vol:im.text('%-7s %+.2f'%(region,p))
    if a.mouths:im.text('Peak duct   %.2f m/s'%aa[7,15])
   if b.multiway:
    for j,(head,*_) in enumerate(a.heads):
     if j:im.same_line()
     if im.button(head.name.split()[0][:8],(71,22)):focus_head(j)
    if im.button('Shell off',(110,22)):inspect_part(10)
    im.same_line()
    if im.button('Whole',(105,22)):frame_design()
   if b.kind==3:im.text('%d x %s   +%.1f g each'%(b.quantity,b.pr.name,b.ballast))
   if b.area:
    im.text('Duct %.1f mm   /   %.2f cm²'%(b.length,b.area*1e4))
    if portTint:
     for k,(color,text) in enumerate([((.11,.20,.75,1),'0'),((.01,.50,.62,1),'5'),((.74,.42,.01,1),'15'),((.85,.08,.02,1),'30+ m/s')]):
      if k:im.same_line()
      im.text_colored(color,text)
   im.text('Moving %.2f g    Bl %.2f T m'%(a.movingMass*1000,a.bl))
   im.text('Fs %.1f Hz    Qts %.3f'%(b.fs,b.qt))
   im.text('%d nodes    %d links'%(a.count,len(a.pairs)))
   slider('Fold yield',46,0,.2,3.,'%.2fx')
   if im.is_item_hovered():im.set_tooltip('Lower to crease more easily. Hold a node and use Ctrl + Shift + wheel for 0.1 mm depth steps.')
   if rack.key('Load twin W3 + reset',(-1,23)):load_preset(boxbench.HOME);im.end();return
   im.separator()
   if b.special:
    im.text_colored(blue,'Four amplifier inputs')
    im.text('220 / 880 / 3500 Hz')
    im.text_wrapped('Drive a single voice coil from the Amplifier menu. Use Full for burnout.')
   elif b.moulded:
    im.text_colored(blue,b.alignment)
    im.text_wrapped('Estimated dimensions and motor parameters.')
   else:
    im.text_colored(blue,'Cabinet joints')
    slider('Glue',47,2,.01,3.,'%.2fx')
    slider('Nails',47,3,.01,3.,'%.2fx')
    im.text('Out   Glue %d/%d    Nails %d/%d'%(aa[3,0],len(a.seams),aa[3,1],len(a.fasteners)))
    im.text('Leak area    %.2f mm²'%aa[3,2])
   if designNotice:im.text_wrapped(designNotice)
  im.end()
 inspection_toolbar(w,h,bottom)
 if not browser.open:
  old=(rig.cut,rig.side,rig.flex,rig.limit)
  viewui.annotations(w,h,section,a,rig,last,inspect_part,active.tick if not replaying else tape.pos*96)
  if section==18:
   viewui.hammer(w,h,rig,active.live or replaying or tape.play,impact_spoke)
  if old!=(rig.cut,rig.side,rig.flex,rig.limit):sample=0
 impact_ui(w,h)
 signal(w)
 top=48+mic_top()
 if faceplate('Readouts',w-350,top,350,42,False):
  page=choose(['Meters','Damage','Replay','Tests','Fields'],page)
 im.end()
 top+=42
 height=bottom-top
 if page==0:
  if faceplate('Air & motion',w-350,top,350,height):
   v=aa[0]
   rack.readout([
    ('PRESSURE','%+.2f Pa'%v[2]),('DRIVE','%+.2f V   %+.2f A'%(v[0],v[1])),
    ('AXIAL FORCE','%+.2f N'%v[3]),('BL / EMF','%.2f T m   %+.2f V'%(aa[3,8],aa[3,9])),
    ('CONE','%+.3f mm'%(1000*v[6])),('COIL','%+.3f mm'%(1000*aa[334,4])),
    ('PEAK / XMAX','%.3f / %.1f mm'%(1000*aa[334,5],b.xmax))])
   if im.is_item_hovered():im.set_tooltip('Peak winding travel relative to the motor / rated one-way Xmax. Neither is a travel clamp.')
   if b.pr_count==2:im.text('L %+.3f   R %+.3f mm'%tuple(1000*aa[332,4:6]))
   elif b.pr_count:im.text('Passive   %+.3f mm'%(1000*v[7]))
   if b.area:
    changed,portTint=im.checkbox('%.2f m/s###speedColor'%v[10],portTint)
    if changed:dirty=True;sample=0
    if im.is_item_hovered():im.set_tooltip('Color port walls by mean air speed in Real shading. Blue 0, cyan 5, gold 15, red 30+ m/s. One flow per duct.')
    im.same_line()
    if im.button('View port',(86,21)):inspect_part(19);mode=0
   if b.tuning:im.text('Nominal Fb   %.1f Hz'%b.tuning)
   im.separator()
   rack.readout([
    ('COPPER / FORMER','%.0f C   %.0f C'%(aa[1,4],aa[1,5])),
    ('SPIDER BREAKS','%d'%aa[2,14]),('BROKEN LINKS','%d'%aa[73,2]),
    ('CONTACT EVENTS','%d'%aa[73,3])])
   slider('Strength',42,1,.02,4,'%.2fx')
   slider('Gravity Y',3,1,-20.,20.,'%.2f')
   if rack.key('Cut power' if not params[9,1] else 'Restore power',(-1,24)):params[9,1]=1-params[9,1]
  im.end()
 elif page==1:failure_ui(w,top,height)
 elif page==2:mic_ui(w,top,height)
 elif page==3:case_ui(w,top,height)
 else:field_ui(w,top,height)
 browser.inset(w,bottom)
 browser.palette(bottom,a,section,inspect_part)


startFile=boxbench.folder.parent/'Start mode.txt'
welcome=False
remember=True

def start_mode(choice):
 global welcome,page,dock,tool,hide,dirty
 welcome=False;hide=False;dirty=True
 if choice=='design':
  edit_active();boxbench.new_speaker()
 elif choice=='break':
  page=3;dock=1;tool=1
 else:page=0;dock=7

def start_screen(w,h):
 global remember
 if faceplate('Welcome',0,0,w,78,False):
  im.set_cursor_pos((35,17))
  im.push_font(bold,30);im.text('ThieleSim');im.pop_font()
  im.same_line();im.set_cursor_pos((206,30))
  im.text_colored(muted,'T S   /   2 9      •      LOUDSPEAKER WORKBENCH')
  im.set_cursor_pos((w-329,21))
  rack.readout([('LOADED',boxbench.DATA[active.b.driver][0])])
 im.end()
 choice=None
 if faceplate('Choose a workspace',0,h-253,w,253,False):
  d=im.get_window_draw_list()
  left=.5*w-580
  im.set_cursor_pos((left,16))
  im.push_font(bold,21);im.text('What would you like to do?');im.pop_font()
  im.same_line();im.set_cursor_pos((left+888,21))
  _,remember=im.checkbox('Remember the way I start',remember)
  for i,(mode,title,first,second) in enumerate([
   ('design','Design a speaker','Pick a driver, build a cabinet and check travel.','Start with a preset or enter your own specs.'),
   ('break','Break a speaker','Grab a cone, crush a cabinet or burn a coil.','Open experiments with the damage tools ready.')]):
   x=left+586*i;y=h-200
   im.set_cursor_screen_pos((x,y))
   im.invisible_button(mode,(574,122))
   over=im.is_item_hovered()
   if im.is_item_clicked():choice=mode
   d.add_rect_filled((x,y),(x+574,y+122),rack.rgb('554b39'),8)
   d.add_rect_filled((x+2,y+2),(x+572,y+118),rack.rgb('fff7de' if over else 'e7dcc6'),7)
   d.add_rect_filled((x+13,y+12),(x+123,y+108),rack.rgb('172323'),6)
   ink=rack.rgb('ffad62' if i else '95ffcb')
   cx=x+68;cy=y+60
   if i:
    for radius in (35,28,13):d.add_circle((cx,cy),radius,ink,48,2)
    pts=[(cx+12,cy-42),(cx-5,cy-17),(cx+9,cy-13),(cx-14,cy+10),(cx,cy+11),(cx-17,cy+41)]
    d.add_polyline(pts,rack.rgb('172323'),10.,0)
    d.add_polyline(pts,ink,3.,0)
   else:
    d.add_rect((cx-24,cy-32),(cx+24,cy+32),ink,1,2.)
    for radius in (17,6):d.add_circle((cx,cy-8),radius,ink,40,2.)
    d.add_rect((cx-15,cy+17),(cx+15,cy+23),ink)
    for t in range(-36,37,6):
     d.add_line((cx-38,cy+t),(cx-38+(7 if t%18==0 else 4),cy+t),ink)
   rack.bulb(d,x+551,y+23,'start'+mode,float(over))
   im.push_font(bold,23)
   d.add_text((x+147,y+20),rack.rgb('28271f'),title)
   im.pop_font()
   d.add_text((x+148,y+55),rack.rgb('3f3a31'),first)
   d.add_text((x+148,y+78),rack.rgb('3f3a31'),second)
  im.set_cursor_pos((left,190))
  if rack.key('Open workbench',(213,34)):choice='workbench'
  im.same_line();im.text('Both workspaces include all tools. Click ThieleSim to return here.')
 im.end()
 if choice:
  if not test:
   try:startFile.write_text(choice if remember else 'ask',encoding='utf8')
   except OSError:pass
  start_mode(choice)


def ui():
 deck.poll()
 poll_mic()
 draw_panels()
 if draft and draft.apply_when_ready and draft.job and draft.job in activity.jobs:
  activity.jobs[draft.job].detail='Apply to workbench when ready'
 activity.update(deck,tape,powerRun,running and timeline=='Power')
 if welcome or (hide and not boxbench.opened):return
 w,h=map(round,im.get_io().display_size)
 if boxbench.opened:
  activity.draw(346,int(h*.71)-12)
 elif not browser.open:
  activity.draw(264,h-(204 if dock in (0,7) else 270))

def draw_panels():
 global running,grab,prevSize
 if params[17,0]<0:params[17,0]=0.
 io=im.get_io();w,h=map(round,io.display_size)
 if prevSize!=(w,h):prevSize=w,h
 if welcome:start_screen(w,h);return
 if not io.want_text_input and not tape.active and im.is_key_pressed(im.Key.f4,False):
  if not boxbench.opened:edit_active()
  else:boxbench.opened=not boxbench.opened
 if boxbench.opened:
  if tape.play:tape.stop()
  running=False;deck.playing=False;release();grab=False
  boxbench.ui(w,h)
  if draft is not None:
   if boxbench.applyNow:
    draft.apply_when_ready=boxbench.b
    boxbench.applyNow=False
   if draft.apply_when_ready==boxbench.b and draft.model is not None and draft.model.b==boxbench.b:
    draft.apply_when_ready=None
    apply_design()
  elif boxbench.applyNow:apply_design()
  return
 close_draft()
 workbench_ui(w,h)
def advance_motion(count):
 # Split at handle / force changes, maintaining one contiguous sample
 # clock for both the source PCM and the recorded radiator channels.
 global running,timeline
 offset=0
 while offset<count:
  nstep=min(count-offset,load_schedule(count-offset)) if timeline else count-offset
  if nstep==0:
   if not tape.active:break
   # An experiment pause is a UI cue. Record its unforced tail as well.
   running=True;continue
  result=active.run(nstep,offset,precision=tape.active or timeline in ('Power','Cooling'),direct=bool(plug) or timeline in ('Power','Cooling'))
  offset+=nstep
  if timeline=='Cooling' and active.tick==coolingTicks:
   timeline=''
   running=False
   params[44,0]=1.
   if not tape.active:break
  if timeline=='Power':
   powerRun.capture(result,nstep)
   if powerRun.done:
    timeline='';running=False
    if not tape.active:break
 return result if offset else aa

def collect_meter(before,measuring):
 count=active.tick-before
 if count:
  raw=q.read_buffer(grid,126000*4,count*48*4)
  q.write_buffer(grid,126000*4,bytes(len(raw)))
  frames=np.frombuffer(raw,'i4').reshape(count,48)
  if measuring and powerRun:
   powerRun.observe(frames,active.mesh)
   if powerRun.done:powerRun.analyze(active.mesh)
  if not active.mesh.kit or sample_capsule():
   tape.feed_meter(frames)
  else:
   tape.reset_meter();tape.msg='Capsule outside the front measurement region'

def rear_camera(enc):
 # Reuse the exact driver pose and visibility preset of the large camera.
 if studio.rear is None:
  studio.rear=studio.make_inset()
  port=studio.rear
  usage=wgpu.TextureUsage
  port.color=dev.create_texture(size=(port.w,port.h,1),format=fmt,usage=usage.RENDER_ATTACHMENT|usage.TEXTURE_BINDING).create_view()
  browser.texture=gui.backend.register_texture(port.color)
  _,port.screen=layout([('uniform',port.view),('read-only-storage',port.frame)],2)
  port.mesh=lambda:None
 port=studio.rear
 mesh=active.mesh
 if port.mesh() is not mesh:
  import weakref
  port.mesh=weakref.ref(mesh)
  port.angle=views.frame(17,mesh,port.w,port.h,False,True)
 y,p,c,d=port.angle
 cam=optical(c,y,p,d*1.05,port.w,port.h,17,0,rig.tracker.frame['Driver'],False,mesh.W)
 cam[4,0]=params[7,2]+active.b.film_flag
 cam[4,3]=0
 cam[5]=port.w,port.h,exposure,1/2.2
 uniforms=rig.uniforms(17,mesh)
 uniforms[4,0]=0.
 cfg=np.vstack((cam,[0,0,0,active.b.roll],[params[16,0],mesh.b.outer*.001,veneer,browser.rearStyle],uniforms)).astype('f')
 studio.inset(enc,cfg)
 rp=enc.begin_render_pass(color_attachments=[dict(view=port.color,load_op='clear',clear_value=(0,0,0,1),store_op='store')])
 rp.set_pipeline(present);rp.set_bind_group(0,port.screen);rp.draw(3);rp.end()

def sample_capsule():
 tracker=rig.tracker
 point=tracker.frame['Box'].local(tracker.points[tracker.lookup[active.mesh.tip]])
 if np.isfinite(point).all() and point[2]>=.04 and np.max(abs(point))<=10:
  tape.mic=point.copy()
  kit_valid=True
 else:kit_valid=False
 return kit_valid

def mic_marker():
 visible=not active.mesh.kit and page==2 and not (running or tape.active or tape.play or deck.playing or audition.playing or tape.monitor.playing or hide or browser.open or boxbench.opened)
 box=rig.tracker.frame['Box']
 return np.array([[*box.world(tape.mic),float(visible)],[*box.rotation[:,2],0.]],'f')

lastMic=None
def render():
 global draft,photoRequest,filmSize,aa,last,sample,pending,dirty,speed,running,slot,triggered,timeline
 studio.force_simple=performance==4
 if not boxbench.opened:close_draft()
 else:audition.playing=False
 w,h=canvas.get_logical_size();pw,ph=canvas.get_physical_size()
 if w<=controls or h<30:return
 pw=int(pw*(w-controls)/w)
 global lasttick,replaying,music
 now=time.perf_counter();elapsed=now-lasttick if lasttick else 1/30
 lasttick=now
 batch_control(elapsed)
 if replaying and (running or pending):
  resume=running;advance=pending;repair_design();running=resume;pending=advance
 if tape.play:aa=tape.tick();dirty=True
 measuring=timeline=="Power" and not tape.active
 monitor=(measuring or (page==2 and not hide)) and not (active.live or tape.active or tape.play or replaying or boxbench.opened)
 # The mic accumulator has room for 96 solver samples per readback.
 batch=min(steps,96) if monitor else steps
 if tape.active:
  stepsNow=96;params[14,2]=0;deck.playing=False
  if music and deck.song is not None:pcm[:96]=deck.drive(96);params[14,2]=1
 elif plug:stepsNow=batch if running else pending
 elif active.live:stepsNow=musicStep(max(1,min(len(pcm),round(elapsed*48000))) if running else pending)
 else:stepsNow=musicStep(batch if running else pending)
 pending=0

 if stepsNow and not tape.play and not replaying:
  before=active.tick
  params[44,1]=float(tape.active or monitor)
  if plug:
   saved=params.copy()
   params[0,:2]=[(0,0),(60,120),(50,230)][plug]
   params[9,0]=0;params[11,0]=0;params[14,2]=0
   try:aa=advance_motion(stepsNow)
   finally:params[:]=saved
  else:aa=advance_motion(stepsNow)
  dirty=True
  if freeze and not triggered and not tape.active and not active.live and (aa[67,15] or aa[71,1]>0):
   triggered=True;running=False
  if monitor:
   params[44,1]=0
   collect_meter(before,measuring)
  elif tape.active:
   tape.capture(aa)
   if not tape.active:running=False;params[44,1]=0
  elif tape.liveMic:tape.reset_meter()

  if not np.isfinite(aa).all():
   global designNotice
   repair_design();designNotice='Solver became unstable. Model reset. Try less drive.'
 speed=stepsNow/48000/max(.0001,elapsed) if stepsNow else 0.
 limit=.45 if performance==4 else .70 if performance==3 else 1.
 k=min(min(scale,.6) if studio.simple else scale if (stepsNow or tape.play) else 1,limit,2048/pw,1280/ph);rw=max(1,int(k*pw));rh=max(1,int(k*ph))
 if replaying and tape.frames:rig.tracker.recorded(tape.frames[tape.pos][0])
 cam=optical(pivot,yaw,pitch,dist*max(1,1.85*rh/rw),rw,rh,section,mode,rig.pose(section),rig.parallel,max(active.mesh.W,active.mesh.H,active.mesh.D))
 cam[4,0]=(2 if glassCone else params[7,2])+4*int(glassRoll)+active.b.film_flag
 cam[4,3]=0
 if params[5,0]>=0 and aa[4,3]>0:cam[4,3]=params[4,3]
 cam[5]=pw,ph,exposure,1 if 'srgb' in fmt else 1/2.2
 global lastMic
 marker=mic_marker()
 if lastMic is None or not np.array_equal(marker,lastMic):
  sample=0;lastMic=marker

 changed=last is None or not np.array_equal(cam,last)
 if changed or dirty:sample=0
 last=cam.copy();cam[2,3]=sample
 enc=dev.create_command_encoder()
 if boxbench.opened:
  if draft is None:draft=preview.Preview(active)
  slot=1-slot;draft.draw(enc,pw,ph,fmt,boxbench,slot);sample=0;last=None
 elif sample<((32 if reconstruction and not studio.simple and mode==0 else 1)):
  slot=1-slot
  sparks=active.tick<=rig.tracker.glow_until
  if replaying and tape.frames:
   sparks=bool(np.any(np.frombuffer(tape.frames[tape.pos][0],'f').reshape(-1,16)[-896:,15]==-3))
  fields=np.array([[float(reconstruction and not studio.simple),float(not changed and stepsNow>0),float(sparks),active.b.roll]],"f")
  visual=params[16].copy()
  visual[2]=veneer if visual[0]<4 else 0
  visual[3]=lightStyle
  if studio.impact is not None:q.write_buffer(stats,776100*16+12,np.float32([showWinding]))
  q.write_buffer(stats,1324*16,np.array([insideLight,float(portTint),active.b.length*.001,floorStyle],dtype="f"))
  q.write_buffer(stats,1388*16,marker)
  q.write_buffer(stats,1391*16,field_config())
  fumes.step(enc,aa,fieldMode>=4)
  visual[1]=1.5*max(active.mesh.W,active.mesh.H,active.mesh.D)
  draw(enc,np.vstack([cam,fields,visual,rig.uniforms(section,active.mesh)]),dirty,slot);sample+=1
  factor=min(np.float32(1),np.float32(2048)/cam[5,0],np.float32(1280)/cam[5,1])
  filmSize=tuple(map(int,cam[5,:2]*factor))
 showRear=browser.rear and not (welcome or hide or browser.open or boxbench.opened or tape.active)
 if showRear and (dirty or not browser.wasVisible or sample==1):rear_camera(enc)
 browser.wasVisible=showRear
 if not boxbench.opened:dirty=False
 rp=enc.begin_render_pass(color_attachments=[dict(view=ctx.get_current_texture().create_view(),load_op='clear',clear_value=(.02,.02,.03,1),store_op='store')])
 rp.set_pipeline(present);rp.set_bind_group(0,[sg0,sg1][slot]);rp.draw(3)
 gui.draw(rp);rp.end()
 q.submit([enc.finish()])
 if photoRequest:photoRequest=False;save_photo()
 if '--bench' in sys.argv:
  bench.append((time.perf_counter(),float(aa[0,15])))
  if len(bench)==180:
   duration=bench[-1][0]-bench[30][0]
   result=(149/duration,(bench[-1][1]-bench[30][1])/48000/duration,k,w,h)
   pathlib.Path('speed.txt').write_text(str(result));canvas.close()
startup()
if not test and '--smoke' not in sys.argv and '--bench' not in sys.argv:
 try:preference=startFile.read_text(encoding='utf8').strip()
 except (OSError,UnicodeError):preference='ask'
 if preference in ('design','break','workbench'):start_mode(preference)
 else:welcome=True
canvas.request_draw(render)
if mcp_mode:
 import control
 try:control.serve(sys.modules[__name__],protocol_in,protocol_out)
 finally:canvas.close();deck.close();audition.close();tape.monitor.close()
 sys.exit(0)
def wait_for_preview():
 deadline=time.monotonic()+30
 while draft.model is None or draft.model.b!=boxbench.b:
  canvas.draw()
  assert not boxbench.buildError,boxbench.buildError
  assert time.monotonic()<deadline,boxbench.b.name
if test:
 import io
 if '--quick' in sys.argv:
  for _ in range(2):canvas.draw()
  assert sample>0 and filmSize==(1920,1080)
  # Exercise the actual dropdown. Loading the preset directly misses menu errors.
  def click_menu(x,y):
   events=im.get_io()
   events.add_mouse_pos_event(x,y)
   canvas.draw()
   for down in (True,False):
    events.add_mouse_button_event(0,down)
    canvas.draw()
   canvas.draw()
  assert performance==active.profile==0
  click_menu(200,92);click_menu(91,126)
  assert launcher==1 and tool==2
  click_menu(960,540);running=False
  assert active.projectile is not None and len(active.projectile.thread)==216
  aa=active.run(96)
  assert aa[45,12]>0
  impact.clear(active);launcher=0;dock=7;tool=1;gun=False;repair_design();canvas.draw()
  for expected in (True,False):
   click_menu(198,270)
   assert rig.parallel==expected and (last[3,3]<0)==expected
  for expected in (True,False):
   for down in (True,False):
    im.get_io().add_key_event(im.Key.o,down)
    canvas.draw()
   assert rig.parallel==expected and (last[3,3]<0)==expected
  click_menu(233,22);click_menu(165,178)
  assert performance==active.profile==4 and studio.simple
  active.run(17)
  assert active.lastPass[2]==8
  click_menu(233,22);click_menu(165,70)
  assert performance==active.profile==0 and not studio.simple
  load_preset(boxbench.HOME)
  edit_active()
  boxbench.new_speaker()
  canvas.draw()
  click_menu(304,350)
  click_menu(86,380)
  assert boxbench.b.print_id==1 and not boxbench.guided
  assert any(job.title.startswith('Build / ') for job in activity.jobs.values())
  click_menu(120,46)
  deadline=time.monotonic()+30
  while boxbench.opened and time.monotonic()<deadline:
   canvas.draw()
   assert not boxbench.buildError,boxbench.buildError
  assert not boxbench.opened and active.b.print_id==1
  assert active.run(96)[0,2]!=0
  load_preset(boxbench.HOME)
  canvas.draw()
  boxbench.opened=True
  combo=next(i for i,d in enumerate(boxbench.library) if d.combo and d.opening)
  for i in (0,1,2,39,41,43,46,95,106,110,112,113,combo,boxbench.HOME):
   boxbench.select(i);canvas.draw()
   wait_for_preview()
   assert last is None and sample==0 and draft.model.b==boxbench.b and draft.model.tick>0
  boxbench.opened=False
  canvas.draw()
  assert sample>0
  for i in (0,1,2,39,41,43,46,95,106,110,112,113,combo,boxbench.HOME):
   boxbench.select(i);apply_design()
   assert active.b==boxbench.b
   if active.b.area:
    inspect_part(19);canvas.draw()
    assert last[4,1]==19 and np.isfinite(last).all() and dist>0
    inspect_part(8)
   running=True;canvas.draw();running=False
   assert aa[0,15]>0 and abs(aa[0,6])>0 and np.isfinite(aa).all()
   inspect_part(13);running=True;canvas.draw();running=False
   assert aa[334,9]>0 and not aa[73,2] and not aa[67,15]
   assert np.isclose(np.linalg.norm(aa[334,12:16].reshape(2,2).mean(0)),aa[334,8],atol=1.e-8)
   inspect_part(8)
   switch_mode(True);running=True;canvas.draw();running=False
   assert active.live and aa[0,15]>0 and aa[334,5]>0 and np.isfinite(aa).all()
   switch_mode(False);assert active.tick==0
   repair_design();tape.ms=6;tape.start(active);running=True
   for j in range(3):canvas.draw()
   assert tape.signal is not None and np.max(abs(tape.signal))>0
  boxbench.select(113);apply_design(persist=False)
  inspect_part(10);canvas.draw()
  assert section==10 and active.b.family=='opposed'
  for j in range(3):
   focus_head(j);canvas.draw()
   assert section==8 and last is not None and np.isfinite(last).all()
  select_feed(1);params[0,:2]=active.b.test_hz,2.83
  aa=active.run(144)
  assert aa[335,0]!=0 and aa[0,1]!=0 and not aa[73,2]
  boxbench.select(41);apply_design(persist=False)
  assert active.b.multiway and len(active.mesh.heads)==3
  select_feed(4);focus_head(2);canvas.draw()
  params[0,:2]=5100.,2.83
  aa=active.run(96);assert abs(aa[335,8])>.001 and aa[335,10]>20 and not aa[335,11]
  params[0,1]=130;params[44,0]=50
  for j in range(6):
   aa=active.run(96)
   if aa[335,11]:break
  assert aa[335,11] and not aa[67,15]
  load_preset(boxbench.HOME)
  for material in (0,3):
   boxbench.b=boxbench.replace(boxbench.b,cone=material)
   apply_design(persist=False);assert active.b.cone==material
   inspect_part(18);canvas.draw();assert section==18 and sample>0
   inspect_part(10);running=True;canvas.draw();running=False
   assert not aa[73,2] and np.isfinite(aa).all()
  load_preset(boxbench.HOME)
  launch('Side');running=False;canvas.draw()
  assert active.cut_spider()==144 and active.cut_spider()==0
  aa=active.run(4);assert aa[2,14]==144 and aa[73,2]==144
  dirty=True;canvas.draw();repair_design()
  heat_test();running=False
  for attempt in range(20):
   aa=active.run(80)
   if aa[2,1]>0 and aa[67,7]>0:break
  dirty=True;canvas.draw()
  assert aa[2,1]>0 and aa[67,7]>0
  load_preset(boxbench.HOME);canvas.draw()
  assert sample>0
  # Verify the live copper transition and debris after mechanical tearing.
  import render as renderer
  a=active.mesh
  hot=active.initial.copy()
  hot[[a.parts['lead'][0],a.parts['winding'][0]],8]=260.
  q.write_buffer(state,0,hot)
  aa=active.run(12)
  assert not aa[67,15] and aa[0,1]!=0 and not aa[6,12]
  repair_design();params[0,:2]=55.,1000.
  aa=active.run(192)
  assert np.isfinite(aa).all() and aa[73,2]>0
  # Electrical overload can break the neck before the roll tears. Use
  # the same ball impact as Rip roll to test both stages of the tear.
  launch('Rip');running=False
  a=active.mesh
  for j in range(8):
   aa=active.run(96)
   if j not in (1,7):continue
   dirty=True;canvas.draw()
   flags=np.frombuffer(q.read_buffer(cuts),'u4')
   f=active.tri
   roll=np.isin(f[:,3],[2,10,11])&np.isin(f[:,:3],a.parts['surround']).any(1)
   torn=np.flatnonzero(roll&np.any(flags[f[:,4:7]]&1,axis=1))
   slots=int(np.frombuffer(q.read_buffer(renderer.studio.scrapArgs),'u4')[0])//180
   cells=np.frombuffer(q.read_buffer(renderer.studio.order,65537*4,48*slots),'u4').reshape(-1,12)
   retained=np.count_nonzero(np.isin(cells[:,0]&65535,torn))
   if j==1:assert 0<len(torn)<roll.sum()/2
   counts=np.bincount(cells[:,0]&65535,minlength=len(f))
   assert len(torn)>0 and np.all(counts[torn]==3), (len(torn),retained)
  load_preset(boxbench.HOME);canvas.draw()
  for k in (9,20,21,22,23,24,25,26,27,28,29,30,31,32):
   inspect_part(k);canvas.draw()
   assert int(last[4,1])==k and (last[3,3]<0)==(k in views.panels or k==22)
  io=im.get_io()
  for down in (True,False):io.add_key_event(im.Key.v,down);canvas.draw()
  canvas.draw();assert browser.open
  for down in (True,False):io.add_key_event(im.Key.escape,down);canvas.draw()
  assert not browser.open
  # Drive the stiff stamped rib past yield before checking chip collisions.
  rig.squeeze=375.
  inspect_part(18);impact_spoke();running=False
  spark_pixels=0
  for _ in range(12):
   aa=active.run(8);dirty=True;canvas.draw()
   spark_pixels=int(np.count_nonzero(np.frombuffer(q.read_buffer(frame,0,1920*1080*32),'f')[3::8]==111))
   if spark_pixels:break
  bursts=rig.tracker.bursts
  assert bursts>0 and spark_pixels>0,(bursts,spark_pixels)
  tape.ms=6;tape.start(active);running=True
  for _ in range(3):canvas.draw()
  assert np.any(np.frombuffer(tape.frames[0][0],'f').reshape(-1,16)[:,15]==-3.)
  seek_take(0);canvas.draw()
  assert bytes(q.read_buffer(state))==tape.frames[0][0]
  import tempfile
  load_preset(boxbench.HOME);canvas.draw()
  previousFolder=recorder.folder
  with tempfile.TemporaryDirectory() as cache:
   recorder.folder=pathlib.Path(cache)
   tape.ms=recorder.MAX_MS;begin_recording(False)
   for _ in range(4):canvas.draw()
   tape.finish();running=False
   assert isinstance(tape.frames,recorder.DiskFrames) and len(tape.frames)==4
   checkSignal=tape.signal.copy();testPath=tape.export()
   import_take(testPath);canvas.draw()
   assert np.allclose(checkSignal,tape.signal,atol=1.e-9)
   load_preset(boxbench.HOME)
  recorder.folder=previousFolder
  import_take(root/'demo.bin')
  assert len(tape.frames)==60 and np.isfinite(tape.signal).all() and abs(tape.signal).max()>0
  aa=tape.show(59);dirty=True;canvas.draw()
  assert aa[0,15]>0 and not aa[67,15]
  import_take(root/'overload.bin')
  seek_take(tape.first_open());dirty=True;canvas.draw()
  assert aa[6,12] in (1,2,4) and aa[67,15] and aa[73,2]>0
  pathlib.Path('box-test.txt').write_text(str(adapter.info)+f' Ortho button and shortcut, contact presets, print dropdown, activity badge, Apply and drive, disk bake/save/reload, 260 C continuity, {len(torn)} damaged surround faces / {retained} retained corners, atlas, cut and orthographic views, {bursts} bursts / {spark_pixels} spark pixels, exact debris replay, 1080p, polymer and aluminum cones and basket view checked, 14 designs including guitar previewed, applied and driven in Full and Live, opposed pair and direct tweeter burnout checked, bore telemetry checked, mic baked, paper ignition, W3 restored and both recorded takes replayed through electrical failure inspection')
  canvas.close();sys.exit(0)
 for i in range(12):a=canvas.draw()
 if not getattr(sys,'frozen',False):
  from PIL import Image
  Image.fromarray(np.asarray(a)).save('../boxdesk.png')
 running=True
 for _ in range(5):canvas.draw()
 canvas.close()

else:
 if '--bench' in sys.argv:
  if '--batch' in sys.argv:steps=int(sys.argv[sys.argv.index('--batch')+1])
  running=True
 if '--smoke' in sys.argv:
  def finish_check():
   pathlib.Path('window-test.txt').write_text(str(adapter.info)+' frames '+str(sample))
   canvas.close()
  loop.call_later(5,finish_check)
 try:loop.run()
 finally:deck.close();audition.close();tape.monitor.close()
