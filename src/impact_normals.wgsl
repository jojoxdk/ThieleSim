@group(0) @binding(0) var<storage,read_write> stats:array<vec4f>;

// Recompute once per rendered view, independent of the 48 kHz physics tick.
@compute @workgroup_size(64) fn smoothImpact(@builtin(global_invocation_id) tid:vec3u){
 let i=tid.x;
 if(i>=u32(stats[776100].x)){return;}
 let span=vec2u(stats[788000u+i].xy);
 var sum=vec3f(0.);
 for(var j=span.x;j<span.y;j++){
  let id=u32(stats[796000u+j].x);
  let edges=vec3u(stats[752193u+2u*id].xyz);
  if(max(stats[658192u+edges.x].y,max(stats[658192u+edges.y].y,stats[658192u+edges.z].y))>=1.){continue;}
  let nodes=vec3u(stats[752192u+2u*id].xyz);
  let a=stats[650000u+2u*nodes.x].xyz;
  let b=stats[650000u+2u*nodes.y].xyz;
  let c=stats[650000u+2u*nodes.z].xyz;
  let v=cross(b-a,c-a);
  sum+=stats[780000u+id].w*v*inverseSqrt(max(1.e-18,length(v)));
 }
 stats[820000u+i]=vec4f(sum/max(1.e-14,length(sum)),0.);
}
