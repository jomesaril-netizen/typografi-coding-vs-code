# Tipografi Coding VS Code

Kirim **judul lagu + artis** atau **link track Spotify** ke agen. Skill mencari rekaman dan lirik, lalu mengukur waktu setiap kata pada potongan audio yang dipilih. Contoh pesan: *“Bikin Mangu — Fourtwnty, 35 detik, pakai December Close-up.”*

Preset **december-closeup** memakai tampilan neon gelap dari “Masalah Masa Depan” versi Close-up Tanpa Panel. Kamera mengikuti kursor dan mundur tipis saat pindah baris sebelum mendekat kembali. Hasilnya vertikal 576 × 1024 pada 60 fps. Tambahkan `--with-audio` untuk menyertakan potongan musik yang dipakai menyelaraskan lirik. Preset `december`, `macro`, dan `classic` tersedia untuk gaya terdahulu. Jika menjalankan `prepare.py` langsung tanpa `--preset`, alur lama tetap memilih `macro`.

Preset **dashboard** menampilkan panel Testing, tab file, nomor baris, minimap, hasil cue dan status bar dalam video vertikal 60 fps. Pilih bahasa pemrograman dengan `--code-language`. Contoh kode dan ekstensi berasal dari [katalog 26 bahasa](references/code-languages.md).

Preset **macro-outro** memakai close-up editor gelap untuk pembuka dan adegan lirik, lalu kamera mundur ke dashboard Testing menjelang akhir. Ketikan berlanjut pada timeline yang sama selama transisi. Pilih bahasa dengan `--code-language`; render bawaan 60 fps. Simpan `dashboard.css` dan `dashboard.js` di samping HTML.

## Memasang skill

Clone repo ke folder skill agen (misalnya ~/.codex/skills/typografi-coding-vs-code) atau arahkan agen ke [SKILL.md](SKILL.md). Contoh pesan: *“Bikin Mangu — Fourtwnty, 30 detik, pakai skill ini.”* Agen menjalankan langkah teknis di bawah.

## Menjalankan di mesin agen

Diperlukan akses internet untuk pencarian dan model pertama, FFmpeg dan FFprobe, Python 3.10+ dengan faster-whisper, serta Node.js 20+ dan Chromium untuk ekspor. uv menyiapkan paket Python di environment terisolasi. Alternatifnya gunakan python -m venv, instal requirements.txt di venv itu, lalu jalankan python scripts/prepare.py. Gunakan sumber yang sesuai untuk tujuan penggunaan.

~~~sh
npm ci
npx --no-install playwright-core install chromium
uv run --with-requirements requirements.txt python scripts/prepare.py "Mangu" --artist Fourtwnty --language id --duration 30 --preset december-closeup --out hasil/mangu
node scripts/render.mjs hasil/mangu/index.html hasil/mangu/mangu.mp4 --with-audio
~~~

Untuk Spotify, berikan URL track sebagai argumen pertama. --country menentukan storefront Apple (default ID). --model menerima nama atau folder model Whisper lokal. FFMPEG, FFPROBE, YT_DLP dan CHROMIUM_PATH bisa diisi dengan lokasi executable. Agen memeriksa rilis, panjang media dan kecocokan teks. Preview resmi bisa berbeda per negara. Pencarian cadangan memerlukan kanal artis dan versi yang cocok. Jika sumber menghalangi akses atau katalog lirik kosong, [panduan agen](SKILL.md) menjelaskan pemulihannya.

## Mengedit kata dan timing

- source.json memuat rilis, sumber audio, sumber lirik bila ditemukan, offset, durasi dan preset. Simpan clip.m4a dan folder fonts di samping index.html untuk playback.
- transcript.json adalah **perkiraan transkripsi dari audio**. lyrics.txt adalah teks pembanding. Jika kedua sumber berbeda terlalu jauh, proses berhenti sebelum membuat animasi. Kesamaan teks belum membuktikan akurasi timing; dengarkan bagian dengan vokal cepat atau bertumpuk.
- words.json adalah data final. Setiap elemen memuat word, start, end (detik relatif klip), dan line (ID frasa). Urutan dan tanda baca dipertahankan. Ubah data ini bila perlu, lalu jalankan perintah berikut. Tidak perlu mengunduh atau mentranskripsi ulang.

~~~sh
python scripts/prepare.py --out hasil/mangu --reviewed hasil/mangu/words.json --preset december-closeup
~~~

## Contoh December Close-up

![Contoh Lampu Kota dengan close-up neon dan zoom saat pindah baris](examples/december-closeup/preview.gif)

“Lampu Kota” memakai dua baris teks orisinal dengan cue contoh. Setelah Node.js, Chromium, FFmpeg, dan Python tersedia, render demo ini dari root repo. Demo memakai klip senyap sebagai acuan durasi dan bisa dirender tanpa mengunduh lagu atau model transkripsi.

~~~sh
mkdir -p hasil/contoh-december
cp examples/december-closeup/source.json hasil/contoh-december/
ffmpeg -f lavfi -i anullsrc=r=44100:cl=stereo -t 6 -c:a aac hasil/contoh-december/clip.m4a
python scripts/prepare.py --out hasil/contoh-december --reviewed examples/december-closeup/words.json --preset december-closeup
node scripts/render.mjs hasil/contoh-december/index.html hasil/contoh-december/hasil.mp4
~~~

Media lagu yang dihasilkan tetap di folder hasil lokal.

~~~sh
python -m unittest discover -s tests
~~~
