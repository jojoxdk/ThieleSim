// Use the current cone tangent and circumferential tangent for optical thickness.
fn coneBasis(i:u32)->mat3x3f{
 let base=u32(stats[18].x);let root=base+48u*((i-base)/48u);let q=i-root;
 let across=s[root+(q+1u)%48u].p.xyz-s[root+(q+47u)%48u].p.xyz;
 let along=s[min(base+384u+q,i+48u)].p.xyz-s[max(base+q,i-48u)].p.xyz;
 let normal=cross(along,across);
 let nz=normal/max(1e-10,length(normal));let ty=across/max(length(across),1e-9);
 return mat3x3f(cross(ty,nz),ty,nz);
}
fn vertex(i:u32,m:u32,corner:u32)->vec3f{
 let p=s[i].p.xyz;
 if(m==15u||(m==16u&&corner==2u)||(m==17u&&corner!=0u)){
  return p-stats[18].w*coneBasis(i)[2];
 }
 return p;
}

// Smooth only along the circumference. Preserve each sharp shoulder in the
// motor machining profile, even if the motor assembly has tilted or detached.
fn motorNormal(f:vec4u,w:vec3f,face:vec3f)->vec3f{
 let a=smoothRest(f.x);let b=smoothRest(f.y);let c=smoothRest(f.z);
 let mid=(a+b+c)/3.;let p=a*w.x+b*w.y+c*w.z;
 let center=stats[1330u+min(2u,u32(s[f.x].life.w)/20u)].xy;
 let radial=mid.xy-center;let r=max(1.e-7,length(radial));
 if(max(abs(a.z-b.z),abs(a.z-c.z))<.000001||r<1.e-6){return face;}
 // Transform the azimuthal tangent with the current triangle Jacobian.
 // Use the two equal-height samples as the chord of the turned surface.
 var chord=s[f.y].p.xyz-s[f.x].p.xyz;var chordRest=b-a;var root=a;
 if(abs(a.z-b.z)>abs(a.z-c.z)){chord=s[f.z].p.xyz-s[f.x].p.xyz;chordRest=c-a;}
 if(abs(b.z-c.z)<abs(chordRest.z)){chord=s[f.z].p.xyz-s[f.y].p.xyz;chordRest=c-b;root=b;}
 let dir=normalize(vec3f(-(root.y+.5*chordRest.y-center.y),root.x+.5*chordRest.x-center.x,0.));
 let r0=normalize(vec3f(root.xy+.5*chordRest.xy-center,0.));
 let rp=normalize(vec3f(p.xy-center,0.));
 let theta=dot(dir,rp);
 let slope=abs(dot(face,normalize(chord+vec3f(1.e-10))));
 let tangent=chord*sign(dot(dir,chordRest))/max(1.e-9,length(chord));
 let sa=length(b.xy-center)-length(a.xy-center);
 let sc=length(c.xy-center)-length(a.xy-center);
 let axial=max(abs(b.z-a.z),abs(c.z-a.z));
 let amp=axial/max(.0000001,length(vec2f(max(abs(sa),abs(sc)),axial)));
 let orient=sign(dot(cross(b-a,c-a),r0));
 return normalize(face+tangent*theta*orient*amp);
}
// In the motor inspection, leave the positive-X half of the winding in front
// so the wire, carrier and gap can be compared in the same view.
fn sectionClip(sec:u32,m:u32,p:vec3f)->bool{
 return invisible(sec,m,dot(cam.cut,vec4f(p,1.))>0.);
}

@group(0) @binding(9) var fibers:texture_3d<f32>;
@group(0) @binding(10) var weaveSampler:sampler;
fn flammable(m:u32)->bool{return m==54u||m==30u||m==5u||m==6u||m==7u||m==12u||m==4u||m==2u||m==10u;}
fn pulp(p:vec3f)->vec4f{
 let a=textureSampleLevel(fibers,weaveSampler,p*13.,0.);
 let b=textureSampleLevel(fibers,weaveSampler,p*vec3f(17.,94.,52.)+a.xyz*.006,0.);
 let c=textureSampleLevel(fibers,weaveSampler,p*vec3f(116.,28.,84.),0.);
 return .43*a+.33*b+.24*c;
}
fn ashFront(burn:f32,uv:vec3f)->f32{
 return burn-.826+(pulp(uv).x-.5)*.37;
}
// Follow a ray across the porous sheet thickness. The front layer can
// erode before the back fibers do. Coordinates stay bound to the rest mesh.
fn porousEdge(f:vec4u,bc:vec2f,ray:vec3f)->f32{
 if(!flammable(f.w)){return -1.;}
 let w=vec3f(1.-bc.x-bc.y,bc);
 let burn=vec3f(s[f.x].th.z,s[f.y].th.z,s[f.z].th.z);
 let level=dot(burn,w);
 if(level<.63){return -1.;}
 let uv=smoothRest(f.x)*w.x+smoothRest(f.y)*w.y+smoothRest(f.z)*w.z;
 if(ashFront(level,uv)<=0.){return -1.;}
 if(level>=.999){return 1.;}
 let a=s[f.x].p.xyz;let b=s[f.y].p.xyz-a;let c=s[f.z].p.xyz-a;
 let ng=cross(b,c);
 let n=ng/max(length(ng),1e-10);
 let tx=cross(c,n)/max(length(ng),1e-10);let ty=cross(n,b)/max(length(ng),1e-10);
 let thick=select(.00028,.00048,f.w==12u);
 let delta=ray*thick/max(.18,abs(dot(n,ray)));
 let v=vec2f(dot(delta,tx),dot(delta,ty));
 let du=(smoothRest(f.y)-smoothRest(f.x))*v.x+(smoothRest(f.z)-smoothRest(f.x))*v.y;
 for(var k=1;k<=5;k++){
  let z=f32(k)*.2;
  let t=bc+z*v;
  let b3=vec3f(1.-t.x-t.y,t);
  if(min(b3.x,min(b3.y,b3.z))<-.035){break;}
  if(ashFront(dot(b3,burn)-.028*z,uv+du*z+n*thick*z)<0.){return z*.8;}
 }
 return 1.;
}
fn missing(f:vec4u,links:vec4u)->bool{
 if(links.w>=100000u&&f.w!=13u){
  let n=468000u+(links.w%100000u)-1u;
  let a=bitcast<vec4u>(stats[n]);let b=bitcast<vec4u>(stats[n+1u]);
  let torn=(cuts[a.x]|cuts[a.y]|cuts[a.z]|cuts[b.x]|cuts[b.y]|cuts[b.z]|cuts[a.w]|cuts[b.w])!=0u;
  if(torn==(links.w>=200000u)){return true;}
 }
 if(f.w==31u){
  let sides=bitcast<vec4u>(stats[380000u+links.w]);
  let a=(cuts[sides.x]|cuts[sides.y])!=0u;
  let b=(cuts[sides.z]|cuts[sides.w])!=0u;
  if(a==b){return true;}
 }
 let mask=cuts[links.x]|cuts[links.y]|cuts[links.z];
 return (mask&1u)!=0u||(!flammable(f.w)&&mask!=0u);
}


// Low bits describe the cone appearance. Bit 2 enables the two actual
// surround skins. These flags belong to the display camera only.
fn glassFace(m:u32)->bool{
 let flags=u32(cam.flags.x);
 let cone=(flags&3u)==2u&&(m==5u||(m>=15u&&m<=17u));
 let roll=(flags&4u)!=0u&&(m==2u||m==10u||m==11u);
 return cone||roll||((flags&8u)!=0u&&(m==4u||m==5u||m==2u||m==10u||m==11u));
}
