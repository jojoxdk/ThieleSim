
// Live axial reduction. Two inertial coordinates per diaphragm, coupled
// by the sheet and by the same cabinet compliance and vent as Full.
@compute @workgroup_size(1) fn liveBlock(){
 let area=stats[3350].xyz;let mass=stats[3351].xyz;
 let k=stats[3352].xyz;let loss=stats[3353].xyz;
 let xmax=stats[3354].xyz;let cp=stats[3355].x;
 let sh=stats[3356].xyz;
 let mi=mass*sh;let mo=mass-mi;let mu=mass*sh*(1.-sh);
 let omega=stats[3357].xyz;
 var x=stats[3360].xyz;var y=stats[3361].xyz;var v=stats[3362].xyz;var w=stats[3363].xyz;
 var capacitor=stats[295].x;
 var phase=stats[1].x;var amps=stats[0].y;var p=stats[0].z;var air=stats[1].y;
 var temp=max(20.,stats[4].z);var env=stats[1336];var peak=stats[1337].y;
 var power=stats[26];let z=u.p[40].z/dt;let drive=u.p[0];let box=u.p[41];
 let count=u32(u.p[44].w);let start=u32(u.p[41].w);
 var volts=0.;var emf=0.;var bl=0.;var res=drive.z;
 let g=u.p[3].z;
 for(var j=0u;j<count;j++){
  let sig=generateSignal(f32(start+j),phase,j);
  volts=sig.y;
  if(u.p[48].z>0.){volts=headStep(volts,true);}
  bl=drive.w*(1.-smoothstep(.6,1.55,abs(x.x)/xmax.x));
  emf=bl*v.x;res=drive.z*(1.+.00393*(temp-20.));
  amps=(volts-capacitor-emf+z*amps)/(z+res+.024+dt*bl*bl/mi.x+u.p[42].z);
  capacitor+=amps*u.p[42].z;
  let watts=amps*amps*res;let heat=dt*u.p[44].x;
  temp=20.+((temp-20.)*cp+heat*watts)/(cp+heat*(.12+.055*abs(v.x)));
  power=vec4f(mix(power.x,watts,dt/.025),max(power.y,temp),power.z+heat*watts,0.);
  let mean=x*sh+y*(1.-sh);let speed=v*sh+w*(1.-sh);
  let beyond=clamp(abs(mean)/xmax-.8,vec3f(0.),vec3f(4.));
  let spring=k*(1.+2.5*beyond*beyond);
  let axial=(mass*g-spring*mean-loss*speed)/(mass+dt*loss+dt*dt*spring);
  let coupling=mu*omega*(omega*(y-x)+.21*(w-v));
  v+=dt*(axial+(coupling+vec3f(bl*amps,0.,0.))/mi);
  w+=dt*(axial-coupling/mo);
  var vol=dot(area,.36*v+.64*w);
  if(u.p[42].w==1.){vol+=stats[1344].w*stats[1378].y;}
  let port=select(0.,1./max(1.e-10,box.y+dt*box.z),box.y>0.);
  air=air*box.y*port;
  let gain=dot(area*area,.1296/mi+.4096/mo);
  p=(p-dt*(vol+air)/box.x)/(1.+dt*u.p[40].w+dt*dt*(port+gain)/box.x);
  if(u.p[48].z>0.&&u.p[42].w==0.){p=lineStep(vol,0.);}
  var differential=p;
  if(u.p[42].w==2.){differential-=hornStep(vol);}
  air+=dt*p*port;
  v+=dt*differential*.36*area/mi;w+=dt*differential*.64*area/mo;
  x+=dt*v;y+=dt*w;
  env=strokeEnvelope(env,x.x,sig.x,phase);phase=sig.x;peak=max(peak,abs(x.x));
  if(j+1024u>=count){
   let slot=296u+4u*(((start+j)/4u)%256u);let lane=(start+j)%4u;
   stats[slot][lane]=amps;stats[slot+1u][lane]=emf;stats[slot+2u][lane]=0.;stats[slot+3u][lane]=volts;
  }
 }
 stats[295].x=capacitor;
 stats[3360]=vec4f(x,0);stats[3361]=vec4f(y,0);stats[3362]=vec4f(v,0);stats[3363]=vec4f(w,0);
 stats[0]=vec4f(volts,amps,p,bl*amps);stats[1]=vec4f(phase,air,x.x,x.y);
 stats[2]=vec4f(dot(area,.36*v+.64*w),0.,abs(air)/max(1.e-9,u.p[42].x),peak);
 stats[3].w=f32(start+count);stats[4]=vec4f(res,amps*amps*res,temp,0.);
 stats[5]=vec4f(temp,20.,20.,20.);stats[14]=vec4f(bl,emf,0.,0.);
 stats[26]=power;stats[284].z+=f32(count)*dt*u.p[44].x;
 stats[1329]=vec4f(x.y,x.z,0.,0.);stats[1336]=env;stats[1337]=vec4f(x.x,peak,0.,0.);
}
@compute @workgroup_size(128) fn livePublish(@builtin(global_invocation_id) gid:vec3u){
 let i=gid.x;if(i>=arrayLength(&nodes)){return;}
 let desc=stats[17000u+i];let unit=u32(desc.z);
 let travelLive=desc.x*stats[3360][unit]+desc.y*stats[3361][unit];
 let speed=desc.x*stats[3362][unit]+desc.y*stats[3363][unit];
 s[i].p.z=nodes[i].r.z+travelLive;s[i].v.z=speed;
 if(u.p[48].z>0.){
  for(var j=0u;j<3u;j++){
   let cfg=stats[1350u+3u*j];
   if(j+1u<driveCount()){
    if(driveIndex(i)==j+1u){
     let amount=desc.x+desc.y;
     s[i].p.z=nodes[i].r.z-amount*stats[1378u+j].x;s[i].v.z=-amount*stats[1378u+j].y;
     if(nodes[i].wall.w%20.==4.){s[i].th.x=stats[1340u+j].z;}
    }
   }else if(i>=u32(cfg.z)&&i<u32(cfg.x)+24u){
    s[i].p=vec4f(nodes[i].r.xyz+stats[1385u+j].xyz*stats[1378u+j].x,s[i].p.w);s[i].v=vec4f(stats[1385u+j].xyz*stats[1378u+j].y,s[i].v.w);
    if(i>=u32(cfg.x)){s[i].th.x=stats[1340u+j].z;}
   }
  }
 }
 if(nodes[i].wall.w==4.){s[i].th.x=stats[4].z;}
}

