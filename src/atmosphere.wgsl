 if(cam.flags.z==0.&&cam.flags.y!=3.&&stats[1323].w>.5){
  let atmosphere=integrateSmoke(eyeAt(pix),d,depth);
  c=c*atmosphere.w+atmosphere.xyz;
 }
 if(stats[1391].x>.5){c=fieldInspect(c,eyeAt(pix),d,depth);}
