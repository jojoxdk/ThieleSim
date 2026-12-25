struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
struct Cam {eye:vec4f,right:vec4f,up:vec4f,fwd:vec4f,flags:vec4f,extra:vec4f,history:vec4f,cabinet:vec4f,cut:vec4f,localX:vec4f,localY:vec4f,localZ:vec4f,gauge:vec4f}
@group(0) @binding(0) var<uniform> cam:Cam;
@group(0) @binding(1) var<storage,read> s:array<State>;
@group(0) @binding(2) var<storage,read> tri:array<vec4u>;
@group(0) @binding(3) var<storage,read> stats:array<vec4f>;
@group(0) @binding(4) var<storage,read_write> vn:array<vec4f>;
@group(0) @binding(5) var<storage,read_write> film:array<vec4f>;
@group(0) @binding(6) var<storage,read> neighbor:array<vec2u>;
@group(0) @binding(7) var<storage,read> cuts:array<u32>;
@compute @workgroup_size(64)
fn normals(@builtin(global_invocation_id) gid:vec3u){
 let i=gid.x;if(i>=arrayLength(&s)){return;}
 var n=vec3f(0);let p=s[i].p.xyz;var sumN=vec3f(0);var count=0.;
 for(var h=0u;h<48u;h++){let pair=neighbor[48u*i+h];if(pair.x==pair.y){break;}
 let face=pair.x>>16u;
 if(missing(tri[face*2u],tri[face*2u+1u])){continue;}
 let area=cross(s[pair.x&65535u].p.xyz-p,s[pair.y].p.xyz-p);
 if(tri[face*2u].w!=0u||stats[25].z>=8.){
  let v=s[pair.x&65535u].p.xyz-p;let u=s[pair.y].p.xyz-p;
  n+=area*(atan2(length(area),dot(v,u))/max(1.e-14,length(area)));
 }else{n+=area;}
 sumN+=area/max(1e-12,length(area));count+=1.;}
 vn[i]=vec4f(n/max(1e-14,length(n)),sqrt(max(0.,2.-2.*length(sumN)/max(1.,count))));
}
fn smoothRest(i:u32)->vec3f{return vn[32768u+i].xyz;}
struct Hit{t:f32,id:u32,uv:vec2f}
// @vertices
var<private> seed:u32;
fn rng()->f32{seed=seed*747796405u+2891336453u;let w=((seed>>((seed>>28u)+4u))^seed)*277803737u;return f32((w>>22u)^w)*2.3283064e-10;}
fn hash(p:vec3f)->f32{var a=fract(p*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
fn noise(p:vec3f)->f32{
 let a=floor(p);let t=smoothstep(vec3f(0),vec3f(1),fract(p));
 let x=vec3f(1,0,0);let y=x.yxz;let z=x.zyx;
 return mix(mix(mix(hash(a),hash(a+x),t.x),mix(hash(a+y),hash(a+y+x),t.x),t.y),mix(mix(hash(a+z),hash(a+x+z),t.x),mix(hash(a+y+z),hash(a+y+x+z),t.x),t.y),t.z);
}
fn keyAxis()->vec3f{
 return array<vec3f,3>(vec3f(-.72,.94,.62),vec3f(.79,.55,.38),vec3f(-.86,.41,.23))[min(2u,u32(cam.cabinet.w))];
}
fn lightColor()->vec3f{
 return array<vec3f,3>(vec3f(1.,.91,.79),vec3f(1.21,.78,.45),vec3f(.64,.83,1.21))[min(2u,u32(cam.cabinet.w))];
}
fn cyclorama(d:vec3f)->vec3f{
 let v=vec2f(dot(d,cam.right.xyz),-dot(d,cam.up.xyz))/(cam.fwd.w*max(.01,dot(d,cam.fwd.xyz)));
 let pos=v*vec2f(.75,1.);
 let halo=exp(-8.*dot(pos,pos));
 let gradient=mix(vec3f(.009,.013,.021),vec3f(.068,.09,.126),smoothstep(-.80,.15,v.y));
 let tint=array<vec3f,3>(vec3f(1.),vec3f(1.09,.75,.58),vec3f(.28,.36,.52))[min(2u,u32(cam.cabinet.w))];
 return (gradient*(.72+.36*halo)+vec3f(.024,.028,.033)*halo)*tint;
}
fn env(d:vec3f)->vec3f{
 var c=mix(vec3f(.07,.09,.14),vec3f(.38,.45,.59),max(d.y,0.));
 c+=lightColor()*1.48*smoothstep(.88,.985,dot(d,normalize(keyAxis())));
 c+=vec3f(1.24,1.42,1.68)*smoothstep(.96,.98,dot(d,normalize(vec3f(1,.4,-.55))));
 return c;
}
fn glow(T:f32)->vec3f{
 let a=clamp((T-420.)/760.,0.,2.);
 return vec3f(a*a*3.4,pow(a,3.4)*.84,pow(a,5.6)*.19);
}
fn firelight(p:vec3f,n:vec3f)->vec3f{
 let dir=stats[285].xyz-p;
 let d2=dot(dir,dir)+.00015;
 return vec3f(1.,.24,.037)*min(1.,stats[284].y/60.)*.002*(.24+.76*max(0.,dot(n,dir*inverseSqrt(d2))))/d2;
}
@group(1) @binding(5) var plume:texture_3d<f32>;
@group(1) @binding(6) var drift:texture_3d<f32>;
@group(1) @binding(7) var curls:texture_3d<f32>;
const gridSize=vec3f(56,72,48);
fn medium(p:vec3f)->vec4f{
 return textureSampleLevel(plume,weaveSampler,clamp(p,vec3f(.5),gridSize-.5)/gridSize,0.);
}
// Two overlapping backtraces keep the sub-voxel detail moving with the gas.
fn wisps(x:vec3f,v:vec3f,phase:f32)->vec3f{
 let q=(x-v*phase)*.031;
 let a=textureSampleLevel(curls,weaveSampler,q,0.).xyz-.5;
 let b=textureSampleLevel(curls,weaveSampler,q*2.87+.083*a,0.).xyz-.5;
 return a*4.65+b*2.45;
}
fn integrateSmoke(o:vec3f,d:vec3f,depth0:f32)->vec4f{
 let corner=stats[1326].xyz;let pitch=stats[1326].w;
 let lo=vec3f(bitcast<vec3u>(stats[1321].xyz));
 if(lo.x==0.){return vec4f(0,0,0,1);}
 let lower=max(vec3f(0),126.-lo);
 let upper=min(gridSize,vec3f(bitcast<vec3u>(stats[1322].xyz))+2.);
 let p=(corner+lower*pitch-o)/(d+vec3f(1e-9));let q=(corner+upper*pitch-o)/(d+vec3f(1e-9));
 let n=min(p,q);let z=max(p,q);let near=max(0.,max(n.x,max(n.y,n.z)));
 let far=min(depth0,min(z.x,min(z.y,z.z)));
 if(near>=far){return vec4f(0,0,0,1);}
 var T=1.;var light=vec3f(0.);
 let ds=max(.64*pitch,(far-near)/80.);
 var dist=near+rng()*ds;
 for(var i=0;i<80;i++){
  if(dist>=far||T<.014){break;}
  let pos=o+d*dist;let x=(pos-corner)/pitch;let raw=medium(x);
  if(raw.x>.025||raw.z>.0006){
   let wind=textureSampleLevel(drift,weaveSampler,clamp(x,vec3f(.5),gridSize-.5)/gridSize,0.);
   let phase=fract(stats[284].z*12.);
   let delta=.08333*wind.xyz/pitch;
   let eddy=mix(wisps(x,delta,phase-.5),wisps(x,delta,fract(phase+.5)-.5),smoothstep(.18,.5,abs(phase-.5)));
   let gas=mix(raw,medium(x+eddy),.89);
   let border=min(x,gridSize-x);
   let fade=smoothstep(.1,5.,min(border.x,min(border.y,border.z)));
   let lit=exp(-pitch*wind.w*1.2);
   let rim=pow(max(0.,dot(d,normalize(vec3f(-1,2,1)))),4.);
   let scatter=mix(vec3f(.027,.028,.037),vec3f(.23,.241,.264)*(1.+rim),lit*lit);
   let hot=smoothstep(240.,1190.,gas.y);
   let reaction=gas.z*max(0.,1.+.84*eddy.y);
   let flame=smoothstep(.06,.41,reaction)*smoothstep(120.,450.,gas.y);
   let core=smoothstep(.23,.96,reaction)*hot;
   let tint=mix(vec3f(1.,.053,.002),vec3f(1.,.58,.095),core);
   let radiance=tint*flame*(1.6+10.*hot)+vec3f(.73,.132,.012)*(gas.w*.24+hot*hot*.52);
   let extinction=fade*(gas.x*max(.05,1.34+eddy.x*1.18)+flame*57.);
   let alpha=1.-exp(-ds*extinction);
   light+=T*alpha*(scatter+radiance);
   T*=1.-alpha;
  }
  dist+=ds;
 }
 return vec4f(light,T);
}

// @surface
var<private> label:f32;
var<private> frontNormal:vec3f;
var<private> depth:f32;
var<private> closestNode:u32;


// Diagnostic transfer functions. All values are in SI before colouring.
fn fieldTint(v:f32,signed:bool)->vec3f{
 if(signed){return select(vec3f(.038,.39,1.95),vec3f(2.2,.31,.035),v>=0.);}
 let cold=mix(vec3f(.015,.08,.66),vec3f(.035,1.2,1.1),smoothstep(0.,.36,v));
 let hot=mix(vec3f(1.9,.46,.03),vec3f(2.,1.85,1.14),smoothstep(.73,1.,v));
 return mix(cold,hot,smoothstep(.32,.72,v));
}
fn fieldInspect(base:vec3f,eye:vec3f,dir:vec3f,z:f32)->vec3f{
 let cfg=stats[1391];let mode=u32(cfg.x);let shape=u32(cfg.w);
 let size=stats[1392];let mouth=stats[1393];let port=stats[1394];let disk=stats[1395];
 let value=stats[1399];
 if(mode==2u&&port.z==0.&&shape!=2u){return base;}
 let rot=transpose(mat3x3f(stats[1396].xyz,stats[1397].xyz,stats[1398].xyz));
 let o=rot*eye+vec3f(stats[1396].w,stats[1397].w,stats[1398].w);let d=rot*dir;
 let end=select(z,999.,cfg.z>.5);
 var center=vec3f(0,0,-size.z);var extent=max(size.xyz-size.w,vec3f(.0001));
 if(mode==1u&&shape==1u){
  var weight=0.;var tint=vec3f(0.);
  for(var k=0u;k<64u;k++){
   let cell0=stats[3400u+k];let v=cell0.xyz-o;
   let along=dot(v,d);let radial=length(v-along*d)/cell0.w;
   if(radial<1.&&along>=0.&&along<end){
    let pressure=stats[1500u+k].x*cfg.y/500.;
    let alpha=min(1.,abs(pressure))*(1.-radial*radial)*.28;
    weight+=alpha;tint+=fieldTint(pressure,true)*alpha;
   }
  }
  return mix(base,tint/max(.00001,weight),.85*(1.-exp(-weight)));
 }
 if(shape==2u){center=vec3f(0,0,-.024);extent=vec3f(.04,.04,.024);}
 if(shape==3u){center=vec3f(-.016,0,-.107);}
 if(shape==4u){center.z=-size.z+disk.w*.53;extent=vec3f(disk.w*1.42,disk.w*1.42,-center.z);}
 if(mode==2u){
  center=mouth.xyz-vec3f(0,0,.5*mouth.w);extent=vec3f(port.x,select(port.x,port.y,port.w==2.),.5*mouth.w);
  if(shape==2u){center=vec3f(0,0,.122);extent=vec3f(.134,.083,.108);}
 }
 if(mode==3u){
  center=vec3f(0.,disk.y,.07*disk.w+.5*value.z);extent=vec3f(disk.x,disk.x,max(.00001,abs(value.z)*.5));
 }
 if(mode>=4u){
  extent=.5*gridSize*stats[1326].w;center=stats[1326].xyz+extent;
 }
 let origin=select(o,eye,mode>=4u);let ray=select(d,dir,mode>=4u);
 let a=(center-extent-origin)/(ray+1.e-10);let b=(center+extent-origin)/(ray+1.e-10);
 let lo=min(a,b);let hi=max(a,b);let near=max(0.,max(lo.x,max(lo.y,lo.z)));
 let far=min(end,min(hi.x,min(hi.y,hi.z)));
 if(far<=near){return base;}
 let samples=select(18.,48.,mode>=4u);
 let step=(far-near)/samples;var opacity=0.;var light=vec3f(0.);
 let offset=rng();
 for(var j=0.;j<samples;j+=1.){
  let p=origin+ray*(near+step*(j+offset));let local=(p-center)/extent;
  var v=value.x/500.;
  if(mode==1u){
   if(shape==3u&&length(local)>1.){continue;}
   if((shape==2u||shape==4u)&&length(local.xy)>1.){continue;}
  }else if(mode==2u){
   if(shape==2u){
    let t=.5+.5*local.z;
    let bounds=.0127*pow(vec2f(.134,.083)/.0127,vec2f(t));
    let mask=pow(abs(p.xy)/bounds,vec2f(2.+4.*t));
    if(mask.x+mask.y>1.){continue;}
    let k=min(23u,u32(t*24.));
    v=stats[1500u+k].y/(15.*stats[1400u+k].y*48000.*1.204*.009);
   }else{
    if(port.w==1.&&length(local.xy)>1.){continue;}
    v=value.y/(15.*port.z);
   }
  }else if(mode==3u){
   if(length(local.xy)>1.){continue;}
   v=value.z/disk.z;
  }else{
   if(stats[1323].w<.5){return base;}
   let uv=.5+.5*local;
   let gas=textureSampleLevel(plume,weaveSampler,uv,0.);
   v=select(gas.y/600.,gas.x/25.,mode==6u);
   if(mode==5u){v=length(textureSampleLevel(drift,weaveSampler,uv,0.).xyz)/3.;}
  }
  v*=cfg.y;
  let alpha=(1.-opacity)*min(1.,clamp(abs(v),0.,2.)*select(2.5,7.,mode>=4u)/samples);
  opacity+=alpha;light+=alpha*fieldTint(v,mode<=3u);
 }
 return base*(1.-.84*opacity)+.84*light;
}
