// The primary raster pass and lighting pass share this projection and light frustum.
struct Lens {
 oldEye:vec4f,oldRight:vec4f,oldUp:vec4f,oldFwd:vec4f,
 lampX:vec4f,lampY:vec4f,lampZ:vec4f,lampOrigin:vec4f,
 jitter:vec4f, settings:vec4f
}
fn lightClip(p:vec3f,l:Lens)->vec3f{
 let r=p-l.lampOrigin.xyz;
 return vec3f(dot(r,l.lampX.xyz)*l.lampX.w,dot(r,l.lampY.xyz)*l.lampY.w,.5-dot(r,l.lampZ.xyz)*l.lampZ.w);
}

