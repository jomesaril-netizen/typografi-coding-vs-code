# Tipografi Coding VS Code

Kirim **judul lagu + artis** atau **link track Spotify** ke agen. Skill mencari rekaman, mengambil audio, mencari teks lirik, dan mengukur waktu kata pada rekaman itu. Hasilnya berupa HTML yang dapat diedit dan video vertikal 576 × 1024, 60 fps.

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

Untuk Spotify, berikan URL track sebagai argumen pertama. --country menentukan storefront Apple (default ID); --model menerima nama atau folder model Whisper lokal. FFMPEG, FFPROBE, YT_DLP dan CHROMIUM_PATH bisa diisi dengan lokasi executable. Agen memeriksa rilis, panjang media dan kecocokan teks. Preview resmi bisa berbeda per negara. Pencarian cadangan memerlukan kanal artis dan versi yang cocok. Jika sumber menghalangi akses atau katalog lirik kosong, [panduan agen](SKILL.md) menjelaskan pemulihannya.

## Mengedit kata dan timing

- source.json memuat rilis, sumber audio, sumber lirik bila ditemukan, offset dan durasi. Simpan clip.m4a di samping index.html untuk playback.
- transcript.json adalah **perkiraan transkripsi dari audio**. lyrics.txt adalah teks pembanding. Jika kedua sumber berbeda terlalu jauh, proses berhenti sebelum membuat animasi. Kesamaan teks belum membuktikan akurasi timing; dengarkan bagian dengan vokal cepat atau bertumpuk.
- words.json adalah data final. Setiap elemen memuat word, start, end (detik relatif klip), dan line (ID frasa). Urutan dan tanda baca dipertahankan. Ubah data ini bila perlu, lalu jalankan perintah berikut. Tidak perlu mengunduh atau mentranskripsi ulang.

~~~sh
python scripts/prepare.py --out hasil/mangu --reviewed hasil/mangu/words.json
~~~

Untuk mencoba render tanpa internet setelah dependensi tersedia, buka [demo orisinal Lampu Kota](assets/panggung.html) atau render langsung:

~~~sh
node scripts/render.mjs assets/panggung.html demo.mp4
python -m unittest discover -s tests
~~~

Media lagu yang dihasilkan tetap di folder hasil lokal.
