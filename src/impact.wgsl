// All impulse and heat contributions are in N and J. Each spring or contact
// is evaluated once and scatters opposite forces before either body moves.
fn propP(i:u32)->vec4f{return stats[650000u+2u*i];}
fn propV(i:u32)->vec3f{return stats[650001u+2u*i].xyz;}
fn stockP(i:u32)->vec4f{return stats[688000u+i];}
fn propSlot(i:u32)->u32{return select(2185000u,2242000u-16384u,i>=4096u)+4u*i;}
fn propAdd(i:u32,f:vec3f,j:f32){
 let p=propSlot(i);
 for(var d=0u;d<3u;d++){atomicAdd(&grid[p+d],bitcast<u32>(i32(round(f[d]*1000.))));}
 atomicAdd(&grid[p+3u],bitcast<u32>(i32(round(j*1.e7))));
}
fn propCell(p:vec3f)->vec3i{return vec3i(floor(p/.012));}
@compute @workgroup_size(128) fn propIndex(@builtin(global_invocation_id) tid:vec3u){
 let i=tid.x;
 if(i>=u32(stats[180].x)){return;}
 let p=propP(i).xyz;
 let cell=propCell(p);
 let first=atomicExchange(&grid[2202000u+hash(cell)],i+1u);
 atomicStore(&grid[2220000u+i],first);
 for(var d=0u;d<3u;d++){
  atomicMin(&grid[2225010u+d],bitcast<u32>(max(.0,100.+p[d])));
  atomicMax(&grid[2225013u+d],bitcast<u32>(max(.0,100.+p[d])));
 }
}
@compute @workgroup_size(128) fn propLinks(@builtin(global_invocation_id) tid:vec3u){
 let id=tid.x;
 if(id>=u32(stats[180].y)){return;}
 let spec=stats[696192u+id];let mat=stats[724192u+id];
 var history=stats[658192u+id];
 if(history.y>=1.){return;}
 let i=u32(spec.x);let j=u32(spec.y);
 let p=propP(i);let q=propP(j);let delta=q.xyz-p.xyz;
 let lengthNow=max(1.e-9,length(delta));let axis=delta/lengthNow;
 let inv=stockP(i).x+stockP(j).x;
 let strain=lengthNow/spec.z-1.-history.x;
 let yieldPoint=mat.x*select(1.,1.-.86*smoothstep(90.,327.,.5*(p.w+q.w)),mat.z==4.);
 let plastic=sign(strain)*max(abs(strain)-yieldPoint,0.)*select(.045,.42,mat.z>=4.);
 let flow=clamp(plastic,-.68-history.x,.85-history.x);
 history.x+=flow;
 history.y+=abs(flow)*select(.5,1.35,mat.z>=4.);
 if(strain>mat.y||history.y>=1.){
  history.y=1.;stats[658192u+id]=history;
  atomicAdd(&grid[2225002],1u);
  if(mat.z==3.){atomicAdd(&grid[2225003],1u);}
  return;
 }
 stats[658192u+id]=history;
 let dv=dot(propV(j)-propV(i),axis);
 let k=spec.w;
 let drag=mat.w*sqrt(k/inv);
 let force=axis*(k*spec.z*(strain-flow)+drag*dv);
 let plasticWork=k*spec.z*spec.z*abs(flow*(strain-.5*flow));
 // Explicit damping does work at the midpoint velocity. Bound the
 // correction using the incident damping budget from Mesh.finish.
 let heat=.5*(.9*plasticWork+drag*dv*dv*dt*(1.-.5*max(stats[692096u+i].w,stats[692096u+j].w)));
 let exchange=(q.w-p.w)*dt*select(.003,.26,mat.z==4.||mat.z==5.);
 propAdd(i,force,heat+exchange);propAdd(j,-force,heat-exchange);
}
fn propHit(diff:vec3f,dv:vec3f,r:f32,inv:f32,mu:f32)->vec4f{
 let dist=length(diff);
 if(dist>=r||dist<1.e-9){return vec4f(0.);}
 let normal=diff/dist;let vn=dot(dv,normal);let slip=dv-normal*vn;
 let friction=length(slip);
 let load=max(0.,(r-dist)*3.7e8-8200.*vn)/inv;
 let drag=min(mu*load,friction*5800./inv);
 let heat=dt*(max(0.,-vn)*min(load,8200.*abs(vn)/inv)+drag*friction);
 return vec4f(load*normal-slip*(drag/max(1.e-9,friction)),heat);
}
// Projectiles, exposed wire segments, free chips and moving face interiors
// share a spatial index. Extra-large triangles fall back to a linear scan.
fn propSurface(f:vec3u,wire:f32,plate:bool,chip:bool){
 var a=s[f.x].p.xyz;var b=s[f.y].p.xyz;var c=s[f.z].p.xyz;
 if(plate){a=propP(f.x).xyz;b=propP(f.y).xyz;c=propP(f.z).xyz;}
 let lo=min(a,min(b,c))-(.0061+wire);let hi=max(a,max(b,c))+(.0061+wire);
 for(var d=0u;d<3u;d++){
  if(hi[d]+100.<bitcast<f32>(atomicLoad(&grid[2225010u+d]))||
     lo[d]+100.>bitcast<f32>(atomicLoad(&grid[2225013u+d]))){return;}
 }
 let low=propCell(lo);let span=propCell(hi)-low+1;
 let cells=span.x*span.y*span.z;
 let linear=cells>300||cells<=0;
 for(var k=0;k<select(cells,1,linear);k++){
  let cell=low+vec3i(k%span.x,k/span.x%span.y,k/(span.x*span.y));
  var h=select(atomicLoad(&grid[2202000u+hash(cell)]),u32(stats[180].x),linear);
  for(var steps=0u;h!=0u&&steps<u32(stats[180].x);steps++){
   let i=h-1u;h=select(atomicLoad(&grid[2220000u+i]),i,linear);
   if(plate&&i>=u32(stats[180].z)){continue;}
   let p=propP(i);let x=p.xyz;
   if(any(x<lo)||any(x>hi)||(!linear&&any(propCell(x)!=cell))){continue;}
   let props=stockP(i);
   let w=closestPatch(x-a,b-a,c-a);
   let diff=x-(w.x*a+w.y*b+w.z*c);
   let radius=props.y+wire;
   let margin=select(radius,radius+.003,plate);
   if(dot(diff,diff)>=margin*margin){continue;}
   var speed=vec3f(0.);var inv=props.x;var temperature=0.;
   for(var j=0u;j<3u;j++){
    let l=f[j];
    if(plate){
     speed+=w[j]*propV(l);inv+=w[j]*stockP(l).x*4.;temperature+=w[j]*propP(l).w;
    }else{
     speed+=w[j]*s[l].v.xyz;temperature+=w[j]*s[l].th.x;
     if(chip){inv+=1.e6*w[j];}
     else{inv+=w[j]*max(1.,nodes[l].range.y*.44)*nodes[l].r.w;}
    }
   }
   let relative=propV(i)-speed;
   var hit=propHit(diff,relative,radius,inv,select(select(.42,.29,props.z>=4.),.19,props.z==6.));
   if(plate){
    // Resolve closing speed before a fast point crosses a thin surface.
    let normal=diff/max(length(diff),1.e-9);
    let vn=dot(relative,normal);
    let closing=-vn+(radius-length(diff))/dt;
    if(closing<=0.){continue;}
    let interior=min(w.x,min(w.y,w.z))>0.;
    let impulse=select(.10,.76,interior)*min(closing,max(0.,-vn)+.23*radius/dt)/inv;
    if(impulse>length(hit.xyz)*dt){
     let slip=relative-normal*vn;
     let friction=min(.29*impulse,length(slip)*.25/inv);
     hit=vec4f((normal*impulse-slip*friction/max(1.e-8,length(slip)))/dt,
      max(0.,impulse*(-vn-.5*inv*impulse))+friction*(length(slip)-.5*inv*friction));
    }
   }
   // Adjacent facets can resolve the same point. Count the resulting
   // change in its kinetic energy once, after summing the impulses.
   if(plate){
    for(var d=0u;d<3u;d++){
     atomicAdd(&grid[2246000u+3u*i+d],bitcast<u32>(i32(round(hit[d]*1000.))));
    }
    // The plate's effective inverse mass was padded for stability.
    let plateInv=.25*(inv-props.x);
    hit.w=max(0.,-dot(hit.xyz,relative)*dt-.5*plateInv*dot(hit.xyz,hit.xyz)*dt*dt);
   }
   let heat=select(.5,.78,plate)*hit.w+dt*.09*(temperature-p.w);
   propAdd(i,hit.xyz,heat);
   for(var j=0u;j<3u;j++){
    let l=f[j];let energy=w[j]*(hit.w-heat);
    if(plate){propAdd(l,-w[j]*hit.xyz,energy);}
    else if(chip){propAdd(4096u+16383u-l,-w[j]*hit.xyz,energy);}
    else{
     for(var d=0u;d<3u;d++){
      atomicSub(&cuts[200000u+3u*l+d],bitcast<u32>(i32(round(w[j]*hit[d]*1.e4))));
     }
     atomicAdd(&grid[2225100u+l],bitcast<u32>(i32(round(energy*1.e7))));
    }
   }
   atomicMax(&grid[2225004],bitcast<u32>(length(hit.xyz)));
  }
 }
}
@compute @workgroup_size(128) fn propContact(@builtin(global_invocation_id) tid:vec3u){
 let i=tid.x;
 if(i<min(atomicLoad(&grid[30061]),fineCapacity())){
  let k=16383u-i;
  if(s[k].life.w<0.){propSurface(vec3u(k),s[k].life.y,false,true);}
 }
 let face=i+u32(stats[180].w);
 if(face<u32(stats[181].x)){
  let cut=vec3u(stats[752193u+2u*face].xyz);
  if(max(stats[658192u+cut.x].y,max(stats[658192u+cut.y].y,stats[658192u+cut.z].y))<1.){
   propSurface(vec3u(stats[752192u+2u*face].xyz),0.,true,false);
  }
 }
 if(i>=u32(stats[180].x)){return;}
 let p=propP(i).xyz;let a=stockP(i);
 let lo=propCell(p-a.y-.0061);let span=propCell(p+a.y+.0061)-lo+1;
 for(var k=0;k<span.x*span.y*span.z;k++){
  let cell=lo+vec3i(k%span.x,k/span.x%span.y,k/(span.x*span.y));
  var next=atomicLoad(&grid[2202000u+hash(cell)]);
  for(var steps=0u;next!=0u&&steps<u32(stats[180].x);steps++){
   let j=next-1u;next=atomicLoad(&grid[2220000u+j]);
   if(j<=i||(i<u32(stats[180].z))!=(j<u32(stats[180].z))){continue;}
   let x=propP(j).xyz;
   if(any(propCell(x)!=cell)){continue;}
   let b=stockP(j);
   if(distance(p,x)>=a.y+b.y){continue;}
   let r=min(a.y+b.y,.93*distance(stats[692096u+i].xyz,stats[692096u+j].xyz));
   let hit=propHit(p-x,propV(i)-propV(j),r,(a.x+b.x)*2.,.39);
   propAdd(i,hit.xyz,.5*hit.w);propAdd(j,-hit.xyz,.5*hit.w);
  }
 }
}
fn takeProp(i:u32)->vec4f{
 var result=vec4f(0.);
 for(var j=0u;j<4u;j++){result[j]=f32(bitcast<i32>(atomicExchange(&grid[propSlot(i)+j],0u)));}
 return result*vec4f(.001,.001,.001,1.e-7);
}
@compute @workgroup_size(128) fn propStep(@builtin(global_invocation_id) tid:vec3u){
 let i=tid.x;
 if(i>=u32(stats[180].x)){return;}
 let a=stockP(i);let p=propP(i);let impulse=takeProp(i);
 var v=propV(i)+dt*(u.p[3].xyz+impulse.xyz*a.x);
 var heat=impulse.w;
 if(stats[181].w>0.&&i<u32(stats[180].z)){
  var kick=vec3f(0.);
  for(var d=0u;d<3u;d++){
   kick[d]=f32(bitcast<i32>(atomicExchange(&grid[2246000u+3u*i+d],0u)))*.001*dt;
  }
  heat=max(0.,heat-.5*a.x*dot(kick,kick));
 }
 let floorY=a.y-stats[1325].y;
 if(p.y+dt*v.y<floorY){
  let old=v;
  v.y=max((floorY-p.y)/dt,-.19*v.y);
  v-=vec3f(v.x,0.,v.z)*min(1.,.48*(v.y-old.y)/max(.0001,length(v.xz)));
  heat+=.25*max(0.,dot(old,old)-dot(v,v))/a.x;
 }
 let temperature=p.w+heat*a.x/a.w-.01*dt*(p.w-20.);
 stats[650000u+2u*i]=vec4f(p.xyz+dt*v,temperature);
 stats[650001u+2u*i]=vec4f(v,0.);
 atomicMax(&grid[2225000u+u32(i>=u32(stats[180].z))],bitcast<u32>(temperature));
}

