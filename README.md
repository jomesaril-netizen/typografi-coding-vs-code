# Tipografi Coding VS Code

Kirim **judul lagu + artis** atau **link track Spotify** ke agen. Skill mencari rekaman dan lirik, lalu mengukur waktu setiap kata pada potongan audio yang dipilih. Contoh pesan: *“Bikin Mangu — Fourtwnty, 35 detik, pakai gaya macro.”*

Preset bawaan **macro** memakai close-up editor miring, zoom yang mengikuti kursor, sorot teks dan kursor, pantulan, fokus antarbaris, dan zoom-out terminal. Hasilnya HTML dengan pemutar audio dan MP4 vertikal 576 × 1024 pada 30 fps. Pilih `--preset classic` untuk gaya awal 60 fps.

## Memasang skill

Clone repo ke folder skill agen (misalnya ~/.codex/skills/typografi-coding-vs-code) atau arahkan agen ke [SKILL.md](SKILL.md). Contoh pesan: *“Bikin Mangu — Fourtwnty, 30 detik, pakai skill ini.”* Agen menjalankan langkah teknis di bawah.

## Menjalankan di mesin agen

Diperlukan akses internet untuk pencarian dan model pertama, FFmpeg dan FFprobe, Python 3.10+ dengan faster-whisper, serta Node.js 20+ dan Chromium untuk ekspor. uv menyiapkan paket Python di environment terisolasi. Alternatifnya gunakan python -m venv, instal requirements.txt di venv itu, lalu jalankan python scripts/prepare.py. Gunakan sumber yang sesuai untuk tujuan penggunaan.

~~~sh
npm ci
npx --no-install playwright-core install chromium
uv run --with-requirements requirements.txt python scripts/prepare.py "Mangu" --artist Fourtwnty --language id --duration 30 --out hasil/mangu
node scripts/render.mjs hasil/mangu/index.html hasil/mangu/mangu.mp4
~~~

Untuk Spotify, berikan URL track sebagai argumen pertama. --country menentukan storefront Apple (default ID). --model menerima nama atau folder model Whisper lokal. FFMPEG, FFPROBE, YT_DLP dan CHROMIUM_PATH bisa diisi dengan lokasi executable. Agen memeriksa rilis, panjang media dan kecocokan teks. Preview resmi bisa berbeda per negara. Pencarian cadangan memerlukan kanal artis dan versi yang cocok. Jika sumber menghalangi akses atau katalog lirik kosong, [panduan agen](SKILL.md) menjelaskan pemulihannya.

## Mengedit kata dan timing

- source.json memuat rilis, sumber audio, sumber lirik bila ditemukan, offset, durasi dan preset. Simpan clip.m4a dan folder fonts hasil preset macro di samping index.html untuk playback.
- transcript.json adalah **perkiraan transkripsi dari audio**. lyrics.txt adalah teks pembanding. Jika kedua sumber berbeda terlalu jauh, proses berhenti sebelum membuat animasi. Kesamaan teks belum membuktikan akurasi timing; dengarkan bagian dengan vokal cepat atau bertumpuk.
- words.json adalah data final. Setiap elemen memuat word, start, end (detik relatif klip), dan line (ID frasa). Urutan dan tanda baca dipertahankan. Ubah data ini bila perlu, lalu jalankan perintah berikut. Tidak perlu mengunduh atau mentranskripsi ulang.

~~~sh
python scripts/prepare.py --out hasil/mangu --reviewed hasil/mangu/words.json --preset macro
~~~

Untuk mencoba render tanpa internet setelah dependensi tersedia, buka [demo orisinal Lampu Kota](assets/panggung.html) atau render langsung:

~~~sh
node scripts/render.mjs assets/panggung.html demo.mp4
python -m unittest discover -s tests
~~~

Media lagu yang dihasilkan tetap di folder hasil lokal.
