"""One cached atlas per accepted design. No solver state is mutated."""
import numpy as np
from engine import dev,q,buf,source,wgpu
import views
from imgui_bundle import imgui as im

class Plates:
 def __init__(self,gui):
  self.gui=gui;self.active=None
  self.w,self.h=320,180
  self.size=(self.w*5,self.h*5,1)
  def image(fmt,usage):
   return dev.create_texture(size=self.size,format=fmt,usage=usage).create_view()
  t=wgpu.TextureUsage
  self.z=image("depth32float",t.RENDER_ATTACHMENT)
  self.surface=image("rgba16float",t.RENDER_ATTACHMENT|t.TEXTURE_BINDING)
  self.color=image("rgba8unorm",t.TEXTURE_BINDING|t.STORAGE_BINDING)
  self.ref=gui.backend.register_texture(self.color)
  module=dev.create_shader_module(code=source('blueprint.wgsl'))
  self.geom=dev.create_render_pipeline(layout='auto',vertex=dict(module=module,entry_point='plate'),
    primitive=dict(topology='triangle-list',cull_mode='none'),
    depth_stencil=dict(format='depth32float',depth_write_enabled=True,depth_compare='less'),
    fragment=dict(module=module,entry_point='relief',targets=[dict(format='rgba16float')]))
  self.ink=dev.create_compute_pipeline(layout='auto',compute=dict(module=module,entry_point='ink'))
  self.paint=dev.create_bind_group(layout=self.ink.get_bind_group_layout(0),entries=[
   dict(binding=3,resource=self.surface),dict(binding=4,resource=self.color)])
 def make(self,a):
  if a is self.active:return
  records=[]
  self.lookup={}
  for v in views.catalog:
   if v.key==19 and not a.b.area:continue
   yaw,pitch,center,basis,points=views.preset(v.key,a)
   if v.key in views.panels and not a.b.special:
    # Keep all six walls inside the same depth interval.
    points=(a.p[a.parts['cabinet']]-center)@basis.T
   radius=max(abs(points[:,0]).max()*self.h/self.w,abs(points[:,1]).max())
   scale=.85/max(.001,radius)
   self.lookup[v.key]=len(records)
   records.append([[*center,v.key],[*basis[0],scale*self.h/self.w],[*basis[1],scale],[*basis[2],.4/max(.001,abs(points[:,2]).max(),radius)]])
  other=a.faces[a.faces[:,3]==13].copy()
  other[:,3]=42
  geometry=np.vstack([a.faces,other])
  buffers=[buf(a.nodes),buf(geometry),buf(np.array(records,'f'))]
  group=dev.create_bind_group(layout=self.geom.get_bind_group_layout(0),entries=[dict(binding=i,resource=dict(buffer=b)) for i,b in enumerate(buffers)])
  enc=dev.create_command_encoder()
  rp=enc.begin_render_pass(color_attachments=[dict(view=self.surface,load_op='clear',clear_value=(0,0,0,0),store_op='store')],
    depth_stencil_attachment=dict(view=self.z,depth_clear_value=1.,depth_load_op='clear',depth_store_op='discard'))
  rp.set_pipeline(self.geom);rp.set_bind_group(0,group)
  for j in range(len(records)):
   x,y=self.w*(j%5),self.h*(j//5)
   rp.set_viewport(x,y,self.w,self.h,0,1);rp.set_scissor_rect(x,y,self.w,self.h)
   rp.draw(len(geometry)*3,1,0,j)
  rp.end()
  cp=enc.begin_compute_pass();cp.set_pipeline(self.ink);cp.set_bind_group(0,self.paint)
  cp.dispatch_workgroups((self.size[0]+7)//8,(self.size[1]+7)//8);cp.end()
  q.submit([enc.finish()]);self.active=a
 def image(self,a,key,x,y,w,h):
  self.make(a)
  j=self.lookup[key];u,v=j%5,j//5
  im.get_window_draw_list().add_image(self.ref,(x,y),(x+w,y+h),((u+.006)/5,(v+.009)/5),((u+.994)/5,(v+.991)/5))
 def hint(self,a,key):
  if not im.is_item_hovered() or im.is_mouse_down(0):return
  info=views.by_key[key]
  im.begin_tooltip()
  im.text_colored((.03,.22,.61,1),info.title+'    /    '+info.follow+' tracking')
  x,y=im.get_cursor_screen_pos()
  self.image(a,key,x,y,288,162)
  im.dummy((288,162))
  im.push_text_wrap_pos(292)
  im.text_unformatted(info.description)
  im.pop_text_wrap_pos()
  im.end_tooltip()
