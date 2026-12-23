// Lapisan hiasan: kelopak beterbangan, kelopak dan mawar utuh di lantai, mawar di pot, dan minuman di meja.
// Tidak ikut hitung cahaya Blender. Terangnya dibaca dari peta cahaya lantai dan benda di dekatnya,
// jadi isi berkas ini bisa diubah kapan saja dan langsung terlihat.
import * as T from 'three';
import { U, umum } from './bahan.js';

const ALAMAT = '../hiasan/';
const JUMLAH = {
  hemat: { udara: 260, lantai: 0.3 },
  sedang: { udara: 520, lantai: 0.62 },
  tinggi: { udara: 900, lantai: 1 },
};
const LANTAI = 4600; // kelopak di lantai pada mutu Tinggi
const acak = (b) => () => (b = (b * 16807) % 2147483647) / 2147483647;
const PI2 = Math.PI * 2;

// ---------- letak barang ----------
const meja = (J) => J.halang.filter((h) => h[2] === 0.72);
// gelas dan botol anggur lama yang diganti: [geser x, geser y, jari-jari] per jenis meja
const LAMA = {
  2: [
    [-0.15, 0.12],
    [0.14, -0.1],
    [0.03, 0.2, 0.05],
  ],
  3: [[-0.12, -0.14]],
};
// jenis, geser x, geser y, putar
const SAJI = {
  0: [['bock', 0.13, 0.17, 0]],
  1: [],
  2: [
    ['chope', -0.15, 0.1, 2.3],
    ['bock', 0.13, -0.12, 0],
    ['botol', 0.19, 0.09, 0.6],
    ['botol', 0.03, 0.2, 3.7],
  ],
  3: [
    ['sisa', -0.12, -0.14, 4],
    ['botol', -0.2, 0.06, 2.4],
  ],
};
const POT = [
  ...[0, 1, 3, 5, 7, 9].map((k) => ({ p: [6.6, -12.6 + 2.8 * k, 1.68], r: 0.3, n: 30, w: k % 3 })),
  { p: [1.2, 14.7, 2.13], r: 0.38, n: 46, w: 0 },
  { p: [-4.9, 14.7, 2.13], r: 0.38, n: 46, w: 1 },
];

// Buang segitiga lama yang sudah ada gantinya: daun kotak di lantai dan gelas anggur.
export function saring(ix, g, jenis, J) {
  if (jenis !== 'benda' && jenis !== 'kaca') return ix;
  const [lo, hi] = J.box,
    p = g.attributes.position.array,
    c = g.attributes.aC.array,
    I = ix.array,
    o = [];
  const X = (i, k) => lo[k] + ((hi[k] - lo[k]) * p[i * 4 + k]) / 65535;
  const lama = meja(J).flatMap((m, k) => (LAMA[k % 4] || []).map((q) => [m[0] + q[0], m[1] + q[1], q[2] || 0.0385]));
  for (let i = 0; i < I.length; i += 3) {
    const t = [I[i], I[i + 1], I[i + 2]],
      z = t.map((v) => X(v, 2));
    let buang = false;
    if (jenis === 'benda' && Math.max(...z) < 0.05 && Math.min(...z) > -0.03)
      buang = t.every((v) => Math.abs(c[v * 4 + 3] - 153) < 3);
    else if (jenis === 'benda' && Math.min(...z) > 1.38 && Math.max(...z) < 2.7) {
      const x = X(t[0], 0),
        y = X(t[0], 1),
        q = POT.find((o) => Math.hypot(o.p[0] - x, o.p[1] - y) < 0.5);
      // bunga kotak dibuang semua; daun kotak hanya disisakan di bagian dalam sebagai isi gelap
      if (q)
        buang =
          t.every((v) => Math.abs(c[v * 4 + 3] - 178.5) < 2) ||
          (t.every((v) => Math.abs(c[v * 4 + 3] - 140) < 2) &&
            Math.hypot(q.p[0] - x, q.p[1] - y, (q.p[2] - z[0]) / 0.75) > q.r * 0.8);
    } else if (Math.min(...z) > 0.7305 && Math.max(...z) < 1.2) {
      const x = X(t[0], 0),
        y = X(t[0], 1);
      buang = lama.some((q) => Math.hypot(q[0] - x, q[1] - y) < q[2]);
    }
    if (!buang) o.push(...t);
  }
  return o.length === I.length ? ix : new T.BufferAttribute(new I.constructor(o), 1);
}

// Cahaya yang sudah dihitung di dekat satu titik: [alam rgb, lampu rgb]
function cahayaDekat(petak, J, x, y, z, r, n) {
  const [lo, hi] = J.box,
    d = [0, 1, 2].map((k) => (hi[k] - lo[k]) / 65535),
    s = [0, 0, 0, 0, 0, 0];
  let b = 0;
  for (const o of petak) {
    if (o.material.userData.benda !== 1) continue;
    const c = o.userData.c;
    if (Math.hypot(c[0] - x, c[1] - y, c[2] - z) > c[3] + r) continue;
    const g = o.userData.g.attributes,
      p = g.position.array,
      N = g.aN.array,
      A = g.aLa.array,
      B = g.aLb.array;
    for (let i = 0; i < p.length; i += 4) {
      const e = Math.hypot(lo[0] + p[i] * d[0] - x, lo[1] + p[i + 1] * d[1] - y, lo[2] + p[i + 2] * d[2] - z);
      if (e > r) continue;
      const f = (N[i] * n[0] + N[i + 1] * n[1] + N[i + 2] * n[2]) / 127;
      if (f < 0.35) continue;
      const w = f * (1.05 - e / r);
      b += w;
      for (let k = 0; k < 3; k++) {
        s[k] += w * (A[i + k] / 255) ** 2;
        s[k + 3] += w * (B[i + k] / 255) ** 2;
      }
    }
  }
  return b ? s.map((v, k) => (v / b) * (k < 3 ? J.RN : J.RL)) : [0.3, 0.26, 0.28, 0.12, 0.07, 0.03];
}

// ---------- shader ----------
const arahCahaya = `
float ar(sampler2D e,vec3 n){return clamp((lum(textureLod(e,d2u(n),6.).rgb)+.02)/(lum(textureLod(e,d2u(vec3(0.,0.,1.)),6.).rgb)+.02),.3,1.8);}
vec3 kena(vec3 n,vec3 La,vec3 Lb){return La*uNat*ar(uEnvN,n)+Lb*uLamp*ar(uEnvL,n);}
`;
const buat = (v, f, u, o = {}) =>
  new T.ShaderMaterial({
    vertexShader: umum.replace('gl_FragCoord', 'position') + arahCahaya + v,
    fragmentShader: umum + arahCahaya + f,
    uniforms: { ...U, ...u },
    ...o,
  });

