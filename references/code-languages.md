# Bahasa kode untuk preset dashboard

Pakai `--code-language Python` untuk memilih kode yang terlihat. Pakai `--language id` jika vokal lagunya berbahasa Indonesia. TypeScript menjadi bawaan saat hanya memilih `--preset dashboard`.

| Pilihan | Ekstensi dalam editor |
| --- | --- |
| Python | .py |
| JavaScript | .js |
| TypeScript | .ts |
| Java | .java |
| Kotlin | .kt |
| C# | .cs |
| Go | .go |
| Rust | .rs |
| C | .c |
| C++ | .cpp |
| Ruby | .rb |
| PHP | .php |
| Swift | .swift |
| Dart | .dart |
| Lua | .lua |
| R | .R |
| Julia | .jl |
| Scala | .scala |
| Elixir | .exs |
| Erlang | .erl |
| Haskell | .hs |
| Clojure | .clj |
| F# | .fsx |
| Bash | .sh |
| PowerShell | .ps1 |
| SQL atau SQLite | .sql |

File [languages.json](../assets/languages.json) menyimpan contoh dari katalog pengguna, nama file, alias, dan pembungkus teks per bahasa. Contoh bisnis dan baris lirik ditampilkan sebagai cuplikan visual. Renderer menjalankan animasi dan menghitung status cue dari timestamp. Panel hasil menampilkan progres frasa.

~~~sh
python scripts/prepare.py --out hasil/lagu --reviewed hasil/lagu/words.json --preset dashboard --code-language "C++"
node scripts/render.mjs hasil/lagu/index.html hasil/lagu/dashboard.mp4
~~~

Simpan index.html, dashboard.js, dashboard.css, clip.m4a dan folder fonts bersama saat memindahkan pratinjau.
