// Cek otomatis: game terbuka, tergambar, tombolnya bekerja, dan tidak ada error.
// Jalankan setelah `npm run build`. Kecepatan (fps) tidak diukur di sini, karena mesin ini tanpa kartu grafis.
import { mkdirSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { buka } from './browser.mjs';

const BATAS_UNDUH = 15e6; // unduhan pertama maksimal 15 MB (rencana game)
const BATAS_SEGITIGA = 1e6;
const gagal = [];
const uji = (nama, lulus, ket = '') => {
  console.log(`${lulus ? 'LULUS' : 'GAGAL'}  ${nama}${ket ? ` (${ket})` : ''}`);
  if (!lulus) gagal.push(nama);
};
const ukuran = (d) =>
  readdirSync(d, { withFileTypes: true }).reduce(
    (n, f) => n + (f.isDirectory() ? ukuran(join(d, f.name)) : statSync(join(d, f.name)).size),
    0,
  );

mkdirSync('hasil', { recursive: true });
// tiap pemain hanya mengunduh satu dari dua berkas film
const berat = ukuran('dist') - Math.min(...readdirSync('dist/film').map((f) => statSync(join('dist/film', f)).size));
uji('ukuran unduhan', berat < BATAS_UNDUH, `${(berat / 1e6).toFixed(1)} MB`);

// HP tegak dulu, lalu diputar mendatar seperti pemain sungguhan
const { hal, masalah, siap, tutup } = await buka({
  lebar: 360,
  tinggi: 800,
  sentuh: true,
  hash: 'v=0&q=hemat&noaa=1&s=.5',
});
const sentuh = await hal.context().newCDPSession(hal);
const jari = (type, ...titik) =>
  sentuh.send('Input.dispatchTouchEvent', { type, touchPoints: titik.map(([id, x, y]) => ({ id, x, y })) });
// menunggu sampai tombol muncul (atau hilang), karena mesin tes ini lambat menggambar
const tampak = (id, ya = true) =>
  hal
    .waitForFunction(
      ([id, ya]) => !!document.querySelector(id)?.checkVisibility({ visibilityProperty: true }) === ya,
      [id, ya],
      {
        timeout: 15_000,
      },
    )
    .then(
      () => true,
      () => false,
    );
const hilang = (id) => tampak(id, false);
const foto = (n) => hal.screenshot({ path: `hasil/cek-${n}.png`, timeout: 90_000 });
try {
  uji('tempat terbuka', typeof siap === 'object' && siap.gl === 0, JSON.stringify(siap));
  uji('jumlah segitiga', siap.tri > 1e5 && siap.tri < BATAS_SEGITIGA, `${siap.tri}`);
  await hal.waitForTimeout(1200);
  uji('kartu muncul saat tegak', (await tampak('#masuk')) && (await hilang('#menu')));
  await foto('tegak');

  await hal.tap('#masuk');
  await hal.waitForTimeout(800);
  uji('layar penuh menyala', await hal.evaluate(() => !!document.fullscreenElement));
  // jendela layar penuh tidak bisa diubah ukurannya, jadi keluar dulu baru diputar
  await hal.evaluate(() => document.exitFullscreen());
  await hal.waitForTimeout(500);
  uji('kartu kembali bila keluar saat tegak', await tampak('#masuk'));
  await hal.setViewportSize({ width: 800, height: 360 });
  await hal.waitForTimeout(1500);
  uji('film pembuka diputar', (await tampak('#lompat')) && (await hilang('#masuk')) && (await hilang('#menu')));
  await hal.waitForFunction(() => document.querySelector('#film video').currentTime > 1, null, { timeout: 30_000 });
  await foto('film');
  await hal.tap('#lompat');
  uji('masuk setelah film dilewati', (await tampak('#menu')) && (await hilang('#film')));

  await hal.tap('#menu');
  await tampak('#panel');
  await foto('menu');
  await hal.tap('text=Kafe');
  uji('menu tertutup setelah memilih', await hilang('#panel'));
  await hal.waitForTimeout(4000);
  const info = () => hal.evaluate(() => window.teras.info());
  const a = await info();
  // jempol kiri mendorong tuas, jempol kanan menggeser pandangan, bersamaan
  await jari('touchStart', [1, 150, 230]);
  await jari('touchStart', [1, 150, 230], [2, 560, 180]);
  await jari('touchMove', [1, 150, 280], [2, 520, 180]);
  await jari('touchMove', [1, 150, 285], [2, 470, 180]);
  await hal.waitForTimeout(3000);
  await foto('jalan');
  await jari('touchEnd');
  await hal.waitForTimeout(500);
  const b = await info();
  const jarak = Math.hypot(a.p[0] - b.p[0], a.p[1] - b.p[1]);
  uji('jalan dengan jempol kiri', jarak > 0.3, `${jarak.toFixed(2)} m`);
  uji('melihat dengan jempol kanan', Math.abs(a.arah - b.arah) > 0.1, `${(a.arah - b.arah).toFixed(2)} rad`);
  await hal.waitForTimeout(1500);
  const c = await info();
  uji('berhenti saat dilepas', Math.hypot(c.p[0] - b.p[0], c.p[1] - b.p[1]) < 0.4);

  await hal.tap('#menu');
  await tampak('#panel');
  const sebelum = await hal.textContent('#mutu');
  await hal.tap('#mutu');
  uji('tombol mutu', (await hal.textContent('#mutu')) !== sebelum);
  await hal.tap('#ui0');
  await hal.waitForTimeout(700);
  uji('sembunyikan tombol', (await tampak('#menu')) && (await hilang('#joy')) && (await hilang('#fps')));
  await hal.tap('#menu');
  await hal.waitForTimeout(700);
  uji('tombol kembali', await tampak('#joy'));
  uji('tanpa error', masalah.length === 0, masalah.slice(0, 3).join(' | ').slice(0, 400));
} finally {
  await tutup();
}
if (gagal.length) {
  console.error(`\n${gagal.length} cek gagal: ${gagal.join(', ')}`);
  process.exit(1);
}
console.log('\nSemua cek lulus.');
process.exit(0);
