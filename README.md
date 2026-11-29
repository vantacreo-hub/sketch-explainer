# Sketch Explainer (Remotion + edge-tts + GitHub Actions)

Video penjelasan vertikal 9:16 (1080×1920, 30 fps) bergaya sketsa:
gambar tersapu muncul, abu-abu berubah jadi berwarna, narasi TTS, dan subtitle yang kata per katanya menyala.
Semua alat di sini gratis.

## Alur

```
script.json  ──►  scripts/tts.py  ──►  public/audio/*.mp3 + src/timeline.json
public/scenes/*.png ─────────────────────────────┐
                                                  ▼
                                   Remotion render ──► out/video.mp4
```

## Cara pakai

### 1. Isi naskah
Edit `script.json`: satu objek per adegan (satu kalimat per adegan paling enak).
Ganti `voice` bila perlu, misalnya `en-US-AriaNeural`, `en-GB-RyanNeural`, `en-AU-WilliamNeural`.
Daftar semua suara: `edge-tts --list-voices`.

### 2. Buat gambar
Satu gambar per adegan, simpan di `public/scenes/01.png`, `02.png`, dan seterusnya (rasio 1:1, minimal 1200 px).
Pakai generator gambar AI gratis. Tempel `meta.stylePrompt` + `prompt` tiap adegan agar gayanya seragam.
Minta gambar **tanpa teks**; teks ditambahkan oleh Remotion.

Untuk uji coba tanpa gambar asli: `npm run placeholders`.

### 3. Jalankan
Di GitHub Codespaces atau komputer sendiri:

```bash
pip install -r requirements.txt
npm install
npm run studio      # pratinjau (setelah `npm run tts` sekali)
npm run build       # TTS + render -> out/video.mp4
```

### 4. Atau biarkan GitHub Actions yang merender
Push ke `main` (atau klik "Run workflow" di tab Actions). Hasilnya ada di **Artifacts → video**.
Repo publik: menit Actions gratis tanpa batas. Repo privat: kuota gratis terbatas.

## Catatan

- `edge-tts` memakai layanan suara Microsoft Edge. Kadang permintaan dari IP server GitHub ditolak (403).
  Kalau itu terjadi, jalankan `npm run tts` di Codespaces/komputer sendiri, lalu commit
  `public/audio/` dan `src/timeline.json` (hapus `public/audio/` dari `.gitignore`)
  dan ubah langkah workflow menjadi `npm run render` saja.
- Musik latar opsional: taruh file di `public/music.mp3`, lalu tambahkan `"music": "music.mp3"` di `meta` pada `script.json`
  dan di daftar `meta` yang disalin `scripts/tts.py` (sudah termasuk kunci `music`). Pakai musik yang bebas hak cipta.
- Ubah tampilan di `src/Scene.tsx` (animasi gambar) dan `src/Subtitles.tsx` (gaya subtitle).
- Versi paket `remotion` dan `@remotion/*` harus sama. Jangan campur versi.
