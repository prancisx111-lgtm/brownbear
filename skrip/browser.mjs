// Menyajikan hasil build dan membukanya di Chromium tanpa layar. Dipakai cek.mjs dan foto.mjs.
import { chromium } from 'playwright-core';
import { preview } from 'vite';

const ARG = [
  '--use-gl=angle',
  '--use-angle=swiftshader',
  '--enable-unsafe-swiftshader',
  '--ignore-gpu-blocklist',
  '--no-sandbox',
];

export async function buka({ lebar, tinggi, hash, sentuh = false }) {
  const server = await preview({ preview: { host: '127.0.0.1', port: 4173, strictPort: true }, logLevel: 'error' });
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ARG });
  const hal = await browser.newPage({
    viewport: { width: lebar, height: tinggi },
    deviceScaleFactor: 1,
    hasTouch: sentuh,
    isMobile: sentuh,
  });
  const masalah = [];
  hal.on('console', (m) => ['error', 'warning'].includes(m.type()) && masalah.push(`${m.type()}: ${m.text()}`));
  hal.on('response', (r) => r.status() >= 400 && masalah.push(`${r.status()}: ${r.url()}`));
  hal.on('pageerror', (e) => masalah.push(`halaman: ${e.message}`));
  hal.on('requestfailed', (r) => masalah.push(`gagal unduh: ${r.url()}`));
  await hal.goto(`http://127.0.0.1:4173/#${hash}`);
  await hal.waitForFunction(
    () => window.SIAP || document.querySelector('#stat').textContent.startsWith('Gagal'),
    null,
    { timeout: 180_000 },
  );
  const siap = await hal.evaluate(() => window.SIAP ?? document.querySelector('#stat').textContent);
  const tutup = async () => {
    await browser.close();
    await server.close();
  };
  return { hal, masalah, siap, tutup };
}
