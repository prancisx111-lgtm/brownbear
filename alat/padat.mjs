// Kompres bentuk + buat versi jauh, lalu tulis paket tempat ke public/tempat/teras.
// Berkas .pak = gzip. Dibuka di browser oleh DecompressionStream.
import fs from 'node:fs';
import { gzipSync } from 'node:zlib';
import { MeshoptEncoder as E, MeshoptSimplifier as S } from 'meshoptimizer';

await E.ready;
await S.ready;
S.useExperimentalFeatures = true;
const AKAR = new URL('..', import.meta.url).pathname,
  KERJA = (process.env.KERJA || AKAR + '.kerja').replace(/\/$/, ''),
  D = KERJA + '/paket/',
  K = (process.env.KELUAR || AKAR + 'public/tempat/teras').replace(/\/$/, '') + '/';
fs.mkdirSync(K, { recursive: true });
const J = JSON.parse(fs.readFileSync(D + 'mesh.json')),
  B = fs.readFileSync(D + 'mesh.bin'),
  out = [];
let off = 0,
  raw = 0,
  t0 = 0,
  t1 = 0;
const put = (u) => {
  const p = (4 - (u.length % 4)) % 4;
  out.push(Buffer.from(u), Buffer.alloc(p));
  const o = off;
  off += u.length + p;
  return [o, u.length];
};
for (const m of J.man) {
  const V = new Uint8Array(B.buffer.slice(B.byteOffset + m.v[0], B.byteOffset + m.v[0] + m.v[1])),
    I = new Uint32Array(B.buffer.slice(B.byteOffset + m.x[0], B.byteOffset + m.x[0] + m.x[1]));
  raw += V.length + I.length * 4;
  const bx = m.g === 'kota' ? J.cbox : J.box,
    U = new Uint16Array(V.buffer),
    P = new Float32Array(m.n * 3),
    st = m.s / 2;
  for (let i = 0; i < m.n; i++)
    for (let k = 0; k < 3; k++) P[i * 3 + k] = bx[0][k] + ((bx[1][k] - bx[0][k]) * U[i * st + k]) / 65535;
  let L = null;
  if (m.g === 'benda' || m.g === 'batu') {
    // komponen berdasarkan posisi: daun = komponen <=2 segitiga
    const id = new Map(),
      w = new Int32Array(m.n);
    for (let i = 0; i < m.n; i++) {
      const k = U[i * st] + ',' + U[i * st + 1] + ',' + U[i * st + 2];
      if (!id.has(k)) id.set(k, i);
      w[i] = id.get(k);
    }
    const p = Int32Array.from({ length: m.n }, (_, i) => i),
      f = (a) => {
        while (p[a] !== a) a = p[a] = p[p[a]];
        return a;
      };
    for (let i = 0; i < I.length; i += 3) {
      const a = f(w[I[i]]),
        b = f(w[I[i + 1]]),
        c = f(w[I[i + 2]]);
      p[b] = a;
      p[f(c)] = a;
    }
    const n = new Int32Array(m.n);
    for (let i = 0; i < I.length; i += 3) n[f(w[I[i]])]++;
    const leaf = [],
      sol = [];
    for (let i = 0; i < I.length; i += 3) {
      const r = f(w[I[i]]);
      if (n[r] <= 2) {
        if (((r * 2654435761) >>> 0) % 100 < 52) leaf.push(I[i], I[i + 1], I[i + 2]);
      } else sol.push(I[i], I[i + 1], I[i + 2]);
    }
    const so = new Uint32Array(sol);
    let r = so;
    if (so.length) {
      const at = new Float32Array(m.n * 3);
      const u8 = V;
      for (let i = 0; i < m.n; i++)
        for (let k = 0; k < 3; k++) at[i * 3 + k] = u8[i * m.s + 16 + k] / 255 + u8[i * m.s + 20 + k] / 255;
      r = S.simplifyWithAttributes(
        so,
        P,
        3,
        at,
        3,
        [0.3, 0.3, 0.3],
        null,
        Math.floor((so.length * 0.12) / 3) * 3,
        m.g === 'batu' ? 0.03 : 0.011,
        ['ErrorAbsolute', 'Prune'],
      )[0];
    }
    L = new Uint32Array(r.length + leaf.length);
    L.set(r);
    L.set(leaf, r.length);
  }
  const [mp, un] = E.reorderMesh(I, true, true),
    V2 = new Uint8Array(un * m.s);
  for (let i = 0; i < m.n; i++) if (mp[i] !== 0xffffffff) V2.set(V.subarray(i * m.s, (i + 1) * m.s), mp[i] * m.s);
  if (L) {
    for (let i = 0; i < L.length; i++) L[i] = mp[L[i]];
  }
  const I2 = I; // reorderMesh sudah memetakan I di tempat
  m.n = un;
  m.v = put(E.encodeGltfBuffer(V2, un, m.s, 'ATTRIBUTES'));
  m.x = put(E.encodeGltfBuffer(new Uint8Array(I2.buffer), I2.length, 4, 'TRIANGLES'));
  t0 += I2.length / 3;
  if (L?.length) {
    m.li = L.length;
    m.lx = put(E.encodeGltfBuffer(new Uint8Array(L.buffer), L.length, 4, 'TRIANGLES'));
    t1 += L.length / 3;
  } else t1 += I2.length / 3;
}
const pak = (n, b) => fs.writeFileSync(K + n + '.pak', gzipSync(b, { level: 9 }));
pak('aset', Buffer.concat(out));
pak('env', fs.readFileSync(D + 'env.bin'));
fs.writeFileSync(K + 'aset.json', JSON.stringify(J));
for (const f of fs.readdirSync(D)) if (f.endsWith('.webp')) fs.copyFileSync(D + f, K + f);
console.log(
  'mentah',
  (raw / 1e6).toFixed(1),
  'MB ->',
  (off / 1e6).toFixed(2),
  'MB; petak',
  J.man.length,
  '; segitiga',
  t0,
  'LOD',
  t1,
);
