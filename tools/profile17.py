"""GPU timestamps across a complete series of steps. Pass boundaries add overhead."""
import os,sys
os.environ['CONELAB_PROFILE']='1'
from workmodel import *
from designs import library
m=Model(library[int(sys.argv[1]) if len(sys.argv)>1 else 39]);m.attach(m.b.fs,2.83)
m.run(64)
batch=m.batch
count=2*len(batch)*32
query=dev.create_query_set(type='timestamp',count=count)
dest=dev.create_buffer(size=count*8,usage=wgpu.BufferUsage.QUERY_RESOLVE|wgpu.BufferUsage.COPY_SRC)
for trial in range(4):
 enc=dev.create_command_encoder()
 for k,(pipe,size) in enumerate(batch*32):
  cp=enc.begin_compute_pass(timestamp_writes=dict(query_set=query,beginning_of_pass_write_index=2*k,end_of_pass_write_index=2*k+1))
  cp.set_bind_group(0,m.bind);cp.set_pipeline(pipe);cp.dispatch_workgroups(size);cp.end()
 enc.resolve_query_set(query,0,count,dest,0)
 q.submit([enc.finish()])
 ts=np.frombuffer(q.read_buffer(dest),'u8').reshape(-1,len(batch),2)
 dt=np.median(ts[:,:,1]-ts[:,:,0],axis=0)*1.e-3
 print('Median us',round(dt.sum(),1),dict(zip([names[m.pipes.index(p)] for p,_ in batch],dt.round(1).tolist())),flush=True)
