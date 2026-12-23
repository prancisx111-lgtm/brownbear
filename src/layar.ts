// Layar penuh dan posisi mendatar. Di HP, game dibuka lewat satu kartu: sekali tekan, layar jadi penuh dan berputar.
// Browser hanya mengizinkan keduanya setelah ada sentuhan, jadi kartunya tidak bisa dilewati otomatis.
import { film } from './film';

const cari = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const akar = document.documentElement;
const kelas = document.body.classList;
const hp = matchMedia('(pointer: coarse)').matches;
const tegak = matchMedia('(orientation: portrait)');

let mulai = !hp; // pemain sudah menekan salah satu tombol di kartu
let bolehTegak = false; // pemain memilih tetap tegak
let gagalPutar = false; // browser tidak bisa memutar layar sendiri, misalnya iPhone

function perbarui() {
  const boleh = !hp || (mulai && (bolehTegak || !tegak.matches));
  kelas.toggle('film', boleh && !film.selesai);
  kelas.toggle('masuk', boleh && film.selesai);
  if (!film.selesai) {
    if (boleh) film.putar(perbarui);
    else film.jeda();
  }
  kelas.toggle('layar-penuh', !!document.fullscreenElement);
  cari('penuh').setAttribute('aria-label', document.fullscreenElement ? 'Keluar dari layar penuh' : 'Layar penuh');
  cari('pesan').textContent = !tegak.matches
    ? 'Paling enak dalam layar penuh.'
    : gagalPutar
      ? 'Putar HP Anda ke posisi mendatar. Kalau tidak berubah, nyalakan putar otomatis.'
      : 'Game ini dimainkan mendatar. Layarnya berputar sendiri.';
  cari('lewat').textContent = tegak.matches ? 'Tetap tegak' : 'Tanpa layar penuh';
}

async function penuhi() {
  try {
    if (!document.fullscreenElement) await akar.requestFullscreen({ navigationUI: 'hide' });
  } catch {
    // tidak didukung: lanjut tanpa layar penuh
  }
  if (!hp) return;
  try {
    // belum ada di tipe bawaan TypeScript
    await (screen.orientation as ScreenOrientation & { lock(arah: string): Promise<void> }).lock('landscape');
    gagalPutar = false;
  } catch {
    gagalPutar = true;
  }
}

cari('masuk').onclick = async () => {
  mulai = true;
  bolehTegak = false;
  await penuhi();
  perbarui();
};
cari('lewat').onclick = () => {
  mulai = true;
  bolehTegak = tegak.matches;
  perbarui();
};
cari('penuh').onclick = async () => {
  if (document.fullscreenElement) await document.exitFullscreen();
  else await penuhi();
  perbarui();
};
cari('penuh').hidden = !document.fullscreenEnabled;

const menu = (buka: boolean) => {
  kelas.toggle('menu', buka);
  cari('menu').setAttribute('aria-expanded', String(buka));
};
cari('menu').onclick = () => {
  if (kelas.contains('bersih')) kelas.remove('bersih');
  else menu(!kelas.contains('menu'));
};
cari('ui0').onclick = () => {
  menu(false);
  kelas.add('bersih');
};
// di HP menu menutupi tuas, jadi ditutup setelah memilih tempat atau menyentuh pemandangan
if (hp) for (const id of ['c', 'jz']) cari(id).addEventListener('pointerdown', () => menu(false));
if (hp) for (const id of ['pv', 'tur']) cari(id).addEventListener('click', () => menu(false));
menu(!hp);

tegak.addEventListener('change', perbarui);
document.addEventListener('fullscreenchange', perbarui);
perbarui();
