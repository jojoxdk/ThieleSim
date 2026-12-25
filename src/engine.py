import os,sys,time,json,pathlib,math
os.environ['WGPU_BACKEND_TYPE']='Vulkan'
import wgpu,numpy as np
root=pathlib.Path(__file__).parent
def source(f):
 code=(root/f).read_text(encoding='utf-8-sig')
 if f in ('vertices.wgsl','blueprint.wgsl'):code=source('inspection.wgsl')+code
 if f=='strand.wgsl':code=f'const PAIR_WIDTH={wire_group}u;\n'+code
 if f =='assembly.wgsl':code+=source('tools.wgsl')+source('probe.wgsl')+source('impact.wgsl')+source('circuit.wgsl')+source('roll.wgsl')+source('wood.wgsl')+source('strand.wgsl')+source('live.wgsl')+source('weave.wgsl')+source('chips.wgsl')
 return code
adapter=wgpu.gpu.request_adapter_sync(power_preference='high-performance')
print(adapter.info,flush=True)
assert adapter.info['backend_type']=='Vulkan'
# One thread per pair of wire samples when the Vulkan device permits it.
group_limits=('max-compute-invocations-per-workgroup','max-compute-workgroup-size-x')
wire_group=640 if min(adapter.limits[k] for k in group_limits)>=640 else 256
dev=adapter.request_device_sync(required_limits={k:wire_group for k in group_limits},required_features=['timestamp-query'] if os.getenv('CONELAB_PROFILE') else [])
q=dev.queue
U=wgpu.BufferUsage
def buf(data,usage=U.STORAGE):
 return dev.create_buffer_with_data(data=data,usage=usage|U.COPY_SRC|U.COPY_DST)
def layout(items,visibility=4):
 bgl=dev.create_bind_group_layout(entries=[dict(binding=i,visibility=visibility,buffer=dict(type=t)) for i,(t,b) in enumerate(items)])
 bg=dev.create_bind_group(layout=bgl,entries=[dict(binding=i,resource=dict(buffer=b)) for i,(t,b) in enumerate(items)])
 return dev.create_pipeline_layout(bind_group_layouts=[bgl]),bg
from functools import lru_cache
@lru_cache(maxsize=12)
def pipeline_set(file,types,names,code):
 bgl=dev.create_bind_group_layout(entries=[dict(binding=i,visibility=4,buffer=dict(type=t)) for i,t in enumerate(types)])
 lay=dev.create_pipeline_layout(bind_group_layouts=[bgl])
 module=dev.create_shader_module(code=code)
 return bgl,[dev.create_compute_pipeline(layout=lay,compute=dict(module=module,entry_point=name)) for name in names]
def kernels(file,items,names):
 types=tuple(t for t,b in items)
 bgl,pipes=pipeline_set(file,types,tuple(names),source(file))
 bg=dev.create_bind_group(layout=bgl,entries=[dict(binding=i,resource=dict(buffer=b)) for i,(t,b) in enumerate(items)])
 return bg,pipes
# Scene capacities are storage limits only. Physics binds the exact point count.
n=16384
N=np.zeros((n,4),'f')
S=np.zeros((n,16),'f')
stat=np.zeros((336,16),'f')
stat[71,0]=1
params=np.array([[55,4,3.6,5.28],[2,0,.00028,.0065],[.32,.85,1,1.2],[0,-9.81,0,1],[.21,.095,.04,.007],[0,1.09,1,1],[0,0,0,0],[.05,.45,0,0],[.12,.14,0,0],[0,0,1,1],[0,0,0,0],[0,0,73,40],[1,1,1,0],[1,1,0,0],[0,0,0,1800],[0,0,0,-1]],'f')

from materials import panels,components
params=np.vstack([params,np.zeros((35,4),'f')])
CUT_WORDS=393216
# Words 900000..1029999 hold permanent core compression, indexed by bond.
# A printed edge has two directed integration points. Reserve four
# words per directed link for local delayed strain and cyclic exposure.
# Rim contact weights and two Jacobi impulse buffers, cleared at commit.
GRID_WORDS=2258500  # impact scratch starts at 2185000
GRAB_START=132000
pcm=np.zeros(2048,'f')
un=buf(bytes(params.nbytes+pcm.nbytes),U.UNIFORM)
state=buf(S);tmp=buf(S)
# 40960..234495 smoke, 235000..300535 frames, 301000..359999
# implicit sheet terms, 360000..376383 contact. No shared scratch.
# Swept rim features and their last contact side, up to three 48-sector frames.
# Bond forces need two private vectors per node beyond the material tables.
stats=buf(bytes((836000+2*n)*16))
cuts=buf(bytes(CUT_WORDS*4));grid=buf(bytes(4*GRID_WORDS))
def reset():
 enc=dev.create_command_encoder()
 for b in (state,tmp,stats,cuts,grid):enc.clear_buffer(b)
 q.submit([enc.finish()])

def hit_ferrite(speed,mesh,sector=0):
 # Apply a radial impulse to eight ceramic nodes only, keeping existing motion.
 # Magnitude specified as impulse per unit mass. The solver decides all damage.
 if not 0<=sector<24 or not 0<=speed<=70:raise ValueError('Strike out of range')
 start=mesh.parts['ferrite'][0]
 ids=np.arange(start+8*sector,start+8*sector+8)
 sample=np.frombuffer(q.read_buffer(state,64*int(ids[0]),64*8),'f').reshape(8,16).copy()
 direction=sample[[2,3,6,7],:3].mean(0)-sample[[0,1,4,5],:3].mean(0)
 length=np.linalg.norm(direction)
 if length<1.e-7:return 0.
 sample[:,4:7]+=direction*(speed/length)
 q.write_buffer(state,int(ids[0])*64,sample)
 return np.sum(1/N[ids,3])*speed
