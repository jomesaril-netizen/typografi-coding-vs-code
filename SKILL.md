---
name: typografi-coding-vs-code
description: Buat animasi lirik vertikal bergaya editor kode pseudo-Rust dari lagu, tautan atau audio. Gunakan untuk ketikan sesuai vokal, kamera halus, preview HTML editable dan render MP4 60 fps.
---

# Tipografi coding VS Code

Gunakan bahasa pengguna. Jika lagu belum disebut, tanyakan judul dan artis. Untuk tautan atau file, periksa identitas rekaman dan versi sebelum memilih bagian vokal. Gunakan durasi yang diminta, atau pilih satu frasa utuh sekitar 30–33 detik. Untuk 60 detik pilih satu rentang kontinu.

1. Periksa audio dan catat sumber, durasi serta offset. Gunakan audio dan lirik yang tersedia untuk penggunaan tersebut. Cocokkan transkripsi per kata dengan rekamannya. Koreksi hasil ASR terhadap vokal, termasuk versi clean, pengulangan dan jeda. Jika akses audio atau lirik belum cukup, sebutkan yang dibutuhkan. Kode bertema lagu tanpa lirik hanya dibuat bila diminta.
2. Salin [panggung HTML](assets/panggung.html) ke folder hasil sebagai index.html. Edit objek song. Isi title, artist, file (.rs), duration (detik), audio (path relatif terhadap HTML), offset (detik dalam audio). Isi offset nol untuk klip siap pakai. Demo visual tanpa audio memakai string kosong.
3. Isi cues per frasa pendek sesuai urutan kata yang terdengar. Gunakan titik, garis bawah, atau tanda kurung untuk sintaks pseudo-Rust. at dan end adalah detik relatif terhadap klip. Pastikan setiap baris selesai sebelum atau tepat saat baris berikutnya masuk. marks berisi pasangan [detik, jumlah karakter Unicode kumulatif]. Contoh untuk baris "lampu.kota()" pada rentang 1–3 detik adalah [[1.8,5],[2.1,5]]. Jumlah yang sama menahan teks selama jeda. Awal dan akhir baris otomatis ditambahkan oleh template.
4. Pertahankan cache glyph dan gerak kamera kontinu dari template. Gunakan drawFrame(frame/60) untuk ekspor deterministik. Buka HTML untuk preview, lalu ikuti [perintah render](README.md) saat MP4 diperlukan.
5. Periksa durasi dan kedua trek jika ada audio, serta frame pembuka, sebelum/sesudah pergantian baris, dan akhir klip. Putar ulang untuk memeriksa vokal serta kursor. Berikan HTML dan file audio pendamping atau MP4 sesuai permintaan. Sebutkan versi rekaman, bagian yang digunakan dan timing yang masih perkiraan.
