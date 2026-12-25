
// Six substeps with the constitutive frame frozen in a co-rotating frame
// for 1/48000 s. integrate supplies the initial acceleration, including
// pressure, floor, contact and mount reactions. Increment only internal
// elastic and damping forces. Delta storage avoids cancellation at rest.
// Sixteen lanes share one node. Compute edge forces in parallel and
// accumulate in the original adjacency order to preserve roundoff.
var<workgroup> contributions:array<vec3f,1024>;
fn woodForce(i:u32,j:u32,stage:u32,src:u32,du:vec3f,dp:vec3f)->vec3f{
  let n=nodes[i];let v=s[i].v.xyz;let h=dt/6.;
  let e=links[j];let b=u32(e.a.x);let role=e.b.y;
  if(!(role==24.||role==20.||role>=16.&&role<=18.||role>=8.&&role<=10.||n.wall.w==14.&&nodes[b].wall.w==14.)){return vec3f(0.);}
  let id=u32(e.a.y);if(atomicLoad(&cuts[id])!=0u){return vec3f(0.);}
  var du2=vec3f(0.);var dp2=du2;
  if(stage==1u){du2=(tmp[b].v.xyz-s[b].v.xyz)/6.;dp2=du2*h;}
  if(stage>1u){du2=stats[src+b].xyz;dp2=stats[src+16384u+b].xyz;}
  let x=s[b].p.xyz-s[i].p.xyz;
  let spin=(angular(i)+angular(b));
  let rate=s[b].v.xyz-v-cross(spin.xyz/max(1.,spin.w),x);
  let diff=dp2-dp+rate*(h*f32(stage));
  let axis=x/max(length(x),1.e-10);
  let core=role>=16.&&role<=18.;
  let dam=select(0.,bitcast<f32>(atomicLoad(&grid[600000u+id])),core);
  let loss=select(1.,clamp((u.p[30].z+165.-max(s[i].th.x,s[b].th.x))/165.,.06,1.)*(1.-.96*max(s[i].th.z,s[b].th.z)),core);
  let restore=select(diff,mix(diff,axis*dot(diff,axis),.58),core||role==1.||role==20.||role==24.);
  var frameFactor=1.;
  if(role==24.&&e.b.w<0.){
   frameFactor-=.68*bitcast<f32>(atomicLoad(&grid[u32(-e.b.w)+3u]));
  }
  return (frameFactor*loss*e.a.z*restore+e.b.x*(du2-du))*(1.-dam);
}
fn woodStep(thread:u32,stage:u32){
 let l=thread/16u;let lane=thread%16u;
 let base=(l%8u)*128u;
 let list=bitcast<vec4u>(stats[390000u+(l+1u)/4u]);
 let valid=l<bitcast<u32>(stats[390000].x);
 let i=select(0u,list[(l+1u)%4u],valid);let n=nodes[i];let h=dt/6.;
 let src=395000u+(stage%2u)*32768u;let dst=395000u+((stage+1u)%2u)*32768u;
 let v=s[i].v.xyz;let dv=(tmp[i].v.xyz-v)/6.;
 var du=dv;var dp=du*h;
 if(stage>1u){du=stats[src+i].xyz;dp=stats[src+16384u+i].xyz;}
 var f=vec3f(0.);
 let count=select(0u,u32(n.range.y),valid);
 for(var k=lane;k<min(count,128u);k+=16u){
  let j=u32(n.range.x)+k;
  contributions[base+k]=woodForce(i,j,stage,src,du,dp);
 }
 workgroupBarrier();
 if(!valid||lane!=0u){return;}
 for(var k=0u;k<min(count,128u);k++){f+=contributions[base+k];}
 // Very high-valence custom joints can spill beyond the shared tile.
 for(var k=128u;k<count;k++){f+=woodForce(i,u32(n.range.x)+k,stage,src,du,dp);}
 du+=dv+f*n.r.w*h;dp+=du*h;
 stats[dst+i]=vec4f(du,0.);stats[dst+16384u+i]=vec4f(dp,0.);
 if(stage==5u){
  var pos=s[i].p.xyz+dt*v+dp;
  var speed=v+du;
  if(pos.y< -stats[1325].y){pos.y= -stats[1325].y;speed.y=max(0.,speed.y);}
  tmp[i].p=vec4f(pos,tmp[i].p.w);tmp[i].v=vec4f(speed,tmp[i].v.w);
 }
}
@compute @workgroup_size(128) fn woodA(@builtin(global_invocation_id) id:vec3u){woodStep(id.x,1u);}
@compute @workgroup_size(128) fn woodB(@builtin(global_invocation_id) id:vec3u){woodStep(id.x,2u);}
@compute @workgroup_size(128) fn woodC(@builtin(global_invocation_id) id:vec3u){woodStep(id.x,3u);}
@compute @workgroup_size(128) fn woodD(@builtin(global_invocation_id) id:vec3u){woodStep(id.x,4u);}
@compute @workgroup_size(128) fn woodE(@builtin(global_invocation_id) id:vec3u){woodStep(id.x,5u);}

