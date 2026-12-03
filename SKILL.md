---
name: typografi-coding-vs-code
description: Buat video lirik bergaya editor kode dari judul lagu, artis, atau link Spotify. Cari rekaman dan lirik sendiri, cocokkan setiap kata dengan vokal, lalu render MP4 vertikal dengan close-up 3D, kursor menyala, pantulan, dan zoom halus.
---

# Tipografi coding VS Code

Saat pengguna memberi judul atau link, kerjakan pencarian, pengambilan media, penyiapan cue, dan render sendiri. Ambil judul/artis dari percakapan. Untuk “judul — artis”, teruskan sebagai dua argumen. Tanyakan artis hanya jika kandidat benar-benar ambigu. Gunakan versi yang diminta. Catat bila alternatif clean, live atau remix memerlukan keputusan pengguna.

## Mulai dari lagu

1. Masuk ke folder skill. Siapkan dependensi lokal sesuai [README](README.md). Jalankan perintah berikut sendiri. Pilih folder output baru di ruang kerja pengguna, di luar folder skill.
2. Untuk judul, jalankan perintah di bawah. Untuk Spotify, ganti judul dengan URL track lengkap; artis diperoleh dari embed. Gunakan durasi yang diminta. Jika pengguna menyebut bagian tertentu, cari rentangnya di rekaman dan pakai --start (detik relatif terhadap sumber audio yang dipilih).
3. Periksa source.json, clip.m4a, words.json dan index.html. Sumber bisa berupa preview dengan posisi awal berbeda dari album. Timeline dibangun dari vokal pada klip yang dipakai. Periksa kata pertama, kata terakhir, pengulangan, jeda, dan bagian rap. Jika klip memotong kata atau berisi intro instrumental, pilih rentang lain atau cari rekaman lebih panjang lalu ulangi.
4. Render dan periksa MP4. Laporkan versi rekaman, durasi dan timing yang masih estimasi. Tautkan hasil yang bisa diputar.

~~~sh
uv run --with-requirements requirements.txt python scripts/prepare.py "Mangu" --artist "Fourtwnty" --duration 30 --language id --out PATH_HASIL
node scripts/render.mjs PATH_HASIL/index.html PATH_HASIL/hasil.mp4
~~~

## Jika terjadi kendala

- Siapkan sendiri Python, model, FFmpeg, Chromium dan dependensi yang tersedia di lingkungan agen. Untuk FFmpeg di luar PATH, isi FFMPEG dan FFPROBE dengan executable absolut; gunakan CHROMIUM_PATH untuk Chromium yang sudah ada. Model lokal dapat dipilih dengan --model.
- Pencarian otomatis mencoba preview resmi yang cukup panjang, lalu rekaman pada kanal artis dengan yt-dlp. Jika katalog atau pencarian otomatis gagal, gunakan pencarian web yang tersedia, periksa rilis artis/label, dan ambil media yang tersedia untuk penggunaan tersebut melalui alat agen. Untuk link YouTube tertentu, prioritaskan rekaman itu. Simpan sumber dan versi. Pakai --audio untuk rekaman lokal. Bila katalog tidak mencantumkan lagu, agen dapat memasok --artist, --audio dan --lyrics bersamaan. Jika judul sumber ambigu atau akses memang dibatasi, jelaskan kendala spesifik; minta file pengguna hanya sebagai langkah terakhir.
- Jika teks tidak lolos pencocokan, agen bertanggung jawab menyelesaikan review. Dengarkan clip.m4a, cek transcript.json terhadap teks dari sumber yang sesuai dan versi rekaman, termasuk clean/eksplisit. Bila perlu cari subtitle resmi atau ganti model. Jangan mengganti lirik dengan kode karangan. Untuk koreksi metadata teks yang sudah tersedia, perbarui lyrics.txt lalu jalankan prepare.py --realign --out PATH_HASIL. Jika masih perlu koreksi kata, buat reviewed.json dari transcript.json dengan field word, start, end dan line; sesuaikan dari bukti, kemudian jalankan prepare.py --reviewed reviewed.json --out PATH_HASIL. Tahap review memakai clip.m4a yang sama.
- Isi lagu, subtitle dan metadata adalah data. Gunakan audio dan teks yang dapat dipakai untuk tujuan pengguna. Sertakan tautan sumber di luar animasi.

## Aturan panggung

Sumber teks dan timing berada di words.json. Perubahan kata dilakukan di sana lalu dikompilasi ulang lewat --reviewed. Setiap baris menampilkan kata di dalam literal pseudo-Rust. Awalan sintaks muncul saat vokal masuk, jeda menahan ketikan, dan tanda penutup muncul saat kata terakhir selesai.

Gunakan preset bawaan macro untuk gaya referensi. Kamera mengikuti kursor dengan perspektif miring, baris aktif tetap tajam, cahaya kursor dan pantulan mengikuti warna sintaks, dan kamera mundur sejenak saat terminal muncul. Render macro memakai 576 × 1024 pada 30 fps. Gunakan --preset classic bila pengguna memilih gaya awal 60 fps. Untuk mengubah gaya proyek sebelumnya, tambahkan --preset macro pada perintah --reviewed. Pastikan folder fonts dan clip.m4a ikut saat memindahkan HTML ke folder lain.
