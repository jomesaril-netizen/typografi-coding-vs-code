# Typografi Coding VS Code

Skill untuk membuat lirik bergaya pseudo-Rust dengan ketikan sesuai vokal dan kamera halus. Agen membaca [SKILL.md](SKILL.md) sebagai titik masuk. Contoh perintah pengguna: *Buat versi 60 detik dari rekaman ini, ikuti vokal per kata.*

## Instalasi

Clone repositori ini ke folder skill agen, misalnya ~/.codex/skills/typografi-coding-vs-code untuk Codex. Untuk agen lain, arahkan agen ke SKILL.md. File assets/panggung.html bisa langsung dibuka di browser untuk mencoba demo visual asli **Lampu Kota** berdurasi 7,5 detik.

## Render MP4

Gunakan Node.js 20+, FFmpeg dengan libx264, dan Chromium. Dari root repositori jalankan:

~~~sh
npm ci
npx --no-install playwright-core install chromium
node scripts/render.mjs assets/panggung.html demo.mp4
~~~

Jika memakai Chromium yang sudah terpasang, isi variabel lingkungan CHROMIUM_PATH dengan path executable dan lewati instalasi browser. FFMPEG dan FFPROBE dapat diisi bila executable berada di luar PATH. Untuk lagu sendiri, letakkan audio di samping salinan HTML dan edit objek song sesuai SKILL.md. Gunakan nama output baru.

Demo menghasilkan video 576 × 1024, 60 fps, 450 frame. Dengan audio, renderer memotong rekaman memakai offset dan durasi klip. Periksa hasil dengan:

~~~sh
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of json demo.mp4
~~~