// Recheck light sheets after their structural solve. The initial penalty
// alone can be overwhelmed by the restoring force on a tightly curved cap.
@compute @workgroup_size(128) fn propSweep(@builtin(global_invocation_id) tid:vec3u){
 let i=tid.x;
 if(i>=arrayLength(&nodes)||nodes[i].r.w<=0.){return;}
 let p=s[i].p.xyz;let end=tmp[i].p.xyz;
 let pad=min(.00022,nodes[i].range.z);
 let reach=.0062+pad;
 for(var d=0u;d<3u;d++){
  if(max(p[d],end[d])+reach+100.<bitcast<f32>(atomicLoad(&grid[2225010u+d]))||
     min(p[d],end[d])-reach+100.>bitcast<f32>(atomicLoad(&grid[2225013u+d]))){return;}
 }
 // Until the first fracture, the exterior of a glass sphere is continuous
 // between nodes. Use its moving polar diameter for the radial contact
 // normal and the local shell point for the actual surface and reaction.
 let surfaceCount=u32(stats[776100].z);
 let roundSurface=surfaceCount>0u&&stats[182].z==0.;
 var center=vec3f(0.);
 if(roundSurface){center=.5*(propP(0u).xyz+propP(surfaceCount-1u).xyz);}
 let low=propCell(min(p,end)-reach);let span=min(vec3i(5),propCell(max(p,end)+reach)-low+1);
 var best=0.;var normal=vec3f(0.);var who=0u;
 for(var k=0;k<span.x*span.y*span.z;k++){
  let cell=low+vec3i(k%span.x,k/span.x%span.y,k/(span.x*span.y));
  var next=atomicLoad(&grid[2202000u+hash(cell)]);
  for(var steps=0u;next!=0u&&steps<u32(stats[180].x);steps++){
   let j=next-1u;next=atomicLoad(&grid[2220000u+j]);
   if(j>=u32(stats[180].z)){continue;}
   let pos=propP(j).xyz;let old=pos-dt*propV(j);
   if(any(propCell(old)!=cell)){continue;}
   if(roundSurface){
    if(j>=surfaceCount){continue;}
    let arm=pos-center;
    let n=normalize(p-center+dt*propV(j));
    let depth=dot(arm,n)+pad-dot(end-center,n);
    if(depth>best&&dot(arm,n)>.75*length(arm)){best=depth;who=j;normal=n;}
    continue;
   }
   let start=p-old;let delta=end-pos;
   let v=delta-start;
   let radius=stockP(j).y+pad;
   let close=start+v*clamp(-dot(start,v)/max(1.e-18,dot(v,v)),0.,1.);
   if(dot(close,close)>radius*radius){continue;}
   let n=start/max(length(start),1.e-10);
   let depth=radius-dot(delta,n);
   if(depth>best){best=depth;who=j;normal=n;}
  }
 }
 if(best<=0.){return;}
 let inv=nodes[i].r.w;
 let force=normal*(select(.33,.81,roundSurface)*best/(dt*dt*(inv+8.*stockP(who).x)));
 tmp[i].p+=vec4f(force*inv*dt*dt,0.);
 tmp[i].v+=vec4f(force*inv*dt,0.);
 propAdd(who,-force,0.);
 atomicMax(&grid[2225004],bitcast<u32>(length(force)));
}
@compute @workgroup_size(128) fn propReaction(@builtin(global_invocation_id) tid:vec3u){
 let i=tid.x;
 if(i>=u32(stats[180].z)){return;}
 let dv=takeProp(i).xyz*stockP(i).x*dt;
 stats[650000u+2u*i]+=vec4f(dv*dt,0.);
 stats[650001u+2u*i]+=vec4f(dv,0.);
}
