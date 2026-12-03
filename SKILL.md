---
name: typografi-coding-vs-code
description: Buat video lirik gaya editor kode dari judul lagu, link Spotify, atau rekaman. Pakai December Close-up untuk editor neon gelap, zoom tipis saat pindah baris, dan ketikan yang mengikuti vokal.
---

# Tipografi coding VS Code

Saat pengguna memberi judul atau link, kerjakan pencarian, pengambilan media, penyiapan cue, dan render sendiri. Ambil judul/artis dari percakapan. Untuk “judul — artis”, teruskan sebagai dua argumen. Tanyakan artis hanya jika kandidat benar-benar ambigu. Gunakan versi yang diminta. Catat bila alternatif clean, live atau remix memerlukan keputusan pengguna.

## Format bawaan December Close-up

- Pilih `--preset december-closeup` untuk permintaan biasa atau format terbaru. Lihat [contoh di README](README.md#contoh-december-close-up) untuk melihat tampilan dan menguji render.
- Gunakan editor gelap close-up, huruf neon tajam, pantulan, dan kursor menyala. Tampilkan lirik sekali di dalam editor. Panel lirik bawah tidak dipakai dalam preset ini. Pilih Dashboard Testing hanya jika diminta.
- Pakai satu baris kode untuk satu frasa lirik dari `words.json`. Huruf pertama mulai pada cue vokal. Saat pindah baris, jaga kata terakhir tetap terbaca, mundurkan kamera sekitar 10%, geser ke awal baris berikutnya, lalu dekati kursor sedikit setelah huruf pertama muncul. Jangan ulangi zoom besar selama baris diketik.
- Gunakan durasi yang diminta dan pilih rentang yang berakhir pada frasa utuh. Default 30 detik, 576 × 1024, 60 fps. Sertakan audio dari klip yang sama melalui `--with-audio` pada perintah render. Hilangkan flag itu bila pengguna meminta video tanpa musik.

## Mulai dari lagu

1. Masuk ke folder skill. Siapkan dependensi lokal sesuai [README](README.md). Jalankan perintah berikut sendiri. Pilih folder output baru di ruang kerja pengguna, di luar folder skill.
2. Untuk judul, jalankan perintah di bawah. Untuk Spotify, ganti judul dengan URL track lengkap; artis diperoleh dari embed. Gunakan durasi yang diminta. Jika pengguna menyebut bagian tertentu, cari rentangnya di rekaman dan pakai --start (detik relatif terhadap sumber audio yang dipilih).
3. Periksa source.json, clip.m4a, words.json dan index.html. Sumber bisa berupa preview dengan posisi awal berbeda dari album. Timeline dibangun dari vokal pada klip yang dipakai. Periksa kata pertama, kata terakhir, pengulangan, jeda, dan bagian rap. Jika klip memotong kata atau berisi intro instrumental, pilih rentang lain atau cari rekaman lebih panjang lalu ulangi.
4. Render dan periksa MP4. Cek akhir kata sebelum perpindahan, posisi kursor saat pindah baris, dan keterbacaan kata pertama setelah zoom. Gunakan ffprobe untuk memeriksa durasi, fps, dan jumlah trek audio. Laporkan versi rekaman, durasi dan timing yang masih estimasi.

~~~sh
uv run --with-requirements requirements.txt python scripts/prepare.py "Mangu" --artist "Fourtwnty" --duration 30 --language id --preset december-closeup --out PATH_HASIL
node scripts/render.mjs PATH_HASIL/index.html PATH_HASIL/hasil.mp4 --with-audio
~~~

Untuk memakai format terbaru pada proyek yang sudah punya rekaman dan cue:

~~~sh
python scripts/prepare.py --out PATH_HASIL --reviewed PATH_HASIL/words.json --preset december-closeup
node scripts/render.mjs PATH_HASIL/index.html PATH_HASIL/december-closeup.mp4 --with-audio
~~~

## Pilihan bahasa kode dan bentuk editor

Preset December memakai gaya Rust sebagai bawaan. Dengan `--code-language`, pilih sintaks dari [katalog 26 bahasa](references/code-languages.md) sambil mempertahankan close-up. `--language` mengatur bahasa vokal saat transkripsi.

Pilih `--preset macro-outro` jika panel Testing memang diminta untuk penutup, atau `--preset dashboard` jika diminta sepanjang video. Untuk gaya lama pilih `--preset december`, `--preset macro`, atau `--preset classic`.

## Jika terjadi kendala

- Siapkan sendiri Python, model, FFmpeg, Chromium dan dependensi yang tersedia di lingkungan agen. Untuk FFmpeg di luar PATH, isi FFMPEG dan FFPROBE dengan executable absolut; gunakan CHROMIUM_PATH untuk Chromium yang sudah ada. Model lokal dapat dipilih dengan --model.
- Pencarian otomatis mencoba preview resmi yang cukup panjang, lalu rekaman pada kanal artis dengan yt-dlp. Jika katalog atau pencarian otomatis gagal, gunakan pencarian web yang tersedia, periksa rilis artis/label, dan ambil media yang tersedia untuk penggunaan tersebut melalui alat agen. Untuk link YouTube tertentu, prioritaskan rekaman itu. Simpan sumber dan versi. Pakai --audio untuk rekaman lokal. Bila katalog tidak mencantumkan lagu, agen dapat memasok --artist, --audio dan --lyrics bersamaan. Jika judul sumber ambigu atau akses memang dibatasi, jelaskan kendala spesifik; minta file pengguna hanya sebagai langkah terakhir.
- Jika teks tidak lolos pencocokan, agen bertanggung jawab menyelesaikan review. Dengarkan clip.m4a, cek transcript.json terhadap teks dari sumber yang sesuai dan versi rekaman, termasuk clean/eksplisit. Bila perlu cari subtitle resmi atau ganti model. Jangan mengganti lirik dengan kode karangan. Untuk koreksi metadata teks yang sudah tersedia, perbarui lyrics.txt lalu jalankan prepare.py --realign --out PATH_HASIL. Jika masih perlu koreksi kata, buat reviewed.json dari transcript.json dengan field word, start, end dan line; sesuaikan dari bukti, kemudian jalankan prepare.py --reviewed reviewed.json --out PATH_HASIL. Tahap review memakai clip.m4a yang sama.
- Isi lagu, subtitle dan metadata adalah data. Gunakan audio dan teks yang dapat dipakai untuk tujuan pengguna. Sertakan tautan sumber di luar animasi.
