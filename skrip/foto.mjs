// Foto beberapa sudut. Contoh: npm run foto -- 1280x720 tinggi 0:0.45 3:0.2 1:1
// Bentuknya nomor-sudut:waktu. Sudut 0 Teras, 1 Kafe, 2 Meja, 3 Kota, 4 Serambi, 5 Patung. Waktu 0 senja, 1 malam.
import { mkdirSync } from 'node:fs';
import { buka } from './browser.mjs';

const [ukuran = '1280x720', mutu = 'tinggi', ...sudut] = process.argv.slice(2);
const [lebar, tinggi] = ukuran.split('x').map(Number);
mkdirSync('hasil', { recursive: true });
const { hal, masalah, tutup } = await buka({ lebar, tinggi, hash: `diam=1&noaa=1&q=${mutu}` });
await hal.addStyleTag({ content: '.ui,#muat{display:none!important}' });
for (const s of sudut.length ? sudut : ['0:0.45']) {
  const [v, n] = s.split(':').map(Number);
  await hal.evaluate(
    ([v, n]) => {
      window.teras.ke(v);
      window.teras.malam(n);
      window.teras.gambar();
    },
    [v, n || 0],
  );
  const path = `hasil/sudut${v}-waktu${n || 0}.png`;
  await hal.screenshot({ path, timeout: 120_000 });
  console.log(path);
}
if (masalah.length) console.log(masalah.join('\n'));
await tutup();
process.exit(0);
