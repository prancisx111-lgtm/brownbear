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
const berat = ukuran('dist');
uji('ukuran unduhan', berat < BATAS_UNDUH, `${(berat / 1e6).toFixed(1)} MB`);

const { hal, masalah, siap, tutup } = await buka({
  lebar: 360,
  tinggi: 640,
  sentuh: true,
  hash: 'v=0&q=hemat&noaa=1&s=.5',
});
try {
  uji('tempat terbuka', typeof siap === 'object' && siap.gl === 0, JSON.stringify(siap));
  uji('jumlah segitiga', siap.tri > 1e5 && siap.tri < BATAS_SEGITIGA, `${siap.tri}`);
  const posisi = () => hal.evaluate(() => window.teras.info().p);
  await hal.click('text=Kafe');
  await hal.waitForTimeout(4000);
  const a = await posisi();
  await hal.keyboard.down('KeyS');
  await hal.waitForTimeout(3000);
  await hal.keyboard.up('KeyS');
  const b = await posisi();
  const jarak = Math.hypot(a[0] - b[0], a[1] - b[1]);
  uji('berjalan', jarak > 0.3, `${jarak.toFixed(2)} m`);
  const sebelum = await hal.textContent('#mutu');
  await hal.click('#mutu');
  uji('tombol mutu', (await hal.textContent('#mutu')) !== sebelum);
  await hal.screenshot({ path: 'hasil/cek.png', timeout: 90_000 });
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
