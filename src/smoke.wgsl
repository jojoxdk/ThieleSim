// Variable-pitch Cartesian grid. SI velocity, temperature above ambient, optical extinction / m.
struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
struct Injection {soot:atomic<u32>,heat:atomic<u32>,solid:atomic<u32>,fire:atomic<u32>,x:atomic<i32>,y:atomic<i32>,z:atomic<i32>,pad:u32}
struct Cell {v:vec4f,gas:vec4f}
struct Flow {step:vec4f,port:vec4f,drive:vec4f}
@group(0) @binding(0) var<uniform> flow:Flow;
@group(0) @binding(1) var<storage,read> nodes:array<State>;
@group(0) @binding(2) var<storage,read> faces:array<vec4u>;
@group(0) @binding(3) var<storage,read> cuts:array<u32>;
@group(0) @binding(4) var<storage,read_write> emit:array<Injection>;
@group(0) @binding(5) var<storage,read_write> field:array<Cell>;
@group(0) @binding(6) var<storage,read_write> tmp:array<Cell>;
@group(0) @binding(7) var<storage,read_write> pressure:array<vec4f>;
@group(0) @binding(8) var<storage,read_write> out:array<vec4f>;
const dims=vec3i(56,72,48);

const start=40960u;
fn idx(p:vec3i)->u32{
 let q=clamp(p,vec3i(0),dims-1);
 return u32(q.x+56*(q.y+72*q.z));
}
fn inBox(p:vec3i)->bool{return all(p>=vec3i(0))&&all(p<dims);}
fn solid(p:vec3i)->bool{return inBox(p)&&atomicLoad(&emit[idx(p)].solid)>0u;}
@compute @workgroup_size(64)
fn inject(@builtin(global_invocation_id) g:vec3u){
 let i=g.x;let h=out[1326].w;let corner=out[1326].xyz;
 if(i<arrayLength(&nodes)){
  let n=nodes[i];let t=max(0.,n.th.x-20.);let fire=select(0.,n.life.x,n.life.w>0.);
  let varnish=n.life.w==4.||n.life.w==5.;
  if(fire>0.||(n.life.w>0.&&(n.life.w%20.<=6.||n.life.w%20.==12.||n.life.w==11.)&&t>135.)){
   let p=vec3i(floor((n.p.xyz-corner)/h));
   if(inBox(p)){
    let k=idx(p);
    let pyro=smoothstep(135.,310.,t)*select(max(0.,1.-n.th.z),.07*(1.-n.th.y),varnish);
    atomicAdd(&emit[k].soot,u32(380.*pyro+840.*fire));
    atomicMax(&emit[k].heat,u32(t));
    atomicAdd(&emit[k].fire,u32(fire*256.));
   }
  }
 }
 if(i>=u32(out[1323].z)){return;}
 let f=faces[2u*i];let c=faces[2u*i+1u];
 if(f.w==13u||(f.w>=15u&&f.w<=17u)||f.w==31u||(cuts[c.x]|cuts[c.y]|cuts[c.z])!=0u){return;}
 let a=nodes[f.x];let b=nodes[f.y];let d=nodes[f.z];
 if(min(a.th.z,min(b.th.z,d.th.z))>.86){return;}
 let v=b.p.xyz-a.p.xyz;let w=d.p.xyz-a.p.xyz;
 let steps=clamp(i32(ceil(max(length(v),max(length(w),length(v-w)))/(h*.72))),1,20);
 for(var j=0;j<=steps;j++){for(var k=0;k<=steps-j;k++){
  let p=vec3i(floor((a.p.xyz+(v*f32(j)+w*f32(k))/f32(steps)-corner)/h));
  if(inBox(p)){
   let m=idx(p);
   let vel=a.v.xyz+((b.v.xyz-a.v.xyz)*f32(j)+(d.v.xyz-a.v.xyz)*f32(k))/f32(steps);
   let fixed=vec3i(clamp(vel,vec3f(-80),vec3f(80))*4096.);
   atomicAdd(&emit[m].solid,1u);
   atomicAdd(&emit[m].x,fixed.x);atomicAdd(&emit[m].y,fixed.y);atomicAdd(&emit[m].z,fixed.z);
  }
 }}
}
// Place the signed acoustic boundary at the moving lip, including box rotation.
fn nozzle(x:vec3f,h:f32,v:vec3f)->vec3f{
 let count=u32(flow.port.y);if(count==0u){return v;}
 let i=u32(flow.port.x);let j=i+count/2u;
 let ring=.5*(nodes[i].p.xyz+nodes[j].p.xyz);
 let step=ring-.5*(nodes[i+count].p.xyz+nodes[j+count].p.xyz);
 let axis=step/max(length(step),1e-8);
 let delta=x-ring-step;let depth=dot(delta,axis);
 if(abs(depth)>2.*h){return v;}
 let radial=delta-depth*axis;
 var r=length(radial)/flow.port.z;
 if(flow.drive.x==2.){
  let edge=nodes[i].p.xyz-ring;
  let ex=edge/max(length(edge),1e-8);
  r=max(abs(dot(radial,ex))/flow.port.z,abs(dot(radial,cross(axis,ex)))/flow.port.w);
 }
 let force=(1.-smoothstep(.7,1.1,r))*(1.-smoothstep(.55,2.,abs(depth)/h));
 return v+axis*force*(flow.drive.y*flow.drive.z-dot(v,axis));
}
const directions=array<vec3i,6>(vec3i(1,0,0),vec3i(-1,0,0),vec3i(0,1,0),vec3i(0,-1,0),vec3i(0,0,1),vec3i(0,0,-1));
@compute @workgroup_size(4,4,4)
fn transport(@builtin(global_invocation_id) g:vec3u){
 let p=vec3i(g);let i=idx(p);let dt=flow.step.x;
 pressure[i]=vec4f(0);
 let weight=atomicLoad(&emit[i].solid);
 if(weight>0u){
  let wall=vec3f(f32(atomicLoad(&emit[i].x)),f32(atomicLoad(&emit[i].y)),f32(atomicLoad(&emit[i].z)));
  tmp[i]=Cell(vec4f(wall*(flow.drive.z/(4096.*f32(weight))),0.),vec4f(0));return;
 }
 let h=select(.003,out[1326].w,out[1326].w>0.);let pos=out[1326].xyz+(vec3f(p)+.5)*h;
 let vel=nozzle(pos,h,field[i].v.xyz);
 let q=vec3f(p)-vel*min(dt/h,1.4/max(.00001,length(vel)));
 let base=vec3i(floor(q));let f=fract(q);
 var a=vec3f(0);var gas=vec4f(0.);var spent=0.;
 for(var j=0;j<8;j++){
  let off=vec3i(j&1,(j>>1)&1,(j>>2)&1);
  let x=base+off;
  if(!inBox(x)){continue;}
  let b=1.-abs(vec3f(off)-f);let weight=b.x*b.y*b.z;
  let prev=field[idx(x)];
  a+=prev.v.xyz*weight;gas+=prev.gas*weight;spent+=prev.v.w*weight;
 }
 var soot=f32(atomicLoad(&emit[i].soot));var heat=f32(atomicLoad(&emit[i].heat));
 var fire=f32(atomicLoad(&emit[i].fire));
 var mixGas=vec4f(0);var neighbors=0.;
 for(var j=0;j<6;j++){
  let cell=p+directions[j];let k=idx(cell);
  soot+=.32*f32(atomicLoad(&emit[k].soot));heat=max(heat,f32(atomicLoad(&emit[k].heat)));
  fire+=.4*f32(atomicLoad(&emit[k].fire));
  if(!solid(cell)){mixGas+=field[k].gas;neighbors+=1.;}
 }
 gas=mix(gas,mixGas/max(1.,neighbors),min(.12,dt*2.5));
 // Gas contains extinction, excess temperature, transient heat release
 // and volatile fuel. Advect local oxidizer depletion in velocity.w.
 gas*=exp(-dt*vec4f(.92,2.8,36.,1.4));
 spent*=exp(-dt*2.1);
 gas.y=mix(gas.y,heat,1.-exp(-dt*19.*min(1.,heat*.006)));
 gas.w=min(2.,gas.w+dt*min(45.,.043*fire+.0018*soot));
 let oxygen=max(0.,1.-spent);
 let reactive=smoothstep(178.,420.,gas.y+min(300.,fire*.85));
 let reacted=min(min(gas.w,oxygen),gas.w*(1.-exp(-dt*42.*reactive*oxygen)));
 gas.w-=reacted;
 spent=min(1.,spent+.85*reacted);
 gas.y=min(1680.,gas.y+reacted*1290.);
 gas.z=min(1.,gas.z+reacted*2.35);
 gas.x=min(155.,gas.x+dt*min(1450.,soot*.42)+reacted*(12.+40.*spent));
 gas.x*=exp(-dt*(1.1*oxygen*smoothstep(610.,1190.,gas.y)));
 // Buoyant plume and cooling; accelerating gas drives the projected flow.
 let lift=9.81*gas.y/(293.+gas.y);
 a=(a+dt*lift*flow.step.yzw)*exp(-dt*3.);
 a=nozzle(pos,h,a);
 tmp[i]=Cell(vec4f(a,spent),gas);
}
@compute @workgroup_size(4,4,4)
fn divergence(@builtin(global_invocation_id) g:vec3u){
 let p=vec3i(g);let i=idx(p);var div=0.;var mask=select(0u,64u,solid(p));
 for(var j=0;j<6;j++){
  let dir=directions[j];if(!solid(p+dir)){mask|=1u<<u32(j);}div+=dot(vec3f(dir),tmp[idx(p+dir)].v.xyz);
 }
 emit[i].pad=mask;
 let dx=tmp[idx(p+directions[0])].v.xyz-tmp[idx(p+directions[1])].v.xyz;
 let dy=tmp[idx(p+directions[2])].v.xyz-tmp[idx(p+directions[3])].v.xyz;
 let dz=tmp[idx(p+directions[4])].v.xyz-tmp[idx(p+directions[5])].v.xyz;
 let curl=.5*vec3f(dy.z-dz.y,dz.x-dx.z,dx.y-dy.x);
 // Transport has finished reading the previous field.
 field[i].v=vec4f(curl,0.);
 pressure[i].w=length(curl);
 pressure[i].z=.5*div;
}
fn relax(p:vec3i,channel:u32){
 let i=idx(p);let mask=emit[i].pad;if(mask>=64u){return;}
 var sum=0.;var count=0.;
 for(var j=0;j<6;j++){
  let q=p+directions[j];
  if((mask&(1u<<u32(j)))!=0u){count+=1.;if(inBox(q)){sum+=select(pressure[idx(q)].x,pressure[idx(q)].y,channel==1u);}}
 }
 let next=(sum-pressure[i].z)/max(1.,count);if(channel==0u){pressure[i].y=next;}else{pressure[i].x=next;}
}
@compute @workgroup_size(4,4,4)
fn evenStep(@builtin(global_invocation_id) g:vec3u){relax(vec3i(g),0u);}
@compute @workgroup_size(4,4,4)
fn oddStep(@builtin(global_invocation_id) g:vec3u){relax(vec3i(g),1u);}
@compute @workgroup_size(4,4,4)
fn projectFlow(@builtin(global_invocation_id) g:vec3u){
 let p=vec3i(g);let i=idx(p);
 var grad=vec3f(0);var v=tmp[i].v.xyz;
 
 let r=vec3i(1,0,0);let u=vec3i(0,1,0);let f=vec3i(0,0,1);
 grad=vec3f(pressure[idx(p+r)].x-pressure[idx(p-r)].x,pressure[idx(p+u)].x-pressure[idx(p-u)].x,pressure[idx(p+f)].x-pressure[idx(p-f)].x);
 v-=.5*grad;
 let ridge=vec3f(pressure[idx(p+r)].w-pressure[idx(p-r)].w,pressure[idx(p+u)].w-pressure[idx(p-u)].w,pressure[idx(p+f)].w-pressure[idx(p-f)].w);
 let h=select(.003,out[1326].w,out[1326].w>0.);
 let curl=field[i].v.xyz;
 v+=min(.63,.34*flow.step.x/h)*cross(ridge/max(.0001,length(ridge)),curl);
 
 // A wall pushes its adjacent gas and leaves a low-pressure wake on retreat.
 for(var j=0;j<6;j++){
  let dir=directions[j];let next=p+dir;
  if(solid(next)){
   let n=vec3f(dir);
   v+=n*dot(tmp[idx(next)].v.xyz-v,n);
  }
 }
 v*=min(1.,min(45.,1.4*h/flow.step.x)/max(.00001,length(v)));
 if(solid(p)){v=vec3f(0);}
 field[i].v=vec4f(v,tmp[i].v.w);field[i].gas=tmp[i].gas;
 out[start+i]=tmp[i].gas;
}
