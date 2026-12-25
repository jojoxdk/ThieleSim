// Each damaged shell triangle is partitioned into three control areas.
// Only original physical faces qualify. Interpolated strips carry no mass.
struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
@group(0) @binding(0) var<storage,read> s:array<State>;
@group(0) @binding(1) var<storage,read> tri:array<vec4u>;
@group(0) @binding(2) var<storage,read> vn:array<vec4f>;
@group(0) @binding(3) var<storage,read> cuts:array<u32>;
@group(0) @binding(4) var<storage,read> adjacent:array<vec2u>;
@group(0) @binding(5) var<storage,read_write> order:array<u32>;
@group(0) @binding(6) var<storage,read_write> args:array<atomic<u32>>;
@group(0) @binding(7) var<storage,read> stats:array<vec4f>;
fn rest(i:u32)->vec3f{return vn[32768u+i].xyz;}
fn orientation(a:vec3f,n:vec3f)->mat3x3f{
 let x=normalize(a);let z=normalize(n);return mat3x3f(x,cross(z,x),z);
}
// Recover the local axes from surviving bonds, also when scrubbing a take.
// A lone point has translation but no rotational DOF.
fn rotation(i:u32)->mat3x3f{
 let p=s[i].p.xyz;let r=rest(i);
 for(var k=0u;k<48u;k++){
  let pair=adjacent[i*48u+k];if(pair.x==pair.y){break;}
  let f=pair.x>>16u;let flags=tri[2u*f+1u];
  if((cuts[flags.x]|cuts[flags.y]|cuts[flags.z])!=0u){continue;}
  let j=pair.x&65535u;let l=pair.y;
  if(max(j,l)>=16384u){continue;}
  let a=s[j].p.xyz-p;let b=s[l].p.xyz-p;
  let u=rest(j)-r;let v=rest(l)-r;
  if(min(length(cross(a,b)),length(cross(u,v)))>1e-11){
   return orientation(a,cross(a,b))*transpose(orientation(u,cross(u,v)));
  }
 }
 return mat3x3f(vec3f(1,0,0),vec3f(0,1,0),vec3f(0,0,1));
}
fn store3(base:u32,p:vec3f){
 let data=bitcast<vec3u>(p);
 order[base]=data.x;order[base+1u]=data.y;order[base+2u]=data.z;
}
@compute @workgroup_size(128) fn reclaim(@builtin(global_invocation_id) gid:vec3u){
 // Find the occupied tail, including replayed spark slots.
 if(gid.x<896u&&s[16383u-gid.x].life.w<0.){atomicMax(&args[4],36u*(gid.x+1u));}
 if(gid.x>=order[0]){return;}
 let face=order[1u+gid.x];let f=tri[2u*face];let ids=tri[2u*face+1u];
 if(ids.w>=200000u||max(f.x,max(f.y,f.z))>=16384u){return;}
 let m=f.w;
 if(m==31u){
  if((cuts[ids.x]|cuts[ids.y]|cuts[ids.z])!=0u){return;}
  let e=bitcast<vec4u>(stats[380000u+ids.w]);
  if(((cuts[e.x]|cuts[e.y])!=0u)==((cuts[e.z]|cuts[e.w])!=0u)){return;}
  let slot=atomicAdd(&args[0],180u)/180u;
  order[65537u+slot*12u]=face|65536u;
  return;
 }
 let roll=m==2u||m==10u||m==11u;
 if(!(roll||m==12u||m==4u||m==5u||m==6u||m==30u||m==18u||(m>=33u&&m<=36u))){return;}
 let mask=vec3u(cuts[ids.x],cuts[ids.y],cuts[ids.z]);
 if(((mask.x|mask.y|mask.z)&1u)==0u){return;}
 for(var c=0u;c<3u;c++){
  let i=f[c];let j=f[(c+1u)%3u];let k=f[(c+2u)%3u];
  if(s[i].th.z>=.999){continue;}
  let rot=rotation(i);
  let ab=rest(j)-rest(i);let ac=rest(k)-rest(i);
  let u=rot*ab;let v=rot*ac;
  let b=s[j].p.xyz-s[i].p.xyz;let d=s[k].p.xyz-s[i].p.xyz;
  let tornB=mask[c]!=0u;let tornC=mask[(c+2u)%3u]!=0u;
  // Both surviving halves meet at the same midpoint. Never span a
  // broken edge to follow a distant node, even after complete separation.
  let left=.5*select(b,u,tornB);
  let right=.5*select(d,v,tornC);
  var n=cross(left,right);
  if(length(n)<1e-12){n=cross(u,v);}
  n=n/max(1e-15,length(n));
  if(roll){
   // The outer face stays on its own skin. Extrude only to the
   // mid-plane. A severed tie uses the locally rotated rest gauge,
   // never a vector to a remote piece of the opposing skin.
   let tail=arrayLength(&order)-32768u;
   let opposite=order[tail+2u*i];
   let tie=order[tail+2u*i+1u];
   if(tie!=0u){
    let inward=rot*(rest(opposite)-rest(i));
    n=.5*select(inward,s[opposite].p.xyz-s[i].p.xyz,cuts[tie]==0u);
   }else{
    // Both skins converge at the bead. Use the adjacent gauge
    // scaled by the area-average depth of this corner partition.
    var depth=vec3f(0.);
    for(var h=1u;h<=2u;h++){
     let q=f[(c+h)%3u];let mate=order[tail+2u*q];
     if(order[tail+2u*q+1u]!=0u){depth+=rot*(rest(mate)-rest(q));}
    }
    n=depth*(7./72.);
   }
  }
  let slot=atomicAdd(&args[0],180u)/180u;
  let base=65537u+slot*12u;
  order[base]=face|((c+1u)<<16u);
  store3(base+1u,left);store3(base+4u,right);store3(base+7u,n);
  order[base+10u]=select(0u,1u,tornB)|select(0u,2u,tornC);
  order[base+11u]=i;
 }
}
