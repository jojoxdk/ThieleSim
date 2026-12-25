"""Time warm conductor contact and physics batches on the GPU, excluding frame rendering.
Run this script from either source directory to compare builds.
"""
import sys,os
sys.path.insert(0,os.getcwd())
os.environ['CONELAB_PROFILE']='1'
from workmodel import *
from designs import library
query=dev.create_query_set(type='timestamp',count=2)
dest=dev.create_buffer(size=16,usage=wgpu.BufferUsage.QUERY_RESOLVE|wgpu.BufferUsage.COPY_SRC)
batch_size=32
for idx in list(map(int,sys.argv[1:])) or [40,39]:
 m=Model(library[idx]);m.attach(m.b.fs,2.83)
 x=m.initial.copy()
 for part in ['lead','winding']:x[m.mesh.parts[part],8]=180.
 q.write_buffer(state,0,x)
 m.run(96)
 batch=m.batch
 samples=[]
 for rep in range(11):
  params[41,3]=m.tick
  q.write_buffer(un,0,params)
  enc=dev.create_command_encoder()
  cp=enc.begin_compute_pass(timestamp_writes=dict(query_set=query,beginning_of_pass_write_index=0,end_of_pass_write_index=1))
  cp.set_bind_group(0,m.bind)
  for p,size in batch*batch_size:
   cp.set_pipeline(p);cp.dispatch_workgroups(size)
  cp.end()
  enc.resolve_query_set(query,0,2,dest,0)
  q.submit([enc.finish()])
  m.tick+=batch_size
  a,b=np.frombuffer(q.read_buffer(dest),'u8')
  samples.append((int(b)-int(a))*1e-3/batch_size)
 v=np.frombuffer(q.read_buffer(stats,0,stat.nbytes),'f').reshape(336,16)
 assert np.isfinite(v).all() and not v[73,2]
 print(idx,'GPU us/tick p10 median p90',np.round(np.percentile(samples,[10,50,90]),2),'mm',v[334,4]*1000,'Pa',v[0,2],'C',v[2,7],flush=True)
