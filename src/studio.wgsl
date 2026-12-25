@group(1) @binding(0) var<uniform> lens:Lens;
@group(1) @binding(1) var surfaces:texture_2d<f32>;
@group(1) @binding(2) var shadeMap:texture_depth_2d;
@group(1) @binding(3) var shadeSampler:sampler_comparison;

@group(1) @binding(8) var fillMap:texture_depth_2d;
@group(1) @binding(9) var<uniform> fillLens:Lens;
// Orthographic soft-box shadow. Receiver-plane bias protects grazing surfaces.
fn panelShadow(map:texture_depth_2d,lightView:Lens,p:vec3f,n:vec3f,angle:f32)->f32{
 let l=lightView.lampZ.xyz;
 let ndl=dot(n,l);
 if(ndl<.001){return 0.;}
 let t=lightClip(p+n*.000062,lightView);
 let uv=.5+vec2f(.5,-.5)*t.xy;
 if(max(abs(t.x),abs(t.y))>.994||t.z<0.||t.z>1.){return 1.;}
 let slope=vec2f(dot(n,lightView.lampX.xyz),-dot(n,lightView.lampY.xyz))/max(ndl,.16)*2.*lightView.lampZ.w/lightView.lampX.w;
 let d=t.z-.000094;
 let size=vec2f(textureDimensions(map));
 // Estimate blocker distance with a compact cross and a few broad samples.
 var blocker=0.;var count=0.;
 var dr=vec2f(cos(angle),sin(angle));
 for(var i=0;i<8;i++){
  let off=dr*array<f32,8>(0.,.0007,.0015,.0025,.0055,.009,.017,.025)[i];
  let z=textureLoad(map,vec2i(clamp((uv+off)*size,vec2f(0),size-1.)),0);
  let dz=d+dot(slope,off)-z;
  if(dz>.0007){blocker+=dz;count+=1.;}
  dr=vec2f(-.73737*dr.x-.67549*dr.y,.67549*dr.x-.73737*dr.y);
 }
 let r=clamp(.00045+.285*blocker/max(1.,count),.0005,.060);
 var light=0.;
 for(var k=0;k<12;k++){
  let off=dr*vec2f(1.,.62)*(r*sqrt((f32(k)+.5)/12.));
  light+=textureSampleCompareLevel(map,shadeSampler,uv+off,d+dot(slope,off));
  dr=vec2f(-.73737*dr.x-.67549*dr.y,.67549*dr.x-.73737*dr.y);
 }
 return mix(light/12.,1.,smoothstep(.88,.99,max(abs(t.x),abs(t.y))));
}
fn directShadow(p:vec3f,n:vec3f,angle:f32)->vec2f{
 if(lens.lampOrigin.w>0.||cam.cabinet.w<0.){return vec2f(1.);}
 return vec2f(panelShadow(shadeMap,lens,p,n,angle),panelShadow(fillMap,fillLens,p,n,angle+1.57));
}
fn viewOffset(pixel:vec2f)->vec3f{
 let uv=(pixel-.5*vec2f(cam.eye.w,cam.right.w))/cam.right.w;
 return abs(cam.fwd.w)*(cam.right.xyz*uv.x-cam.up.xyz*uv.y);
}
fn eyeAt(pixel:vec2f)->vec3f{
 return cam.eye.xyz+select(vec3f(0.),viewOffset(pixel),cam.fwd.w<0.);
}
fn viewRay(pixel:vec2f)->vec3f{
 return cam.fwd.xyz+select(viewOffset(pixel),vec3f(0.),cam.fwd.w<0.);
}
fn fieldHeight(z:f32)->f32{return select(cam.fwd.w*z,-cam.fwd.w,cam.fwd.w<0.);}
// Obscurance from the current frame's surface depths, in physical units.
fn contactAO(p:vec3f,n:vec3f,z:f32,xy:vec2i,angle:f32)->f32{
 let pixelSize=fieldHeight(z)/cam.right.w;
 let maxRad=clamp(.012/pixelSize,5.,72.);
 var total=0.;
 var dir=vec2f(cos(angle),sin(angle));
 for(var k=0;k<14;k++){
  let f=(f32(k)+.75)/14.;
  let off=round(dir*(1.2+f*f*maxRad));
  let tc=xy+vec2i(off);
  dir=vec2f(-.73737*dir.x-.67549*dir.y,.67549*dir.x-.73737*dir.y);
  if(any(tc<vec2i(0))||any(tc>=vec2i(i32(cam.eye.w),i32(cam.right.w)))){continue;}
  let z1=textureLoad(surfaces,tc,0).w;
  if(z1<=0.){continue;}
  let px=vec2f(tc)+.5+lens.jitter.xy;
  let delta=eyeAt(px)+z1*viewRay(px)-p;
  let l=length(delta);
  total+=max(0.,dot(delta,n)/max(l,1e-7)-.07)*(1.-smoothstep(.002,.016,l));
 }
 return clamp(1.-total*.121,.23,1.);
}
fn softbox(r:vec3f,dir:vec3f,size:vec2f,spread:f32)->f32{
 let axis=normalize(cross(dir,vec3f(0,1,0)));
 let top=cross(axis,dir);
 let cosine=dot(r,dir);
 let pos=abs(vec2f(dot(r,axis),dot(r,top))/max(.1,cosine));
 let mask=1.-smoothstep(size-spread,size+spread,pos);
 let power=size/(size+.46*spread);
 return mask.x*mask.y*power.x*power.y*smoothstep(.05,.55,cosine);
}
fn lightRig(n:vec3f,v:vec3f,mat:Finish,vis:vec2f,ao:f32)->vec3f{
 if(cam.cabinet.w<0.){return mat.base+mat.emission;}
 let l=lens.lampZ.xyz;
 let r=reflect(-v,n);
 let nv=clamp(dot(n,v),.001,1.);
 let albedo=mat.base;
 let rough=clamp(mat.rough,.14,1.);
 let metal=mat.metal;
 let F=mix(vec3f(.038),albedo,metal);
 let rim=pow(1.-nv,5.);
 let specTint=F+(max(vec3f(1.-rough),F)-F)*rim;
 let spread=.016+rough*rough*1.3;
 let fill=fillLens.lampZ.xyz;
 let strip=normalize(vec3f(.62,.78,-.34));
 let key=lightColor();
 let cool=array<vec3f,3>(vec3f(.62,.78,1.),vec3f(.61,.71,.88),vec3f(1.,.47,.22))[min(2u,u32(cam.cabinet.w))];
 let diffuse=mat.base*(1.-metal);
 let sky=mix(vec3f(.054,.049,.044),vec3f(.156,.18,.215),n.y*.5+.5);
 let lambert=sky+cool*.69*vis.y*max(0.,dot(n,fill))+vec3f(.68,.78,1.)*.52*max(0.,dot(n,strip));
 let ambient=diffuse*lambert*ao;
 let keyDiff=key*1.38*diffuse*max(0.,dot(n,l))*vis.x;
 let card=softbox(r,l,vec2f(.48,.31),spread);
 let glint=softbox(r,strip,vec2f(.68,.065),spread);
 let bounce=softbox(r,fill,vec2f(.116,.78),spread);
 let ceiling=softbox(r,normalize(vec3f(-.1,.96,-.18)),vec2f(.96,.085),spread);
 let specAmbient=mix(vec3f(.026,.023,.025),vec3f(.145,.174,.21),smoothstep(-.35,.7,r.y))*(1.-rough*.52);
 let radiance=specAmbient+key*card*6.3*vis.x+cool*(glint*5.8+bounce*3.4*vis.y+ceiling*3.85);
 return (ambient+keyDiff+specTint*radiance*mix(ao,1.,.22))*lens.settings.x+mat.emission;
}
fn floorLight(p:vec3f,d:vec3f,pix:vec2f,a:f32)->vec3f{
 let st=p.xz;
 let dist=length(st*vec2f(1.7,2.8));
 let focus=exp(-dist*dist*2.);
 let shade=directShadow(p,vec3f(0,1,0),a);
 let soft=.014+.021*focus;
 let diffuse=(vec3f(.78,.87,1.)*soft+shade.y*vec3f(.74,.85,1.)*(.016+.025*focus)+shade.x*mix(vec3f(1.),lightColor(),.47)*(.028+.036*focus))*select(1.,.35,cam.cabinet.w==2.);
 let brushed=noise(vec3f(st*vec2f(320.,680.),0.))-.5;
 // Keep texture and local tilt fixed in floor space as the camera orbits.
 if(stats[1324].w<1.5){
  let wood=stats[1324].w>.5;
  let row=floor(st.y/.117);let start=hash(vec3f(row,7.,2.));
  let tile=select(st/.61,vec2f(st.x/.89+start,st.y/.117),wood);
  let panel=hash(vec3f(floor(tile),4.));
  let uv=fract(tile);
  let edge=min(uv,1.-uv)*select(vec2f(.61),vec2f(.89,.117),wood);
  let seam=smoothstep(.00025,.00135,min(edge.x,edge.y));
  let warp=noise(vec3f(st*vec2f(4.,13.),panel*9.));
  let fleck=noise(vec3f(st*510.,10.));
  var color=vec3f(.78,.87,.93)*(.61+.39*warp+.19*panel+.21*brushed+.22*fleck);
  var tilt=vec2f(warp-.5,panel-.5)*.047;
  if(wood){
   let grain=st.y*650.+5.*warp+1.1*noise(vec3f(st*32.,2.));
   let fiber=noise(vec3f(st.x*8.,grain,panel));
   color=vec3f(2.1,1.04,.46)*(.44+.37*panel+.21*warp+.30*fiber+.11*sin(grain)+.14*brushed);
   tilt.y+=.029*(uv.y-.5)+.014*(fiber-.5);
  }
  tilt+=.018*vec2f(fleck-.5,brushed)+.065*(1.-seam)*sign(uv-.5);
  let refl=reflect(d,normalize(vec3f(tilt.x,1.,tilt.y)));
  let gloss=pow(max(0.,dot(refl,normalize(keyAxis()))),select(35.,79.,wood));
  let highlight=shade.x*lightColor()*gloss*.25;
  let finish=(diffuse*color+highlight)*(.24+.76*seam);
  return mix(finish,cyclorama(d),smoothstep(.82,3.1,length(st)));
 }
 let falloff=smoothstep(.26,1.14,length(st));
 return mix(diffuse*(1.+.05*brushed),cyclorama(d),falloff);
}
// Measurement mic. Its grille centre is the acoustic sample point.
// Intersect a short cylinder and both ends against the scene depth.
fn microphone(o:vec3f,d:vec3f)->vec4f{
 let axis=stats[1389].xyz;
 let v=o-stats[1388].xyz;
 let z=dot(v,axis);let dz=dot(d,axis);
 let p=v-axis*z;let ray=d-axis*dz;
 let radius=.0026;let body=.027;
 let a=dot(ray,ray);let b=dot(ray,p);
 let disc=b*b-a*(dot(p,p)-radius*radius);
 if(disc<0.){return vec4f(0.);}
 let side=(-b-sqrt(disc))/max(a,1.e-10);
 let end=(select(body,0.,dz>0.)-z)/select(dz,1.e-9,abs(dz)<1.e-9);
 let t=max(side,end);
 let h=z+t*dz;
 let r=p+ray*t;
 if(t<=0.||t>=depth||h<-.000001||h>body+.000001||dot(r,r)>radius*radius*1.001){return vec4f(0.);}
 let normal=select(r/radius,axis*sign(-dz),end>side);
 let shell=vec3f(.15,.18,.2);
 var color=select(shell,vec3f(.016,.023,.027),h<.006||h>.021);
 if(h<.006){
  let mesh=sin(h*14800.)*sin((r.x+r.y+r.z)*15100.);
  color+=vec3f(.09)*smoothstep(-.1,.6,mesh);
 }
 if(abs(h-.0065)<.0007||abs(h-.022)<.0005||h>body-.0003){color=vec3f(1.,.41,.049);}
 let l=normalize(vec3f(-.6,.94,.5));
 let tint=color*(.44+max(dot(normal,l),0.))+vec3f(.45)*pow(max(0.,dot(normal,normalize(l-d))),22.);
 return vec4f(tint,t);
}
// Refract through an internal ribbon volume in the marble's material frame.
fn artGlass(p:vec3f,d:vec3f,local:vec3f,n:vec3f,angle:f32,toLocal:mat3x3f)->vec3f{
 let q=local/.008;
 let wave=vec3f(noise(q*7.),noise(q*9.+8.),noise(q*11.+2.))-.5;
 let normal=normalize(n+wave*.023);
 let ray=refract(d,normal,1./1.51);
 let dir=toLocal*ray;
 let span=max(.01,-2.*dot(q,dir));
 var c=vec3f(0.);var trans=1.;
 for(var i=0;i<36;i++){
  let x=q+dir*span*((f32(i)+.5)/36.);
  let a=3.5*x.z+.15*sin(6.*x.z);
  let uv=mat2x2f(cos(a),sin(a),-sin(a),cos(a))*x.xy;
  let width=.74*sqrt(max(.0,1.-x.z*x.z));
  let f=uv.y-.14*sin(5.*uv.x)-.16*uv.x;
  let opacity=(1.-smoothstep(.045,.11,abs(f)))*(1.-smoothstep(.84,1.,length(uv)/max(.01,width)));
  let ribbon=mix(vec3f(.006,.072,.85),vec3f(.004,.82,.28),smoothstep(-.28,.24,uv.x));
  let light=.5+.42*cos(9.*uv.x+2.*x.z);
  c+=trans*opacity*(ribbon*light+vec3f(.015,.33,.42)*pow(abs(sin(14.*uv.x)),12.));
  trans*=1.-.79*opacity;
 }
 let fresnel=.041+.959*pow(1.-clamp(-dot(d,normal),0.,1.),5.);
 let reflected=reflect(d,normal);
 let glint=pow(max(0.,dot(reflected,normalize(keyAxis()))),290.);
 let exitRay=refract(ray,-normalize(n+ray*span),1.51);
 c+=trans*env(exitRay)*vec3f(.54,.91,.87);
 return mix(c,env(reflected)*2.,fresnel)+directShadow(p,n,angle).x*glint*vec3f(4.8,4.4,3.6);
}
fn opaquePixel(xy:vec2i,pixel:vec2f,entry:vec4f)->vec3f{
 let ray=viewRay(pixel);let d=normalize(ray);let o=eyeAt(pixel);
 let phase=fract(52.982*f32(fract(dot(vec2f(xy),vec2f(.06711056,.00583715)))));
 let angle=6.283185*fract(phase+lens.settings.y*.61803398);
 var t=select(100.,length(ray)*entry.w,entry.z>0.);
 var ground=false;
 if((cam.flags.y==8.)&&d.y<-.0001){
  let y=(-stats[1325].y-o.y)/d.y;
  if(y>0.&&y<t){t=y;ground=true;}
 }
 let sphere=o-stats[16].xyz;
 let b=dot(sphere,d);let det=b*b-dot(sphere,sphere)+cam.flags.w*cam.flags.w;
 var probe=false;
 if(cam.flags.w>0.&&det>0.){
  let ball=-b-sqrt(det);
  if(ball>.0001&&ball<t){t=ball;probe=true;}
 }
 depth=t;label=127.;closestNode=0u;frontNormal=vec3f(0,1,0);
 let p=o+d*t;
 if(probe){
  frontNormal=normalize(p-stats[16].xyz);
  let ball=Finish(vec3f(.72,.125,.017),frontNormal,.56,.22,vec3f(0.));
  return lightRig(frontNormal,-d,ball,directShadow(p,frontNormal,angle),1.);
 }
 if(ground){
  label=99.;
  return floorLight(p,d,pixel,angle);
 }
 if(entry.z<=0.){return cyclorama(d);}
 if(entry.z>2000000.){
  label=112.;
  let id=u32(entry.z)-2000001u;
  var norm=normalize(vec3f(entry.xy,sqrt(max(0.,1.-dot(entry.xy,entry.xy)))));
  var base=vec3f(.59,.012,.018);var metal=0.;var rough=.55;var temp=20.;
  if(id<u32(stats[181].x)){
   let face=stats[752192u+2u*id];let mat=u32(face.w);
   let weights=vec3f(1.-entry.x-entry.y,entry.xy);
   let a=stats[650000u+2u*u32(face.x)].xyz;
   let b=stats[650000u+2u*u32(face.y)].xyz;
   let c=stats[650000u+2u*u32(face.z)].xyz;
   norm=normalize(cross(b-a,c-a));var n=vec3f(0.);var rest=vec3f(0.);temp=0.;
   for(var j=0u;j<3u;j++){
    let i=u32(face[j]);let pt=stats[650000u+2u*i];
    rest+=weights[j]*stats[692096u+i].xyz;temp+=weights[j]*pt.w;
    let group=u32(stats[780000u+id][j]);
     let local=stats[820000u+group].xyz;
     n+=weights[j]*local;
    }
    if(dot(n,n)>.01){norm=normalize(n);}
    if(mat==6u){
    frontNormal=select(norm,-norm,dot(norm,d)>0.);
    if(length(rest)>.007){
     let tangent=normalize(b-a);
     let up=normalize(cross(b-a,c-a));
     let ra=stats[692096u+u32(face.x)].xyz;
     let rb=stats[692096u+u32(face.y)].xyz;
     let rc=stats[692096u+u32(face.z)].xyz;
     let x=normalize(rb-ra);let z=normalize(cross(rb-ra,rc-ra));
     let frame=mat3x3f(x,cross(z,x),z)*transpose(mat3x3f(tangent,cross(up,tangent),up));
     return artGlass(p,d,rest,frontNormal,angle,frame);
    }
    let rim=pow(1.-abs(dot(frontNormal,d)),3.);
    return mix(vec3f(.024,.25,.31),env(reflect(d,frontNormal)),.26+.7*rim);
   }
   let grain=noise(rest*3600.);
   base=vec3f(.89,.83,.69)*(.78+.27*grain);
   if(mat==0u){
    let pore=noise(rest*5900.);
    let grain2=noise(rest*1230.);
    base=vec3f(.82,.735,.59)*(.74+.18*grain2+.15*grain-.28*smoothstep(.76,.93,pore));
    norm=normalize(norm+.073*(vec3f(grain,grain2,pore)-.5));
    rough=.56+.18*grain;
   }
   if(mat==1u){base=vec3f(.54,.39,.23)*(.65+.28*sin(rest.z*9700.)+.35*grain);}
   if(mat==2u){base=vec3f(.13,.037,.018);}
   if(mat>=4u){
    metal=.85;rough=.31+.15*grain;
    let mill=noise(rest*vec3f(66.,1580.,103.));
    let patina=noise(rest*45.);
    base=select(vec3f(.35,.36,.39),vec3f(.32,.37,.41),mat==5u)*(.76+.18*mill+.21*patina);
    if(mat==5u){
     let wear=smoothstep(.174,.18,abs(rest.x))+smoothstep(.138,.144,abs(rest.y));
     rough=.48+.13*patina+.05*grain-.07*wear;
     base+=vec3f(.105)*wear;
     norm=normalize(norm+.022*(vec3f(mill,grain,patina)-.5));
    }
    base=mix(base,vec3f(.18,.092,.049),smoothstep(125.,350.,temp));
   }
  }else{
   let seg=id-u32(stats[181].x);
   let wool=seg>=u32(stats[181].y);
   let row=select(768192u+seg,772000u+seg-u32(stats[181].y),wool);
   let ends=vec2u(stats[row].xy);
   let a=stats[650000u+2u*ends.x].xyz;let b=stats[650000u+2u*ends.y].xyz;
   let tangent=normalize(b-a);
   let u=normalize(cross(tangent,select(vec3f(0,1,0),vec3f(1,0,0),abs(tangent.y)>.9)));
   let spin=entry.x;
   let lengthwise=entry.y+f32(seg);
   let twist=spin*select(4.,38.,wool)+lengthwise*select(17.,.74,wool);
   let lint=noise(vec3f(spin*71.,lengthwise*6.,3.));
   let ply=cos(twist+.48*lint);
   let curl=cos(3.*twist+lengthwise*22.);
   let fiber=.58+.22*ply+.28*lint+.09*curl;
   norm=normalize(cos(spin)*u+sin(spin)*cross(tangent,u)+.19*sin(twist)*tangent);
   if(wool){
    let radial=normalize(p-mix(a,b,entry.y));
    norm=normalize(radial+(.32*sin(twist)+.11*curl)*cross(tangent,radial)+.07*lint*tangent);
   }
   base=select(vec3f(.48,.009,.012),mix(vec3f(.29,.22,.14),vec3f(.8,.72,.54),smoothstep(.019,.031,length(stats[692096u+ends.x].xyz))),wool)*fiber;
   rough=select(.46,.87,wool);
  }
  frontNormal=select(norm,-norm,dot(norm,d)>0.);
  let surface=Finish(base,frontNormal,metal,rough,vec3f(3.,.45,.05)*smoothstep(490.,1200.,temp));
  return lightRig(frontNormal,-d,surface,directShadow(p,frontNormal,angle),1.);
 }
 if(entry.z>1048576.){
  let particle=s[u32(entry.z)-1048577u];
  label=110.;
  if(particle.life.w== -3.){
   label=111.;frontNormal=-d;
   let heat=smoothstep(480.,1660.,particle.th.x);
   let core=1.-smoothstep(.08,.91,abs(entry.y));
   let brightness=(.19+.81*core)*(1.-.95*entry.x)*heat;
   return vec3f(.23,.034,.006)+brightness*vec3f(11.,.42+5.8*heat*core,.06+1.8*heat*heat*core);
  }
  let n0=normalize(vec3f(entry.xy,sqrt(max(0.,1.-dot(entry.xy,entry.xy)))));
  frontNormal=select(n0,-n0,dot(n0,d)>0.);
  let chip=particle.life.w== -2.;
  let heat=smoothstep(490.,1400.,particle.th.x);
  var tint=select(mix(vec3f(.52,.38,.24),vec3f(.05,.028,.021),smoothstep(180.,410.,particle.th.x)),vec3f(.56,.57,.59),chip);
  if(particle.life.w== -4.){tint=select(vec3f(.56,.32,.13),vec3f(.34,.12,.043),stats[25].z==0.);}
  let source=u32(particle.life.z);
  if(source==12u){tint=mix(vec3f(.61,.23,.045),vec3f(.066,.026,.01),smoothstep(180.,410.,particle.th.x));}
  if(source==2u){tint=select(vec3f(.10,.089,.076),vec3f(.038,.035,.033),cam.history.w==1.);}
  let fiber=Finish(tint*(.35+.65*fract(particle.life.z)),frontNormal,select(0.,.89,chip),select(.93,.21+.14*fract(particle.life.z),chip),heat*vec3f(3.,.64*heat,.08));
  return lightRig(frontNormal,-d,fiber,directShadow(p,frontNormal,angle),1.);
 }
 if(entry.z>65536.){
  let token=u32(entry.z)-1u;
  let face=tri[2u*(token&65535u)];let owner=face[((token>>16u)&3u)-1u];
  let kind=token>>18u;let m=face.w;
  closestNode=owner;label=f32(m);
  var normal=normalize(vec3f(entry.xy,sqrt(max(0.,1.-dot(entry.xy,entry.xy)))));
  if(dot(normal,d)>0.){normal=-normal;}
  frontNormal=normal;
  let pieceState=s[owner];let local=p-pieceState.p.xyz+smoothRest(owner);
  let grain=pulp(local).x;
  let alloy=(m==31u&&stats[25].z==6.)||m==18u||m>=33u||(m==5u&&stats[1328].w==3.);
  var color=select(vec3f(.054,.047,.040),vec3f(.39,.18,.042),m==6u);
  if(m==12u){color=vec3f(.49,.165,.026);}
  if(m==5u&&stats[1328].w==0.){color=vec3f(.035,.042,.047);}
  if(alloy){color=select(vec3f(.063,.072,.087),vec3f(.43,.46,.49),m==5u||kind==1u);}
  else if(kind!=0u){color=mix(color,vec3f(.52,.38,.21),select(.24,.7,kind==2u));}
  let roll=m==2u||m==10u||m==11u;
  if(roll){
   let rubber=cam.history.w>.5;
   let skin=select(vec3f(.027,.028,.032),vec3f(.013,.015,.018),rubber);
   let core=select(vec3f(.092,.081,.066),vec3f(.029,.031,.035),rubber);
   color=select(skin,core,kind==1u);
  }
  if(m==31u){
   color=array<vec3f,8>(vec3f(.38,.164,.062),vec3f(.52,.31,.15),vec3f(.45,.25,.112),vec3f(.69,.46,.23),vec3f(.39,.23,.09),vec3f(.47,.31,.15),vec3f(.67,.69,.72),vec3f(.84,.81,.75))[u32(stats[25].z)];
  }
  if(m==5u&&stats[1328].w==2.){color=vec3f(.4,.67,.54);}
  if(m==5u&&stats[1328].w==0.&&kind==1u){color=vec3f(.23,.235,.24);}
  let burn=smoothstep(.02,.72,pieceState.th.z);
  color=mix(color*(.52+.96*grain),vec3f(.009,.006,.004),burn);
  if(cam.flags.z==1.){return vec3f(.04,1.,.76);}
  if(cam.flags.z==2.){return mix(vec3f(.015,.11,.49),vec3f(1.,.08,.008),clamp(pieceState.p.w*6.,0.,1.));}
  if(cam.flags.z==3.){return mix(vec3f(.017,.033,.10),vec3f(1.,.17,.035),clamp(pieceState.th.x/550.,0.,1.));}
  let finishPiece=Finish(color,normal,select(0.,.72,alloy),select(select(.84,.42,alloy),.48,roll&&cam.history.w>.5),vec3f(1.,.22,.014)*smoothstep(430.,900.,pieceState.th.x));
  return lightRig(normal,-d,finishPiece,directShadow(p,normal,angle),1.);
 }
 let h=Hit(t,u32(entry.z)-1u,entry.xy);
 let f=tri[2u*h.id];let mat=f.w;

 let w=vec3f(1.-entry.x-entry.y,entry.xy);
 label=f32(mat);closestNode=u32(vn[32768u+select(select(f.z,f.y,w.y>w.z),f.x,w.x>=max(w.y,w.z))].w);
 let thermal=s[f.x].th*w.x+s[f.y].th*w.y+s[f.z].th*w.z;
 let life=s[f.x].life*w.x+s[f.y].life*w.y+s[f.z].life*w.z;
 let strain=dot(w,vec3f(s[f.x].p.w,s[f.y].p.w,s[f.z].p.w));
 let lead=s[f.x].life.w%20.==5.||s[f.y].life.w%20.==5.;
 var n=vec3f(0.,1.,0.);
 if(mat==13u){
  let seg=s[f.y].p.xyz-s[f.x].p.xyz;
  let delta=p-s[f.x].p.xyz;
  let line=delta-seg*clamp(dot(delta,seg)/max(1e-12,dot(seg,seg)),0.,1.);
  n=line/max(1e-10,length(line));
 }else{
  let va=vertex(f.x,mat,0u);
  let ng=normalize(cross(vertex(f.y,mat,1u)-va,vertex(f.z,mat,2u)-va));
  let sn=vn[f.x].xyz*w.x+vn[f.y].xyz*w.y+vn[f.z].xyz*w.z;
  n=select(ng,normalize(sn),length(sn)>.15&&mat!=0u&&mat!=8u&&mat!=9u&&mat!=1u&&mat<16u);
 if(mat==0u&&stats[25].z>=8.){
  // Only blend normals on the same side of a crease. Keep port lips sharp.
  var sum=vec3f(0.);
  for(var h=0u;h<3u;h++){
   let corner=vn[f[h]].xyz;
   sum+=w[h]*mix(ng,corner,smoothstep(.94,.989,dot(ng,corner)));
  }
  n=normalize(sum);
 }
 if((mat==37u||mat==39u||mat==40u||mat==54u||(mat>=42u&&mat<=45u))&&length(sn)>.12){n=normalize(sn);}
 if(mat==8u||mat==9u){n=motorNormal(f,w,ng);}
 if(mat>=33u&&mat<=36u&&length(sn)>.12){
  // Shade the small edge radius of a machined flange. The broad front
  // and the cylindrical wall remain independent smoothing domains.
  let node=u32(vn[32768u+f.x].w);
  let unit=stats[1330u+min(2u,u32(s[node].life.w)/20u)];
  let root=u32(unit.w);let sector=(node-root)%48u;
  let i=root+sector;
  let radial=normalize(s[i].p.xyz-s[i+48u].p.xyz+vec3f(1e-10));
  let axial=normalize(s[i].p.xyz-s[i+144u].p.xyz+vec3f(1e-10));
  let rest=smoothRest(f.x)*w.x+smoothRest(f.y)*w.y+smoothRest(f.z)*w.z;
  let radius=length(rest.xy-unit.xy)/unit.z;
  let height=rest.z/unit.z;
  let side=mat==35u;
  let rimDistance=select(1.-radius,min(height,.052-height),side);
  let bevel=1.-smoothstep(0.,.009,max(0.,rimDistance));
  let outwards=select(select(axial,-axial,mat==34u),radial,side);
  let other=select(radial,select(-axial,axial,height>.026),side);
  let flat=normalize(sn)*sign(dot(sn,outwards));
  n=select(normalize(flat+other*bevel),normalize(sn),mat==36u);
 }
 if((mat==18u||mat==46u||mat==49u||(mat>=50u&&mat<=53u))&&length(sn)>.12){
  let soft=normalize(sn)*sign(dot(sn,ng));
  n=normalize(mix(ng,soft,smoothstep(.25,.86,dot(ng,soft))*.88));
 }
 }
 if(dot(n,d)>0.){n=-n;}
 frontNormal=n;
 let uv=smoothRest(f.x)*w.x+smoothRest(f.y)*w.y+smoothRest(f.z)*w.z;
 // Subtract the measured cabinet pose before displaying panel displacement.
 if(cam.gauge.x>0.&&(mat==0u||mat==37u||mat==38u||mat==31u||(mat>=42u&&mat<=48u))){
  let pw=vec4f(p,1.);
  let local=vec3f(dot(cam.localX,pw),dot(cam.localY,pw),dot(cam.localZ,pw));
  let x=clamp(length(local-uv)/cam.gauge.x,0.,1.);
  let cold=mix(vec3f(.012,.030,.076),vec3f(.018,.72,.77),smoothstep(0.,.45,x));
  let warm=mix(vec3f(.018,.72,.77),vec3f(1.55,.63,.04),smoothstep(.45,.78,x));
  let ink=mix(select(cold,warm,x>.45),vec3f(1.9,.045,.016),smoothstep(.78,1.,x));
  return ink*(.58+.42*abs(dot(n,d)));
 }
 if(cam.flags.z==1.&&min(w.x,min(w.y,w.z))<.037){return vec3f(.04,1.,.76);}
 if(cam.flags.z==2.){return mix(vec3f(.015,.11,.49),vec3f(1.,.08,.008),clamp(strain*6.,0.,1.));}
 if(cam.flags.z==3.){
  let heat=clamp((thermal.x+select(0.,thermal.w,mat==12u))/550.,0.,1.);
  return mix(mix(vec3f(.017,.033,.10),vec3f(.88,.035,.008),smoothstep(0.,.52,heat)),vec3f(1.,.95,.26),smoothstep(.45,1.,heat));
 }
 let matl=finish(h,mat,p,uv,n,thermal,life,strain,lead);
 let shading=select(matl.normal,faceForward(matl.normal,d,matl.normal),stats[25].w==2.);
 if(stats[25].w==2.&&mat>=39u&&mat<=42u){n=shading;}
 let visibility=directShadow(p,n,angle);
 var ao=1.;
 if(lens.lampOrigin.w==0.&&cam.cabinet.w>=0.){ao=contactAO(p,n,entry.w,xy,angle);}
 return lightRig(shading,-d,matl,visibility,ao);
}
// Refract the opaque visibility layer once through the current moving skin.
@group(1) @binding(4) var behind:texture_2d<f32>;
fn studioPixel(xy:vec2i,pixel:vec2f)->vec3f{
 let entry=textureLoad(surfaces,xy,0);
 if(entry.z>65536.||entry.z<=0.||cam.flags.z!=0.||(cam.flags.x<2.||cam.flags.x==3.)){return opaquePixel(xy,pixel,entry);}
 let f=tri[2u*(u32(entry.z)-1u)];
 if(!glassFace(f.w)){return opaquePixel(xy,pixel,entry);}
 let w=vec3f(1.-entry.x-entry.y,entry.xy);
 let a=vertex(f.x,f.w,0u);
 let ng=normalize(cross(vertex(f.y,f.w,1u)-a,vertex(f.z,f.w,2u)-a));
 let smoothed=vn[f.x].xyz*w.x+vn[f.y].xyz*w.y+vn[f.z].xyz*w.z;
 var n=select(ng,normalize(smoothed),length(smoothed)>.15&&f.w<16u);
 let eyeDir=viewRay(pixel);let d=normalize(eyeDir);
 if(dot(n,d)>0.){n=-n;}
 let roll=f.w==2u||f.w==10u||f.w==11u;
 let flags=u32(cam.flags.x);
 let membrane=(flags&8u)!=0u&&select((flags&3u)!=2u,(flags&4u)==0u,roll);
 let uv=smoothRest(f.x)*w.x+smoothRest(f.y)*w.y+smoothRest(f.z)*w.z;
 let r=length(uv.xy-stats[1330].xy);let lip=stats[18].z;
 var rib=0.;
 if(membrane){
  // Pressed PET rolls off a narrow raised crest on each swept flute.
  // Carry the die pattern with the strained material through rotation.
  let pos=uv.xy/max(r,1e-6);
  let v=r/lip;
  let fade=smoothstep(.345,.48,v)*(1.-smoothstep(.98,1.19,v));
  let angle=atan2(pos.y,pos.x)+.86*log(max(.25,v));
  let phase=fract(angle*5.729578)-.5;
  rib=exp(-phase*phase*115.)*fade;
  let x=smoothRest(f.x);
  let y=smoothRest(f.y)-x;let z=smoothRest(f.z)-x;
  let slope=panelRotation(f.xyz,y,normalize(cross(y,z)))*vec3f(.86*pos+vec2f(-pos.y,pos.x),0.);
  n=normalize(n+rib*phase*5.6*slope);
 }
 let ct=clamp(-dot(n,d),0.,1.);
 let gauge=select(stats[18].w*select(1.,1.7,roll),select(.000022,.000018,roll),membrane);
 let bend=(refract(d,n,1./1.52)-d)*gauge/max(.22,ct);
 let offset=vec2f(dot(bend,cam.right.xyz),-dot(bend,cam.up.xyz))*cam.right.w/fieldHeight(entry.w);
 let coord=clamp(xy+vec2i(round(offset)),vec2i(0),vec2i(i32(cam.eye.w)-1,i32(cam.right.w)-1));
 let back=textureLoad(behind,coord,0);
 var through=opaquePixel(coord,pixel+vec2f(coord-xy),back);
 if(depth<entry.w*length(eyeDir)&&label==127.){return through;}
 // The outer atmosphere pass stops at the glass. Integrate the gas
 // behind it up to the refracted opaque sample before absorption.
 let skin=entry.w*length(eyeDir);
 if(stats[1323].w>.5&&cam.flags.y!=3.&&depth>skin){
  let gas=integrateSmoke(eyeAt(pixel)+d*skin,d,depth-skin);
  through=through*gas.w+gas.xyz;
 }
 depth=skin;frontNormal=n;label=f32(f.w);
 closestNode=u32(vn[32768u+select(select(f.z,f.y,w.y>w.z),f.x,w.x>=max(w.y,w.z))].w);
 let edge=select(max(smoothstep(.951*lip,.995*lip,r),1.-smoothstep(stats[18].y,stats[18].y*1.08,r)),pow(1.-ct,2.),roll);
 let fresnel=.043+.957*pow(1.-ct,5.);
 let reflected=reflect(d,n);
 let strip=abs(reflected.x+.53*reflected.y-.18);
 let studio=env(reflected)+vec3f(3.,4.,4.6)*(1.-smoothstep(.015,.04,abs(reflected.y-.59)))+vec3f(7.,8.,9.)*(1.-smoothstep(.018,.053,strip))*smoothstep(-.4,.3,reflected.y);
 if(membrane){
  // Embossed translucent film reflects the light strips over the real motor.
  let tint=vec3f(.88,.925,.97)+.037*cos(vec3f(.2,2.,4.)+19.*ct+7.*r/lip);
  let panel=1.-smoothstep(.025,.24,strip);
  let sky=1.-smoothstep(.015,.14,abs(reflected.y-.59));
  let soft=env(reflected)*.53+vec3f(.88,.935,1.)*(sky+.85*panel);
  let coat=tint*(.038+.006*noise(uv*17000.)+.145*rib)+soft*(.29+.6*fresnel+.46*rib);
  let temp=dot(w,vec3f(s[f.x].th.x,s[f.y].th.x,s[f.z].th.x));
  let melt=dot(w,vec3f(s[f.x].life.y,s[f.y].life.y,s[f.z].life.y));
  let warped=smoothstep(115.,254.,temp);
  let clear=coat+through*(1.-fresnel)*.83;
  return mix(clear,vec3f(.66,.56,.39)*(.38+soft*.63),.33*warped+.55*melt);
 }
 let absorption=exp(-vec3f(225.,17.,102.)*(gauge/max(.16,ct)+.011*edge));
 return mix(through*absorption,studio,fresnel)+edge*vec3f(.021,.39,.19);
}
@compute @workgroup_size(8,8)
fn studio(@builtin(global_invocation_id) gid:vec3u){
 let res=vec2u(u32(cam.eye.w),u32(cam.right.w));if(any(gid.xy>=res)){return;}
 let i=gid.x+gid.y*res.x;
 seed=i*34673u+u32(lens.settings.y)*112139u+113u;
 let pix=vec2f(gid.xy)+.5+lens.jitter.xy;
 let d=normalize(viewRay(pix));
 var c=studioPixel(vec2i(gid.xy),pix);
 if(stats[1388].w>.5){
  let mic=microphone(eyeAt(pix),d);
  if(mic.w>0.){c=mic.xyz;depth=mic.w;label=127.;closestNode=0u;}
 }
 // @atmosphere
 film[2u*i]=vec4f(clamp(c,vec3f(0),vec3f(12)),label+128.*f32(closestNode));
 film[2u*i+1u]=vec4f(frontNormal,depth);
}
