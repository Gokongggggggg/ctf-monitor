# ctf-monitor

Checks 4 sources once a day (05:00 WIB) via GitHub Actions. Each Discord channel
has its own webhook; sources sharing a channel are combined into one message.
If nothing is new, that channel gets no message.

| Channel | Sources | Secret |
|---|---|---|
| strellic | https://str.lc/feed.xml | `DISCORD_WEBHOOK_STRELLIC` |
| jorian | https://jorianwoltjer.com/blog/rss.xml + https://book.jorianwoltjer.com/sitemap-pages.xml | `DISCORD_WEBHOOK_JORIAN` |
| arkark | https://github.com/arkark/my-ctf-challenges/tree/main/challenges | `DISCORD_WEBHOOK_ARKARK` |

## Setup

Create one webhook per Discord channel, then store it as a repo secret (paste the
URL when prompted, input is hidden):

    gh secret set DISCORD_WEBHOOK_STRELLIC -R Gokongggggggg/ctf-monitor
    gh secret set DISCORD_WEBHOOK_JORIAN -R Gokongggggggg/ctf-monitor
    gh secret set DISCORD_WEBHOOK_ARKARK -R Gokongggggggg/ctf-monitor

Or via the web: Settings > Secrets and variables > Actions > New repository secret.

Manual test without waiting for the schedule:

    gh workflow run monitor.yml -R Gokongggggggg/ctf-monitor

## Notes

- The first run only saves a baseline, it sends no message.
- `state.json` is committed on every run on purpose so the repo stays active and the Actions schedule does not get disabled after 60 days.
- If one source errors (or its channel secret is not set), the other sources/channels keep working; the failed state is left untouched so the update is retried on the next run.
- Every message uses `@everyone`, so if all 3 channels update at once there are 3 pings in 3 different channels.
