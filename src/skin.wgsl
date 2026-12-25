struct State {p:vec4f,v:vec4f,th:vec4f,life:vec4f}
@group(0) @binding(0) var<storage,read> original:array<State>;
@group(0) @binding(1) var<storage,read> mapSkin:array<vec4f>;
@group(0) @binding(2) var<storage,read_write> skin:array<State>;
@compute @workgroup_size(128) fn embed(@builtin(global_invocation_id) gid:vec3u){
 let i=gid.x;
 if(i<16384u){skin[i]=original[i];return;}
 let m=mapSkin[2u*(i-16384u)];let t=mapSkin[2u*(i-16384u)+1u];let x=original[u32(m.x)];let y=original[u32(m.y)];
 var point=mix(x.p,y.p,m.z)+t.y*(original[u32(t.x)].p-x.p);
 if(t.w!=0.){point+=t.w*(original[u32(t.z)].p-x.p);}
 skin[i]=State(point,mix(x.v,y.v,m.z),mix(x.th,y.th,m.z),mix(x.life,y.life,m.z));
}
