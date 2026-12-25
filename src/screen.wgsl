struct Cam {eye:vec4f,right:vec4f,up:vec4f,fwd:vec4f,flags:vec4f,extra:vec4f,history:vec4f}
@group(0) @binding(0) var<uniform> cam:Cam;
@group(0) @binding(1) var<storage,read> film:array<vec4f>;
@vertex fn vs(@builtin(vertex_index) id:u32)->@builtin(position) vec4f{
 return vec4f(f32((id<<1u)&2u)*2.-1.,f32(id&2u)*2.-1.,0.,1.);
}
@fragment fn fs(@builtin(position) p:vec4f)->@location(0) vec4f{
 let res=select(vec2i(i32(cam.eye.w),i32(cam.right.w)),vec2i(cam.extra.xy*min(1.,min(2048./cam.extra.x,1280./cam.extra.y))),cam.history.x>1.5);
 let xy=vec2i(p.xy*vec2f(res)/cam.extra.xy);
 if(any(xy>=res)){return vec4f(.008,.012,.015,1);}
 let pos=p.xy*vec2f(res)/cam.extra.xy-.5;
 let f=fract(pos);let base=vec2i(floor(pos));
 var rgb=vec3f(0);
 if(all(vec2f(res)==cam.extra.xy)){rgb=film[2*(xy.x+res.x*xy.y)].xyz;}else{
 for(var y=0;y<2;y++){for(var x=0;x<2;x++){
 let at=clamp(base+vec2i(x,y),vec2i(0),res-1);
 let weight=1.-abs(f-vec2f(f32(x),f32(y)));rgb+=film[2*(at.x+res.x*at.y)].xyz*weight.x*weight.y;
 }}}
 let w=1.;
 let c=rgb/w*cam.extra.z;
 let color=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),vec3f(0),vec3f(1));
 return vec4f(pow(color,vec3f(cam.extra.w)),1);
}
