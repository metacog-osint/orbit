// The sphere: NASA's day picture where the Sun is up, NASA's night lights where it is down, and air at the edge.
export const earthVert = `
varying vec3 vN; varying vec3 vW; varying vec2 vUv;
void main(){ vUv=uv; vN=normalize(mat3(modelMatrix)*normal); vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const earthFrag = `
precision highp float;
uniform sampler2D uDay,uNight; uniform vec3 uSun; varying vec3 vN; varying vec3 vW; varying vec2 vUv;
void main(){
  vec3 N=normalize(vN),V=normalize(cameraPosition-vW),S=uSun;
  float mu=dot(N,S),nv=max(dot(N,V),0.);
  vec3 t=texture2D(uDay,vUv).rgb; float ocean=smoothstep(.35,.6,(t.b-t.r)/(t.b+.02));
  vec3 day=pow(t,vec3(2.1)); day=mix(day*1.25,mix(vec3(.008,.032,.082),day*vec3(.6,.9,1.1),.4),ocean);
  float lit=smoothstep(-.06,.16,mu)*(.18+.95*max(mu,0.));
  vec3 warm=mix(vec3(1.,.55,.32),vec3(1.),smoothstep(0.,.32,mu));
  vec3 c=day*lit*warm*2.1;
  vec3 H=normalize(S+V); float nh=max(dot(N,H),0.);
  c+=ocean*lit*warm*vec3(1.,.93,.8)*(pow(nh,130.)*.24+pow(nh,22.)*.05);
  float n=max(texture2D(uNight,vUv).r-.09,0.);
  c+=vec3(1.,.70,.36)*pow(n,1.35)*2.6*(1.-smoothstep(-.16,.0,mu));
  c+=day*vec3(.05,.08,.15)*(1.-smoothstep(-.1,.1,mu));
  float air=smoothstep(-.22,.42,mu); vec3 sky=mix(vec3(.95,.42,.2),vec3(.27,.56,1.),smoothstep(-.12,.24,mu));
  c+=sky*air*(pow(1.-nv,3.2)*1.05+.035);
  c+=vec3(.10,.22,.45)*pow(1.-nv,5.)*.22;
  gl_FragColor=vec4(pow(1.-exp(-c*1.35),vec3(1./2.2)),1.);
}`;
// The thin air outside the edge: brightness falls with the height at which the line of sight passes Earth.
export const airVert = `varying vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const airFrag = `
precision highp float; uniform vec3 uSun; varying vec3 vW;
void main(){
  vec3 D=normalize(vW-cameraPosition); vec3 P=cameraPosition-D*dot(cameraPosition,D); float b=length(P); if(b<.994) discard;
  float mu=dot(P/b,uSun), h=max(b-1.,0.);
  float a=(exp(-h/.0075)*.85+exp(-h/.022)*.28)*smoothstep(-.30,.30,mu);
  a+=exp(-h/.006)*.05;
  a*=1.-smoothstep(.045,.06,h);
  vec3 c=mix(vec3(1.,.45,.2),vec3(.36,.66,1.),smoothstep(-.14,.2,mu));
  gl_FragColor=vec4(c,clamp(a,0.,1.));
}`;
// Satellites. The card carries each one along its orbit from its last SGP4 place (f and g series), so nothing jumps.
export const satVert = `
precision highp float;
attribute vec3 vel; attribute vec3 col; attribute float layer; attribute float base;
uniform float uDt,uPx,uNear,uMu; uniform float uShow[9]; uniform float uSize[9]; uniform float uFar[9]; varying vec4 vC; varying float vBig;
void main(){
  float r2=dot(position,position); int L=int(layer+.5);
  float show=0.,size=0.,far=0.;
  for(int k=0;k<9;k++){ if(k==L){ show=uShow[k]; size=uSize[k]; far=uFar[k]; } }
  if(r2<.5||show<.004){ gl_Position=vec4(2.,2.,2.,1.); gl_PointSize=0.; vC=vec4(0.); vBig=0.; return; }
  float r=sqrt(r2),u=uMu/(r2*r),p=dot(position,vel)/r2,q=dot(vel,vel)/r2-u,t=uDt,t2=t*t;
  float f=1.-u*t2*.5+u*p*t2*t*.5+u*(3.*q-15.*p*p+u)*t2*t2/24.;
  float g=t-u*t2*t/6.+u*p*t2*t2*.25;
  vec3 P=position*f+vel*g;
  gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
  float z=mix(1.,uNear,far);
  float s=max(base*size*pow(z,.62),.55);
  float a=show*mix(1.,clamp(.18+.82*z,.18,1.),far);
  float px=s*uPx; if(px<1.4){ a*=px/1.4; px=1.4; }
  gl_PointSize=px+1.; vBig=step(4.5,px); vC=vec4(col,a);
}`;
export const satFrag = `
precision highp float; varying vec4 vC; varying float vBig;
void main(){
  float d=length(gl_PointCoord-.5)*2.; float a=1.-smoothstep(.62,1.,d); if(a*vC.a<.01) discard;
  vec3 c=mix(vC.rgb,vec3(1.),.45*(1.-smoothstep(0.,.55,d))*vBig+.12);
  c*=mix(1.,1.-.75*smoothstep(.62,.9,d),vBig);
  gl_FragColor=vec4(c,a*vC.a);
}`;
export const starVert = `attribute float mag; attribute vec3 col; uniform float uPx; varying vec4 vC;
void main(){ gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); float b=clamp((6.6-mag)/6.,.04,1.3); gl_PointSize=(1.1+1.9*b)*uPx; vC=vec4(col,clamp(.16+b*.95,0.,1.)); }`;
export const starFrag = `precision mediump float; varying vec4 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vC.rgb,vC.a*(1.-smoothstep(.2,1.,d))); }`;
