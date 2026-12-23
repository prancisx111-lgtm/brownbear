import { MeshoptDecoder as D } from 'meshoptimizer';
import * as T from 'three';
import { bahan, U } from './bahan.js';
import { pasang, saring } from './hiasan.js';

const $ = (q) => document.querySelector(q),
  H = new URLSearchParams(location.hash.slice(1)),
  HP = matchMedia('(pointer:coarse)').matches;
const muat = (p, s) => {
  $('#bar i').style.width = p * 100 + '%';
  if (s) $('#stat').textContent = s;
};
// .pak = gzip, dibuka di browser supaya ukuran unduhan sama di server mana pun
const ambil = async (id) => {
  const r = await fetch(import.meta.env.BASE_URL + 'tempat/teras/' + id);
  if (!r.ok) throw new Error(id + ' ' + r.status);
  const b = id.endsWith('.pak') ? new Response(r.body.pipeThrough(new DecompressionStream('gzip'))) : r;
  return new Uint8Array(await b.arrayBuffer());
};
const tidur = () => new Promise((r) => setTimeout(r, 0));
async function tekstur(id, ulang, mip = true, aniso = 1) {
  const b = await ambil(id),
    im = await createImageBitmap(new Blob([b], { type: 'image/webp' }), {
      premultiplyAlpha: 'none',
      colorSpaceConversion: 'none',
    });
  const t = new T.Texture(im);
  t.flipY = false;
  t.colorSpace = T.NoColorSpace;
  t.wrapS = t.wrapT = ulang ? T.RepeatWrapping : T.ClampToEdgeWrapping;
  t.generateMipmaps = mip;
  t.minFilter = mip ? T.LinearMipmapLinearFilter : T.LinearFilter;
  t.magFilter = T.LinearFilter;
  t.anisotropy = aniso;
  t.needsUpdate = true;
  return t;
}
const K = {
  hemat: { dpr: 1, m: 0, lod: 5, label: 'Hemat' },
  sedang: { dpr: 1.5, m: 0.38, lod: 7, label: 'Sedang' },
  tinggi: { dpr: 2, m: 0.6, lod: 13, label: 'Tinggi' },
};
const PV = [
  ['Teras', [1.3, -9.2, 1.68], [2.3, 4, 1.75], 66],
  ['Kafe', [-1.0, -4.6, 1.55], [-6, 1.2, 2.25], 62],
  ['Meja', [3.42, -9.12, 1.27], [4.95, -8.22, 0.84], 48],
  ['Kota', [3.5, 9.1, 1.66], [8.4, 24, 0.25], 62],
  ['Serambi', [3.6, 8.2, 1.62], [-5.4, -6, 2.7], 68],
  ['Patung', [2.2, 11.0, 1.2], [7.4, 15.6, 2.5], 56],
];
(async () => {
  try {
    const cv = $('#c'),
      rd = new T.WebGLRenderer({
        canvas: cv,
        antialias: !H.has('noaa'),
        powerPreference: 'high-performance',
        stencil: false,
        preserveDrawingBuffer: H.has('diam'),
      });
    rd.outputColorSpace = T.LinearSRGBColorSpace;
    rd.toneMapping = T.NoToneMapping;
    rd.autoClear = true;
    rd.info.autoReset = false;
    const gl = rd.getContext(),
      an = Math.min(8, rd.capabilities.getMaxAnisotropy());
    muat(0.05, 'membuka bentuk');
    await tidur();
    const J = JSON.parse(new TextDecoder().decode(await ambil('aset.json'))),
      B = await ambil('aset.pak');
    await D.ready;
    muat(0.2, 'membuka tekstur');
    await tidur();
    const tx = {};
    for (const [n, u, m, a] of [
      ['bata_d', 1, 1, an],
      ['bata_n', 1, 1, an],
      ['bata_r', 1, 1, an],
      ['plester_d', 1, 1, 4],
      ['plester_n', 1, 1, 4],
      ['langit', 0, 0, 1],
      ['lt_alam', 0, 0, 1],
      ['lr_alam', 0, 0, 1],
      ['lt_lampu', 0, 0, 1],
      ['lr_lampu', 0, 0, 1],
    ]) {
      tx[n] = await tekstur(n + '.webp', u, !!m, a);
    }
    tx.langit.wrapS = T.RepeatWrapping;
    tx.pAvg = J.pAvg;
    // peta pantulan: mip dibuat sendiri
    const eb = await ambil('env.pak'),
      ev = new Uint16Array(eb.buffer, eb.byteOffset, eb.byteLength / 2);
    let eo = 0;
    const EW = J.EW;
    const envt = () => {
      const mm = [];
      for (let l = 0; l < 7; l++) {
        const w = EW >> l,
          h = w / 2;
        mm.push({ data: ev.slice(eo, eo + w * h * 4), width: w, height: h });
        eo += w * h * 4;
      }
      const l7 = [];
      for (let w = EW >> 7, h = w / 2; w >= 1; w >>= 1, h = Math.max(1, h >> 1)) {
        const d = new Uint16Array(w * Math.max(1, h) * 4);
        for (let i = 0; i < d.length; i++) d[i] = mm[6].data[i % mm[6].data.length];
        l7.push({ data: d, width: w, height: Math.max(1, h) });
      }
      const t = new T.DataTexture(mm[0].data, EW, EW / 2, T.RGBAFormat, T.HalfFloatType);
      t.mipmaps = [...mm, ...l7];
      t.generateMipmaps = false;
      t.minFilter = T.LinearMipmapLinearFilter;
      t.magFilter = T.LinearFilter;
      t.wrapS = T.RepeatWrapping;
      t.needsUpdate = true;
      return t;
    };
    U.uEnvN.value = envt();
    U.uEnvL.value = envt();
    const sl = new T.DataTexture(ev.slice(eo, eo + 64 * 32 * 4), 64, 32, T.RGBAFormat, T.HalfFloatType);
    sl.minFilter = sl.magFilter = T.LinearFilter;
    sl.wrapS = T.RepeatWrapping;
    sl.needsUpdate = true;
    U.uSkyLow.value = sl;
    const M = bahan(J, tx),
      sc = new T.Scene(),
      cam = new T.PerspectiveCamera(60, 1, 0.08, 4000);
    cam.up.set(0, 0, 1);
    sc.matrixAutoUpdate = false;
    // mesh per petak
    const petak = [],
      kota = [];
    let n = 0;
    for (const m of J.man) {
      const V = new Uint8Array(m.n * m.s);
      D.decodeGltfBuffer(V, m.n, m.s, B.subarray(m.v[0], m.v[0] + m.v[1]), 'ATTRIBUTES');
      const g = new T.BufferGeometry();
      // satu buffer GPU per tipe tampilan akan mubazir -> salin per atribut
      const cnt = m.n,
        cp = (Ty, st, of, c) => {
          const o = new Ty(cnt * c),
            s = new Ty(V.buffer);
          for (let i = 0; i < cnt; i++) for (let k = 0; k < c; k++) o[i * c + k] = s[i * st + of + k];
          return new T.BufferAttribute(o, c, true);
        };
      g.setAttribute('position', cp(Uint16Array, m.s / 2, 0, 4));
      g.attributes.position.itemSize = 4;
      if (m.g !== 'lampu' && m.g !== 'kaca') {
        const p = g.attributes.position.array,
          a = new Uint8Array(cnt * 4);
        for (let i = 0; i < cnt; i++) a[i * 4] = p[i * 4 + 3] >> 8;
        g.setAttribute('aM', new T.BufferAttribute(a, 4, true));
      }
      g.setAttribute('aN', cp(Int8Array, m.s, 8, 4));
      g.setAttribute('aC', cp(Uint8Array, m.s, 12, 4));
      if (m.s >= 24) {
        g.setAttribute('aLa', cp(Uint8Array, m.s, 16, 4));
        g.setAttribute('aLb', cp(Uint8Array, m.s, 20, 4));
      }
      if (m.s === 32) {
        const o = new Float32Array(cnt * 2),
          s = new Float32Array(V.buffer);
        for (let i = 0; i < cnt; i++) {
          o[i * 2] = s[i * 8 + 6];
          o[i * 2 + 1] = s[i * 8 + 7];
        }
        g.setAttribute('aU', new T.BufferAttribute(o, 2));
      }
      const ix = (c, x) => {
        const I = new Uint32Array(c);
        D.decodeGltfBuffer(new Uint8Array(I.buffer), c, 4, B.subarray(x[0], x[0] + x[1]), 'TRIANGLES');
        return new T.BufferAttribute(cnt < 65536 ? new Uint16Array(I) : I, 1);
      };
      const jaring = (c, x) => saring(ix(c, x), g, m.g, J);
      g.setIndex(jaring(m.i, m.x));
      g.boundingSphere = new T.Sphere(new T.Vector3(m.c[0], m.c[1], m.c[2]), m.c[3]);
      let g2 = g;
      if (m.lx) {
        g2 = new T.BufferGeometry();
        for (const k in g.attributes) g2.setAttribute(k, g.attributes[k]);
        g2.setIndex(jaring(m.li, m.lx));
        g2.boundingSphere = g.boundingSphere;
      }
      const o = new T.Mesh(g, M[m.g]);
      o.matrixAutoUpdate = false;
      if (m.g === 'kaca') o.renderOrder = 5;
      if (m.g === 'kota') {
        o.renderOrder = 2;
        kota.push(o);
      }
      o.userData = { g, g2, c: m.c };
      petak.push(o);
      sc.add(o);
      if (++n % 12 === 0) {
        muat(0.35 + (0.55 * n) / J.man.length, 'menata ' + m.g);
        await tidur();
      }
    }
    const L = new T.Mesh(new T.BufferGeometry(), M.lantai);
    L.geometry.setAttribute(
      'position',
      new T.Float32BufferAttribute([-6.5, -13.5, 0, 7, -13.5, 0, 7, 15.1, 0, -6.5, 15.1, 0], 3),
    );
    L.geometry.setIndex([0, 1, 2, 0, 2, 3]);
    L.renderOrder = 1;
    L.frustumCulled = false;
    sc.add(L);
    const S = new T.Mesh(new T.SphereGeometry(100, 32, 20), M.langit);
    S.frustumCulled = false;
    S.renderOrder = 4;
    sc.add(S);
    const rv = J.river,
      rg = new T.BufferGeometry();
    {
      const p = [],
        ii = [],
        w = rv[0].length;
      rv.forEach((r) => r.forEach((q) => p.push(...q)));
      for (let i = 0; i < rv.length - 1; i++)
        for (let j = 0; j < w - 1; j++) {
          const a = i * w + j;
          ii.push(a, a + 1, a + w, a + 1, a + w + 1, a + w);
        }
      rg.setAttribute('position', new T.Float32BufferAttribute(p, 3));
      rg.setIndex(ii);
    }
    M.sungai.side = T.DoubleSide;
    const RV = new T.Mesh(rg, M.sungai);
    RV.renderOrder = 3;
    sc.add(RV);
    kota.push(RV);
    const titik = (P, mat) => {
      const g = new T.BufferGeometry();
      g.setAttribute(
        'position',
        new T.Float32BufferAttribute(
          P.flatMap((q) => q.slice(0, 3)),
          3,
        ),
      );
      g.setAttribute(
        'aS',
        new T.Float32BufferAttribute(
          P.map((q) => q[3]),
          1,
        ),
      );
      g.setAttribute(
        'aW',
        new T.Float32BufferAttribute(
          P.flatMap((q) => q.slice(4, 7)),
          3,
        ),
      );
      const o = new T.Points(g, mat);
      o.frustumCulled = false;
      o.renderOrder = 6;
      sc.add(o);
      return o;
    };
    const GP = [...J.bulb.map((p) => [...p, 0.42, 0.34, 0.19, 0.07])];
    for (const l of J.lamps) {
      const w = l[3];
      if (w < 5) GP.push([l[0], l[1], l[2] - 0.07, 0.38, 0.42, 0.2, 0.06]);
      else if (w > 30) GP.push([l[0], l[1], l[2], w > 60 ? 1.9 : 1.3, 0.36, 0.2, 0.075]);
    }
    titik(GP, M.pendar);
    const KP = titik(
      J.light.map((p) => [p[0], p[1], p[2], p[3] * 7, 0.62, 0.34, 0.12]),
      M.pendar,
    );
    kota.push(KP);
    // Kelopak, mawar, dan minuman: lapisan terpisah, tidak perlu hitung cahaya ulang.
    const bahanHias = { sc, J, tx, tekstur, petak };
    let hias = await pasang(bahanHias);
    import.meta.hot?.accept('./hiasan.js', async (m) => {
      if (!m) return;
      const baru = await m.pasang(bahanHias);
      hias.lepas();
      hias = baru;
      hias.mutu(mutu);
    });
    // cermin lantai
    const mc = new T.PerspectiveCamera();
    mc.up.set(0, 0, 1);
    mc.matrixAutoUpdate = false;
    let rt = null,
      mutu = null;
    function setMutu(k) {
      mutu = k;
      hias.mutu(k);
      const q = K[k];
      const d = Math.min(devicePixelRatio || 1, q.dpr) * (+H.get('s') || 1);
      rd.setPixelRatio(d);
      ukur();
      $('#mutu').textContent = 'Mutu: ' + q.label;
    }
    function ukur() {
      const w = innerWidth,
        h = innerHeight;
      rd.setSize(w, h, false);
      cam.aspect = w / h;
      const v = rd.getDrawingBufferSize(new T.Vector2());
      U.uRes.value.copy(v);
      const q = K[mutu];
      rt?.dispose();
      rt = null;
      if (q.m) {
        rt = new T.WebGLRenderTarget(Math.round(v.x * q.m), Math.round(v.y * q.m), {
          type: T.HalfFloatType,
          generateMipmaps: true,
          minFilter: T.LinearMipmapLinearFilter,
          magFilter: T.LinearFilter,
          depthBuffer: true,
        });
      }
      M.lantai.uniforms.tM.value = rt?.texture || null;
      M.lantai.uniforms.uPakaiM.value = rt ? 1 : 0;
    }
    // kamera
    const s = { p: new T.Vector3(), yaw: 0, pit: 0, f: 62 },
      t = { p: new T.Vector3(), yaw: 0, pit: 0, f: 62 };
    let tur = !H.has('v') && !H.has('diam'),
      tt = +(H.get('t') || 0);
    const arah = (p, q) => {
      const d = new T.Vector3(...q).sub(new T.Vector3(...p)).normalize();
      return [Math.atan2(d.x, d.y), Math.asin(d.z)];
    };
    function ke(i, cepat) {
      const v = PV[i],
        [y, p] = arah(v[1], v[2]);
      t.p.set(...v[1]);
      let dy = y - t.yaw;
      dy -= Math.round(dy / 6.28318) * 6.28318;
      t.yaw += dy;
      t.pit = p;
      t.f = v[3];
      document.querySelectorAll('#pv button').forEach((b, j) => b.classList.toggle('on', j === i));
      if (cepat) {
        s.p.copy(t.p);
        s.yaw = t.yaw;
        s.pit = t.pit;
        s.f = t.f;
      }
    }
    PV.forEach((v, i) => {
      const b = document.createElement('button');
      b.textContent = v[0];
      b.onclick = () => {
        tur = false;
        ui();
        ke(i);
      };
      $('#pv').append(b);
    });
    const HL = J.halang;
    const batas = (p) => {
      for (let k = 0; k < 2; k++)
        for (const [x, y, r] of HL) {
          const dx = p.x - x,
            dy = p.y - y,
            d = Math.hypot(dx, dy),
            R = r + 0.22;
          if (d < R && d > 1e-4) {
            p.x = x + (dx / d) * R;
            p.y = y + (dy / d) * R;
          }
        }
      p.x = Math.min(6.05, Math.max(-5.35, p.x));
      p.y = Math.min(14.15, Math.max(-12.3, p.y));
    };
    const ptr = new Map(),
      joy = { x: 0, y: 0, id: null },
      key = {};
    let jarak = 0;
    cv.addEventListener('pointerdown', (e) => {
      cv.setPointerCapture(e.pointerId);
      ptr.set(e.pointerId, [e.clientX, e.clientY]);
      if (tur) {
        tur = false;
        t.p.copy(s.p);
        t.yaw = s.yaw;
        t.pit = s.pit;
        t.f = s.f;
        ui();
      }
      jarak = 0;
      $('#petunjuk').classList.add('pudar');
    });
    cv.addEventListener('pointermove', (e) => {
      const a = ptr.get(e.pointerId);
      if (!a) return;
      const dx = e.clientX - a[0],
        dy = e.clientY - a[1];
      a[0] = e.clientX;
      a[1] = e.clientY;
      if (ptr.size === 1) {
        const k = ((t.f * Math.PI) / 180 / innerHeight) * 1.15;
        t.yaw -= dx * k;
        t.pit = Math.max(-1.1, Math.min(1.2, t.pit + dy * k));
      } else if (ptr.size === 2) {
        const [p, q] = [...ptr.values()],
          d = Math.hypot(p[0] - q[0], p[1] - q[1]);
        if (jarak) t.f = Math.max(24, Math.min(80, (t.f * jarak) / d));
        jarak = d;
      }
    });
    const lep = (e) => {
      ptr.delete(e.pointerId);
      jarak = 0;
    };
    cv.addEventListener('pointerup', lep);
    cv.addEventListener('pointercancel', lep);
    cv.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        t.f = Math.max(24, Math.min(80, t.f * Math.exp(e.deltaY * 0.0008)));
      },
      { passive: false },
    );
    // tuas pindah ke tempat jempol menyentuh, lalu kembali saat dilepas
    const jz = $('#jz'),
      jj = $('#joy'),
      R = 56;
    jz.addEventListener('pointerdown', (e) => {
      if (joy.id !== null) return;
      jz.setPointerCapture(e.pointerId);
      joy.id = e.pointerId;
      joy.o = [Math.max(e.clientX, R + 8), Math.min(e.clientY, innerHeight - R - 8)];
      jj.style.cssText = `left:${joy.o[0] - R}px;top:${joy.o[1] - R}px;bottom:auto`;
      $('#petunjuk').classList.add('pudar');
      if (tur) {
        tur = false;
        t.p.copy(s.p);
        t.yaw = s.yaw;
        t.pit = s.pit;
        t.f = s.f;
        ui();
      }
      gj(e);
    });
    const gj = (e) => {
      if (joy.id !== e.pointerId) return;
      const x = (e.clientX - joy.o[0]) / R,
        y = (e.clientY - joy.o[1]) / R;
      const l = Math.max(1, Math.hypot(x, y));
      joy.x = x / l;
      joy.y = -y / l;
      $('#joy i').style.transform = `translate(${joy.x * 34}px,${-joy.y * 34}px)`;
    };
    jz.addEventListener('pointermove', gj);
    const jl = (e) => {
      if (joy.id !== e.pointerId) return;
      joy.id = null;
      joy.x = joy.y = 0;
      jj.style.cssText = $('#joy i').style.transform = '';
    };
    jz.addEventListener('pointerup', jl);
    jz.addEventListener('pointercancel', jl);
    addEventListener('keydown', (e) => {
      key[e.code] = 1;
      if (tur && /Key[WASD]|Arrow/.test(e.code)) {
        tur = false;
        t.p.copy(s.p);
        t.yaw = s.yaw;
        t.pit = s.pit;
        t.f = s.f;
        ui();
      }
    });
    addEventListener('keyup', (e) => (key[e.code] = 0));
    let waktu = +(H.get('n') ?? 0.45),
      wt = waktu;
    $('#waktu').value = waktu;
    $('#waktu').oninput = (e) => (wt = +e.target.value);
    function ui() {
      $('#tur').classList.toggle('on', tur);
      if (tur) document.querySelectorAll('#pv button').forEach((b) => b.classList.remove('on'));
    }
    $('#tur').onclick = () => {
      tur = !tur;
      if (!tur) {
        t.p.copy(s.p);
        t.yaw = s.yaw;
        t.pit = s.pit;
        t.f = s.f;
      }
      ui();
    };
    let pilih = false;
    $('#mutu').onclick = () => {
      pilih = true;
      const k = Object.keys(K);
      setMutu(k[(k.indexOf(mutu) + 1) % 3]);
    };
    setMutu(H.get('q') || (HP ? 'sedang' : 'tinggi'));
    addEventListener('resize', ukur);
    ke(+(H.get('v') || 0), true);
    ui();
    // jalur tur: titik kamera + titik pandang
    const TR = [
      [
        [1.6, -10.2, 1.66],
        [2.6, 4, 1.9],
      ],
      [
        [2.6, -5.6, 1.6],
        [4.5, 9, 1.7],
      ],
      [
        [1.4, -1.6, 1.55],
        [-5.5, 1.8, 2.3],
      ],
      [
        [-0.4, 1.4, 1.5],
        [-6, -1.5, 2.1],
      ],
      [
        [1.0, 5.2, 1.6],
        [-4.5, -6, 2.5],
      ],
      [
        [3.4, 8.2, 1.65],
        [7.5, 22, 0.9],
      ],
      [
        [4.4, 10.6, 1.6],
        [16, 24, -0.5],
      ],
      [
        [2.6, 11.2, 1.62],
        [-4.5, 2, 2.6],
      ],
      [
        [3.4, 3.0, 1.6],
        [4.6, -9, 1.6],
      ],
      [
        [3.2, -6.2, 1.62],
        [-1, -13, 3.0],
      ],
    ];
    const c1 = new T.CatmullRomCurve3(
        TR.map((q) => new T.Vector3(...q[0])),
        true,
        'centripetal',
      ),
      c2 = new T.CatmullRomCurve3(
        TR.map((q) => new T.Vector3(...q[1])),
        true,
        'centripetal',
      );
    let lt = performance.now(),
      fr = 0,
      ft = 0,
      fps = 0,
      low = 0;
    const hal = (x) => x * x * (3 - 2 * x),
      cl = (a, b, x) => a + (b - a) * x;
    function langkah(now) {
      const rd0 = (now - lt) / 1000,
        dt = Math.min(0.1, rd0);
      lt = now;
      // selama film pembuka diputar, HP tidak perlu menggambar pemandangan di belakangnya
      if (document.body.classList.contains('film')) return;
      U.uTime.value = H.has('diam') ? 3 : (U.uTime.value + dt) % 3600;
      if (tur) {
        tt = (tt + dt / 110) % 1;
        const p = c1.getPoint(tt),
          q = c2.getPoint(tt),
          [y, pi] = arah(p.toArray(), q.toArray());
        const k = 1 - Math.exp(-dt * (tt < 0.004 ? 60 : 2.2));
        s.p.lerp(p, k);
        let dy = y - s.yaw;
        dy -= Math.round(dy / 6.28318) * 6.28318;
        s.yaw += dy * k;
        s.pit += (pi - s.pit) * k;
        s.f += (64 - s.f) * k;
      } else {
        const x = joy.x + (key.KeyD || key.ArrowRight ? 1 : 0) - (key.KeyA || key.ArrowLeft ? 1 : 0),
          y = joy.y + (key.KeyW || key.ArrowUp ? 1 : 0) - (key.KeyS || key.ArrowDown ? 1 : 0);
        if (x || y) {
          const v = 1.9 * dt,
            c = Math.cos(t.yaw),
            n = Math.sin(t.yaw);
          t.p.x += (n * y + c * x) * v;
          t.p.y += (c * y - n * x) * v;
          t.p.z += (1.62 - t.p.z) * Math.min(1, dt * 3);
          batas(t.p);
        }
        const k = 1 - Math.exp(-dt * (x || y ? 12 : 3.2)),
          k2 = 1 - Math.exp(-dt * (ptr.size ? 18 : 4));
        s.p.lerp(t.p, k);
        s.yaw += (t.yaw - s.yaw) * k2;
        s.pit += (t.pit - s.pit) * k2;
        s.f += (t.f - s.f) * k2;
      }
      waktu += (wt - waktu) * Math.min(1, dt * 3);
      const w = hal(waktu);
      U.uNight.value = w;
      U.uNat.value.set(cl(0.92, 0.028, w ** 0.55), cl(0.86, 0.043, w ** 0.5), cl(0.98, 0.105, w ** 0.55));
      U.uLamp.value = cl(1.5, 1.75, w);
      U.uExp.value = cl(1.02, 1.55, w);
      gambar();
      fr++;
      ft += rd0;
      if (ft > 1) {
        fps = fr / ft;
        fr = ft = 0;
        $('#fps').textContent = Math.round(fps) + ' fps' + (!HP ? ' · ' + ((tri / 1000) | 0) + ' ribu segitiga' : '');
        if (!pilih && !H.has('q') && fps < 25) {
          if (++low >= 3) {
            low = 0;
            const k = Object.keys(K),
              i = k.indexOf(mutu);
            if (i > 0) setMutu(k[i - 1]);
          }
        } else low = 0;
      }
    }
    let tri = 0;
    const pl = new T.Plane(),
      q4 = new T.Vector4(),
      cp = new T.Vector4(),
      RX = new T.Matrix4().makeScale(1, 1, -1);
    function gambar() {
      cam.position.copy(s.p);
      const a = innerWidth / innerHeight;
      cam.fov =
        a > 1
          ? (2 * Math.atan((Math.tan((s.f * Math.PI) / 360) / Math.min(a, 2)) * 1.12) * 180) / Math.PI
          : Math.min(82, s.f * 1.08);
      cam.lookAt(
        s.p.x + Math.sin(s.yaw) * Math.cos(s.pit),
        s.p.y + Math.cos(s.yaw) * Math.cos(s.pit),
        s.p.z + Math.sin(s.pit),
      );
      cam.updateProjectionMatrix();
      cam.updateMatrixWorld();
      rd.info.reset();
      if (rt) {
        for (const o of petak) {
          const c = o.userData.c;
          o.geometry = o.userData.g2;
          o.visible = o.material !== M.kaca && Math.hypot(c[0] - s.p.x, c[1] - s.p.y) - c[3] < 24;
        }
        for (const o of kota) o.visible = false;
        L.visible = false;
        hias.tampil(false);
        U.uMir.value = 1;
        // kamera cermin: pantulkan terhadap z=0; balik sumbu X agar arah sisi muka tetap benar
        const e = cam.matrixWorld.clone().premultiply(RX);
        e.multiply(new T.Matrix4().makeScale(1, -1, 1));
        mc.matrixWorld.copy(e);
        mc.matrixWorldInverse.copy(e).invert();
        mc.projectionMatrix.copy(cam.projectionMatrix);
        pl.setFromNormalAndCoplanarPoint(new T.Vector3(0, 0, 1), new T.Vector3(0, 0, 0.004)).applyMatrix4(
          mc.matrixWorldInverse,
        );
        cp.set(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant);
        const P = mc.projectionMatrix;
        q4.x = (Math.sign(cp.x) + P.elements[8]) / P.elements[0];
        q4.y = (Math.sign(cp.y) + P.elements[9]) / P.elements[5];
        q4.z = -1;
        q4.w = (1 + P.elements[10]) / P.elements[14];
        cp.multiplyScalar(2 / cp.dot(q4));
        P.elements[2] = cp.x;
        P.elements[6] = cp.y;
        P.elements[10] = cp.z + 1;
        P.elements[14] = cp.w;
        mc.projectionMatrixInverse.copy(P).invert();
        mc.matrixWorldAutoUpdate = false;
        const rs = U.uRes.value.clone();
        U.uRes.value.set(rt.width, rt.height);
        rd.setRenderTarget(rt);
        rd.clear();
        rd.render(sc, mc);
        rd.setRenderTarget(null);
        U.uRes.value.copy(rs);
        U.uMir.value = 0;
        for (const o of petak) o.visible = true;
        for (const o of kota) o.visible = true;
        L.visible = true;
        hias.tampil(true);
      }
      hias.lihat(s.p);
      const lod = K[mutu].lod;
      for (const o of petak) {
        const c = o.userData.c;
        const d = Math.hypot(c[0] - s.p.x, c[1] - s.p.y, c[2] - s.p.z) - c[3];
        o.geometry = d < lod * Math.min(1.6, 60 / s.f) - c[3] * 0.0 ? o.userData.g : o.userData.g2;
      }
      rd.render(sc, cam);
      tri = rd.info.render.triangles;
    }
    muat(1, 'siap');
    gambar();
    window.SIAP = { tri, calls: rd.info.render.calls, gl: gl.getError() };
    window.teras = {
      ke: (i) => {
        tur = false;
        ke(i, true);
      },
      malam: (v) => {
        waktu = wt = v;
        const w = hal(v);
        U.uNight.value = w;
        U.uNat.value.set(cl(0.92, 0.028, w ** 0.55), cl(0.86, 0.043, w ** 0.5), cl(0.98, 0.105, w ** 0.55));
        U.uLamp.value = cl(1.5, 1.75, w);
        U.uExp.value = cl(1.02, 1.55, w);
      },
      jam: (v) => (U.uTime.value = v),
      gambar,
      set: (p, q, f) => {
        const [y, b] = arah(p, q);
        s.p.set(...p);
        s.yaw = y;
        s.pit = b;
        s.f = f;
        t.p.copy(s.p);
        t.yaw = y;
        t.pit = b;
        t.f = f;
      },
      info: () => ({ tri, calls: rd.info.render.calls, mutu, fps, p: s.p.toArray(), arah: s.yaw }),
    };
    document.body.classList.add('siap');
    if (H.has('diam')) {
      window.teras.malam(waktu);
      gambar();
    } else rd.setAnimationLoop(langkah);
  } catch (e) {
    console.error(e);
    $('#stat').textContent = 'Gagal: ' + e.message + ' (WebGL 2 diperlukan)';
  }
})();
