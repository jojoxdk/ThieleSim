// Tail of state is part of the take. Scratch lists are rebuilt from live chips.
// grid 30061 fines allocated, 62 impacts, 63 max travel, 64/65 start cursors.
fn sparkCapacity()->u32{return 4u*min(32u,(arrayLength(&s)-arrayLength(&nodes))/16u);}
fn fineCapacity()->u32{return min(768u,arrayLength(&s)-arrayLength(&nodes)-sparkCapacity());}
fn indexChip(k:u32){
 let count=atomicLoad(&grid[30061]);
 if(k==0u){
  atomicStore(&grid[30064],atomicLoad(&grid[30062]));
  atomicStore(&grid[30065],count);
 }
 if(k>=min(count,fineCapacity())){return;}
 let f=s[16383u-k];
 if(f.life.w!= -2.){return;}
 let bucket=16384u+(hash(vec3i(floor(f.p.xyz/.002)))&8191u);
 atomicStore(&grid[24576u+k],atomicExchange(&grid[bucket],k+1u));
 atomicMax(&grid[30063],bitcast<u32>(dt*length(f.v.xyz)));
}
// First intersection along relative trajectories. Ignore separating overlaps.
fn chipTime(x:vec3f,v:vec3f,r:f32)->f32{
 let b=dot(x,v);let a=dot(v,v);
 let c=dot(x,x)-r*r;let disc=b*b-a*c;
 if(b>=0.||disc<0.||a<1e-12){return 1.;}
 return max(0.,c/(-b+sqrt(disc)));
}
fn findChip(k:u32){
 let count=min(fineCapacity(),atomicLoad(&grid[30065]));
 if(k>=count){return;}
 let f=s[16383u-k];if(f.life.w!= -2.){return;}
 let reach=f.life.y+.00062+dt*length(f.v.xyz)+bitcast<f32>(atomicLoad(&grid[30063]));
 let lo=vec3i(floor((f.p.xyz-reach)/.002));let hi=vec3i(floor((f.p.xyz+reach)/.002));
 var first=dt;var other=0u;
 // Very fast fragments can cross several cells per step. Fall back to a linear scan.
 let scan=any(hi-lo>vec3i(4));let end=select(hi,lo,scan);
 for(var z=lo.z;z<=end.z;z++){for(var y=lo.y;y<=end.y;y++){for(var h=lo.x;h<=end.x;h++){
  var link=select(atomicLoad(&grid[16384u+(hash(vec3i(h,y,z))&8191u)]),count,scan);
  while(link!=0u){
   let j=link-1u;link=select(atomicLoad(&grid[24576u+j]),j,scan);
   if(k==j){continue;}
   let g=s[16383u-j];if(g.life.w!= -2.){continue;}
   let t=chipTime(f.p.xyz-g.p.xyz,f.v.xyz-g.v.xyz,.72*(f.life.y+g.life.y));
   if(t<first||(t==first&&(other==0u||j+1u<other))){first=t;other=j+1u;}
  }
 }}}
 atomicStore(&grid[25344u+k],other);
}
// The emission cursor is monotonic. At most one turn of the ring is
// written per tick, so even simultaneous failures have disjoint slots.
fn freshFine(slot:u32)->bool{
 let start=atomicLoad(&grid[30065]);
 let capacity=max(1u,fineCapacity());
 return (slot+capacity-start%capacity)%capacity<atomicLoad(&grid[30061])-start;
}
// Reciprocal pairs read the same old state and stage equal and opposite impulses.
fn chipStep(k:u32,f:State)->State{
 let mate=atomicLoad(&grid[25344u+k]);
 if(mate==0u||freshFine(mate-1u)||atomicLoad(&grid[25344u+mate-1u])!=k+1u){return f;}
 let g=s[16384u-mate];let x=f.p.xyz-g.p.xyz;let dv=f.v.xyz-g.v.xyz;
 let r=.72*f.life.y;let t=chipTime(x,dv,r+.72*g.life.y);
 let contact=x+t*dv;
 if(length(contact)<1e-10){return f;}
 let n=normalize(contact);let closing=max(0.,-dot(dv,n));
 // Thin chips with the same areal density as the drag model.
 let m=.62*1.36*f.life.y*f.life.y;let b=.62*1.36*g.life.y*g.life.y;
 let reduced=m*b/(m+b);let e=.36;
 let loss=.5*reduced*closing*closing*(1.-e*e);
 let shear=dv+closing*n;
 let impulse=reduced*((1.+e)*closing*n-shear*min(.18,.32*closing/max(.001,length(shear))));
 var result=f;
 result.v=vec4f(f.v.xyz+impulse/m,f.v.w);
 result.p=vec4f(f.p.xyz-t*impulse/m,f.p.w);
 let omega=f.th.yzw*f.v.w-cross(n,impulse)*(2.5/(m*r));
 if(length(omega)>.001){result.th=vec4f(f.th.x,normalize(omega));result.v.w=length(omega);}
 if(k+1u<mate&&closing>4.&&loss>2.e-7){
  let event=atomicAdd(&grid[30062],1u);
  if(event-atomicLoad(&grid[30064])<sparkCapacity()/4u){
   let slot=4u*(event%max(1u,sparkCapacity()/4u));
   let at=f.p.xyz+t*f.v.xyz-r*n;
   tmp[16383u-fineCapacity()-slot]=State(vec4f(at,loss),vec4f((m*f.v.xyz+b*g.v.xyz)/(m+b),closing),vec4f(n,0.),vec4f(0.));
  }
 }
 return result;
}
fn publishFine(k:u32){
 let limit=fineCapacity();let i=16383u-k;
 if(k<limit){
  if(k<atomicLoad(&grid[30061])){s[i]=tmp[i];}
  return;
 }
 let cap=sparkCapacity();if(k>=limit+cap){return;}
 let lane=(k-limit)%4u;
 let start=atomicLoad(&grid[30064]);let groups=max(1u,cap/4u);
 let offset=((k-limit)/4u+groups-start%groups)%groups;
 if(offset<atomicLoad(&grid[30062])-start){
  let hit=tmp[i+lane];let n=hit.th.xyz;
  let a=normalize(cross(n,select(vec3f(0,1,0),vec3f(1,0,0),abs(n.y)>.8)));
  let seed=fract(f32((start+offset)%997u)*.618034+f32(lane)*.27639);
  let angle=6.283185*seed;
  let jet=normalize(cos(angle)*a+sin(angle)*cross(n,a)+(.83*sin(angle*3.7))*n);
  // Optical proxy for hot ejecta. Allocate 8% of lost energy to four steel grains.
  let radius=clamp(pow(hit.p.w*.02/(4.18879*7800.*900000.),1./3.),.0000003,.000025);
  let speed=min(32.,hit.v.w*(.17+.37*fract(7.35*seed+.27)));
  s[i]=State(vec4f(hit.p.xyz,0.),vec4f(hit.v.xyz+speed*jet,0.),vec4f(1440.+540.*seed,jet),vec4f(0.,radius,seed,-3.));
 }else{
  var f=s[i];if(f.life.w!= -3.){return;}
  let v=(f.v.xyz+dt*u.p[3].xyz)/(1.+dt*.000048*length(f.v.xyz)/f.life.y);
  f.p=vec4f(f.p.xyz+dt*v,0.);f.v=vec4f(v,0.);
  f.life.x+=dt;f.th.x=20.+(f.th.x-20.)/(1.+dt*.00017/f.life.y);
  if(f.th.x<490.||f.p.y< -stats[1325].y){f.life.w=0.;}
  s[i]=f;
 }
}
