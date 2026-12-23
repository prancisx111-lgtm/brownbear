// Film pembuka: diputar sambil game dimuat. Bisa dilewati begitu game siap.
const kelas = document.body.classList;
const kotak = document.getElementById('film') as HTMLElement;
const video = kotak.querySelector('video') as HTMLVideoElement;
const lewati = document.getElementById('lompat') as HTMLButtonElement;
const alamat = new URLSearchParams(location.hash.slice(1));
const hemat = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;

/** Tidak diputar bila pemain meminta sedikit gerakan, menghemat kuota, atau alamatnya menunjuk satu sudut tertentu. */
export const film = {
  selesai:
    !!hemat ||
    matchMedia('(prefers-reduced-motion: reduce)').matches ||
    alamat.has('diam') ||
    alamat.get('film') === '0',
  putar,
  jeda: () => video.pause(),
};

let habis = false; // film sudah sampai akhir, tinggal menunggu game
let kabari = () => {};

function selesai() {
  if (film.selesai) return;
  film.selesai = true;
  video.pause();
  kabari();
  // berkasnya dilepas setelah layar berganti, supaya memorinya kembali
  setTimeout(() => kotak.remove(), 1500);
}

function putar(setelah: () => void) {
  kabari = setelah;
  if (habis) return;
  video.play().catch((e: DOMException) => {
    // jeda dari kita sendiri bukan kegagalan
    if (e.name !== 'AbortError') selesai();
  });
}

if (film.selesai) kotak.remove();
else {
  video.preload = 'auto';
  video.addEventListener('ended', () => {
    habis = true;
    if (kelas.contains('siap')) selesai();
  });
  video.querySelector('source:last-of-type')?.addEventListener('error', selesai);
  video.addEventListener('error', selesai);
  lewati.onclick = selesai;
  new MutationObserver(() => {
    if (habis && kelas.contains('siap')) selesai();
  }).observe(document.body, { attributeFilter: ['class'] });
}