// Satu kelopak: helai melengkung, letaknya dihitung penuh di GPU.
// aQ = rumah xyz + acak, aW = jenis foto, ukuran, putar, sifat (0 diam, 1 ikut angin, 2 jatuh, 3 arus angin)
const kelopakV = (bayang) => `
uniform sampler2D lA,rA,lB,rB;attribute vec4 aQ,aW;attribute vec3 aLa,aLb;varying vec2 vU;varying vec3 vP,vE,vT;varying vec4 vC;varying float vH;
float angin(vec2 p){float a=ns(vec2(p.y*.13-uTime*.40,uTime*.05+p.x*.06));return smoothstep(.52,.86,a);}
mat3 pt(vec3 a,float s){float c=cos(s),q=sin(s),o=1.-c;a=normalize(a);return mat3(o*a.x*a.x+c,o*a.x*a.y+a.z*q,o*a.z*a.x-a.y*q,o*a.x*a.y-a.z*q,o*a.y*a.y+c,o*a.y*a.z+a.x*q,o*a.z*a.x+a.y*q,o*a.y*a.z-a.x*q,o*a.z*a.z+c);}
void main(){float r=aQ.w,r2=fract(r*57.31),r3=fract(r*131.7),r4=fract(r*311.9),kind=aW.w;
 vec3 P=aQ.xyz;float sk=1.,H=0.,guling=0.,g=0.;vec2 q=position.xy;
 vec3 sumbu=normalize(vec3(r2-.5,r3-.5,.25*(r4-.5)));
 if(kind<.5){g=angin(P.xy);}
 else if(kind<1.5){ // diam lama, lalu tertiup dan melompat maju mengikuti angin
  float L=5.+7.*r2,t=uTime/L+r3*9.,k=floor(t),f=fract(t),h=smoothstep(0.,.36,f);vec2 a=vec2(.38*(r4-.35),1.);
  P.xy+=a*(k+h)*(.9+1.5*r3);vec2 b=vec2(9.6,26.6),o=vec2(-3.4,-12.4);vec2 w=fract((P.xy-o)/b);P.xy=o+w*b;
  sk*=smoothstep(0.,.02,w.x)*smoothstep(1.,.98,w.x)*smoothstep(0.,.02,w.y)*smoothstep(1.,.98,w.y);
  float s=sin(3.14159*min(f/.36,1.));H=s*(.04+.55*r4*r4);guling=6.28318*h*(1.+floor(r2*2.99));g=s;}
 else if(kind<2.5){ // jatuh dari atas, mendarat, diam sebentar
  float v=.42+.3*r2,L=9.2/v,t=uTime/L+r*37.,k=floor(t),f=fract(t)*9.2;vec2 a=vec2(hs(vec2(k,r*913.)),hs(vec2(k+7.,r*517.)));
  float s=min(f/6.4,1.),u=s*6.4;P=vec3(mix(-5.6,6.9,a.x),mix(-14.,14.2,a.y),6.4-u);H=P.z;
  float e=1.-s*s*s;P.x+=(sin(u*1.35+r3*6.)*.42+cos(u*.6+r2*9.)*.3)*e+s*(r4*1.2-.3);P.y+=sin(u*1.1+r4*7.)*.4*e+s*(1.2+1.6*r2);P.x=max(P.x,-5.75);
  guling=(6.4-u)*(1.6+2.2*r4);sk=smoothstep(0.,.5,f)*smoothstep(9.2,8.7,f);g=.4*(1.-step(1.,s));}
 else if(kind>3.5){ // jatuh di sekitar pemain, supaya selalu ada yang lewat dekat mata
  vec3 b=vec3(9.,9.,4.6);float v=.35+.3*r2;vec3 a=vec3(aQ.xy*b.xy+vec2(sin(uTime*.7+r*40.)*.5+uTime*(r4*.3-.05),uTime*(.35+.35*r3)+cos(uTime*.6+r*60.)*.4),-uTime*v+r*77.);
  P.xy=cameraPosition.xy+(fract((a.xy-cameraPosition.xy)/b.xy)-.5)*b.xy;float w=fract(a.z/b.z);P.z=w*b.z;H=P.z;guling=uTime*(1.8+2.4*r4)+r*90.;vec2 e=abs(P.xy-cameraPosition.xy);
  sk=smoothstep(0.,.05,w)*smoothstep(1.,.9,w)*smoothstep(4.5,4.,max(e.x,e.y))*step(-5.75,P.x)*step(-13.,P.y);if(P.x>6.7||P.y>14.7)sk*=smoothstep(.3,.9,P.z);sk*=smoothstep(.25,.6,length(P-cameraPosition));}
 else{ // arus: kelopak berbaris mengikuti hembusan panjang di atas teras
  float s=fract(uTime*(.030+.006*r2)+r),y=mix(-15.,17.,s),n=floor(r2*2.99);
  float z=.95+.75*sin(y*.34+uTime*.13+n*2.1)+.55*sin(y*.17+n*4.);vec2 c=vec2(1.2+2.6*sin(y*.19+n*2.4+uTime*.05),max(z,.18));
  float w=uTime*(.9+.8*r3)+r4*6.283+y*.8,R=.1+.75*r4*r4+.25*r3;P=vec3(c.x+cos(w)*R,y+(r3-.5)*1.5,max(c.y+sin(w)*R*.7,.03));H=P.z;
  guling=uTime*(2.+3.*r3)+r*40.;sk=smoothstep(.12,.4,ns(vec2(y*.21-uTime*.55,n*7.+uTime*.03)))*smoothstep(0.,.05,s)*smoothstep(1.,.94,s);}
 float S=aW.y*sk,cu=mix(.12,.46,r2)*(1.+.5*g),ro=.36*r3*r3; // lengkung cawan dan ujung menggulung
 float t=max(q.y-.2,0.),z=cu*(q.x*q.x*.75+.3*q.y*q.y)+ro*t*t*1.6;vec3 n=normalize(vec3(-cu*1.5*q.x,-cu*.6*q.y-ro*3.2*t,1.));
 float balik=step(.62,r4);vec3 l=vec3(q,z);if(balik>.5){l.z=cu*.62+ro*.35-l.z;l.x=-l.x;n=vec3(n.x,-n.y,n.z);n.xy*=-1.;n.x=-n.x;}
 float dn=kind<1.5?1.:smoothstep(.5,0.,H);
 mat3 M=pt(vec3(cos(aW.z),sin(aW.z),0.),(r3-.5)*.26*dn+g*.5*sin(uTime*(11.+5.*r2)+r*50.)*step(kind,.5));
 float cz=cos(aW.z),sz=sin(aW.z);M=M*mat3(cz,sz,0.,-sz,cz,0.,0.,0.,1.);if(guling!=0.)M=pt(sumbu,guling)*M;
 vec3 d=M*l*S;vec3 N=normalize(M*n);
 vec2 lp=P.xy;
 vec2 lu=(clamp(lp,vec2(-6.2,-13.3),vec2(6.5,14.4))-vec2(-6.5,-13.5))/vec2(13.5,28.6);
 vec3 a=textureLod(lA,lu,0.).rgb,b=textureLod(lB,lu,0.).rgb;vec3 La=a*a*RN*dot(textureLod(rA,lu,0.).rgb,vec3(1.)),Lb=b*b*RL*dot(textureLod(rB,lu,0.).rgb,vec3(1.));
 float up=smoothstep(0.,2.5,H);La=mix(La,textureLod(uEnvN,d2u(vec3(0.,0.,1.)),6.).rgb,up*.7);Lb=mix(Lb,textureLod(uEnvL,d2u(vec3(0.,0.,1.)),6.).rgb,up*.5);
 if(aLa.x>0.){La=aLa;Lb=aLb;}
 vE=kena(N,La,Lb);vT=kena(-N,La,Lb);
 vU=(vec2(mod(aW.x,4.),floor(aW.x/4.))*.25)+vec2(q.x*.5+.5,.5-q.y*.5)*.25;
 float m=fract(r*733.1);vC=m<.60?vec4(1.,1.,1.,0.):m<.76?vec4(.52,.34,.42,0.):m<.90?vec4(1.,.66,.70,.62):m<.96?vec4(1.,.90,.82,.92):vec4(.60,.46,.86,.86);
 vH=H;
${
  bayang
    ? ` vP=vec3(P.xy+d.xy*(1.16+H*2.)+vec2(.05,.03)*S,aQ.z>.5&&kind<.5?aQ.z-.002:.0025);`
    : ` float lt=aQ.z>.5&&kind<.5?aQ.z:0.;float dasar=kind<1.5?.003+lt:.003;vP=vec3(P.xy,max(kind<1.5?H:P.z,0.)+dasar)+d;vP.z=max(vP.z,lt+.0025);`
}
 gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;

const kelopakF = `
uniform sampler2D tB;uniform float uAA;varying vec2 vU;varying vec3 vP,vE,vT;varying vec4 vC;varying float vH;
void main(){vec4 x=texture2D(tB,vU);float w=fwidth(x.a);float a=clamp((x.a-.42)/max(w,.02)+.5,0.,1.);if(a<mix(.5,.02,uAA))discard;
 vec3 al=x.rgb*x.rgb;float l=lum(al);al=mix(al,vec3(clamp(l*2.6+.16,0.,.92)),vC.a)*vC.rgb;
 vec3 E=gl_FrontFacing?vE:vT,B=gl_FrontFacing?vT:vE;
 vec3 c=al*(E*1.3+B*.6*(.35+al));gl_FragColor=vec4(keluar(c).rgb,a);}`;
const bayangF = `
uniform sampler2D tB;varying vec2 vU;varying vec3 vP,vE,vT;varying vec4 vC;varying float vH;
void main(){float a=texture2D(tB,vU,2.6).a;a=smoothstep(.05,.95,a)*.62*exp(-vH*14.);if(a<.01)discard;gl_FragColor=vec4(0.,0.,0.,a);}`;

const mawarV = `
attribute vec4 aP,aD;attribute vec3 aLa,aLb;varying vec2 vU;varying vec3 vN,vP,vA,vB;varying float vR,vJ;
void main(){vec3 n=normalize(aD.xyz);vec3 u=normalize(cross(vec3(0.,.01,1.),n)),v=cross(n,u);float a=aP.w*71.,c=cos(a),s=sin(a);vec3 U1=u*c+v*s,V1=v*c-u*s;
 vec2 q=position.xy;float r=min(length(q),1.2);float S=.046+.020*fract(aP.w*37.);float z=.62*(1.-r*r)+.10*sin(atan(q.y,q.x)*5.+a)*r*r;
 vec3 g=normalize(vec3(q*1.1,1.));float ay=sin(uTime*1.3+aP.y*2.+a)*.004;vP=aP.xyz+(U1*q.x+V1*q.y+n*z)*S+vec3(ay,ay*.6,0.);vN=normalize(U1*g.x+V1*g.y+n*g.z);
 vR=r;vJ=aD.w;vA=aLa;vB=aLb;vU=vec2(step(.5,fract(aP.w*13.))*.5,.5)+vec2(q.x*.5+.5,.5-q.y*.5)*.5;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
const mawarF = `
uniform sampler2D tB;uniform float uAA;varying vec2 vU;varying vec3 vN,vP,vA,vB;varying float vR,vJ;
void main(){vec4 x=texture2D(tB,vU);float w=fwidth(x.a);float a=clamp((x.a-.45)/max(w,.02)+.5,0.,1.);if(a<mix(.5,.02,uAA))discard;vec3 al=x.rgb*x.rgb;float l=lum(al);
 vec4 t=vJ<.5?vec4(1.35,1.2,1.2,0.):vJ<1.5?vec4(1.,.58,.66,.72):vec4(1.,.90,.74,.95);al=mix(al,vec3(clamp(l*(vU.x>.5?13.:5.)+.12,0.,.9)),t.a)*t.rgb;
 vec3 N=normalize(vN);al*=mix(1.,.72,smoothstep(.55,1.05,vR));vec3 E=kena(N,vA,vB);gl_FragColor=vec4(keluar(al*E*1.15+al*al*kena(-N,vA,vB)*.3).rgb,a);}`;

// Mawar utuh yang jatuh di lantai. aP = x, y, arah, acak; aS = ukuran, panjang tangkai, kemiringan, warna + 10 bila terguling angin.
const jatuhV = (bayang) => `
uniform sampler2D lA,rA,lB,rB;attribute vec4 aP,aS;attribute vec3 aN,aU;varying vec3 vU,vN,vP,vA,vB;varying float vJ,vZ;
mat3 pt(vec3 a,float s){float c=cos(s),q=sin(s),o=1.-c;return mat3(o*a.x*a.x+c,o*a.x*a.y+a.z*q,o*a.z*a.x-a.y*q,o*a.x*a.y-a.z*q,o*a.y*a.y+c,o*a.y*a.z+a.x*q,o*a.z*a.x+a.y*q,o*a.y*a.z-a.x*q,o*a.z*a.z+c);}
void main(){float S=aS.x,l=aS.y,r=aP.w,r2=fract(r*57.3),r3=fract(r*131.7),h=S*.88*max(.95*cos(aS.z)-.15*sin(aS.z),.1*cos(aS.z)+.8*sin(aS.z)),H=0.,sk=1.;vec2 P=aP.xy;mat3 G=mat3(1.);
 if(aS.w>9.5){ // diam, lalu didorong hembusan dan menggelinding
  float L=7.+6.*r2,t=uTime/L+r3*9.,k=floor(t),f=fract(t),g=smoothstep(0.,.42,f),D=.55+.5*r3,d=(k+g)*D;
  P+=vec2(.12*(r2-.5),1.)*d;float w=fract((P.y+12.4)/26.4);P.y=w*26.4-12.4;P.x=clamp(P.x-floor((P.x+.6)/4.6)*4.6,-.6,4.);sk=smoothstep(0.,.02,w)*smoothstep(1.,.98,w);
  float a=min(f/.42,1.);H=abs(sin(a*9.42))*.018*(1.-a)*step(f,.42);G=pt(vec3(-1.,0.,0.),d/h);}
 float c=cos(aP.z),q=sin(aP.z),ce=cos(aS.z),se=sin(aS.z);vec3 Z=vec3(c*ce,q*ce,se),X=vec3(-q,c,0.),Y=cross(Z,X);
 vec3 p=position;float u=0.;if(aU.z>1.5){u=clamp(-p.z,0.,1.);float n=1.-step(2.5,aU.z);p.xy+=vec2(.16*(r2-.5),.05)*l*4.*u*(1.-u);p.z=-.45-u*(l+.05);if(n<.5){float b=step(1.6,l);p.xy*=b;}}
 else{float a=r*71.,ca=cos(a),sa=sin(a);p.xy=mat2(ca,sa,-sa,ca)*p.xy;}
 vec3 n=aN;if(aU.z<1.5){float a=r*71.,ca=cos(a),sa=sin(a);n.xy=mat2(ca,sa,-sa,ca)*n.xy;}
 vec3 d=G*(X*p.x+Y*p.y+Z*p.z)*S*sk;vN=G*(X*n.x+Y*n.y+Z*n.z);
 vec2 lu=(clamp(P,vec2(-6.2,-13.3),vec2(6.5,14.4))-vec2(-6.5,-13.5))/vec2(13.5,28.6);
 vec3 a=textureLod(lA,lu,0.).rgb,b=textureLod(lB,lu,0.).rgb;vA=a*a*RN*dot(textureLod(rA,lu,0.).rgb,vec3(1.));vB=b*b*RL*dot(textureLod(rB,lu,0.).rgb,vec3(1.));
 vU=aU;if(aU.z<.5)vU.x+=.5*step(.5,r3);vJ=mod(aS.w,10.);vZ=(h+d.z)/S;
${bayang ? ' vP=vec3(P+d.xy*(1.+H*6.)+vec2(.10,.06)*S,.0028);vZ=H;' : ' vP=vec3(P,h+H)+d;vP.z=max(vP.z,.003);'}
 gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
const jatuhF = `
uniform sampler2D tB;uniform float uAA;varying vec3 vU,vN,vP,vA,vB;varying float vJ,vZ;
void main(){vec3 al=vec3(.075,.11,.03);float a=1.;
 if(vU.x>-.5&&(vU.z<1.5||vU.z>2.5)){vec4 x=texture2D(tB,vU.xy);float w=fwidth(x.a);a=clamp((x.a-.45)/max(w,.02)+.5,0.,1.);if(a<mix(.5,.02,uAA))discard;al=x.rgb*x.rgb;
  float l=lum(al);if(vU.z>2.5)al*=vec3(.62,.62,.5);else if(vU.z<.5){vec4 t=vJ<.5?vec4(1.35,1.2,1.2,0.):vJ<1.5?vec4(1.,.58,.66,.72):vec4(1.,.90,.74,.95);al=mix(al,vec3(clamp(l*(vU.x>.5?13.:5.)+.12,0.,.9)),t.a)*t.rgb;}
  else{vec4 t=vJ<.5?vec4(.92,.8,.8,0.):vJ<1.5?vec4(1.,.58,.66,.62):vec4(1.,.90,.76,.92);al=mix(al,vec3(clamp(l*2.6+.16,0.,.92)),t.a)*t.rgb;}}
 vec3 N=normalize(vN);N*=dot(N,cameraPosition-vP)<0.?-1.:1.;
 vec3 E=kena(N,vA,vB),B=kena(-N,vA,vB);gl_FragColor=vec4(keluar((al*E*1.2+al*(.3+al)*B*.35)*mix(.38,1.,smoothstep(0.,1.1,vZ))).rgb,a);}`;
const jatuhB = `
varying vec3 vU,vN,vP,vA,vB;varying float vJ,vZ;
void main(){float a=vU.z<1.5?smoothstep(1.,.25,length(vU.xy))*.88:smoothstep(1.,.2,abs(vU.x))*.42;a*=exp(-vZ*22.);if(a<.01)discard;gl_FragColor=vec4(0.,0.,0.,a);}`;

const daunV = `
attribute vec4 aP,aD;attribute vec3 aLa,aLb;varying vec2 vU;varying vec3 vE,vT,vP;
void main(){float r=aP.w,r2=fract(r*71.7),r3=fract(r*197.3);vec3 d=normalize(aD.xyz);vec3 a=normalize(vec3(r-.5,r2-.5,r3-.35));vec3 t=normalize(d*.55+a*1.1),n=normalize(d+a.zxy*.5-t*dot(d+a.zxy*.5,t)),u=cross(t,n);
 vec2 q=position.xy;float S=.036+.020*r2;vec3 l=vec3(q.x,q.y+.6,abs(q.x)*.32-q.y*q.y*.22);float ay=sin(uTime*1.7+r*50.+aP.y)*.05;l.z+=ay*(q.y+1.);
 vP=aP.xyz+(u*l.x+t*l.y+n*l.z)*S;vec3 N=normalize(n-u*sign(q.x)*.28+t*q.y*.4);float o=aD.w;vE=kena(N,aLa,aLb)*o;vT=kena(-N,aLa,aLb)*o;vU=vec2(.5+.25*step(.5,r3),.25)+vec2(q.x*.5+.5,.5-q.y*.5)*.25;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
const daunF = `
uniform sampler2D tB;uniform float uAA;varying vec2 vU;varying vec3 vE,vT,vP;
void main(){vec4 x=texture2D(tB,vU);float w=fwidth(x.a);float a=clamp((x.a-.45)/max(w,.02)+.5,0.,1.);if(a<mix(.5,.02,uAA))discard;vec3 al=x.rgb*x.rgb*vec3(.62,.62,.50);
 vec3 E=gl_FrontFacing?vE:vT,B=gl_FrontFacing?vT:vE;gl_FragColor=vec4(keluar(al*E+al*vec3(1.3,1.2,.5)*B*.45).rgb,a);}`;

// aT = u, v, jenis, jari-jari. Jenis: 0 bir, 1 busa samping, 2 busa atas, 3 permukaan bir, 4 kaca botol, 5 label, 6 tatakan, 7 porselen, 8 kawat
const isiV = `
attribute vec4 aT,aS;attribute vec3 aN,aLa,aLb;varying vec3 vP,vN,vA,vB;varying vec4 vT,vS;
void main(){vS=aS;vP=position;vN=aN;vT=aT;vA=aLa;vB=aLb;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`;
// pantulan kecil dan tajam dari lampu terkuat di dekatnya
const sorot = `varying vec4 vS;vec3 sorot(vec3 N,vec3 V,float t){vec3 l=normalize(vS.xyz-vP),h=normalize(l+V);return vec3(1.,.66,.34)*vS.w*uLamp*(pow(max(dot(N,h),0.),t)+.25*pow(max(dot(N,h),0.),t*.12));}`;
const isiF = `
uniform sampler2D tBusa,tMuka,tLabel;varying vec3 vP,vN,vA,vB;varying vec4 vT;
${sorot}
vec3 tembus(vec3 N,vec3 V,float R,vec3 k,out float L){vec3 n=normalize(vec3(N.xy,1e-4));vec3 d=refract(-V,N,1./1.34);float h=max(1.-d.z*d.z,.05);L=min(2.*R*max(-dot(d,n),.04)/h,R*5.);
 vec3 q=n*R+d*L;vec3 e=normalize(vec3(q.xy,1e-4));vec3 o=refract(d,-e,1.34);if(dot(o,o)<.1)o=reflect(d,-e);return env(normalize(o),.16)*exp(-L*k);}
void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vP);if(dot(N,V)<0.)N=-N;float j=floor(vT.z+.5);vec3 E=kena(N,vA,vB);vec3 c;
 float F=.03+.97*pow(1.-clamp(dot(N,V),0.,1.),5.);
 if(j<.5){float L;vec3 K=vec3(4.,19.,78.);vec3 b=tembus(N,V,vT.w,K,L);vec3 T1=exp(-(L*.35+.012)*K);
  float nv=clamp(dot(N,V),0.,1.);c=b*1.15*mix(.35,1.,smoothstep(0.,.45,nv))+T1*vec3(1.,.86,.55)*E*.24*mix(.6,1.,nv);c*=mix(.62,1.12,smoothstep(0.,.75,vT.y));c+=vec3(.95,.52,.10)*E*.28*smoothstep(.86,1.,vT.y);
  vec2 g=vec2(vT.x*78.,vP.z/.0042);float col=floor(g.x),ph=hs(vec2(col,3.));g.y-=uTime*(3.+4.*ph)+ph*40.;vec2 id=vec2(col,floor(g.y));float h=hs(id+.5);vec2 f=fract(g)-.5;f.x+=(h-.5)*.5;
  float r=.08+.2*hs(id+9.)*hs(id+4.)*2.,dd=length(f*vec2(1.,1.15));float w=fwidth(dd)+.02;float ring=smoothstep(w,0.,abs(dd-r*.8)-.03)*step(.62,h)*step(.4,ph);
  float px=clamp(1.6-fwidth(g.x)*2.2,0.,1.);c+=ring*px*(b+E*vec3(.9,.7,.4))*.42;}
 else if(j<1.5){vec3 t=texture2D(tBusa,vec2(vT.x*4.,vT.y)).rgb;t*=t;vec3 al=min(t*1.55*vec3(1.,.965,.88),vec3(.95));c=al*(E*.92+kena(vec3(0.,0.,1.),vA,vB)*.16)+vec3(.8,.4,.08)*E*.18*smoothstep(.75,1.,vT.y);}
 else if(j<2.5){vec2 p=vT.xy/.030;p.x=abs(fract(p.x*.5)*2.-1.);p.y=.10+.6*abs(fract(p.y*.5)*2.-1.);vec3 t=texture2D(tBusa,p).rgb;t*=t;float r=length(vT.xy)/vT.w;
  c=min(t*1.62*vec3(1.,.97,.90),vec3(.95))*E*mix(1.08,.66,smoothstep(.72,1.,r));}
 else if(j<3.5){vec3 t=texture2D(tMuka,vT.xy).rgb;t*=t;float bu=smoothstep(.10,.45,t.b);c=t*E*mix(.75,1.1,bu)+env(reflect(-V,N),.08)*F*(1.-bu);}
 else if(j<4.5){float L;vec3 b=tembus(N,V,vT.w,vec3(20.,52.,170.),L);float f=.05+.95*pow(1.-clamp(dot(N,V),0.,1.),4.);
  c=b*1.1+vec3(.010,.0045,.001)*E+env(reflect(-V,N),.02)*f*1.2+sorot(N,V,900.);}
 else if(j<5.5){vec3 t=texture2D(tLabel,vec2(vT.x*.5,vT.y*.75)).rgb;c=t*t*.92*E*(.94+.1*ns(vP.xz*900.))+env(reflect(-V,N),.5)*F*.25;}
 else if(j<6.5){vec3 t=texture2D(tLabel,vec2(.5+vT.x*.5,vT.y*.667)).rgb;c=t*t*.85*E;}
 else if(j<7.5){c=vec3(.78,.75,.69)*E+env(reflect(-V,N),.12)*F;}
 else{c=env(reflect(-V,N),.3)*vec3(.62,.56,.47);}
 gl_FragColor=keluar(c);}`;
const kacaF = `
uniform sampler2D tEmbun;varying vec3 vP,vN,vA,vB;varying vec4 vT;${sorot}
void main(){vec3 V=normalize(cameraPosition-vP),N=normalize(vN);if(dot(N,V)<0.)N=-N;float e=0.;
 if(vT.z>.5&&vT.z<1.5){vec2 u=vec2(vT.x*3.,vT.y);e=texture2D(tEmbun,u).r;float dx=e-texture2D(tEmbun,u+vec2(.006,0.)).r,dy=e-texture2D(tEmbun,u+vec2(0.,.004)).r;
  vec3 t=normalize(vec3(-N.y,N.x,1e-4));N=normalize(N+t*dx*.9+vec3(0.,0.,1.)*dy*.9);}
 float nv=clamp(dot(N,V),0.,1.),F=.05+.95*pow(1.-nv,4.);vec3 c=env(reflect(-V,N),.02)*F*1.2+sorot(N,V,700.)*.8+kena(N,vA,vB)*e*.12;
 // kaca tebal (gagang, kaki): terang dari belakang yang dibengkokkan
 float tb=step(1.5,vT.z);vec3 d=refract(-V,N,.66);c+=env(normalize(d),.12)*tb*.42*smoothstep(0.,.5,nv)+env(vec3(-V.xy,abs(V.z)),.2)*.16*pow(1.-nv,2.);
 vec3 g0=vec3(.42);c=max(agx(g0+c*uExp)-agx(g0),0.);gl_FragColor=vec4(c*1.35,clamp(F*.22+.02+e*.10+tb*.14,0.,1.));}`;
const alasF = `
varying vec3 vP,vN,vA,vB;varying vec4 vT;
void main(){float r=length(vT.xy);if(r>1.)discard;float k=pow(1.-r,1.6);vec3 E=kena(vec3(0.,0.,1.),vA,vB);float t=smoothstep(.55,0.,length(vT.xy-vec2(.32,.18)))*vT.z;
 gl_FragColor=vec4(agx(vec3(.9,.42,.05)*E*uExp*.55)*t*.55,k*.8);}`;

// ---------- bentuk minuman ----------
class Kisi {
  constructor(rinci = 1) {
    this.rinci = rinci;
    this.p = [];
    this.n = [];
    this.t = [];
    this.l = [];
    this.s = [];
    this.lampu = [0, 0, 9, 0]; // lampu terkuat di dekat benda
    this.i = [];
  }
  // permukaan f(u,v) -> [x,y,z], normal dari selisih kecil
  tambah(f, nu, nv, jenis, uv, m, L) {
    nu = nu > 4 ? Math.max(6, Math.round(nu * this.rinci)) : nu;
    nv = nv > 4 ? Math.max(4, Math.round(nv * this.rinci)) : nv;
    const a = this.p.length / 3,
      e = 1e-3,
      c = Math.cos(m[3]),
      s = Math.sin(m[3]);
    const pt = (q) => [m[0] + c * q[0] - s * q[1], m[1] + s * q[0] + c * q[1], m[2] + q[2]];
    for (let j = 0; j <= nv; j++)
      for (let i = 0; i <= nu; i++) {
        const u = i / nu,
          v = j / nv,
          v1 = Math.min(v + e, 1),
          v0 = Math.max(v - e, 0);
        const P = new T.Vector3(...pt(f(u, v))),
          x = new T.Vector3(...pt(f(u + e, v))).sub(new T.Vector3(...pt(f(u - e, v)))),
          y = new T.Vector3(...pt(f(u, v1))).sub(new T.Vector3(...pt(f(u, v0))));
        const N = x.cross(y);
        if (N.length() < 1e-14) N.set(0, 0, 1);
        N.normalize();
        this.p.push(P.x, P.y, P.z);
        this.n.push(N.x, N.y, N.z);
        this.t.push(...uv(u, v), jenis, m[4] || 0);
        this.l.push(...L);
        this.s.push(...this.lampu);
      }
    for (let j = 0; j < nv; j++)
      for (let i = 0; i < nu; i++) {
        const k = a + j * (nu + 1) + i;
        this.i.push(k, k + 1, k + nu + 1, k + 1, k + nu + 2, k + nu + 1);
      }
  }
  jadi() {
    const g = new T.BufferGeometry(),
      f = (n, a, k) => g.setAttribute(n, new T.Float32BufferAttribute(a, k));
    f('position', this.p, 3);
    f('aN', this.n, 3);
    f('aT', this.t, 4);
    f('aS', this.s, 4);
    f(
      'aLa',
      this.l.filter((_, i) => i % 6 < 3),
      3,
    );
    f(
      'aLb',
      this.l.filter((_, i) => i % 6 > 2),
      3,
    );
    g.setIndex(this.i);
    return g;
  }
}
// garis profil [r, z] dihaluskan antar titik; titik kembar = sudut tajam
const profil = (P) => (v) => {
  const x = v * (P.length - 1),
    i = Math.min(P.length - 2, Math.floor(x)),
    f = x - i;
  return [P[i][0] + (P[i + 1][0] - P[i][0]) * f, P[i][1] + (P[i + 1][1] - P[i][1]) * f];
};
const halus = (P, n) => {
  const c = new T.CatmullRomCurve3(
    P.map((q) => new T.Vector3(q[0], q[1], 0)),
    false,
    'centripetal',
  );
  return c.getPoints(n).map((q) => [Math.max(q.x, 0), q.y]);
};
const putar = (P, lekuk) => {
  const f = profil(P);
  return (u, v) => {
    const [r, z] = f(v),
      a = u * PI2,
      k = lekuk ? lekuk(a, z) : 1;
    return [Math.cos(a) * r * k, Math.sin(a) * r * k, z];
  };
};
const pipa = (P, r, gepeng = 1) => {
  const c = new T.CatmullRomCurve3(P.map((q) => new T.Vector3(...q)));
  return (u, v) => {
    const p = c.getPoint(v),
      t = c.getTangent(v),
      b = new T.Vector3(0, 1, 0),
      n = new T.Vector3().crossVectors(b, t).normalize(),
      a = u * PI2;
    return p
      .addScaledVector(n, Math.cos(a) * r)
      .addScaledVector(b, Math.sin(a) * r * gepeng)
      .toArray();
  };
};
const uv = (u, v) => [u, v];
const GELAS = {
  // kaca luar, isi cairan (bawah, garis busa, puncak busa)
  chope: {
    luar: [
      [0.036, 0],
      [0.041, 0.004],
      [0.0415, 0.03],
      [0.042, 0.08],
      [0.0425, 0.132],
    ],
    z: [0.013, 0.1, 0.127],
  },
  sisa: {
    luar: [
      [0.036, 0],
      [0.041, 0.004],
      [0.0415, 0.03],
      [0.042, 0.08],
      [0.0425, 0.132],
    ],
    z: [0.013, 0.066, 0.07],
  },
  bock: {
    luar: [
      [0.013, 0.028],
      [0.026, 0.046],
      [0.0345, 0.075],
      [0.0365, 0.105],
      [0.0345, 0.14],
      [0.0325, 0.172],
    ],
    z: [0.036, 0.137, 0.169],
  },
};

function gelas(isi, kaca, jenis, m, L) {
  const G = GELAS[jenis],
    luar = halus(G.luar, 14),
    [z0, z1, z2] = G.z,
    tebal = 0.0022,
    chope = jenis !== 'bock';
  const rz = (z) => {
    const i = Math.max(
        1,
        luar.findIndex((q) => q[1] >= z),
      ),
      a = luar[i - 1],
      b = luar[i];
    return a[0] + ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1] || 1) - tebal;
  };
  const cincin = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => a + ((b - a) * i) / n).map((z) => [rz(z), z]);
  const R = rz((z0 + z1) / 2);
  // bir
  isi.tambah(putar([[0, z0], ...cincin(z0 + 0.001, z1, 8)]), 32, 9, 0, uv, [...m, R], L);
  if (jenis === 'sisa') {
    isi.tambah(
      putar([
        [0, z1],
        [rz(z1) * 0.5, z1],
        [rz(z1), z1 + 0.0012],
      ]),
      32,
      2,
      3,
      (u, v) => [0.5 + 0.485 * v * Math.cos(u * PI2), 0.5 + 0.485 * v * Math.sin(u * PI2)],
      m,
      L,
    );
    // sisa busa yang menempel di dinding gelas
    isi.tambah(
      (u, v) => {
        const a = u * PI2,
          z = z1 + v * (0.008 + 0.012 * Math.max(0, Math.sin(a * 2 + 1) * Math.sin(a * 5)));
        return [Math.cos(a) * rz(z), Math.sin(a) * rz(z), z];
      },
      48,
      2,
      1,
      (u, v) => [u, 0.1 + 0.6 * v],
      m,
      L,
    );
  } else {
    isi.tambah(putar(cincin(z1, z2 - 0.004, 3)), 32, 3, 1, (u, v) => [u, 1 - v], m, L);
    const rt = rz(z2 - 0.004);
    isi.tambah(
      (u, v) => {
        const a = u * PI2,
          k = 1 - v,
          b = 0.0011 * Math.sin(a * 3 + 1) * k + 0.0008 * Math.sin(a * 7) * k * k;
        return [Math.cos(a) * rt * k, Math.sin(a) * rt * k, z2 - 0.004 + 0.0075 * (1 - k ** 3) + b * (1 - k)];
      },
      32,
      6,
      2,
      (u, v) => [Math.cos(u * PI2) * rt * (1 - v), Math.sin(u * PI2) * rt * (1 - v)],
      [...m, rt],
      L,
    );
  }
  // kaca: dinding luar, bibir, dinding dalam yang kosong
  const lekuk = chope
    ? (a, z) =>
        1 -
        0.05 *
          Math.abs(Math.sin(a * 5)) ** 0.7 *
          T.MathUtils.smoothstep(z, 0.004, 0.02) *
          (1 - T.MathUtils.smoothstep(z, 0.075, 0.095))
    : null;
  kaca.tambah(putar(luar, lekuk), chope ? 60 : 36, 14, 1, (u, v) => [u, 1 - v], m, L);
  const top = luar.at(-1);
  kaca.tambah(
    putar([
      [top[0], top[1]],
      [top[0] - 0.0006, top[1] + 0.0012],
      [top[0] - 0.0016, top[1] + 0.0012],
      [top[0] - tebal, top[1]],
    ]),
    36,
    3,
    0,
    uv,
    m,
    L,
  );
  kaca.tambah(putar(cincin(z2, top[1], 3)), 32, 3, 0, uv, m, L);
  if (chope) {
    kaca.tambah(
      pipa(
        [
          [0.0405, 0, 0.108],
          [0.058, 0, 0.113],
          [0.0735, 0, 0.098],
          [0.075, 0, 0.066],
          [0.066, 0, 0.036],
          [0.0405, 0, 0.028],
        ],
        0.0058,
        1.35,
      ),
      10,
      20,
      2,
      uv,
      m,
      L,
    );
    kaca.tambah(
      putar([
        [0, 0.001],
        [0.036, 0.001],
      ]),
      24,
      1,
      0,
      uv,
      m,
      L,
    );
  } else
    kaca.tambah(
      putar(
        halus(
          [
            [0.034, 0],
            [0.034, 0.002],
            [0.02, 0.005],
            [0.0065, 0.011],
            [0.0058, 0.02],
            [0.013, 0.028],
          ],
          12,
        ),
      ),
      32,
      12,
      2,
      uv,
      m,
      L,
    );
}

