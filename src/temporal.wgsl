// Color resolve in display pixel space, with per-triangle motion vectors.
// Current geometry is one jittered sample. History is always on the unjittered grid.
struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
struct Cam {eye:vec4f,right:vec4f,up:vec4f,fwd:vec4f,flags:vec4f,extra:vec4f,history:vec4f,cabinet:vec4f}
@group(0) @binding(0) var<uniform> cam:Cam;
@group(0) @binding(1) var<uniform> lens:Lens;
@group(0) @binding(2) var<storage,read> sampleData:array<vec4f>;
@group(0) @binding(3) var<storage,read> history:array<vec4f>;
@group(0) @binding(4) var<storage,read_write> resolved:array<vec4f>;
@group(0) @binding(5) var<storage,read> previous:array<State>;
@group(0) @binding(6) var<storage,read> current:array<State>;
@group(0) @binding(7) var<storage,read> ids:array<vec4u>;
@group(0) @binding(8) var visibility:texture_2d<f32>;

// Only resolved hot metal contributes. No glow from occluded sparks.
// Quarter resolution sensor halo, accumulated in unsigned fixed point.
@group(0) @binding(9) var<storage,read_write> scatter:array<atomic<u32>>;
@compute @workgroup_size(8,8)
fn halation(@builtin(global_invocation_id) gid:vec3u){
 let res=vec2u(u32(cam.eye.w),u32(cam.right.w));
 if(any(gid.xy>=res)){return;}
 let sample=sampleData[2u*(gid.x+res.x*gid.y)];
 if(sample.w!=111.||sample.x<.3){return;}
 let center=(vec2f(gid.xy)+.5)*.25-.5;
 let cell=vec2i(round(center));
 for(var y=-4;y<=4;y++){for(var x=-4;x<=4;x++){
  let p=cell+vec2i(x,y);
  if(any(p<vec2i(0))||p.x>=512||p.y>=320){continue;}
  let r=vec2f(p)-center;
  let d=dot(r,r);
  let amount=sample.x*(.013*exp(-d*.87)+.0017*exp(-d*.18));
  atomicAdd(&scatter[p.x+512*p.y],u32(8192.*amount));
 }}
}
fn halo(at:vec2f)->vec3f{
 if(cam.history.z<.5){return vec3f(0.);}
 let pos=(at+.5)*.25-.5;let base=vec2i(floor(pos));
 var power=0.;
 for(var j=0;j<2;j++){for(var i=0;i<2;i++){
  let p=clamp(base+vec2i(i,j),vec2i(0),vec2i(511,319));
  let w=1.-abs(fract(pos)-vec2f(f32(i),f32(j)));
  power+=w.x*w.y*f32(atomicLoad(&scatter[p.x+512*p.y]))/8192.;
 }}
 return vec3f(1.,.25,.048)*min(3.,power);
}
fn freshtag(t:f32)->u32{return u32(t)&127u;}
fn sampleDistance(a:vec2f)->f32{return dot(a,a);}
fn flow(i:u32)->vec3f{return current[i].p.xyz-previous[i].p.xyz;}
fn luminance(a:vec3f)->f32{return dot(a,vec3f(.25,.625,.125));}
fn mapHDR(a:vec3f)->vec3f{return a/(1.+luminance(a));}
fn revertHDR(a:vec3f)->vec3f{return a/max(.01,1.-luminance(a));}
@compute @workgroup_size(8,8)
fn resolve(@builtin(global_invocation_id) gid:vec3u){
 let size=vec2i(i32(cam.eye.w),i32(cam.right.w));
 let targetSize=vec2i(cam.extra.xy*min(1.,min(2048./cam.extra.x,1280./cam.extra.y)));
 let xy=vec2i(gid.xy);
 if(any(xy>=targetSize)){return;}
 let uv=(vec2f(xy)+.5)/vec2f(targetSize);
 let q=uv*vec2f(size)-.5-lens.jitter.xy;
 let base=clamp(vec2i(round(q)),vec2i(0),size-1);
 let src=2*(base.x+size.x*base.y);
 let dst=2*(xy.x+targetSize.x*xy.y);
 let center=sampleData[src];let mat=freshtag(center.w);
 let geom=sampleData[src+1];let n=geom.xyz;
 if(cam.history.x<2.5||cam.flags.z!=0.){
  resolved[dst]=center+vec4f(halo(q),0.);resolved[dst+1]=geom;return;
 }
 let ctr=mapHDR(center.xyz);
 var lo=ctr;var hi=ctr;
 var col=vec3f(0);var total=0.;
 // Local contrast and depth-aware interpolation of the current frame.
 for(var j=-1;j<=1;j++){for(var i=-1;i<=1;i++){
  let at=clamp(base+vec2i(i,j),vec2i(0),size-1);
  let p=2*(at.x+at.y*size.x);
  let s=sampleData[p];let c=mapHDR(s.xyz);
  hi=max(hi,c);lo=min(lo,c);
  let other=sampleData[p+1];
  let continuity=select(.10,1.,freshtag(s.w)==mat&&dot(n,other.xyz)>.76&&abs(geom.w-other.w)<.001+.015*geom.w);
  let distance2=sampleDistance(vec2f(at)-q);
  let weight=exp2(-3.8*distance2)*continuity;
  col+=c*weight;total+=weight;
 }}
 col/=max(total,.00001);
 if(lens.settings.z>.5){
  let v=vec2f(uv-.5)*vec2f(f32(size.x)/f32(size.y),1.);
  let dir=normalize(cam.fwd.xyz+cam.fwd.w*(cam.right.xyz*v.x-cam.up.xyz*v.y));
  var pos=cam.eye.xyz+dir*geom.w;
  if(cam.fwd.w<0.){
   pos=cam.eye.xyz-cam.fwd.w*(cam.right.xyz*v.x-cam.up.xyz*v.y)+cam.fwd.xyz*geom.w;
  }
  let fragment=textureLoad(visibility,base,0);
  if(fragment.z>1048576.&&fragment.z<2000001.){pos-=flow(u32(fragment.z)-1048577u);}
  else if(mat<80u&&fragment.z>0.){
   let token=u32(fragment.z)-1u;
   let f=ids[2u*(token&65535u)];
   if(token>=65536u){pos-=flow(f[((token>>16u)&3u)-1u]);}else{
   pos-=flow(f.x)*(1.-fragment.x-fragment.y)+flow(f.y)*fragment.x+flow(f.z)*fragment.y;}
  }
  let rel=pos-lens.oldEye.xyz;
  let z=dot(rel,lens.oldFwd.xyz);
  let oldDepth=select(length(rel),z,lens.oldFwd.w<0.);
  let span=select(max(.0001,z)*lens.oldFwd.w,-lens.oldFwd.w,lens.oldFwd.w<0.);
  let oldUV=.5+vec2f(dot(rel,lens.oldRight.xyz),-dot(rel,lens.oldUp.xyz))*vec2f(lens.oldRight.w/lens.oldEye.w,1.)/span;
  let pp=oldUV*vec2f(targetSize)-.5;
  let motion=length(pp-vec2f(xy));
  if(z>.0001&&all(pp>=vec2f(-.5))&&all(pp<vec2f(targetSize)-.5)){
   let p0=vec2i(floor(pp));let f=fract(pp);
   var weight=0.;var sum=vec3f(0.);
   for(var j=0;j<=1;j++){for(var i=0;i<=1;i++){
    let coord=clamp(p0+vec2i(i,j),vec2i(0),targetSize-1);
    let k=2*(coord.x+coord.y*targetSize.x);
    let last=history[k];let oldN=history[k+1];
    let nd=dot(n,oldN.xyz);
    let dz=abs(oldN.w-oldDepth);
    let same=freshtag(last.w)==mat;
    let epsilon=.00018+.002*geom.w;
    let confidence=select(select(0.,.32,motion<.1),1.,same&&nd>.83&&dz<epsilon);
    let bilinear=1.-abs(f-vec2f(f32(i),f32(j)));
    let a=confidence*bilinear.x*bilinear.y;
    sum+=mapHDR(last.xyz)*a;weight+=a;
   }}
   if(weight>.01){
    let margin=.002+(hi-lo)*.08;
    let past=clamp(sum/weight,lo-margin,hi+margin);
    let lumChange=abs(luminance(col)-luminance(past));
    let valid=mix(.91,.57,smoothstep(.1,5.,motion))*mix(1.,.58,smoothstep(.14,.6,lumChange)*smoothstep(.2,3.,motion));
    col=mix(col,past,min(lens.settings.w,valid)*min(1.,weight*1.6));
   }
  }
 }
 resolved[dst]=vec4f(revertHDR(col)+halo(q),center.w);
 resolved[dst+1]=geom;
}
