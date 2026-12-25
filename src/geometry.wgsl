struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
struct Cam {eye:vec4f,right:vec4f,up:vec4f,fwd:vec4f,flags:vec4f,extra:vec4f,history:vec4f,cabinet:vec4f,cut:vec4f,localX:vec4f,localY:vec4f,localZ:vec4f,gauge:vec4f}
@group(0) @binding(0) var<uniform> cam:Cam;
@group(0) @binding(1) var<storage,read> s:array<State>;
@group(0) @binding(2) var<storage,read> tri:array<vec4u>;
@group(0) @binding(3) var<storage,read> stats:array<vec4f>;
@group(0) @binding(4) var<storage,read> vn:array<vec4f>;
@group(0) @binding(5) var<storage,read> cuts:array<u32>;
@group(0) @binding(6) var<uniform> lens:Lens;
@group(0) @binding(7) var<storage,read> order:array<u32>;
struct VertexOut {
 @builtin(position) clip:vec4f,
 @location(0) bary:vec2f,
 @location(1) @interpolate(flat) id:u32,
 @location(2) world:vec3f,
 @location(3) @interpolate(flat) mat:u32
}
fn outside()->VertexOut{return VertexOut(vec4f(2.,2.,2.,1.),vec2f(0.),0u,vec3f(0.),0u);}
fn emitVertex(p:vec3f,uv:vec2f,id:u32,m:u32,shadow:bool)->VertexOut{
 var clip=vec4f(0.);
 if(shadow){
  clip=vec4f(lightClip(p,lens),1.);
 }else{
  let rel=p-cam.eye.xyz;
  let z=dot(rel,cam.fwd.xyz);
  let size=vec2f(cam.eye.w,cam.right.w);
  let xy=vec2f(dot(rel,cam.right.xyz),dot(rel,cam.up.xyz))*(2.*size.y/abs(cam.fwd.w))/size;
  let jitter=vec2f(1.,-1.)*2.*lens.jitter.xy/size;
  // Negative aperture stores orthographic field height in metres.
  clip=select(vec4f(xy-jitter*z,.0001,z),vec4f(xy-jitter,1.-z/16.,1.),cam.fwd.w<0.);
 }
 return VertexOut(clip,uv,id,p,m);
}
fn unpack3(base:u32)->vec3f{
 return bitcast<vec3f>(vec3u(order[base],order[base+1u],order[base+2u]));
}
// Two facets per anchored tuft. The roots use fixed material coordinates
// on the exposed triangular return and move with its surviving nodes.
fn breakout(f:vec4u,id:u32,k:u32,shadow:bool)->VertexOut{
 let i=k/6u;let corner=k%6u;
 let seed=(id*991u+i*83u)*2654435761u;
 let a=f32(seed&1023u)/1024.;let b=f32((seed>>10u)&1023u)/1024.;
 let c=f32(seed>>20u)/4096.;
 let x=s[f.x].p.xyz;let u=s[f.y].p.xyz-x;let v=s[f.z].p.xyz-x;
 let origin=x+sqrt(a)*mix(u,v,b);
 let normal=cross(u,v);
 if(length(normal)<1.e-10){return outside();}
 let n=normalize(normal)*select(-1.,1.,c>.5);
 let t=normalize(u);let y=cross(n,t);
 let stock=u32(stats[25].z);
 let scale=min(stats[25].y,min(length(u),length(v)));
 var span=(.07+.29*c*c)*scale;
 var width=scale*(.009+.052*b*b);
 var tip=origin+span*(n*(.4+.56*a)+y*(a-.5)+t*(b-.5));
 if(stock==0u||stock==3u){
  let grain=select(t,y,stats[25].x>.5);
  tip=origin+span*(n*.61+grain*(a-.5)*4.8);
  width*=.63;
 }else if(stock==6u){
  tip=origin+span*(n*.35+t*.79);width*=1.5;
 }else if(stock==7u){width=.061*scale;tip=origin+n*width;}
 // The front and rear skin tear into short overlapping tongues at
 // the exposed core. Work along the edge that lies in a single skin.
 if(i<18u&&stock!=6u){
  let du=vn[32768u+f.y].xyz-vn[32768u+f.x].xyz;
  let dv=vn[32768u+f.z].xyz-vn[32768u+f.x].xyz;
  let outer=abs(dot(du,dv-du))<abs(dot(du-dv,dv));
  let along=select(v-u,u,outer);
  let start=select(x+u,x,outer);
  let inward=select(-u,v-u,outer);
  let pos=(f32(i/2u)+.5)/9.;
  let root=start+along*pos;
  let axis=normalize(cross(along,inward)+vec3f(1e-16))*select(-1.,1.,i%2u==1u);
  let bark=select(.57,1.,stock==0u);
  let cluster=.5+.5*sin(f32(id%127u)*.98+pos*5.2);
  let extent=(.045+.28*cluster+.14*c*c)*bark;
  let tooth=root+axis*scale*extent+along*((b-.5)*.103)+inward*(.09*c-.045);
  let side=root+along*select(-.074,.074,corner==1u||corner==3u);
  let point=select(select(side,root+inward*(.08+.24*b),corner==2u||corner==4u),tooth,corner==0u||corner==5u);
  return emitVertex(point,vec2f(0),id|65536u|524288u,31u,shadow);
 }
 let foot=origin+select(-width,width,corner==1u||corner==3u)*t;
 let ridge=origin+y*width*.74+n*width*.51;
 let point=select(select(foot,ridge,corner==2u||corner==4u),tip,corner==0u||corner==5u);
 return emitVertex(point,vec2f(0),id|65536u|524288u,31u,shadow);
}
fn remnant(v:u32,shadow:bool)->VertexOut{
 let base=65537u+12u*(v/180u);let k=v%180u;
 let packed=order[base];let id=packed&65535u;let f=tri[id*2u];let m=f.w;
 if(m==31u){return breakout(f,id,k,shadow);}
 let i=order[base+11u];let loose=order[base+10u];
 let left=unpack3(base+1u);let right=unpack3(base+4u);let n=unpack3(base+7u);
 let mid=(left+right)*(2./3.);
 let roll=m==2u||m==10u||m==11u;
 let center=s[i].p.xyz+select(vec3f(0.),.5*n,roll);
 let paper=(roll&&cam.history.w==3.)||m==4u||m==6u||m==12u||m==30u||(m==5u&&stats[1328].w==1.);
 let steel=m==18u||m>=33u;
 let thickness=select(select(select(.00025,.00011,m==6u),clamp(stats[1328].z*.021,.00075,.0026),steel),1.,roll);
 // Close the front and back of the corner cell and all four returns.

 let quad=array<u32,6>(0u,1u,2u,0u,2u,3u)[k%6u];
 var p=vec3f(0.);var kind=0u;
 if(k<144u){
  // Traverse a complementary zigzag from edge midpoint to centroid.
  // Adjacent pieces use the same chip boundary until they pull apart.
  let side=k/72u;let segment=(k%72u)/12u;let part=k%12u;
  let next=select(left,right,side!=0u);
  let crack=(loose&(1u<<side))!=0u;
  let endNode=f[(((packed>>16u)-1u)+1u+side)%3u];
  let key=(id*37u+min(i,endNode)*173u)%977u;
  var path=array<vec3f,2>();
  for(var j=0u;j<2u;j++){
   let t=f32(segment+j)/6.;
   let random=f32((key*47u+(segment+j)*347u)%941u)/941.-.5;
   let offset=select(0.,random*.30*t*(1.-t)*4.,paper&&crack);
   path[j]=mix(next,mid,t)+offset*next;
  }
  if(part<6u){
   let point=select(vec3f(0.),path[select(0u,1u,part%3u==2u)],part%3u!=0u);
   p=point+n*thickness*select(.5,-.5,part>=3u);
  }else{
   p=path[select(0u,1u,quad==1u||quad==2u)]+n*thickness*select(.5,-.5,quad>=2u);
   kind=select(0u,1u,crack);
  }
 }else if(k<156u){
  let end=select(left,right,k>=150u);
  p=select(vec3f(0.),end,quad==1u||quad==2u)+n*thickness*select(.5,-.5,quad>=2u);
 }else{
  let strand=(k-156u)/3u;let side=strand/4u;
  if(!paper||(loose&(1u<<side))==0u){return outside();}
  let end=select(left,right,side!=0u);
  let salt=fract(f32((id*73u+i*19u+strand*137u)%991u)*.0177);
  let t=(f32(strand%4u)+.15+.7*salt)*.25;
  let root=mix(end,mid,t)-.12*end;
  let span=min(.00095,length(mid-end)*.40);
  let tangent=(mid-end)/max(length(mid-end),1e-9);
  let normal=normalize(end+vec3f(1e-12));
  let tip=root+span*((.68+salt)*normal+(.58-salt)*normalize(n+vec3f(1e-14))+(.45-salt)*tangent);
  p=select(root+tangent*select(-1.,1.,k%3u==1u)*min(.00013,span*.13),tip,k%3u==2u);
  kind=2u;
 }
 return emitVertex(center+p,vec2f(0.),packed|(kind<<18u),m,shadow);
}
fn propPoint(i:u32)->vec3f{return stats[650000u+2u*i].xyz;}
fn yarnNormal(i:u32)->vec3f{
 let b=vec4u(stats[776101u+i]);
 return propPoint(i)-.25*(propPoint(b.x)+propPoint(b.y)+propPoint(b.z)+propPoint(b.w));
}
fn impactVertex(index:u32,shadow:bool)->VertexOut{
 let count=u32(stats[181].x);
 if(index<12u*count){
  let id=index/12u;
  let corner=array<u32,12>(0,3,5,3,1,4,5,4,2,3,4,5)[index%12u];
  let face=stats[752192u+2u*id];let edge=vec3u(stats[752193u+2u*id].xyz);
  if(face.w==0.&&stats[776100].w>.5){return outside();}
  for(var j=0u;j<3u;j++){if(stats[658192u+edge[j]].y>=1.){return outside();}}
  let uv=array<vec2f,6>(vec2f(0),vec2f(1,0),vec2f(0,1),vec2f(.5,0),vec2f(.5),vec2f(0,.5))[corner];
  let a=corner%3u;let b=(a+1u)%3u;
  var p=propPoint(u32(face[a]));
  if(corner>=3u){
   let ids=vec3u(stats[780000u+id].xyz);
   let na=stats[820000u+ids[a]].xyz;let nb=stats[820000u+ids[b]].xyz;
   let span=propPoint(u32(face[b]))-p;
   // Hermite midpoint. Keep hard steel boundaries straight on both sides.
   var bend=.125*(nb*dot(nb,span)-na*dot(na,span));
   if(face.w==5.||dot(na,nb)<.5){bend=vec3f(0.);}
   p+=.5*span+bend;
  }
  return emitVertex(p,uv,2000000u+id,13u,shadow);
 }
 let v=index-12u*count;let stitches=u32(stats[181].y);
 let wool=v>=stitches*144u;
 let k=select(v,v-stitches*144u,wool);
 if(!wool&&stats[776100].w>.5){return outside();}
 let segment=select(k/144u,k/96u,wool);
 let row=select(768192u,772000u,wool);
 let rec=stats[row+segment];let seam=vec3u(rec.xyz);
 if(stats[658192u+seam.z].y>=1.){return outside();}
 let a=propPoint(seam.x);let b=propPoint(seam.y);
 let j=k%6u;let side=j==1u||j==2u||j==4u;
 let around=u32(j==2u||j==4u||j==5u);
 var tangent=normalize(b-a);
 var center=select(a,b,side);
 var angle=1.04719755*f32(k%36u/6u+around);
 var radius=.00043;
 if(wool){
  angle=.39269908*f32(k%96u/6u+around);
  radius=rec.w;
  // Adjacent spans share their end ring until the load path tears.
  if((side&&segment+1u<u32(stats[776100].y))||(!side&&segment>0u)){
   let other=vec3u(stats[row+select(segment-1u,segment+1u,side)].xyz);
   if(select(other.y==seam.x,other.x==seam.y,side)&&stats[658192u+other.z].y<1.){
    tangent=normalize(select(b-propPoint(other.x),propPoint(other.y)-a,side));
   }
  }
 }else{
  let n=normalize(stats[820000u+u32(stats[776101u+seam.x].x)].xyz);
  let t=.25*f32(k%144u/36u+u32(side));
  // Both legs bite into the hide on either side of the seam.
  let prev=propPoint(u32(stats[768192u+(segment+stitches-2u)%stitches].x));
  let next=propPoint(u32(stats[768192u+(segment+2u)%stitches].x));
  let along=normalize(next-prev);
  let across=normalize(cross(n,along));
  let bite=sign(dot(across,b-a))*.00174*across;
  let leg=select(-.00078,.00078,segment%2u==0u)*along;
  tangent=normalize(b-a+2.*(bite+leg));
  center=mix(a,b,t)+(bite+leg)*(2.*t-1.)+n*(.00058-.00106*pow(abs(2.*t-1.),2.));
 }
 var u=normalize(cross(tangent,select(vec3f(0,1,0),vec3f(1,0,0),abs(tangent.y)>.9)));
 if(wool){
  let root=yarnNormal(select(seam.x,seam.y,side));
  u=normalize(root-tangent*dot(root,tangent));
 }
 let radial=cos(angle)*u*select(1.,.88,wool)+sin(angle)*cross(tangent,u)*select(1.,1.13,wool);
 let id=count+segment+select(0u,stitches,wool);
 return emitVertex(center+radius*radial,vec2f(angle,select(0.,1.,side)),2000000u+id,13u,shadow);
}
fn project(i:u32,shadow:bool)->VertexOut{
 if(i>=100000000u){return impactVertex(i-100000000u,shadow);}
 if(i>=67108864u){
  let offset=i-67108864u;let index=16383u-offset/36u;
  let particle=s[index];if(particle.life.w>=0.){return outside();}
  let part=offset%36u;let segment=part/6u;
  let corner=array<vec2f,6>(vec2f(0,-1),vec2f(1,-1),vec2f(1,1),vec2f(0,-1),vec2f(1,1),vec2f(0,1))[part%6u];
  let seed=fract(particle.life.z);let radius=particle.life.y;let mid=particle.p.xyz;
  if(particle.life.w== -3.){
   if(shadow||segment>0u){return outside();}
   // Camera-facing shutter trail. Never project it ahead of the actual grain.
   let ray=select(normalize(mid-cam.eye.xyz),cam.fwd.xyz,cam.fwd.w<0.);
   let vel=particle.v.xyz;let across=cross(ray,vel);
   let width=max(radius*11.,1.32*abs(cam.fwd.w)*select(dot(mid-cam.eye.xyz,ray),1.,cam.fwd.w<0.)/cam.right.w);
   let side=select(cam.right.xyz,across/max(1.e-8,length(across)),length(across)>.0001);
   let point=mid-vel*corner.x*min(particle.life.x,.00027)
    +side*width*corner.y*(1.-.84*corner.x)+cross(ray,side)*width*(2.*corner.x-1.);
   return emitVertex(point,corner,1048576u+index,13u,false);
  }
  let chip=particle.life.w== -2.;let axis=particle.th.yzw;
  let a=normalize(cross(axis,select(vec3f(1,0,0),vec3f(0,1,0),abs(axis.x)>.8)));
  let b=cross(axis,a);let c=cos(particle.p.w);let d=sin(particle.p.w);
  let along=a*c+b*d;let normal=a*d-b*c;
  // One continuous bent strip with two peeled fibre ends or a folded metal lip.
  let lip=segment>=4u;
  let u0=select((f32(segment)+corner.x)*.25,(f32(segment)-4.+corner.x)*.5,lip);
  let t=select(2.*u0-1.,.16+1.08*u0,lip);
  let twist=t*(seed-.5)*select(2.8,.86,chip);
  let side=axis*cos(twist)+normal*sin(twist);
  let ridge=normal*cos(twist)-axis*sin(twist);
  let flake=.23+.18*seed+.07*sin(t*8.+14.*seed)-.13*t*t;
  let width=select(corner.y*flake,flake*(1.-.2*(1.+corner.y))+.17*u0,lip);
  let bend=select((seed-.42)*t*t+.09*sin(t*4.+seed*9.),(.14+seed*.28)*abs(t),chip);
  let curl=select(0.,u0*(.25+seed*.21),lip);
  let pos=mid+radius*(along*t*select(1.,select(1.45,3.1,stats[25].z==0.),particle.life.w== -4.)+side*width+ridge*(bend+curl));
  // Older takes only distinguished wood, chips and pulp.
  let fallback=select(select(5u,34u,chip),31u,particle.life.w== -4.);
  let material=select(fallback,u32(particle.life.z),particle.life.z>=1.);
  return emitVertex(pos,vec2f(t,width),1048576u+index,material,shadow);
 }
 if(i>=1048576u){return remnant(i-1048576u,shadow);}
 let regular=3u*order[0];
 let wire=i>=regular;
 var idx=i/3u;
 if(wire){idx=order[0]+(i-regular)/48u;}
 let id=order[1u+idx];let f=tri[2u*id];let cut=tri[2u*id+1u];
 if(missing(f,cut)){return outside();}
 let sec=u32(cam.flags.y);
 let m=f.w;
 var p=vec3f(0.);var uv=vec2f(0.);
 if(wire){
  let lead=s[f.x].life.w%20.==5.||s[f.y].life.w%20.==5.;
  if((cut.w!=0u&&cuts[cut.w]!=0u)){return outside();}
  let first=s[f.x];let last=s[f.y];let segment=last.p.xyz-first.p.xyz;
  let length0=length(segment);
  if(length0<1e-9){return outside();}
  let axis=segment/length0;
  let basisX=normalize(cross(axis,select(vec3f(0,0,1),vec3f(0,1,0),abs(axis.z)>.88)));
  let basisY=cross(axis,basisX);
  let radius=stats[1325].w*select(1.,1.6,lead&&(u32(cam.flags.x)&8u)==0u);
  let wedge=(i-regular)%48u;
  let arc=(wedge/6u+array<u32,6>(0u,1u,1u,0u,1u,0u)[wedge%6u])%8u;
  let angle=f32(arc)*.7853981634;
  let t=array<f32,6>(0.,0.,1.,0.,1.,1.)[wedge%6u];
  let radial=cos(angle)*basisX+sin(angle)*basisY;
  let molten=first.life.y>.999||last.life.y>.999;
  if(molten){
   p=first.p.xyz+radius*(radial*1.5+axis*(t-.5)*2.);
   uv=vec2f(0.);
  }else{
   p=first.p.xyz+segment*t+axis*((t-.5)*radius*.27)+radial*radius;
   uv=vec2f(t,0.);
  }
 }else{
  if(m>=15u&&m<=17u&&(u32(cam.flags.x)&3u)!=2u){return outside();}
  if(shadow&&glassFace(m)){return outside();}
  if((m==6u||m==7u)&&min(s[f.x].th.z,min(s[f.y].th.z,s[f.z].th.z))>.97){return outside();}
  let corner=i%3u;
  p=vertex(f[corner],m,corner);
  uv=vec2f(select(0.,1.,corner==1u),select(0.,1.,corner==2u));
 }
 return emitVertex(p,uv,id,m,shadow);
}
@vertex fn opaque_vs(@builtin(vertex_index) i:u32)->VertexOut{
 let v=project(i,false);
 if(v.id<65536u&&glassFace(v.mat)){return outside();}
 return v;
}
@vertex fn main_vs(@builtin(vertex_index) i:u32)->VertexOut{return project(i,false);}
@vertex fn light_vs(@builtin(vertex_index) i:u32)->VertexOut{return project(i,true);}
fn clipped(f:VertexOut,dir:vec3f)->bool{
 if(f.id>=2000000u){return false;}
 let view=u32(cam.flags.y);
 if(((view>=20u&&view<=24u)||view==31u||view==32u)&&f.id<1048576u){
  let part=tri[2u*(f.id&65535u)];
  if(s[part.x].life.w>=20.){return true;}
 }
 if(f.id>=1048576u&&f.mat==13u){return sectionClip(view,34u,f.world);}
 if(f.id>=65536u){return sectionClip(u32(cam.flags.y),f.mat,f.world);}
 return sectionClip(u32(cam.flags.y),f.mat,f.world)||porousEdge(tri[2u*f.id],f.bary,dir)>=1.;
}
@fragment fn vis_fs(f:VertexOut)->@location(0) vec4f{
 let geometric=cross(dpdx(f.world),dpdy(f.world));
 let parallel=cam.fwd.w<0.;
 let depth=select(1./f.clip.w,dot(f.world-cam.eye.xyz,cam.fwd.xyz),parallel);
 if(clipped(f,select(normalize(f.world-cam.eye.xyz),cam.fwd.xyz,parallel))){discard;}
 if(f.id>=1048576u&&f.mat==13u){return vec4f(f.bary,f32(f.id+1u),depth);}
 if(f.id>=65536u){
  var normal=geometric/max(1.e-16,length(geometric));
  if(normal.z<0.){normal=-normal;}
  return vec4f(normal.xy,f32(f.id+1u),depth);
 }
 return vec4f(f.bary,f32(f.id+1u),depth);
}
@fragment fn light_fs(f:VertexOut){
 if(clipped(f,-lens.lampZ.xyz)){discard;}
}