function botol(isi, m, L) {
  const P = halus(
    [
      [0.031, 0],
      [0.0345, 0.004],
      [0.035, 0.03],
      [0.035, 0.115],
      [0.0335, 0.142],
      [0.022, 0.172],
      [0.0145, 0.195],
      [0.0132, 0.232],
    ],
    26,
  );
  isi.tambah(putar(P), 28, 26, 4, uv, [...m, 0.033], L);
  isi.tambah(
    putar([
      [0.0132, 0.232],
      [0.0162, 0.233],
      [0.0162, 0.243],
      [0.0125, 0.244],
    ]),
    24,
    3,
    4,
    uv,
    [...m, 0.015],
    L,
  );
  isi.tambah(
    putar(
      halus(
        [
          [0.0125, 0.244],
          [0.0135, 0.247],
          [0.0125, 0.256],
          [0.006, 0.2595],
          [0, 0.26],
        ],
        8,
      ),
    ),
    20,
    8,
    7,
    uv,
    m,
    L,
  );
  // label membungkus setengah lingkar
  isi.tambah(
    (u, v) => {
      const a = (u - 0.5) * 1.62;
      return [Math.cos(a) * 0.0353, Math.sin(a) * 0.0353, 0.109 - v * 0.0855];
    },
    12,
    1,
    5,
    (u, v) => [0.004 + u * 0.99, v],
    m,
    L,
  );
  for (const s of [-1, 1])
    isi.tambah(
      pipa(
        [
          [0, s * 0.0135, 0.256],
          [0.004, s * 0.018, 0.246],
          [0.01, s * 0.0172, 0.226],
          [0.0165, s * 0.006, 0.213],
          [0.017, 0, 0.211],
        ],
        0.0009,
      ),
      5,
      10,
      8,
      uv,
      m,
      L,
    );
}

