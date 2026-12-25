from engine import *
A=4096
packed=np.zeros((16*A,8),'u4')
faces=buf(packed)
from fumes import Fumes
fumes=Fumes(faces)

normal=buf(bytes(4*n*16))
skin=buf(bytes(2*n*64));mapping=buf(bytes(n*32))
emb,embed=kernels('skin.wgsl',[('read-only-storage',state),('read-only-storage',mapping),('storage',skin)],['embed'])
adjbuf=np.zeros((2*n,96),'u4')
adjacent=buf(adjbuf)
view=buf(bytes(13*16),U.UNIFORM)
def pixels():return dev.create_buffer(size=2048*1280*32,usage=U.STORAGE|U.COPY_SRC)
frame=pixels()
history=[pixels(),pixels()]
items=list(zip(['uniform','read-only-storage','read-only-storage','read-only-storage','storage','storage','read-only-storage','read-only-storage'],[view,skin,faces,stats,normal,frame,adjacent,cuts]))
import fibers
lay,group=fibers.layout(items)
code=source('lighting.wgsl').replace('// @atmosphere',source('atmosphere.wgsl')).replace('// @vertices',source('vertices.wgsl')).replace('// @surface',source('surface.wgsl'))
module=dev.create_shader_module(code=code)
normals=dev.create_compute_pipeline(layout=lay,compute=dict(module=module,entry_point='normals'))
from studio import Studio
studio=Studio(items,code,packed,history,fumes)

lastVisibility=None
def draw(enc,params,refit,slot=0):
 global lastVisibility
 params=np.array(params,dtype='f',order='C',copy=True)
 if len(params)==6:params=np.vstack([params, np.array([[1,0,0,0],[1,1,1,0]],"f")])
 if len(params)==8:
  # Neutral cutting plane and identity pose for the editor and offscreen tools.
  params=np.vstack([params,np.array([[1,0,0,0],*np.eye(4)[:3],[0,0,0,0]],'f')])
 newVisibility=(*params[4,:2],params[7,1])
 refit=refit or lastVisibility!=newVisibility
 lastVisibility=newVisibility

 if refit or studio.last is None:
  cp=enc.begin_compute_pass();cp.set_bind_group(0,emb);cp.set_pipeline(embed[0]);cp.dispatch_workgroups(256);cp.end()
 if min(params[5,:2])<1:params[5,:2]=params[:2,3]
 params[6,0]+=2.
 q.write_buffer(view,0,params)
 if refit or studio.last is None:
  cp=enc.begin_compute_pass();cp.set_bind_group(0,group)
  cp.set_pipeline(normals);cp.dispatch_workgroups((2*n+63)//64);cp.end()
 studio.shade(enc,params,refit,slot)
