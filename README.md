# BrownBear: Godfather

[![Periksa](https://github.com/prancisx111-lgtm/brownbear/actions/workflows/periksa.yml/badge.svg)](https://github.com/prancisx111-lgtm/brownbear/actions/workflows/periksa.yml)

Game 3D di browser HP tentang kota Belle Époque yang kehilangan bunyinya.

![Teras kota saat senja](docs/gambar/teras-senja.jpg)

Setiap malam kabut mengambil satu bunyi dari kota. Malam ini malam ke-27. Kamu berjalan di jalanan yang pucat dan bisu, mencari bunyi yang hilang, lalu melihat tempat itu hidup kembali: warna, cahaya, musik, dan orang-orangnya. Tidak ada pertarungan.

| ![Kafe pada malam hari](docs/gambar/kafe-malam.jpg) | ![Kota dilihat dari teras](docs/gambar/kota-senja.jpg) |
|---|---|

Semua gambar di atas diambil langsung dari game.

## Status

- [x] Teras kota: bisa dijelajahi, waktunya bisa diubah dari senja ke malam
- [ ] Teras dibuat lebih ringan untuk HP
- [ ] Tokoh yang bisa berjalan
- [ ] Momen "hidup kembali" dan teka-teki pertama
- [ ] Dua tempat lagi, mode foto, busana
- [ ] Bertemu pemain lain
- [ ] Rilis

## Menjalankan

Butuh Node 22.12 atau lebih baru.

```bash
git clone https://github.com/prancisx111-lgtm/brownbear.git
cd brownbear
npm ci
npm run dev
```

Lalu buka `http://localhost:8080`. Di mesin Linux yang masih kosong, `skrip/siapkan.sh` memasang Node, cloudflared, dan semua paketnya sekaligus.

Geser untuk melihat, tuas kiri atau WASD untuk berjalan, cubit atau gulir untuk mendekat.

## Perintah

| Perintah | Fungsi |
|---|---|
| `npm run dev` | Preview langsung, berubah begitu kode disimpan |
| `npm run build` | Membuat versi jadi di `dist/` |
| `npm run periksa` | Cek format dan tipe |
| `npm run rapikan` | Merapikan format kode |
| `npm run cek` | Membuka hasil build, mencoba tombol, dan memastikan tidak ada error |
| `npm run foto -- 1280x720 tinggi 0:0.45` | Memotret sudut tertentu ke folder `hasil/` |
| `npm run cahaya` | Menghitung cahaya di Blender, hanya bagian yang berubah |
| `alat/film/ringkas.sh film.mp4` | Memperkecil film pembuka menjadi dua berkas di `public/film/` |
| `python3 alat/foto_asli.py` | Membuat ulang tekstur kelopak, mawar, dan bir dari foto asli |

`cek` dan `foto` butuh `npm run build` lebih dulu dan Chromium: `npx playwright-core install --only-shell chromium`.

## Isi repo

| Folder | Isi |
|---|---|
| `src/` | Kode game (three.js). Nama game ada di `src/nama.json` |
| `public/tempat/` | Tempat yang sudah jadi: bentuk, tekstur, dan peta cahaya |
| `public/film/` | Film pembuka yang diputar selama game dimuat |
| `alat/film/` | Pembuat film pembuka: tokoh, baju, gerak, kamera. Dirender lewat workflow **Film pembuka** |
| `alat/` | Pembuat tempat: bentuk dari Python, cahaya dari Blender |
| `skrip/` | Pemeriksa, foto, dan penyiapan mesin |
| `.github/workflows/` | Pemeriksaan otomatis dan hitung cahaya di GitHub Actions |

## Kenapa ringan

Cahaya dan bayangan dihitung sekali di Blender, dalam dua lapis: langit dan lampu. Hasilnya disimpan di model. HP tinggal mencampur keduanya, jadi senja bisa berubah ke malam tanpa menghitung bayangan.

## Supaya tidak membangun dari nol

| Yang diubah | Yang perlu dijalankan |
|---|---|
| Kelopak, bunga, bir (`src/teras/hiasan.js`) | Tidak ada. Langsung berganti di `npm run dev`, tanpa memuat ulang halaman |
| Shader dan kontrol (`bahan.js`, `teras.js`) | Tidak ada. Halaman memuat ulang sendiri |
| Bangunan atau lampu (`alat/`) | Workflow **Hitung cahaya** di tab Actions |

Hiasan meminjam cahaya dari peta yang sudah ada, jadi tidak ikut dihitung di Blender. Workflow **Hitung cahaya** membagi pekerjaan ke 19 mesin sekaligus dan melewati bagian yang masukannya tidak berubah. Hitungan penuh dari nol 2 menit 25 detik sampai artifact `teras` siap diunduh (diukur 23 Desember 2026), lalu foto dan tesnya menyusul. Pilihan `coba` memakai sampel lebih sedikit untuk melihat arah cahaya. Hasilnya berupa artifact yang bisa dilihat dulu sebelum dipakai.

## Lisensi

Kode dan karya di repo ini belum berlisensi terbuka, jadi hak ciptanya tetap milik pembuatnya. Aset pihak ketiga tercatat di [LISENSI-PIHAK-KETIGA.md](LISENSI-PIHAK-KETIGA.md).
