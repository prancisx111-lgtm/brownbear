import { defineConfig } from 'vite';
import nama from './src/nama.json' with { type: 'json' };

// Alamat uji tambahan, misalnya HOST_UJI=uji.domain-anda.com
const hostUji = process.env.HOST_UJI?.split(',').filter(Boolean) ?? [];
const server = { host: '0.0.0.0', port: 8080, allowedHosts: ['.e2b.app', '.trycloudflare.com', ...hostUji] };

export default defineConfig({
  base: './',
  server,
  preview: server,
  build: { target: 'es2022', chunkSizeWarningLimit: 1000 },
  plugins: [
    {
      name: 'nama-game',
      transformIndexHtml: (html) =>
        html
          .replaceAll('%JUDUL%', `${nama.nama}: ${nama.anak}`)
          .replaceAll('%NAMA%', nama.nama)
          .replaceAll('%ANAK%', nama.anak),
    },
  ],
});
