// Semua shader. Koordinat: X kanan, Y depan, Z atas (meter).
import * as T from 'three';
export const U = {
  uNat: { value: new T.Vector3(1, 1, 1) },
  uLamp: { value: 1 },
  uNight: { value: 0 },
  uExp: { value: 1 },
  uMir: { value: 0 },
  uTime: { value: 0 },
  uEnvN: { value: null },
  uEnvL: { value: null },
  uSkyLow: { value: null },
  uRes: { value: new T.Vector2(1, 1) },
};
const umum = `
precision highp float;precision highp int;
uniform vec3 uNat;uniform float uLamp,uNight,uExp,uMir,uTime;uniform sampler2D uEnvN,uEnvL,uSkyLow;uniform vec2 uRes;
#define PI 3.14159265
vec2 d2u(vec3 d){return vec2(atan(d.x,d.y)/(2.*PI)+.5,.5-asin(clamp(d.z,-1.,1.))/PI);}
float hs(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
vec3 env(vec3 d,float r){vec2 u=d2u(d);return textureLod(uEnvN,u,r*6.).rgb*uNat+textureLod(uEnvL,u,r*6.).rgb*uLamp;}
vec3 skyLow(vec3 d){return textureLod(uSkyLow,d2u(d),0.).rgb*uNat;}
vec3 agx(vec3 v){
 v=mat3(.842479062,.042328242,.042375655,.0784336,.878468636,.0784336,.079223745,.079166127,.879142974)*v;
 v=clamp((log2(max(v,1e-7))+12.47393)/16.5,0.,1.);vec3 a=v*v,b=a*a;
 v=15.5*b*a-40.14*b*v+31.96*b-6.868*a*v+.4298*a+.1191*v-.00232;
 float l=lum(v);v=pow(max(v,0.),vec3(1.19));v=l*0.+mix(vec3(lum(v)),v,1.28);
 v=mat3(1.196879005,-.052896852,-.052971636,-.098020881,1.15190313,-.09804345,-.099029744,-.098961177,1.151073673)*v;
 return clamp(v,0.,1.);}
vec4 keluar(vec3 c){if(uMir>.5)return vec4(min(c,vec3(24.)),1.);c=agx(c*uExp);
 return vec4(c+(hs(gl_FragCoord.xy+fract(uTime)*61.)-.5)/200.,1.);}
vec3 kabut(vec3 c,vec3 P){vec3 d=P-cameraPosition;float L=length(d);if(L<30.)return c;vec3 n=d/L;
 float low=exp(-max(P.z+33.,0.)/26.);float k=.00055+.0011*low;float f=1.-exp(-(L-30.)*k);
 vec3 h=skyLow(normalize(vec3(n.xy,.05)));h=h*.9/(1.+lum(h)*.45)+vec3(.05,.027,.013)*uLamp*uNight*low;return mix(c,h,f);}
vec3 cahaya(vec3 alb,float ro,float me,vec3 N,vec3 P,vec3 La,vec3 Lb,float ks){
 vec3 E=La*uNat+Lb*uLamp;vec3 V=normalize(cameraPosition-P);float nv=clamp(dot(N,V),0.,1.);vec3 R=reflect(-V,N);
 vec3 F0=mix(vec3(.04),alb,me);vec3 F=F0+(max(vec3(1.-ro),F0)-F0)*pow(1.-nv,5.);
 float inn=clamp((-6.1-P.x)*8.,0.,1.)+clamp((-13.1-P.y)*8.,0.,1.);inn=min(inn,1.)*step(-1.,P.z);vec3 er=inn>.5?mix(E*.9,textureLod(uEnvL,d2u(R),2.).rgb*uLamp*.5,.35):env(R,ro);float oc=clamp(lum(E)/(lum(env(N,1.))+1e-4),0.,1.);
 return alb*(1.-me)*E+er*F*mix(oc,1.,.12)*ks;}
`;
const vs = `
uniform vec3 uLo,uHi;attribute float aM;attribute vec4 aN,aC,aLa,aLb;
#ifdef KOTA
attribute vec2 aU;varying vec2 vU;varying float vS;
#endif
varying vec3 vP,vN,vA,vB;varying vec4 vC;varying float vM,vId;
void main(){vec3 p=mix(uLo,uHi,position);vP=p;vN=aN.xyz;vId=aN.w*127.;vC=aC;vM=aM;vA=aLa.rgb;vB=aLb.rgb;
#ifdef KOTA
 vU=aU;
#endif
 gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
const vary = `varying vec3 vP,vN,vA,vB;varying vec4 vC;varying float vM,vId;`;
export function bahan(info, tex) {
  const box = (b) => ({ uLo: { value: new T.Vector3(...b[0]) }, uHi: { value: new T.Vector3(...b[1]) } }),
    RN = info.RN.toFixed(1),
    RL = info.RL.toFixed(1),
    RE = info.RE.toFixed(1);
  const mk = (v, f, u = {}, o = {}) =>
    new T.ShaderMaterial({ vertexShader: v, fragmentShader: umum + f, uniforms: { ...U, ...u }, ...o });
  const M = {};
  M.benda = mk(
    vs,
    vary +
      `void main(){vec3 N=normalize(vN);vec3 V=cameraPosition-vP;if(dot(N,V)<0.)N=-N;vec3 alb=vC.rgb*vC.rgb;
  if(alb.r>.5&&alb.b>.4&&vC.a<.3&&N.z>.9&&vP.x>-6.){vec2 q=vP.xy*3.1;q+=vec2(ns(q*1.7),ns(q*1.7+9.))*1.6;float v=abs(ns(q*1.3)-.5)*2.,v2=abs(ns(q*3.4+4.)-.5)*2.;alb*=mix(vec3(.50,.47,.46),vec3(1.),smoothstep(0.,.16,v)*.75+.25)*mix(.82,1.,smoothstep(0.,.12,v2))*(.88+.2*ns(q*.6));}
  if(N.z>.8&&vP.z>.42&&vP.z<.475&&vC.a>.7&&alb.r>.2){vec2 q=vP.xy/.011;vec2 w=fwidth(q);float f=smoothstep(.8,.25,max(w.x,w.y));vec2 g=abs(fract(q)-.5);float hole=smoothstep(.12,.2,.36-max(g.x,g.y)+.0)*step(.5,fract((floor(q.x)+floor(q.y))*.5)+.25);alb*=mix(.8,mix(1.05,.42,hole),f);}
  vec3 La=vA*vA*${RN},Lb=vB*vB*${RL};vec3 c=cahaya(alb,vC.a,vM,N,vP,La,Lb,1.);gl_FragColor=keluar(c);}`,
    box(info.box),
    { side: T.DoubleSide },
  );
  M.batu = mk(
    vs,
    `uniform sampler2D tD,tN;` +
      vary +
      `void main(){vec3 N=normalize(vN);vec3 alb=vC.rgb*vC.rgb;vec3 La=vA*vA*${RN},Lb=vB*vB*${RL};float ro=vC.a;
  vec3 a=abs(N);vec2 u;vec3 tx,ty;if(a.z>.7){u=vP.xy;tx=vec3(1,0,0);ty=vec3(0,1,0);}else if(a.x>a.y){u=vP.yz;tx=vec3(0,1,0);ty=vec3(0,0,1);}else{u=vP.xz;tx=vec3(1,0,0);ty=vec3(0,0,1);}
  vec2 q=u*.55;vec3 d=texture2D(tD,q).rgb;vec3 d2=texture2D(tD,q*.23+.37).rgb;vec2 b=texture2D(tN,q).rg*2.-1.;
  if(vId<1.5){float g=lum(d*d)/TDAVG,g2=lum(d2*d2)/TDAVG;float st=ns(vec2(u.x*5.,u.y*.45))*ns(u*.7+3.);
   alb*=mix(1.,g,.85)*mix(1.,g2,.5);alb*=mix(vec3(1.),vec3(.72,.70,.66),smoothstep(.25,.75,st)*.55*(1.-a.z));
   alb*=mix(vec3(.62,.58,.52),vec3(1.),smoothstep(-.05,.55,vP.z+ns(u*3.)*.25));
   vec3 Nn=normalize(N+(tx*b.x+ty*b.y)*.8);vec3 Ld=normalize(vec3(.35,.25,.75));float m=1.+dot(Nn-N,Ld)*.85;La*=m;Lb*=1.+dot(Nn-N,-Ld)*.35;N=Nn;}
  else{float row=floor(u.y/.24),sx=fract(u.x/.32+mod(row,2.)*.5),sy=fract(u.y/.24);float h=hs(vec2(floor(u.x/.32+mod(row,2.)*.5),row));alb*=.75+.55*h;float e=smoothstep(.0,.06,sx)*smoothstep(0.,.1,sy);alb*=mix(.35,1.,e);ro=.42+.2*h;}
  gl_FragColor=keluar(kabut(cahaya(alb,ro,vM,N,vP,La,Lb,.8),vP));}`.replaceAll('TDAVG', tex.pAvg.toFixed(4)),
    { ...box(info.box), tD: { value: tex.plester_d }, tN: { value: tex.plester_n } },
  );
  M.kota = mk(
    vs,
    `varying vec2 vU;` +
      vary +
      `void main(){vec3 N=normalize(vN);vec3 alb=vC.rgb*vC.rgb;vec3 La=vA*vA*${RN};vec3 e=vec3(0.);vec3 V=normalize(cameraPosition-vP);float dist=length(cameraPosition-vP);
  float glow=exp(-max(vP.z+31.-5.*step(-20.,vP.z),0.)/5.);vec3 sp=vec3(0.);
  if(vC.a>.5){vec2 c=vec2(vU.x,vU.y*5.);vec2 id=floor(c),f=fract(c),w=max(fwidth(c),vec2(1e-3));float fade=smoothstep(.62,.2,max(w.x,w.y));
   float gf=step(id.y,.5);float hw=mix(.17,.30,gf);vec2 lo=vec2(.5-hw,mix(.20,.06,gf)),hi=vec2(.5+hw,mix(.82,.80,gf));
   vec2 A=clamp((f-lo)/w+.5,0.,1.)*clamp((hi-f)/w+.5,0.,1.);float win=A.x*A.y;vec2 B=clamp((f-lo+.05)/w+.5,0.,1.)*clamp((hi+.05-f)/w+.5,0.,1.);float fr=B.x*B.y-win;
   float mul=clamp((abs(f.x-.5)-.012)/w.x+.5,0.,1.);float cor=clamp((.045-abs(f.y-.95))/w.y+.5,0.,1.);
   float sd=floor(vM*255.+.5);float r=hs(id+sd*1.37),r2=hs(id*1.7+sd*.73+5.);float on=step(r,mix(.17,.44,uNight)+gf*.35);
   vec3 warm=mix(vec3(1.,.46,.15),vec3(1.,.70,.36),r2)*(.35+1.5*r2*r2);win=mix(.2,win,fade);on=mix(.3,on,fade);
   vec2 Sq=clamp((f-vec2(lo.x-.13,lo.y))/w+.5,0.,1.)*clamp((vec2(hi.x+.13,hi.y)-f)/w+.5,0.,1.);float sh=max(Sq.x*Sq.y-win-fr*0.,0.)*step(.5,id.y)*step(id.y,3.5);float lat=.75+.25*step(.45,fract(f.y*34.));
   float rel=clamp((.012-abs(f.y-.03))/w.y+.5,0.,1.)+clamp((.10-abs(f.y-.13))/w.y+.5,0.,1.)*step(.55,fract(c.x*17.))*.6*step(abs(f.x-.5),.36)*step(1.5,id.y)*step(id.y,2.5);
   alb*=1.+(fr*.35+cor*.22)*fade;alb=mix(alb,mix(vec3(.10,.15,.15),vec3(.16,.17,.19),step(.5,fract(sd*.37)))*lat,sh*fade*.9);alb=mix(alb,vec3(.03),clamp(rel,0.,1.)*fade*.75*step(.5,id.y));alb*=mix(1.,.82+.36*ns(vU*vec2(3.,9.)),fade);
   vec3 R=reflect(-V,N);float F=.05+.75*pow(1.-clamp(dot(N,V),0.,1.),4.);
   alb=mix(alb,vec3(.018),win);sp=skyLow(normalize(vec3(R.xy,abs(R.z)+.05)))*F*win*(1.-on)*.9;e=warm*on*win*mul*uLamp*1.15;
  }else{float s=ns(vP.xy*1.4+vP.z*2.)*.5+ns(vP.xy*.25)*.5;alb*=.6+.5*s;vec3 R=reflect(-V,N);sp=skyLow(normalize(vec3(R.xy,abs(R.z)+.02)))*(.015+.22*pow(1.-clamp(dot(N,V),0.,1.),4.));}
  e+=alb*vec3(1.,.52,.2)*glow*uLamp*(.55+1.1*uNight);
  gl_FragColor=keluar(kabut(alb*La*uNat+sp+e,vP));}`,
    box(info.cbox),
    { defines: { KOTA: 1 }, side: T.DoubleSide },
  );
  M.lampu = mk(
    `uniform vec3 uLo,uHi;attribute vec4 aC;varying vec3 vP;varying vec4 vC;void main(){vP=mix(uLo,uHi,position);vC=aC;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    `varying vec3 vP;varying vec4 vC;void main(){vec3 c=vC.rgb*vC.rgb*${RE};float k=1.+.05*sin(uTime*9.+vP.x*7.+vP.y*3.);gl_FragColor=keluar(c*uLamp*k);}`,
    box(info.box),
    { side: T.DoubleSide },
  );
  M.kaca = mk(
    `uniform vec3 uLo,uHi;attribute vec4 aN;varying vec3 vP,vN;void main(){vP=mix(uLo,uHi,position);vN=aN.xyz;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    `varying vec3 vP,vN;void main(){vec3 V=normalize(cameraPosition-vP);vec3 N=normalize(vN);if(dot(N,V)<0.)N=-N;float w=ns(vP.yz*2.3+vP.x)*.012;N=normalize(N+vec3(0.,w,-w));float F=.045+.85*pow(1.-clamp(dot(N,V),0.,1.),5.);
   vec3 R=reflect(-V,N);vec3 c=env(R,.06)*F;if(uMir>.5){gl_FragColor=vec4(c,.05);return;}vec3 g0=vec3(.42);c=max(agx(g0+c*uExp)-agx(g0),0.);gl_FragColor=vec4(c*1.25,clamp(F*.75+.02,0.,1.));}`,
    box(info.box),
    {
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      blending: T.CustomBlending,
      blendSrc: T.OneFactor,
      blendDst: T.OneMinusSrcAlphaFactor,
    },
  );
  M.langit = mk(
    `varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;}`,
    `uniform sampler2D tL;varying vec3 vD;void main(){vec3 d=normalize(vD);float az=atan(d.x,d.y)/(2.*PI)+.5,el=degrees(asin(d.z));vec2 u=vec2(az,clamp((90.-el)/96.,0.,.999));
   vec2 gx=dFdx(u),gy=dFdy(u);gx.x-=floor(gx.x+.5);gy.x-=floor(gy.x+.5);vec3 c=textureGrad(tL,u,gx,gy).rgb;c=c*c*${RN};
   float n=uNight;float l=lum(c);c=mix(c,vec3(l)*vec3(.8,.9,1.25),n*.55)*1.12/(1.+l*.2)*uNat;
   vec2 q=vec2(az*900.,el*2.5);vec2 i=floor(q);float s=hs(i);if(n>.3&&s>.985){vec2 f=fract(q)-.5-(vec2(hs(i+7.),hs(i+3.))-.5)*.6;f.x*=cos(radians(el));c+=vec3(.55,.6,.8)*exp(-dot(f,f)*70.)*(s-.985)*66.*smoothstep(.3,1.,n)*smoothstep(4.,26.,el)*smoothstep(1.4,.5,l)*(.8+.2*sin(uTime*2.+s*900.));}
   gl_FragColor=keluar(c);}`,
    { tL: { value: tex.langit } },
    { side: T.BackSide, depthWrite: false },
  );
  M.sungai = mk(
    `varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
    `varying vec3 vP;void main(){vec3 V=normalize(cameraPosition-vP);vec2 p=vP.xy*.12;float a=ns(p+uTime*.12)-.5,b=ns(p*2.3-uTime*.17)-.5;vec3 N=normalize(vec3((a+b)*.10,(b-a)*.10,1.));vec3 R=reflect(-V,N);R.z=abs(R.z)+.01;
   float F=.03+.97*pow(1.-clamp(dot(N,V),0.,1.),4.);vec3 c=mix(vec3(.02,.03,.035)*uNat,skyLow(normalize(R)),clamp(F,0.,1.));gl_FragColor=keluar(kabut(c,vP));}`,
  );
  M.lantai = mk(
    `varying vec3 vP;varying vec4 vS;void main(){vP=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);vS=gl_Position;}`,
    `uniform sampler2D tD,tN,tR,lA,rA,lB,rB,tM;uniform float uPakaiM;varying vec3 vP;varying vec4 vS;
  void main(){vec2 uv=vP.xy/2.35;vec3 d=texture2D(tD,uv).rgb;d*=d;vec3 nm=texture2D(tN,uv).rgb;vec3 rr=texture2D(tR,uv).rgb;float h=nm.b;vec2 b=nm.rg*2.-1.;
   float big=ns(vP.xy*.42+7.)*.6+ns(vP.xy*1.3)*.4;float wet=smoothstep(.34,.72,big);float gen=smoothstep(.10,-.12,h-.42-.34*(wet-.55))*wet; // genangan tipis di sela batu
   float macro=.78+.5*ns(vP.xy*.9+2.);vec3 alb=d*vec3(1.06,.98,.90)*macro*1.55;
   vec3 V=normalize(cameraPosition-vP);float dist=length(cameraPosition-vP);float nk=mix(1.25,.7,wet)*mix(1.,.45,smoothstep(6.,26.,dist));
   vec3 N=normalize(vec3(b*nk,1.));N=normalize(mix(N,vec3(0,0,1),gen*.94));
   float ro=mix(mix(.62,.30,wet)*mix(.75,1.15,rr.r),.045,gen);alb*=mix(1.,.56,wet*.85);alb*=mix(1.,.55,gen);
   vec2 lu=(vP.xy-vec2(-6.5,-13.5))/vec2(13.5,28.6);vec3 Sa=texture2D(lA,lu).rgb,Ra=texture2D(rA,lu).rgb,Sb=texture2D(lB,lu).rgb,Rb=texture2D(rB,lu).rgb;Sa=Sa*Sa*${RN};Sb=Sb*Sb*${RL};
   vec3 w=vec3(dot(N,vec3(.8165,0.,.57735)),dot(N,vec3(-.40825,.70711,.57735)),dot(N,vec3(-.40825,-.70711,.57735)));w=max(w,0.);w*=w;
   vec3 La=Sa*3.*dot(w,Ra),Lb=Sb*3.*dot(w,Rb);float ao=mix(1.,rr.g,.9)*mix(.55,1.,smoothstep(.12,.5,h));vec3 E=(La*uNat+Lb*uLamp)*ao;
   float nv=clamp(dot(N,V),0.02,1.);float F=.04+(max(1.-ro,.04)-.04)*pow(1.-nv,5.);vec3 R=reflect(-V,N);R.z=abs(R.z);vec3 rf;
   if(uPakaiM>.5){vec2 s=vS.xy/vS.w*.5+.5;s.y=1.-s.y;float st=min(1.,3.2/dist);vec2 o;vec3 Vv=(viewMatrix*vec4(N.xy,0.,0.)).xyz;o=vec2(Vv.x*.20,Vv.z*.42)*mix(.35,1.,st);
    float lod=ro*5.2;float dy=ro*.10*mix(.35,1.,st);
    rf=textureLod(tM,s+o,lod).rgb*.36+textureLod(tM,s+o+vec2(0.,dy),lod).rgb*.22+textureLod(tM,s+o-vec2(0.,dy),lod).rgb*.22+textureLod(tM,s+o-vec2(0.,dy*2.2),lod+.5).rgb*.2;
   }else{vec3 P2=vP;float t=min((sign(R.x)*7.-P2.x)/(R.x+1e-4),(sign(R.y)*15.-P2.y)/(R.y+1e-4));vec3 hit=P2+R*max(t,0.);rf=env(normalize(hit-vec3(.6,1.2,2.)),ro);}
   rf=min(rf,vec3(mix(7.,3.,smoothstep(5.,18.,dist))));float oc=mix(clamp(lum(E)/.12,.25,1.),1.,gen);
   vec3 c=alb*E+rf*F*oc*mix(1.,1.15,gen);gl_FragColor=keluar(c);}`,
    {
      tD: { value: tex.bata_d },
      tN: { value: tex.bata_n },
      tR: { value: tex.bata_r },
      lA: { value: tex.lt_alam },
      rA: { value: tex.lr_alam },
      lB: { value: tex.lt_lampu },
      rB: { value: tex.lr_lampu },
      tM: { value: null },
      uPakaiM: { value: 0 },
    },
  );
  // cahaya pendar (sprite) : aS = ukuran meter, aW = warna
  M.pendar = mk(
    `attribute float aS;attribute vec3 aW;uniform vec2 uRes;uniform float uMin,uLamp,uNight,uTime;varying vec3 vW;void main(){vec4 v=viewMatrix*vec4(position,1.);float d=-v.z;v.xyz*=1.-min(.35/d,.5)*step(d,60.);gl_Position=projectionMatrix*v;
   float s=aS*projectionMatrix[1][1]*uRes.y*.5/max(d,.1);float f=exp(-max(d-30.,0.)*.0012);gl_PointSize=clamp(s,uMin,uRes.y*.6);vW=aW*f*uLamp*min(1.,s/uMin)*(1.+.04*sin(uTime*7.+position.x*5.));}`,
    `varying vec3 vW;void main(){vec2 p=gl_PointCoord*2.-1.;float r=dot(p,p);if(r>1.)discard;float k=1.-r;float g=k*k*k*.35+exp(-r*26.)*.65;gl_FragColor=vec4(vW*g,0.);}`,
    { uMin: { value: 2.5 } },
    { transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor },
  );
  M.kelopak = mk(
    `attribute vec4 aQ;varying vec3 vP;varying vec3 vW;uniform float uTime;void main(){float t=uTime*(.35+.25*aQ.w)+aQ.w*40.;vec3 p=aQ.xyz;p.z=5.2-mod(p.z+t*.55,5.2);p.x+=sin(t*1.1+aQ.w*20.)*.35+mod(t*.12+aQ.w*7.,2.)-1.;p.y+=cos(t*.8+aQ.w*11.)*.35;
   float a=t*2.3,b=t*1.7;mat2 A=mat2(cos(a),sin(a),-sin(a),cos(a)),B=mat2(cos(b),sin(b),-sin(b),cos(b));vec3 q=position*.022*(.7+.6*aQ.w);q.xz=A*q.xz;q.yz=B*q.yz;vP=p+q;vW=mix(vec3(.62,.42,.72),vec3(.78,.42,.16),step(.62,fract(aQ.w*7.)));gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    `varying vec3 vP,vW;void main(){vec3 E=env(vec3(0,0,1),1.)*.9;gl_FragColor=keluar(vW*vW*E*1.3);}`,
    {},
    { side: T.DoubleSide },
  );
  return M;
}
