"""Repeatable material-space grain and continuous microstructure for the char front."""
from engine import dev,q,wgpu,np
grain=dev.create_texture(size=(128,128,128),dimension='3d',format='rgba8unorm',usage=wgpu.TextureUsage.COPY_DST|wgpu.TextureUsage.TEXTURE_BINDING)
rng=np.random.default_rng(217)
data=rng.integers(0,256,(128,128,128,4),dtype=np.uint8)
q.write_texture(dict(texture=grain),data,dict(bytes_per_row=512,rows_per_image=128),(128,128,128))
view=grain.create_view()
linear=dev.create_sampler(address_mode_u='repeat',address_mode_v='repeat',address_mode_w='repeat',min_filter='linear',mag_filter='linear')
def surface_layout(items,vis=4):
 entries=[dict(binding=i,visibility=vis,buffer=dict(type=t)) for i,(t,b) in enumerate(items)]
 entries+=[dict(binding=9,visibility=vis,texture=dict(view_dimension='3d',sample_type='float')),dict(binding=10,visibility=vis,sampler=dict(type='filtering'))]
 raw=dev.create_bind_group_layout(entries=entries)
 fields=[dict(binding=i,resource=dict(buffer=b)) for i,(t,b) in enumerate(items)]
 fields+=[dict(binding=9,resource=view),dict(binding=10,resource=linear)]
 return raw,dev.create_bind_group(layout=raw,entries=fields)
def layout(items,vis=4):
 raw,bg=surface_layout(items,vis)
 return dev.create_pipeline_layout(bind_group_layouts=[raw]),bg
