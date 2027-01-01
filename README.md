# ctf-monitor

Cek 4 sumber sekali sehari (05:00 WIB) lewat GitHub Actions, kirim 1 pesan ke
Discord kalau ada yang baru, diem kalau nggak ada.

Sumber:
- https://str.lc/feed.xml (post baru)
- https://jorianwoltjer.com/blog/rss.xml (post baru)
- https://book.jorianwoltjer.com/sitemap-pages.xml (halaman baru / lastmod berubah)
- https://github.com/arkark/my-ctf-challenges/tree/main/challenges (folder baru)

## Setup

Tambahkan webhook channel Discord sebagai secret repo:

    gh secret set DISCORD_WEBHOOK_URL -R Gokongggggggg/ctf-monitor

Atau lewat web: Settings > Secrets and variables > Actions > New repository secret.

Test manual tanpa nunggu jadwal:

    gh workflow run monitor.yml -R Gokongggggggg/ctf-monitor

## Catatan

- Run pertama cuma nyimpen baseline, nggak kirim pesan.
- `state.json` sengaja di-commit tiap run supaya repo tetap aktif dan jadwal Actions tidak mati setelah 60 hari.
- Kalau satu sumber error, sumber lain tetap jalan dan state sumber yang error nggak diubah.