// Satu mawar utuh, satuan = jari-jari kepala: kubah foto, kelopak luar yang menangkup, tangkai, dua daun.
function bentukMawar() {
  const P = [],
    N = [],
    U = [],
    I = [];
  const kisi = (a, b, f) => {
    const o = P.length / 3;
    for (let y = 0; y <= b; y++)
      for (let x = 0; x <= a; x++) {
        const [p, n, u] = f((x / a) * 2 - 1, (y / b) * 2 - 1);
        P.push(...p);
        N.push(...n);
        U.push(...u);
      }
    for (let y = 0; y < b; y++)
      for (let x = 0; x < a; x++) {
        const k = o + y * (a + 1) + x;
        I.push(k, k + 1, k + a + 2, k, k + a + 2, k + a + 1);
      }
  };
  const sat = (v) => {
    const l = Math.hypot(...v) || 1;
    return v.map((x) => x / l);
  };
  kisi(6, 6, (x, y) => {
    const r = Math.min(Math.hypot(x, y), 1.2);
    return [
      [x * 0.94, y * 0.94, 0.52 * (1 - r * r)],
      sat([x * 1.1, y * 1.1, 1]),
      [x * 0.25 + 0.25, 0.75 - y * 0.25, 0],
    ];
  });
  for (let k = 0; k < 9; k++) {
    const luar = k > 4 ? 1 : 0,
      j = [0, 1, 2, 4, 5][k % 5];
    kisi(4, 4, (x, y) => {
      const t = (y + 1) / 2,
        a = k * 2.39996 + x * (0.74 - 0.1 * luar),
        r = 0.1 + (0.86 + 0.16 * luar) * Math.sin(t * 1.5) + 0.05 * Math.sin(x * 5 + k),
        z = -0.55 + (0.8 - 0.22 * luar) * t ** 1.5 - 0.06 * x * x;
      const m = 1 - t * 0.75;
      return [
        [Math.cos(a) * r, Math.sin(a) * r, z],
        sat([Math.cos(a), Math.sin(a), -m]),
        [((j % 4) + x * 0.5 + 0.5) * 0.25, (Math.floor(j / 4) + 0.5 - y * 0.5) * 0.25, 1],
      ];
    });
  }
  // mangkuk rapat di balik kelopak supaya tidak ada celah, lalu lima helai hijau di pangkal
  kisi(9, 3, (x, y) => {
    const t = (y + 1) / 2,
      a = x * Math.PI,
      r = 0.08 + 0.8 * Math.sin(t * 1.5);
    return [
      [Math.cos(a) * r, Math.sin(a) * r, -0.52 + 0.55 * t ** 1.5],
      sat([Math.cos(a), Math.sin(a), t * 0.75 - 1]),
      [(0.5 + 0.22 * Math.sin(a * 2)) * 0.25, (0.62 - 0.3 * t) * 0.25, 1],
    ];
  });
  for (let k = 0; k < 5; k++)
    kisi(2, 3, (x, y) => {
      const t = (y + 1) / 2,
        a = k * 1.2566 + x * 0.42 * (1 - t * 0.55),
        r = 0.1 + 0.62 * Math.sin(t * 1.3),
        l = t > 0.99 ? 0 : 1;
      return [
        [
          Math.cos(k * 1.2566 + (a - k * 1.2566) * l) * r,
          Math.sin(k * 1.2566 + (a - k * 1.2566) * l) * r,
          -0.62 + 0.3 * t ** 1.6,
        ],
        sat([Math.cos(a), Math.sin(a), -0.8]),
        [-1, 0, 1],
      ];
    });
  kisi(5, 4, (x, y) => {
    const a = x * Math.PI,
      R = 0.05 + 0.13 * Math.max(0, -y - 0.5) ** 2 * 4 * 0.5;
    return [
      [Math.cos(a) * R, Math.sin(a) * R, -(y + 1) / 2],
      [Math.cos(a), Math.sin(a), 0],
      [0, 0, 2],
    ];
  });
  for (const [s, u] of [
    [1, 0.42],
    [-1, 0.66],
  ])
    kisi(2, 3, (x, y) => {
      const t = (y + 1) / 2;
      return [
        [s * (0.04 + 1.25 * t), 0.12 + 0.16 * Math.abs(x) + 0.25 * t * (1 - t), -u + x * 0.13 + t * 0.06],
        sat([-s * 0.3 * (1 - 2 * t), 1, 0.25 * x]),
        [0.5 + (x * 0.5 + 0.5 + (s > 0 ? 1 : 0)) * 0.25, 0.25 + (0.5 - y * 0.5) * 0.25, 3],
      ];
    });
  return [P, N, U, I];
}

