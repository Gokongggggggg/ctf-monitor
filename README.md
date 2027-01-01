# ctf-monitor

Cek 4 sumber sekali sehari (05:00 WIB) lewat GitHub Actions. Tiap channel Discord
punya webhook sendiri; sumber yang satu channel digabung jadi 1 pesan. Kalau
nggak ada yang baru, channel itu nggak dapat pesan.

| Channel | Sumber | Secret |
|---|---|---|
| strellic | https://str.lc/feed.xml | `DISCORD_WEBHOOK_STRELLIC` |
| jorian | https://jorianwoltjer.com/blog/rss.xml + https://book.jorianwoltjer.com/sitemap-pages.xml | `DISCORD_WEBHOOK_JORIAN` |
| arkark | https://github.com/arkark/my-ctf-challenges/tree/main/challenges | `DISCORD_WEBHOOK_ARKARK` |

## Setup

Bikin 1 webhook di tiap channel Discord, lalu simpan sebagai secret (paste URL
saat diminta, inputnya disembunyikan):

    gh secret set DISCORD_WEBHOOK_STRELLIC -R Gokongggggggg/ctf-monitor
    gh secret set DISCORD_WEBHOOK_JORIAN -R Gokongggggggg/ctf-monitor
    gh secret set DISCORD_WEBHOOK_ARKARK -R Gokongggggggg/ctf-monitor

Atau lewat web: Settings > Secrets and variables > Actions > New repository secret.

Test manual tanpa nunggu jadwal:

    gh workflow run monitor.yml -R Gokongggggggg/ctf-monitor

## Catatan

- Run pertama cuma nyimpen baseline, nggak kirim pesan.
- `state.json` sengaja di-commit tiap run supaya repo tetap aktif dan jadwal Actions tidak mati setelah 60 hari.
- Kalau satu sumber error (atau secret channel-nya belum diset), sumber/channel lain tetap jalan; state yang gagal nggak diubah jadi update-nya diulang di run berikutnya.
- Tiap pesan pakai `@everyone`, jadi kalau 3 channel update bareng, ada 3 ping di 3 channel berbeda.
