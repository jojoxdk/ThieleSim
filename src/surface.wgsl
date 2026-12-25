struct Finish { base:vec3f, normal:vec3f, metal:f32, rough:f32, emission:vec3f }
// Build the material rotation per triangle. A cracked-off piece may
// move independently of the rest of the enclosure and camera.
fn panelRotation(face:vec3u,b:vec3f,flat:vec3f)->mat3x3f{
 let u=s[face.y].p.xyz-s[face.x].p.xyz;
 let v=s[face.z].p.xyz-s[face.x].p.xyz;
 let crossNow=cross(u,v);
 if(length(crossNow)<1e-13||length(flat)<.5){
  return mat3x3f(vec3f(1,0,0),vec3f(0,1,0),vec3f(0,0,1));
 }
 let tx=normalize(u);let tz=normalize(crossNow);let bx=normalize(b);
 return mat3x3f(tx,cross(tz,tx),tz)*transpose(mat3x3f(bx,cross(flat,bx),flat));
}
// Read stain and fuel loss across one woven panel instead of showing
// the diagonal used to rasterize it. Never bridge a tear or feed-through.
fn spiderStain(h:Hit,linear:vec2f)->vec2f{
 let k=h.id*2u;
 let f=tri[k];
 let next=tri[k+2u];
 let first=next.w==12u&&next.x==f.y&&next.z==f.z;
 let a=select(k-2u,k,first);
 let left=tri[a];let right=tri[a+2u];
 if(left.w!=12u||right.w!=12u||left.y!=right.x||left.z!=right.z){return linear;}
 let other=select(a,a+2u,first);
 if(missing(tri[other],tri[other+1u])){return linear;}
 let uv=select(vec2f(1.-h.uv.y,h.uv.x+h.uv.y),h.uv,first);
 let t=uv*uv*(3.-2.*uv);
 let i=left.x;let x=left.y;let j=left.z;let y=right.y;
 let u=mix(vec2f(s[i].life.z,s[i].th.z),vec2f(s[x].life.z,s[x].th.z),t.x);
 let v=mix(vec2f(s[j].life.z,s[j].th.z),vec2f(s[y].life.z,s[y].th.z),t.x);
 return mix(u,v,t.y);
}
// Distance to the fine lettering stamped into the metal cheeks.
// Coordinates are local to the sheet so the impression follows a tear.
fn stamp(q:vec2f)->f32{
 let index=i32(floor(q.x+4.));
 let p=vec2f(fract(q.x)-.5,q.y);
 let d=abs(p);
 let left=abs(p.x+.275);
 let bars=abs(d.y-.38);
 var line=1.;
 if(index==0){line=min(left,abs(length(vec2f(max(0.,p.x+.095),p.y))-.38));}
 if(index==1||index==6){line=min(left,min(bars,abs(p.y)+max(0.,p.x-.18)));}
 if(index==2){line=abs(d.x-.37*(p.y+.38));}
 if(index==3){line=d.x;}
 if(index==4){line=min(abs(d.x-.37*(.38-p.y)),abs(p.y+.13)+max(0.,d.x-.19));}
 if(index==5){line=min(left,abs(p.y+.38));}
 if(index==7){line=min(d.x,abs(p.y-.38));}
 return max(line,max(d.x-.275,d.y-.38));
}
fn finish(h:Hit,mat:u32,p:vec3f,uvIn:vec3f,normal:vec3f,thermal:vec4f,life:vec4f,strain:f32,lead:bool)->Finish{
 var uv=uvIn;var n=normal;
 var base=vec3f(.028,.032,.041);var metal=0.;var rough=.65;var emission=vec3f(0.);
 if(h.id==99998u){base=vec3f(.96,.15,.014);metal=.68;rough=.21;}
 if(mat>=50u&&mat<=56u){
  let grain=noise(uv*2800.);
  if(mat==50u){
   let lathe=noise(uv*vec3f(460.,460.,22000.));
   return Finish(vec3f(.34,.36,.39)*(.84+.14*grain+.16*lathe),n,.83,.24+.11*lathe,emission);
  }
  if(mat==56u){
   let knit=sin((uv.x+uv.z+uv.y)*15200.)*sin((uv.x-uv.z-uv.y)*16800.);
   return Finish(vec3f(.022,.026,.033)*(.94+.34*knit+.25*grain),n,.04,.52+.15*knit,emission);
  }
  if(mat==51u){
   let weave=sin(uv.x*4100.)*sin((uv.y+uv.z)*4200.);
   return Finish(vec3f(.23,.24,.26)*(.57+.54*weave),n,.82,.39,emission);
  }
  if(mat==52u){return Finish(vec3f(.91,.53,.146)*(.91+.18*grain),n,.91,.25,emission);}
  if(mat==54u){
   let pores=vec3f(grain,noise(uv*2200.),noise(uv*3500.))-.5;
   return Finish(vec3f(.021,.024,.029)*(.43+1.2*grain)*(1.-.9*thermal.z),normalize(n+.38*pores),0.,.95,emission);
  }
  if(mat==55u){
   let trace=abs(fract(uv.x*620.+.11*floor(uv.z*330.))-.5)<.065;
   return Finish(select(vec3f(.014,.145,.085),vec3f(.77,.44,.09),trace),n,.34,.42,emission);
  }
  return Finish(vec3f(.022,.025,.03)*(.85+.3*grain),n,select(.52,.0,mat==56u),.55,emission);
 }
 let finishID=u32(cam.cabinet.z);
 let dark=finishID==2u;
 if((u32(cam.flags.x)&8u)!=0u){
  let grain=noise(uv*18600.);
  let rr=uv.xy/stats[1330].z;
  if(mat==8u){
   let brushed=noise(uv*vec3f(9400.,24000.,11400.));
   return Finish(vec3f(.69,.71,.72)*(.83+.31*brushed),n,.46,.36,emission);
  }
  if(mat==45u){
   let nap=noise(uv*vec3f(4400.,18000.,7800.))+.5*grain;
   let phase=atan2(rr.y,rr.x);
   let angle=(floor(phase*1.9098593)+.5)*.5235988;
   let distance=length(rr-.736*vec2f(cos(angle),sin(angle)));
   let hole=1.-smoothstep(.077,.094,distance);
   return Finish(vec3f(.91,.89,.85)*(.73+.38*nap)*(.63+.37*hole),normalize(n+.12*vec3f(grain-.5,nap-.75,0.)),0.,.93,emission);
  }
  if(mat==18u||mat==37u||mat==44u||(mat>=33u&&mat<=36u)){
   return Finish(vec3f(.019,.021,.023)*(.87+.24*grain),n,.01,.385+.06*grain,emission);
  }
  if(mat==48u){
   let mark=abs(rr-vec2f(.79,.202));
   let plus=max(mark.x,mark.y)<.038&&min(mark.x,mark.y)<.007;
   let solderMask=select(vec3f(.013,.159,.094),vec3f(.59,.018,.012),rr.y>.225);
   return Finish(select(solderMask,vec3f(.95),plus)*(.86+.25*grain),n,.08,.37,emission);
  }
  if(mat==49u){return Finish(vec3f(.75,.76,.77),n,.81,.25+.1*grain,emission);}
  if(mat==43u){return Finish(vec3f(.85,.58,.21),n,.85,.28,emission);}
 }
 if(stats[25].w==2.){
  let local=uv+vec3f(0.,0.,.10152);
  let side=abs(local.z);
  let shell=select(vec3f(.92,.91,.88),vec3f(.023,.026,.027),dark);
  if(mat==48u&&uv.x<-.10){
   // Socket details in the moulded rear insert are surface relief.
   let q=vec2f(local.z,uv.y+.073);
   let slot=abs(q-vec2f(-.011,.0))-vec2f(.0078,.0056);
   let jack=max(slot.x,slot.y);
   let audio=length(q-vec2f(.012,0.))-.0048;
   let plug=length(vec2f(max(0.,abs(q.x)-.006),q.y+.024))-.0053;
   let port=min(min(jack,audio),plug);
   let pin=length(vec2f(abs(q.x)-.006,q.y+.024));
   let base=select(shell*.48,vec3f(.009,.012,.013),port<0.);
   let metal=abs(port)<.00072||pin<.00135;
   return Finish(select(base,vec3f(.67,.66,.59),metal),n,select(.06,.68,metal),.35,emission);
  }
  if(mat==46u&&uv.x<-.086){return Finish(shell*.79,n,.23,.38,emission);}
  if((mat==4u||mat==5u)&&(u32(cam.flags.x)&3u)==3u){
   let line=exp(-abs(length(uv.xy)-.031)*3300.);
   return Finish(shell*(1.-.28*line),n,.10,.265,emission);
  }
  if(mat==42u||mat==39u||mat==40u){
   let face=tri[2u*h.id].xyz;
   let a=smoothRest(face.x);
   let b=smoothRest(face.y)-a;let c=smoothRest(face.z)-a;
   let rot=panelRotation(face,b,normalize(cross(b,c)));
   let axis=vec3f(.981627,.190809,0.);
   let up=vec3f(-axis.y,axis.x,0.);
   let loc=vec2f(dot(local,up),local.z);
   let radius=length(loc);
   if(dot(local,axis)>.105&&radius<.088){
    let radial=rot*normalize(local);
    let shade=select(-radial,radial,dot(radial,n)>0.);
    n=normalize(mix(shade,n,smoothstep(.065,.088,radius)));
    let cut=abs(radius-.049-.009*exp(-pow(side*105.,2.))*step(0.,loc.x));
    let badge=abs(length(loc-vec2f(.049,0.))-.004);
    let gap=min(min(cut,abs(radius-.037)),abs(radius-.019));
    let seam=1.-smoothstep(.00016,.00071,gap);
    var base=shell*(1.-.87*seam);
    if(radius<.0117&&mat!=42u){base=vec3f(.006,.007,.008);}
    if(badge<.001){base=vec3f(.48,.31,.13);}
    return Finish(base,n,.1,.235,emission);
   }
   if(mat==42u){
    // Rounded side panel swept between the woofer and the tapered tail.
    let track=vec2f(-.075,-.013);
    let q=uv.xy-track*clamp(dot(uv.xy,track)/dot(track,track),0.,1.);
    let arc=length(q)-.093;
    let back=.068-side;
    let edge=.5*(arc+back+sqrt((arc-back)*(arc-back)+.00007));
    let mask=smoothstep(.048,.058,side);
    let plate=mask*(1.-smoothstep(-.0003,.0003,edge));
    let bead=exp(-abs(edge+.003)*320.);
    let lip=length(uv.xy)-.082;
    let stripe=exp(-abs(lip)*225.);
    let gold=select(vec3f(1.,.64,.405),vec3f(.28,.345,.33),dark);
    let tint=select(gold,vec3f(.80,.75,.64),finishID==1u);
    var base=mix(shell,tint*(.94+.12*noise(uv*8100.)),plate);
    let label=local.xy+vec2f(.121,.018);
    if(abs(label.x)<.032&&abs(label.y)<.009&&plate>.9){
     let glyph=vec2f(sign(local.z)*dot(label,axis.xy),dot(label,up.xy))/.0067;
     let cut=1.-smoothstep(.017,.079,stamp(glyph));
     let light=1.-smoothstep(.03,.094,stamp(glyph+vec2f(.03,.055)));
     base=base*(1.-.8*cut)+.52*light*(1.-cut);
    }
    let seam=1.-.96*mask*exp(-abs(edge)*1050.);
    let trim=normalize(vec3f(q*(1.7+6.*bead)+uv.xy*stripe*5.,sign(local.z)));
    let bevel=rot*trim;
    n=normalize(mix(n,select(-bevel,bevel,dot(n,bevel)>0.),plate*.99));
    let polish=max(bead,stripe)*plate;
    return Finish(base*seam,n,.055+plate*.56+.27*polish,.225-.051*plate-.07*polish,emission);
   }
  }
  if(mat==2u||mat==10u||mat==40u){return Finish(vec3f(.014,.016,.019),n,.06,.43,emission);}
  if(mat==18u||mat==33u){return Finish(vec3f(.016,.017,.019),n,.18,.32,emission);}
 }
 if(stats[25].w>.5&&mat==4u&&u32(cam.flags.x)%4u==3u){
  return Finish(vec3f(.68,.70,.74),n,.80,.33,vec3f(0.));
 }
 if(mat==48u){
  // Copper traces, exposed pads and IC packages on the board.
  let q=uv.xy*vec2f(92.,142.);
  let cell=abs(fract(q)-.5);
  let chip=step(.37,noise(vec3f(floor(q),2.11)));
  let pad=step(.13,cell.x)*step(cell.x,.305)*step(.45,fract(q.y*8.))*step(cell.y,.34);
  let line=step(.937,fract(q.x*6.))*.24+step(.94,fract(q.y*4.))*.18;
  let mask=step(cell.x,.215)*step(cell.y,.36)*chip;
  let body=mix(vec3f(.022,.034,.029),vec3f(.009,.011,.013),mask);
  let copper=clamp(.83*chip*pad+line,0.,1.)*(1.-mask);
  return Finish(mix(body,vec3f(.68,.41,.105),copper),n,.18+.68*copper,.4,vec3f(0.));
 }
 if(mat==42u){return Finish(vec3f(.91,.90,.865)*(.986+.02*noise(uv*4300.)),n,.14,.18,vec3f(0.));}
 if(mat==43u){return Finish(vec3f(.87,.47,.205)*(.94+.1*noise(uv*vec3f(510.,510.,9600.))),n,.92,.22,vec3f(0.));}
 if(mat==44u||mat==45u){
  let grain=noise(uv*5300.);
  return Finish(vec3f(.027,.030,.034)*(.69+.63*grain),normalize(n+.082*(grain-.5)*vec3f(.3,1.,.4)),.035,select(.44,.72,mat==45u),vec3f(0.));
 }
 if(mat==47u){return Finish(vec3f(.52,.43,.31),n,.08,.43,vec3f(0.));}
 if(mat==49u){return Finish(vec3f(.49,.51,.54)*(.925+.13*noise(uv*4300.)),n,.82,.29,vec3f(0.));}
 if(mat==46u){return Finish(vec3f(.095,.106,.119),n,.77,.32,vec3f(0.));}
 if(mat==37u){return Finish(vec3f(.009,.018,.055),n,.47,.216,vec3f(0.));}
 if(mat==38u){return Finish(vec3f(.021,.023,.027)*(.55+.85*noise(uv*720.)),n,.09,.28,vec3f(0.));}
 if(mat==39u){return Finish(vec3f(.74,.75,.79),n,.82,.31,vec3f(0.));}
 if(mat==40u){return Finish(vec3f(.016,.018,.021),n,.07,.51,vec3f(0.));}
 if(mat==41u){return Finish(vec3f(.52,.18,.048),n,.75,.32,vec3f(1.,.21,.02)*smoothstep(480.,1120.,thermal.x));}
 let grain=noise(uv*5400.);
 let fleck=vec3f(grain,noise(uv*5400.+67.),noise(uv*5400.-91.))-.5;
 if(mat==0u&&stats[25].w==3.){let g=noise(uv*2900.);return Finish(vec3f(.021,.022,.025)*(.62+1.15*g),normalize(n+.14*(g-.5)*vec3f(1.,-.4,1.)),.06,.72,vec3f(0.));}
 if(mat==0u||(mat>=19u&&mat<=22u)){
  let finish=select(u32(cam.cabinet.x),3u,mat>=19u);
  let face=tri[2u*h.id].xyz;
  let a=smoothRest(face.x);
  let b=smoothRest(face.y)-a;let c=smoothRest(face.z)-a;
  let area=cross(b,c);
  let flat=area/max(length(area),1e-13);
  let rotation=panelRotation(face,b,flat);
  // Select the grain plane, core and seams from the undeformed face.
  // Apply bump and bevel offsets in that same space, then light in world space.
  n=transpose(rotation)*normal;
  let top=abs(flat.y)>.67;let endgrain=abs(flat.x)>.67;
  let st0=select(select(uv.xy,uv.xz,top),uv.zy,endgrain);
  let st=select(st0,st0.yx,stats[25].x>.5);
  let bands=noise(vec3f(st.x*28.,st.y*200.,2.));
  let wood=noise(vec3f(st.x*17.,st.y*1450.+bands*5.,2.));
  let line=sin(st.y*6700.+bands*17.+wood*4.);
  base=vec3f(.172,.052,.019)*(.35+.55*wood+.32*bands+.11*line+.15*grain);
  rough=.44;n=normalize(n+.05*fleck);
  if(finish==1u||finish==2u){
    let fibre=noise(vec3f(st*vec2f(2900.,5300.),15.));
    let stain=noise(uv*200.);
    base=vec3f(.42,.238,.108)*(.73+.052*stain+.28*fibre+.14*grain);
    if(finish==2u){base*=vec3f(.67,.59,.52);}
    rough=.81;n=normalize(n+.16*fleck);
  }
  if(finish==3u){
    let mark=sin(11.*bands+3100.*st.y+2.*wood);
    base=vec3f(.67,.453,.24)*(.67+.18*wood+.14*bands+.07*mark+.06*grain);
    if((endgrain&&mat==0u)||mat>=21u){base*=.77+.18*sin(uv.y*3500.+bands);}
    rough=.48;
  }
  if(mat==0u&&finish<4u){
   let half=stats[1325].xyz;
   let pos=uv+vec3f(0,0,half.z-select(0.,stats[1403].x,stats[25].w==4.));
   let e=(1.-smoothstep(vec3f(0),vec3f(.0018),max(vec3f(0),half-abs(pos))))*sign(pos);
   let slope=e-flat*dot(e,flat);
   if(length(slope)>.001){n=normalize(n+slope*.94);}
   if(cam.cabinet.z==1.){
    // Quarter-sawn walnut. Wide bands warp the much finer longitudinal pores.
    let u=st.x;let t=st.y;
    let burl=noise(vec3f(u*12.,t*36.,4.5));
    let drift=noise(vec3f(u*6.,t*24.,11.));
    let z=t+.009*drift+.0018*burl+.00021*sin(82.*u+12.*t);
    let contour=noise(vec3f(u*12.,z*270.,2.));
    let late=pow(.5+.5*sin(1480.*z+contour*2.2),4.);
    let streak=noise(vec3f(u*48.,z*1870.,1.));
    let pore=noise(vec3f(u*392.,z*6800.,8.));
    let ray=noise(vec3f(u*101.,z*4760.,9.));
    let band=clamp(.57*burl+.48*contour+.37*streak-.16*late+.15*ray-.28,0.,1.);
    base=mix(vec3f(.053,.015,.007),vec3f(.32,.123,.043),band)*(.88+.18*pore+.12*grain);
    base*=1.-.39*smoothstep(.70,.93,pore)*(.55+.45*late);
    rough=.365+.12*ray+.065*grain;
    n=normalize(n+.024*fleck+vec3f(0.,.046*(pore-.5),0.));
   }
   if(cam.cabinet.z==2.){
    let orange=noise(uv*1560.);
    base=vec3f(.038,.052,.069)*(.76+.29*orange+.17*grain);
    rough=.48+grain*.12;metal=.16;n=normalize(n+.102*fleck);
   }
  }
  if(mat==0u){
   // Cut panel edges expose the core. Locate the real butt joints on the
   // matching skins, even when a damaged panel moves or the cabinet opens.
   let half=stats[1325].xyz;
   let skin=stats[1328].y;
   let q=half-abs(uv+vec3f(0,0,half.z-select(0.,stats[1403].x,stats[25].w==4.)));
   let side=abs(flat.z)<.5;
   let alongJoint=select(q.z,min(q.z,q.y),endgrain);
   let seam=abs(alongJoint-skin);
   let recessed=select(q.z,select(q.y,q.x,endgrain),side);
   if(recessed>.001||side&&alongJoint<skin){
    let end=noise(vec3f(uv*vec3f(900.,3100.,1640.)));
    base=mix(vec3f(.132,.059,.021),vec3f(.51,.291,.135),.16+.45*grain+.33*end);
    rough=.82;n=normalize(n+.125*fleck);
   }
   if(side){
    let join=1.-smoothstep(.00009,.00050,seam);
    base*=1.-.83*join;rough+=.1*join;
    n=normalize(n+vec3f(0,0,.28*sign(uv.z+half.z)*sign(alongJoint-skin)*join));
   }
  }
  if(finish==4u||finish==5u){
    let flute=sin(st.y*select(1047.,740.,finish==5u));
    let pulp=noise(uv*3700.)+noise(uv*980.);
    base=select(vec3f(.385,.189,.068),vec3f(.53,.317,.136),finish==5u)*(.78+.15*pulp+.075*flute+.06*grain);
    rough=.91;n=normalize(n+.19*fleck+.025*vec3f(0.,flute,0.));
    let flap=abs(st.y+.04329);
    let corr=abs(uv.x-.117+noise(uv*720.)*.00033);
    if(top&&flap<.0006){base*=.25;}
    if((top&&flap<.011)||(corr<.012&&(top||uv.y>.026))){
     rough=.24;base*=vec3f(.93,.78,.67);n=normalize(n+.042*fleck);
    }
    let fold=min(.054-abs(uv.y),.162-abs(uv.x));
    if(!top&&!endgrain){base*=.57+.43*smoothstep(0.,.0025,fold);}
    base*=1.-.38*smoothstep(.02,.1,strain);
  }
  if(finish==6u){
    let brushed=noise(vec3f(st.x*160.,st.y*18500.,17.));
    base=vec3f(.66,.7,.75)*(.83+.23*brushed);
    metal=.96;rough=.28+.12*brushed;
    n=normalize(n+vec3f(.008,.064,.028)*fleck);
  }
  if(finish==7u){
    let loc=st*560.;let cell=floor(loc);var edgeDist=2.;
    for(var u0=-1;u0<=1;u0++){for(var v0=-1;v0<=1;v0++){
      let pt=cell+vec2f(f32(u0),f32(v0));
      let offset=vec2f(hash(vec3f(pt,1)),hash(vec3f(pt,2)));
      edgeDist=min(edgeDist,length(loc-pt-offset));
    }}
    base=vec3f(.83,.856,.87)*(.77+.16*grain+.09*bands-.32*smoothstep(.47,.88,edgeDist));
    rough=.72;n=normalize(n+.16*fleck);
  }
  if(stats[25].z>=8.&&mat==0u){
   let profile=stats[1567];
   var axis=vec3f(0.,0.,1.);
   for(var j=0u;j<u32(profile.y);j++){
    let part=stats[1568u+j];
    if(face.x<=u32(part.w)){axis=part.xyz;break;}
   }
   let phase=6.283185*dot(uv,axis)/max(4.e-5,profile.x);
   let tint=array<vec3f,3>(vec3f(.64,.56,.41),vec3f(.042,.29,.30),vec3f(.075,.083,.098));
   base=tint[u32(stats[25].z)-8u]*(.94+.09*grain+.025*cos(phase));
   n=normalize(n+.015*fleck+.019*sin(phase)*axis);
   rough=select(.47,.32,stats[25].z==9.);metal=.015;
  }
  // Fabric and piping stay in the panel rest frame after a drop.
  let cover=u32(stats[1643].x);
  if(cover>0u&&mat==0u){
   let bounds=stats[1325].xyz;
   let edge=bounds-abs(uv+vec3f(0.,0.,bounds.z));
   if(min(edge.x,min(edge.y,edge.z))<.0005){
    let tweed=cover==2u;
    let vinyl=select(vec3f(.013,.012,.011),vec3f(.71,.122,.008),cover==5u);
    let twill=.5+.5*sin(2250.*(st.x+st.y)+.45*grain);
    let leather=noise(vec3f(st*830.,13.));
    base=select(vinyl*(.61+.52*leather+.23*grain),vec3f(.54,.293,.079)*(.57+.48*twill+.16*grain),tweed);
    rough=select(.53,.81,tweed);n=normalize(n+.18*fleck);
    let border=min(edge.x,edge.y);
    if(uv.z>-.0005&&abs(flat.z)>.8&&border>.012){
     let cloth=array<vec3f,6>(vec3f(.29,.31,.3),vec3f(.139,.059,.023),vec3f(.071,.028,.016),
                          vec3f(.026,.024,.021),vec3f(.5,.328,.18),vec3f(.034,.033,.032));
     let thread=sin(st.x*2800.)*cos(st.y*1670.);
     base=cloth[cover-1u]*(.66+.34*thread+.33*grain);
     rough=.87;
     if(cover==3u){
      let stripe=abs(fract((st.x+vec2f(st.y,-st.y)*.59)*25.)-.5);
      base+=vec3f(.33,.143,.049)*(1.-smoothstep(.01,.04,min(stripe.x,stripe.y)));
     }
     if(cover==1u){base+=vec3f(.085,.093,.107)*sin(st.y*782.);}
     if(border<.015){
      base=select(vec3f(.68,.52,.3),vec3f(.59,.332,.074),cover==4u);
      rough=.32;metal=.36;
     }
    }
   }
  }
  n=normalize(rotation*n);
 }

 if(mat==2u||mat==10u||mat==11u){
 let cell=pulp(uv);let pores=.47*noise(uv*8600.)+.53*cell.x;
 let pinhole=smoothstep(.63,.85,cell.y);
 let mold=noise(uv*vec3f(890.,890.,11900.));base=vec3f(.026,.027,.03)*(.48+.7*pores+.25*grain);
 if(cam.history.w>3.5){
   base=vec3f(.27,.3,.34)*(.89+.14*mold);rough=.23;metal=.36;
 }else if(cam.history.w>2.5){
   let sheet=tri[2u*h.id];
   let stress=dot(vec3f(1.-h.uv.x-h.uv.y,h.uv),vec3f(s[sheet.x].v.w,s[sheet.y].v.w,s[sheet.z].v.w));
   let whitening=smoothstep(.045,.45,stress)*(.48+.42*grain);
   base=mix(vec3f(.075,.064,.051),vec3f(.23,.187,.13),whitening)*(.56+.79*pores);rough=.86;n=normalize(n+.17*fleck);
 }else if(cam.history.w>1.5){
   let thread=sin(uv.x*16300.)*sin(uv.y*16300.);
   base=vec3f(.042,.04,.037)*(.81+.18*grain+.18*thread);rough=.68;n=normalize(n+.06*fleck+.09*thread*vec3f(1.,-1.,0.));
 }else if(cam.history.w>.5){
   base=vec3f(.021,.024,.028)*(.97+.06*grain);rough=.31+.1*pores+.044*mold;
   n=normalize(n+.019*fleck);
 }else{
   base*=(.87+.23*noise(uv*2610.))*(1.-.51*pinhole);
   rough=.56+.23*pores+.13*pinhole;
   n=normalize(n+(.07+.19*pinhole)*fleck+.063*(cell.xyz-.5));
 }
 let unit=min(2u,u32(s[tri[2u*h.id].x].life.w)/20u);
 let rel=uv.xy-stats[1330u+unit].xy;
 let angle=fract(atan2(rel.y,rel.x)*.15915494)*48.;
 let k=32u+unit*48u;
 let wear=mix(stats[k+u32(angle)%48u].yz,stats[k+(u32(angle)+1u)%48u].yz,fract(angle));
 let faded=smoothstep(.045,.68,wear.x);
 let wearLine=sin(length(rel)*8700.+9.*noise(uv*580.)+3.*pores);
 let crazing=smoothstep(.88,.99,wearLine)*smoothstep(.38,.68,pores)*smoothstep(.24,.85,wear.x);
 base=mix(base,vec3f(.16,.135,.107)*(.56+pores),.53*faded)*(1.-.76*crazing);
 rough=mix(rough,.94,faded);n=normalize(n+(.18*faded+.46*crazing)*fleck);
 if(mat==11u){base*=1.12;}}
 if(mat==11u){base*=vec3f(1.16,1.05,.98);}
 if(mat==3u||mat==5u||mat==30u){let center=stats[1330u+u32(s[tri[2u*h.id].x].life.w)/20u].xy;
 let radial=length(uv.xy-center);
 metal=select(.03,.8,mat==3u);base=mix(vec3f(.035,.04,.05),vec3f(.126,.14,.16),metal)*(.94+.04*grain+.045*sin(110000.*radial));rough=.38;n=normalize(n+.05*fleck);}
 if((mat==5u&&(u32(cam.flags.x)&3u)==1u)||mat==30u){let fibers=pulp(uv);
  let thread=noise(uv*vec3f(950.,18500.,2700.));
  base=vec3f(.054,.047,.040)*(.43+.53*grain+.36*thread+.27*fibers.z);
  if(stats[25].w==3.){base*=vec3f(.51,.58,.67);}
  rough=.68+.21*fibers.x;n=normalize(n+fleck*.113+.08*(fibers.xyz-.5));}
 let foil=mat==5u&&(u32(cam.flags.x)&3u)==3u;
 let poly=mat==5u&&(u32(cam.flags.x)&3u)==0u;
 if(foil){
  let r=length(uv.xy-stats[1330].xy);
  base=vec3f(.57,.61,.66)*(.91+.08*grain+.025*sin(148000.*r));
  metal=.92;rough=.29+.055*grain;
 }
 if((mat==5u&&(u32(cam.flags.x)&3u)!=2u)||mat==30u||mat==4u){
  let f=tri[2u*h.id];let bc=vec3f(1.-h.uv.x-h.uv.y,h.uv);
  let pulpCone=(mat==5u&&(u32(cam.flags.x)&3u)==1u)||mat==30u;
  let fold=select(dot(bc,vec3f(s[f.x].v.w,s[f.y].v.w,s[f.z].v.w)),thermal.w,pulpCone);
  let bend=dot(bc,vec3f(vn[f.x].w,vn[f.y].w,vn[f.z].w));
  if(fold>.01){
   // Split shading normals along yielded hinges. Highlight only narrow
   // ridges with both permanent damage and an actual change in slope.
   let u=s[f.y].p.xyz-s[f.x].p.xyz;let v=s[f.z].p.xyz-s[f.x].p.xyz;
   let area=cross(u,v);let mag=max(1e-11,length(area));
   let face=area*sign(dot(area,n))/mag;
   let hard=smoothstep(.04,.55,fold);
   let slope=length(face-normal);
   var edgeDist=mag*min(bc.x/max(length(v-u),1e-8),min(bc.y/max(length(v),1e-8),bc.z/max(length(u),1e-8)));
   if(pulpCone){
    // A cone band consists of (inner, outer, inner) and (outer,
    // outer, inner) triangles. Distance is measured across the band,
    // never to the triangulation diagonal. Follow displaced surfaces.
    let first=f.y==f.x+48u;
    let across=select(bc.z,bc.y,first);
    let along=select(length(u),length(v),first);
    edgeDist=mag*min(across,1.-across)/max(along,1.e-8);
   }
   let width=select(.000045+.00011*grain,.00012+.00013*grain,pulpCone);
   let ridge=1.-smoothstep(0.,width,edgeDist);
   let work=hard*select(smoothstep(.035,.27,bend+.4*slope),
    (1.-smoothstep(width,4.*width,edgeDist))*(.38+.62*smoothstep(.01,.10,bend+slope)),pulpCone);
   let line=work*(.034+.56*ridge*select(smoothstep(.035,.20,slope),.72,pulpCone));
   if(foil){
    rough=mix(rough,.41,work);
   }else{
    base=mix(base,select(vec3f(.65,.56,.44),vec3f(.73,.79,.84),poly)*(.63+.60*grain),line);
    rough=mix(rough,select(.96,.71,poly),work);
   }
   n=normalize(mix(n,face,.9*work)+fleck*(.09+.22*line));
  }
 }
 if(mat==23u||mat==24u){
  base=select(vec3f(.64,.012,.007),vec3f(.013,.016,.022),mat==24u)*(.90+.20*grain);
  n=normalize(n+.035*fleck);rough=.27+.14*grain;
 }
 if(mat==28u||mat==29u){
  metal=.87;rough=.29+.16*grain;
  base=select(vec3f(.29,.31,.33),vec3f(.018,.021,.026),mat==29u)*(.83+.32*grain);
  n=normalize(n+.045*fleck);
 }
 if(mat==27u){
  base=vec3f(.162,.15,.144)*(.52+.93*grain);
  rough=.92;n=normalize(n+.4*fleck);
 }
 if(mat==26u){
  base=vec3f(.49,.51,.53)*(.82+.30*grain);metal=.96;rough=.22+.27*grain;
  n=normalize(n+.065*fleck);
 }
 if(mat==25u){base=vec3f(.82,.48,.13)*(.90+.2*grain);metal=.93;rough=.225;}
 if(mat>=33u&&mat<=36u){
  base=vec3f(.055,.066,.082)*(.93+.12*grain);
  rough=.27+.055*grain;metal=.66;n=normalize(n+.017*fleck);
 }
 if(mat==18u||mat==32u){base=vec3f(.077,.092,.106)*(.86+.22*grain);rough=.32;metal=.76;n=normalize(n+.043*fleck);}
 if(mat==14u){
  let resin=pulp(uv);let amber=.12+.55*resin.z;
  base=mix(vec3f(.014,.008,.005),vec3f(.135,.055,.011),amber)*(.75+.38*grain);
  rough=.145+.135*resin.x;metal=.04;n=normalize(n+.025*fleck);
 }
 let paperDome=mat==4u&&stats[1619][min(2u,u32(s[tri[2u*h.id].x].life.w)/20u)]>.5;
 if(mat==4u){
  let f=tri[2u*h.id];let w=vec3f(1.-h.uv.x-h.uv.y,h.uv);
  let work=dot(w,vec3f(s[f.x].v.w,s[f.y].v.w,s[f.z].v.w));
  let grad=dot(w,vec3f(vn[f.x].w,vn[f.y].w,vn[f.z].w));
  let stress=smoothstep(.13,.78,work);
  let ridge=smoothstep(.155,.49,grad+.055*(grain-.5));
  let white=stress*(.008+.75*ridge*ridge)*(.70+.30*grain);
  base=mix(vec3f(.023,.027,.034)*(.93+.14*grain),vec3f(.9,.91,.89),white);
  let stipple=noise(uv*14100.)-.5;
  base*=.96+.12*stipple+.085*grain;
  rough=.46+.34*white+.05*stipple;n=normalize(n+fleck*(.044+.13*white));
  if(paperDome){
   let pulpTex=pulp(uv);
   let fibers=noise(uv*vec3f(17500.,1650.,8900.));
   base=mix(vec3f(.041,.036,.031)*(.48+.46*grain+.37*fibers+.23*pulpTex.z),vec3f(.82,.74,.60),white);
   rough=.76+.18*pulpTex.x;metal=0.;
   n=normalize(n+.093*fleck+.112*(pulpTex.xyz-.5));
  }
 }
 let trim=stats[25].w;
 if(trim>=4.&&(mat==5u||mat==4u)&&!paperDome){
  let local=(uv.xy-stats[1330].xy)/stats[1330].z;
  let weave=sin(1600.*(uv.x+uv.y))*sin(1600.*(uv.x-uv.y));
  if(trim==4.||trim==6.){
   base*=.69+.25*weave;rough=.28+.12*weave;metal=.29;
  }
  if(trim==5.){base*=.51;rough=.33;}
  if(trim==7.){base=vec3f(.022,.024,.027)*(.84+.31*grain);rough=.52;}
  if(trim==8.){
   if(mat==5u){base=vec3f(.52,.012,.008)*(.85+.28*grain);metal=.63;rough=.24;}
   if(mat==4u){
    let stroke=abs(abs(local.x)-1.35*abs(local.y));
    if(length(local)<.174&&stroke<.038){base=vec3f(.82,.81,.77);metal=.85;rough=.23;}
   }
  }
 }
 if(mat==31u){
  // Raw fracture surface, interpolated in material rather than world space.
  let ply=stats[25].z==3.;
  let cell=select(uv,uv.yxz,stats[25].x>.5);
  let strands=noise(cell*vec3f(270.,7100.,4800.));
  let flecks=noise(cell*5900.);
  let layer=.5+.5*sin((uv.z+uv.x*.03)*18.85/max(.0001,stats[25].y));
  base=select(vec3f(.38,.177,.072),vec3f(.58,.358,.148),stats[25].z>0.);
  base*=.62+.48*strands+.25*flecks-select(0.,.36*pow(layer,6.),ply);
  let face=tri[2u*h.id].xyz;
  let a=smoothRest(face.x);let b=smoothRest(face.y)-a;
  let area=cross(b,smoothRest(face.z)-a);
  let rotation=panelRotation(face,b,area/max(length(area),1e-13));
  let stock=u32(stats[25].z);
  let torn=noise(cell*vec3f(1320.,2310.,1810.));
  let clump=noise(cell*vec3f(490.,710.,655.));
  if(stock==1u||stock==2u){
   base*=.44+.48*clump+.65*torn+.25*smoothstep(.53,.8,strands);
  }else if(stock==4u||stock==5u){
   let flute=abs(sin(cell.x*1170.+cell.y*415.)-.8*sin(uv.z*1100.));
   base*=.21+.87*(1.-smoothstep(.13,.29,flute));
  }else if(stock==6u){base=vec3f(.64,.66,.68)*(.67+.5*torn);}
  else if(stock==7u){base=vec3f(.84,.83,.76)*(.53+.51*smoothstep(.15,.52,clump));}
  rough=select(.94,.31,stock==6u);metal=select(0.,.9,stock==6u);
  n=normalize(n+(.32+.65*torn)*(rotation*fleck));
 }
 if(mat==13u){metal=.96;base=vec3f(.96,.43,.18)*(.94+.095*grain);rough=.23;}
 if(mat==7u||mat==6u){let scorch=smoothstep(.02,.86,thermal.z+.07*noise(p*1400.));
 base=mix(select(vec3f(.51,.225,.024),vec3f(.53,.018,.036),mat==6u&&(u32(cam.flags.x)&8u)!=0u),vec3f(.013,.008,.005),scorch)*(.81+.34*grain);rough=.48;}
 if(mat==13u){
    let enamel=select(vec3f(.64,.156,.038),vec3f(.68,.019,.045),(u32(cam.flags.x)&8u)!=0u);
    let coating=select(enamel,vec3f(.055,.081,.122),lead&&(u32(cam.flags.x)&8u)==0u);
    base=mix(coating,base,thermal.y);metal=.68+.28*thermal.y;rough=.29-.09*thermal.y;
    if(lead&&(u32(cam.flags.x)&8u)==0u){
     let f=tri[2u*h.id];let axis=normalize(s[f.y].p.xyz-s[f.x].p.xyz);
     let tang=normalize(cross(axis,select(vec3f(0,0,1),vec3f(1,0,0),abs(axis.z)>.92)));
     let az=atan2(dot(n,tang),dot(n,cross(axis,tang)));
     let along=(f32(f.y%48u)+h.uv.x)*12.56637;
     let braid=sin(az*5.+along)*sin(az*5.-along);
     base=mix(vec3f(.33,.14,.046),vec3f(.91,.74,.48),.53+.46*braid);
     base*=.42+.58*thermal.y;metal=.68+.25*thermal.y;rough=.32;
     n=normalize(n+.19*axis*braid);
     // Oxide accumulates along individual strands. Keep the highlights
     // of exposed copper instead of painting a whole span flat black.
     let dose=life.z*(1.+.32*braid+.36*(grain-.5));
     let tarnish=smoothstep(.025,.45,dose);
     let oxide=smoothstep(.27,.95,dose);
     base=mix(base,vec3f(.23,.077,.021)*(.78+.36*braid),tarnish);
     base=mix(base,vec3f(.038,.028,.022)*(.83+.52*braid+.32*grain),oxide);
     rough=mix(rough,.76,oxide);
     metal=mix(metal,.23,oxide);
     if(thermal.w>0.){metal=1.;rough=.14;}
     return Finish(base,n,metal,rough,glow(thermal.x)+firelight(p,n)*base);
    }
 }
 if(mat==8u||mat==9u){
  let local=uv.xy- stats[1330u+min(2u,u32(life.w)/20u)].xy;
  let radial=length(local);
  let turning=.5+.5*sin(52800.*radial+1.6*grain);
  let machine=.44*noise(vec3f(uv.z*19000.,uv.x*140.,uv.y*98.))+.56*turning;
  metal=.89;base=vec3f(.52,.54,.59)*(.67+.11*grain+.32*machine);
  rough=.255+.115*machine;n=normalize(n+vec3f(.012,.012,.052)*fleck);
  let r=radial/max(.001,stats[1328].z);
  let groove=1.-smoothstep(.001,.005,min(abs(r-.428),abs(r-.121)));
  let relief=smoothstep(.84,.91,abs(n.z))*groove;
  rough+=.13*relief;base*=1.-.52*relief;
  if(mat==9u){metal=.25;rough=.72;base=vec3f(.043,.042,.045)*(.74+.49*grain);n=normalize(n+.135*fleck);}
 }
 if(mat==12u){
  let cloth=pulp(uv);
  let yarn=sin(uv.x*17000.)*sin(uv.y*17000.);
  let relief=.71+.28*cloth.z+.21*yarn+.14*grain;
  base=vec3f(.52,.178,.028)*relief;
  rough=.56+.24*cloth.x;
  n=normalize(n+fleck*.087+.077*yarn*vec3f(1,-1,0));
  // Heat stains the resin before the cloth burns. Keep the woven relief
  // visible through carbonization and follow the eroding edge for ash.
  let dose=spiderStain(h,vec2f(life.z,thermal.z));
  let burn=dose.y;
  let front=burn-.826+(cloth.x-.5)*.37;
  if(dose.x>0.||burn>0.){
   let fiber=(cloth.y-.5)*.63+(grain-.5)*.09+.036*yarn;
   let stain=smoothstep(.003,.46,dose.x+burn*2.+fiber*min(1.,dose.x+burn*4.));
   let coal=smoothstep(.045,.33,burn+fiber*smoothstep(.0,.18,burn));
   let ash=smoothstep(-.26,-.025,front)*smoothstep(.25,.74,cloth.z+.13*yarn);
   let toasted=mix(base,vec3f(.158,.042,.009)*relief,stain);
   let charcoal=mix(vec3f(.021,.014,.011),vec3f(.235,.197,.157),ash);
   base=mix(toasted,charcoal*relief*(.56+.82*grain),coal);
   rough=mix(rough,.93,coal);
   n=normalize(n+coal*(.28*fleck+.17*(cloth.xyz-.5)));
   let ray=select(normalize(p-cam.eye.xyz),cam.fwd.xyz,cam.fwd.w<0.);
   if(porousEdge(tri[2u*h.id],h.uv,ray)>0.){base*=.38;}
   let rim=smoothstep(-.22,-.04,front)*(1.-smoothstep(.01,.09,front));
   let ember=rim*smoothstep(340.,690.,thermal.x)*smoothstep(.29,.73,cloth.w+.19*yarn);
   emission+=vec3f(3.2,.46,.035)*ember;
  }
  emission+=glow(thermal.x)*.24+firelight(p,n)*base+life.x*vec3f(.31,.054,.007)*relief;
  return Finish(base,n,metal,rough,emission);
 }
 if(mat!=99u){
  let damage=clamp(life.z+.9*thermal.z,0.,1.);
  base=mix(base,vec3f(.015,.006,.002)*(.48+grain),damage);
  rough=mix(rough,.83,damage);
  // Only copper stores melt fraction here. Cloth stores contact heat.
  if(mat==13u&&thermal.w>0.){metal=1.;rough=.14;}
  emission+=glow(thermal.x)*select(1.,.24,flammable(mat))+firelight(p,n)*base+life.x*vec3f(.43,.074,.009);
 }
 if(flammable(mat)&&thermal.z>.015){
  let grain3=pulp(uvIn);
  let front=thermal.z-.826+(grain3.x-.5)*.37;
  let coal=smoothstep(-.79,-.49,front);
  let ash=smoothstep(-.24,-.01,front)*(.45+.55*grain3.y);
  let ragged=grain3.xyz-.5;
  let sepia=mix(vec3f(.19,.052,.008),vec3f(.009,.005,.003),coal);
  let residue=mix(sepia,vec3f(.31,.274,.227)*(.34+grain3.z),ash);
  base=mix(base,residue,smoothstep(.015,.19,thermal.z));
  rough=mix(rough,.94,coal);metal*=1.-coal;
  n=normalize(n+ragged*(.12+.95*coal));
  let side=porousEdge(tri[2u*h.id],h.uv,select(normalize(p-cam.eye.xyz),cam.fwd.xyz,cam.fwd.w<0.));
  if(side>0.){
   base*=.28+.3*grain3.x;
   n=normalize(n+.92*ragged);
   emission*=.46;
  }
  let crust=smoothstep(-.19,-.02,front);
  let flicker=smoothstep(.25,.85,grain3.z+.19*grain3.w);
  emission*=1.-.66*coal;
  emission+=vec3f(4.8,.69,.06)*smoothstep(272.,570.,thermal.x)*crust*(.14+flicker);
 }
 // Diffuse transmission through a fibrous sheet. Char and longer
 // oblique optical paths reduce the backlight without exposing geometry.
 let foam=(mat==2u||mat==10u||mat==11u)&&cam.history.w<.5;
 let paper=paperDome||(mat==5u&&(u32(cam.flags.x)&3u)==1u)||mat==30u;
 let light=stats[1324].x;
 if((foam||paper)&&(light>0.||stats[284].y>0.)){
  let micro=pulp(uvIn);
  let density=select(1.18,1.66,foam)*(.76+.46*micro.y+.13*grain);
  let viewAngle=abs(dot(normal,select(normalize(cam.eye.xyz-p),-cam.fwd.xyz,cam.fwd.w<0.)));
  let trans=exp(-density/max(.42,viewAngle)-4.3*thermal.z-1.5*life.z);
  let tint=select(vec3f(.98,.54,.23),vec3f(.55,.33,.19),foam);
  let lamp=vec3f(.018,.012,-.056)-p;
  let fire=stats[285].xyz-p;
  let rearLight=max(0.,-dot(normal,normalize(lamp)));
  let rearFlame=max(0.,-dot(normal,normalize(fire+vec3f(1e-9))));
  let interior=light*vec3f(1.,.78,.52)*.006/(.001+dot(lamp,lamp))*(.12+.88*rearLight);
  let blaze=min(1.,stats[284].y/150.)*vec3f(1.,.26,.036)*.002*rearFlame/(.00035+dot(fire,fire));
  emission+=trans*tint*(interior+blaze);
 }
 // One speed for the whole duct, from the current acoustic volume flow.
 if(mat==32u&&stats[1324].y>.5&&cam.flags.z==0.){
  let speed=stats[2].z;
  let cool=mix(vec3f(.012,.042,.54),vec3f(.008,.84,1.),clamp(speed/5.,0.,1.));
  let warm=mix(cool,vec3f(1.,.63,.018),clamp((speed-5.)/10.,0.,1.));
  let tint=mix(warm,vec3f(1.,.018,.007),clamp((speed-15.)/15.,0.,1.));
  let depth=clamp(-uvIn.z/max(stats[1324].z,.0001),0.,1.);
  let attenuation=.14+.86*exp(-4.*depth);
  return Finish(.56*tint,n,.18,.36,.65*attenuation*tint);
 }
 return Finish(base,n,metal,rough,emission);
}