// ---------- pasang ----------
export async function pasang({ sc, J, tx, tekstur, petak }) {
  for (const o of petak)
    if (o.geometry.attributes.aLa && o.geometry.attributes.aM)
      o.material.userData.benda = o.material.defines?.KOTA ? 0 : 1;
  const ambil = async (n, u, a) => (tx['h_' + n] ??= await tekstur(ALAMAT + n + '.webp', u, true, a));
  const [tB, tBusa, tMuka, tEmbun, tLabel] = await Promise.all([
    ambil('bunga', 0, 2),
    ambil('busa', 1, 4),
    ambil('permukaan', 0, 2),
    ambil('embun', 1, 2),
    ambil('label', 0, 4),
  ]);
  const isiGrup = [],
    ac = acak(4711),
    gauss = () => Math.sqrt(-2 * Math.log(ac() + 1e-9)) * Math.cos(PI2 * ac());
  const taruh = (g, m, urut) => {
    const o = new T.Mesh(g, m);
    o.frustumCulled = false;
    o.matrixAutoUpdate = false;
    o.renderOrder = urut;
    sc.add(o);
    isiGrup.push(o);
    return o;
  };
  const uAA = { value: location.hash.includes('noaa') ? 0 : 1 };
  const konst = { RN: J.RN.toFixed(1), RL: J.RL.toFixed(1) };
  const uK = {
    tB: { value: tB },
    uAA,
    lA: { value: tx.lt_alam },
    rA: { value: tx.lr_alam },
    lB: { value: tx.lt_lampu },
    rB: { value: tx.lr_lampu },
  };
  // tepi kelopak dihaluskan MSAA; alfa layar dibiarkan penuh
  const tepi = {
    side: T.DoubleSide,
    alphaToCoverage: !!uAA.value,
    blending: T.CustomBlending,
    blendSrc: T.OneFactor,
    blendDst: T.ZeroFactor,
    blendSrcAlpha: T.ZeroFactor,
    blendDstAlpha: T.OneFactor,
  };

  // --- kelopak ---
  const helai = (n) => {
    const g = new T.InstancedBufferGeometry(),
      p = [],
      i = [];
    for (let y = 0; y <= n; y++) for (let x = 0; x <= n; x++) p.push((x / n) * 2 - 1, (y / n) * 2 - 1, 0);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const k = y * (n + 1) + x;
        i.push(k, k + 1, k + n + 2, k, k + n + 2, k + n + 1);
      }
    g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
    g.setIndex(i);
    return g;
  };
  const isikan = (g, Q) => {
    g.setAttribute('aQ', new T.InstancedBufferAttribute(new Float32Array(Q.flatMap((q) => q.slice(0, 4))), 4));
    g.setAttribute('aW', new T.InstancedBufferAttribute(new Float32Array(Q.flatMap((q) => q.slice(4))), 4));
    return g;
  };
  const jenisK = () => [0, 1, 1, 2, 2, 3, 4, 5][Math.floor(ac() * 8)],
    ukur = () => 0.021 + 0.017 * ac() ** 1.3;
  const UD = [];
  // 3 = arus angin panjang, 4 = di sekitar pemain, 2 = jatuh lalu mendarat
  for (let i = 0; i < JUMLAH.tinggi.udara; i++)
    UD.push([ac(), ac(), 0, ac(), jenisK(), ukur(), ac() * PI2, [3, 4, 2, 4, 3][i % 5]]);
  // tumpukan di lantai: di bawah pot mawar, sekitar meja, kaki dinding, dan pagar
  const M = meja(J),
    pusat = [];
  for (const q of POT) if (q.p[0] > 6) pusat.push([5.75, q.p[1], 0.42, 0.9, 6]);
  pusat.push([1.0, 13.9, 0.9, 0.45, 4], [-4.6, 13.8, 0.8, 0.5, 4], [4.6, 13.6, 1.1, 0.5, 2]);
  for (const m of M) pusat.push([m[0], m[1], 0.62, 0.7, 1.6]);
  for (let i = 0; i < 26; i++)
    pusat.push([-1.6 + ac() * 6.4, -12 + ac() * 25, 0.14 + ac() * 0.4, 0.5 + ac() * 1.3, 1.1]);
  const jb = pusat.reduce((s, q) => s + q[4], 0),
    LT = [];
  while (LT.length < LANTAI) {
    let x, y;
    const s = ac();
    if (s < 0.2) [x, y] = [-5.8 + ac() * 12.1, -12.8 + ac() * 27.2];
    else if (s < 0.33) [x, y] = [6.32 - Math.abs(gauss()) * 0.28, -12.8 + ac() * 27];
    else if (s < 0.42) [x, y] = [-5.86 + Math.abs(gauss()) * 0.22, -12.8 + ac() * 27];
    else {
      let k = ac() * jb,
        c = pusat[0];
      for (const q of pusat)
        if ((k -= q[4]) < 0) {
          c = q;
          break;
        }
      [x, y] = [c[0] + gauss() * c[2], c[1] + gauss() * c[3]];
    }
    if (x < -5.88 || x > 6.36 || y < -12.9 || y > 14.5) continue;
    if (J.halang.some((h) => h[2] < 0.5 && Math.hypot(h[0] - x, h[1] - y) < Math.min(h[2], 0.33))) continue;
    LT.push([x, y, 0, ac(), jenisK(), ukur(), ac() * PI2, ac() < 0.13 ? 1 : 0]);
  }
  // beberapa jatuh di atas meja, tidak menimpa gelas atau lilin
  const DM = [],
    CM = [];
  M.forEach((m, k) => {
    const L = cahayaDekat(petak, J, m[0], m[1], 0.73, 0.34, [0, 0, 1]);
    for (let n = 0, c = 0; n < 6 && c < 60; c++) {
      const a = ac() * PI2,
        r = 0.31 * Math.sqrt(ac()),
        x = Math.cos(a) * r,
        y = Math.sin(a) * r;
      if (r < 0.1 || SAJI[k % 4].some((q) => Math.hypot(q[1] - x, q[2] - y) < 0.075)) continue;
      DM.push([m[0] + x, m[1] + y, 0.7315, ac(), jenisK(), ukur() * 0.85, ac() * PI2, 0]);
      CM.push(L);
      n++;
    }
  });
  const gU = isikan(helai(4), UD),
    gM = [3, 1].map((n) => {
      const g = isikan(helai(n), DM);
      g.setAttribute('aLa', new T.InstancedBufferAttribute(new Float32Array(CM.flatMap((l) => l.slice(0, 3))), 3));
      g.setAttribute('aLb', new T.InstancedBufferAttribute(new Float32Array(CM.flatMap((l) => l.slice(3))), 3));
      return g;
    });
  // lantai dibagi 6 jalur: yang dekat melengkung halus, yang jauh cukup selembar
  const JALUR = 6,
    jalur = Array.from({ length: JALUR }, (_, k) => {
      const a = -13 + (27.6 * k) / JALUR,
        b = a + 27.6 / JALUR,
        Q = LT.filter((q) => q[1] >= a && q[1] < b);
      return { a, b, n: Q.length, dekat: isikan(helai(3), Q), jauh: isikan(helai(1), Q) };
    });
  const mK = buat(
    kelopakV(false)
      .replaceAll('*RN', '*' + konst.RN)
      .replaceAll('*RL', '*' + konst.RL),
    kelopakF,
    uK,
    tepi,
  );
  const opsiB = {
    side: T.DoubleSide,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -2,
  };
  const mB = buat(
    kelopakV(true)
      .replaceAll('*RN', '*' + konst.RN)
      .replaceAll('*RL', '*' + konst.RL),
    bayangF,
    uK,
    opsiB,
  );
  for (const j of jalur) {
    j.o = taruh(j.dekat, mK, 0.5);
    j.s = taruh(j.jauh, mB, 1.5);
  }
  taruh(gM[1], mB, 1.5);
  taruh(gM[0], mK, 0.5);
  taruh(gU, mK, 0.5);

  // --- mawar di pot ---
  {
    const g = helai(4),
      P = [],
      D = [],
      A = [],
      B = [];
    for (const q of POT)
      for (let i = 0; i < q.n; i++) {
        // tersebar rata di setengah bola atas, agak acak
        const t = (i + 0.5) / q.n,
          z = 1 - t * 1.05 + (ac() - 0.5) * 0.12,
          a = i * 2.39996 + (ac() - 0.5) * 0.7,
          r = Math.sqrt(Math.max(0, 1 - z * z)),
          d = [Math.cos(a) * r, Math.sin(a) * r, z];
        const p = [q.p[0] + d[0] * q.r, q.p[1] + d[1] * q.r, q.p[2] + d[2] * q.r * 0.78];
        const l = cahayaDekat(petak, J, ...p, 0.16, d);
        P.push(...p, ac());
        D.push(
          d[0] + (ac() - 0.5) * 0.7,
          d[1] + (ac() - 0.5) * 0.7,
          d[2] + 0.25 + (ac() - 0.5) * 0.4,
          ac() < 0.68 ? 0 : q.w || 1,
        );
        A.push(...l.slice(0, 3));
        B.push(...l.slice(3));
      }
    const f = (g, n, a, k) => g.setAttribute(n, new T.InstancedBufferAttribute(new Float32Array(a), k));
    const pasangkan = (g, V, F) => {
      f(g, 'aP', P, 4);
      f(g, 'aD', D, 4);
      f(g, 'aLa', A, 3);
      f(g, 'aLb', B, 3);
      g.instanceCount = P.length / 4;
      taruh(g, buat(V, F, { tB: uK.tB, uAA }, tepi), 0.5);
      for (const q of [P, D, A, B]) q.length = 0;
    };
    pasangkan(g, mawarV, mawarF);
    for (const q of POT) {
      const L = Array.from({ length: 5 }, (_, i) => {
        const a = (i * PI2) / 4,
          d = i === 4 ? [0, 0, 1] : [Math.cos(a) * 0.9, Math.sin(a) * 0.9, 0.42];
        return [d, cahayaDekat(petak, J, ...q.p.map((v, k) => v + d[k] * q.r * 0.85), 0.2, d)];
      });
      for (let i = 0; i < q.n * 5; i++) {
        const z = 1 - 1.25 * ac(),
          a = ac() * PI2,
          r = Math.sqrt(Math.max(0, 1 - z * z)),
          d = [Math.cos(a) * r, Math.sin(a) * r, z],
          k = 0.8 + 0.17 * ac();
        // terang daun dicampur dari lima arah di sekitar pot
        const w = L.map((l) => Math.max(0.02, l[0][0] * d[0] + l[0][1] * d[1] + l[0][2] * d[2]) ** 2),
          jw = w.reduce((s, v) => s + v, 0),
          l = [0, 1, 2, 3, 4, 5].map((c) => L.reduce((s, v, n) => s + v[1][c] * w[n], 0) / jw);
        P.push(q.p[0] + d[0] * q.r * k, q.p[1] + d[1] * q.r * k, q.p[2] + d[2] * q.r * k * 0.76, ac());
        D.push(...d, 0.45 + 0.55 * ((k - 0.8) / 0.17));
        A.push(...l.slice(0, 3));
        B.push(...l.slice(3));
      }
    }
    pasangkan(helai(2), daunV, daunF);
  }

  // --- mawar utuh di lantai ---
  {
    const Q = [];
    const boleh = (x, y) =>
      x > -5.6 &&
      x < 6.2 &&
      y > -12.6 &&
      y < 14.2 &&
      !J.halang.some((h) => Math.hypot(h[0] - x, h[1] - y) < Math.min(h[2], 0.4) + 0.06) &&
      !Q.some((q) => Math.hypot(q[0] - x, q[1] - y) < 0.13);
    const tambah = (x, y, w, angin) => {
      const S = 0.04 + 0.012 * ac(),
        l = !angin && ac() < 0.45 ? 2.4 + 2.2 * ac() : 0.35,
        e = l > 1 ? Math.asin((0.8 * S - 0.004) / ((0.5 + l) * S)) : 0.1 + 0.75 * ac();
      Q.push([x, y, ac() * PI2, ac(), S, l, e, w + (angin ? 10 : 0)]);
    };
    const warna = () => (ac() < 0.7 ? 0 : ac() < 0.6 ? 1 : 2);
    for (let c = 0; Q.length < 44 && c < 900; c++) {
      const k = ac(),
        q = pusat[Math.floor(ac() * pusat.length)];
      const [x, y] =
        k < 0.3 ? [-1.5 + ac() * 6.6, -11 + ac() * 24] : [q[0] + gauss() * q[2] * 0.9, q[1] + gauss() * q[3] * 0.8];
      if (boleh(x, y)) tambah(x, y, warna(), false);
    }
    for (let i = 0; i < 9; i++) tambah(-0.4 + ac() * 4.2, -12 + (26 * (i + ac())) / 9, warna(), true);
    const jadi = (P, N, U, I) => {
      const g = new T.InstancedBufferGeometry();
      g.setAttribute('position', new T.Float32BufferAttribute(P, 3));
      g.setAttribute('aN', new T.Float32BufferAttribute(N, 3));
      g.setAttribute('aU', new T.Float32BufferAttribute(U, 3));
      g.setIndex(I);
      g.setAttribute('aP', new T.InstancedBufferAttribute(new Float32Array(Q.flatMap((q) => q.slice(0, 4))), 4));
      g.setAttribute('aS', new T.InstancedBufferAttribute(new Float32Array(Q.flatMap((q) => q.slice(4))), 4));
      return g;
    };
    const isi = (b) =>
      jatuhV(b)
        .replaceAll('*RN', '*' + konst.RN)
        .replaceAll('*RL', '*' + konst.RL);
    taruh(jadi(...bentukMawar()), buat(isi(false), jatuhF, uK, tepi), 0.5);
    // bayangan: cakram di bawah kepala dan pita di bawah tangkai
    const c = [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ];
    taruh(
      jadi(
        [...c.flatMap(([x, y]) => [x * 1.25, 0, y * 1.25]), ...c.flatMap(([x, y]) => [x * 0.16, 0, -(y + 1) / 2])],
        Array(8).fill([0, 1, 0]).flat(),
        [...c.flatMap(([x, y]) => [x, y, 1]), ...c.flatMap(([x, y]) => [x, y, 2])],
        [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7],
      ),
      buat(isi(true), jatuhB, uK, opsiB),
      1.5,
    );
  }

  // --- minuman ---
  const sajian = [];
  {
    const alas = new Kisi();
    const tembus = {
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      blending: T.CustomBlending,
      blendSrc: T.OneFactor,
      blendDst: T.OneMinusSrcAlphaFactor,
    };
    const mIsi = buat(
        isiV,
        isiF,
        { tBusa: { value: tBusa }, tMuka: { value: tMuka }, tLabel: { value: tLabel } },
        { side: T.DoubleSide },
      ),
      mKaca = buat(isiV, kacaF, { tEmbun: { value: tEmbun } }, tembus);
    const hidang = (q, k, rinci) => {
      const isi = new Kisi(rinci),
        kaca = new Kisi(rinci);
      const S = SAJI[k % 4];
      const L = cahayaDekat(petak, J, q[0], q[1], 0.73, 0.34, [0, 0, 1]);
      const lm = J.lamps
        .map((l) => [l[0], l[1], l[2], l[3] / (0.3 + Math.hypot(l[0] - q[0], l[1] - q[1], l[2] - 0.85) ** 2)])
        .sort((a, b) => b[3] - a[3])[0];
      isi.lampu = kaca.lampu = [lm[0], lm[1], lm[2], Math.min(9, 1.6 + lm[3] * 0.35)];
      for (const [j, dx, dy, rz] of S) {
        const m = [q[0] + dx, q[1] + dy, 0.731, rz + k];
        const lebar = j === 'botol' ? 0.075 : 0.092;
        if (rinci === 1)
          alas.tambah(
            (u, v) => [(u - 0.5) * 2 * lebar, (v - 0.5) * 2 * lebar, 0.0006],
            1,
            1,
            j === 'botol' ? 0 : 1,
            (u, v) => [u * 2 - 1, v * 2 - 1],
            m,
            L,
          );
        if (j === 'botol') botol(isi, m, L);
        else {
          isi.tambah(
            putar([
              [0, 0.003],
              [0.0515, 0.003],
              [0.0525, 0.0022],
              [0.0525, 0],
            ]),
            32,
            3,
            6,
            (u, v) => {
              const r = Math.min(1, v * 3) * 0.47;
              return [0.5 + r * Math.cos(u * PI2), 0.5 + r * Math.sin(u * PI2)];
            },
            m,
            L,
          );
          m[2] += 0.0032;
          gelas(isi, kaca, j, m, L);
        }
      }
      return [isi.jadi(), kaca.jadi()];
    };
    // yang dekat halus dan berkaca, yang jauh kasar dan tanpa kaca
    M.forEach((q, k) => {
      if (!SAJI[k % 4].length) return;
      const [isi, kaca] = hidang(q, k, 1),
        [jauh, sisa] = hidang(q, k, 0.4);
      sisa.dispose();
      sajian.push({ x: q[0], y: q[1], isi, jauh, o: taruh(isi, mIsi, 0.4), k: taruh(kaca, mKaca, 5.5) });
    });
    taruh(
      alas.jadi(),
      buat(isiV, alasF, {}, { ...tembus, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 }),
      1.4,
    );
  }

  return {
    mutu(k) {
      const n = JUMLAH[k];
      gU.instanceCount = n.udara;
      for (const j of jalur) j.dekat.instanceCount = j.jauh.instanceCount = Math.round(j.n * n.lantai);
    },
    lihat(p) {
      for (const j of jalur) {
        const d = Math.max(j.a - p.y, p.y - j.b, 0);
        j.o.geometry = d < 3.5 ? j.dekat : j.jauh;
      }
      for (const m of sajian) {
        const d = Math.hypot(m.x - p.x, m.y - p.y);
        m.o.geometry = d < 4 ? m.isi : m.jauh;
        m.k.visible = d < 9;
      }
    },
    tampil(v) {
      for (const o of isiGrup) o.visible = v;
    },
    lepas() {
      for (const o of isiGrup) {
        sc.remove(o);
        o.geometry.dispose();
        o.material.dispose();
      }
    },
  };
}
