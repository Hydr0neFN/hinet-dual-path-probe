**English** · [繁體中文](README.md)

# CHT Static vs. Dynamic IP Ping Comparison for CS2

On an otherwise idle line, CS2 would suddenly spike to 200 ms. I had a Raspberry Pi hold a static-IP and a dynamic-IP session on the same HiNet line at once and measured both for almost a month. Median ping on the game path was 33 ms on both. The difference is in the tail and the jitter: p99 to Cloudflare was 4 ms static, 193 ms dynamic.

**TL;DR:** get the static-IP plan; it makes a real difference (your line may differ). The difference is stability, not a lower average ping. The prose in this repository was written by Claude.

> **The measurement ended on 2026-09-21**; the probe and the hourly auto-publish are both off. The dataset is final: `2026-08-26 11:55:50` → `2026-09-21 01:40:11`, **106,748 samples** (53,375 pairs).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/history-dark.en.svg">
  <img alt="Daily history: game-path p95 nearly identical on both paths; the dynamic path's Cloudflare median switches between 3 and 24 ms; its jitter stays above the static path's" src="data/history-light.en.svg">
</picture>

*One point per day. The middle panel is the story: the dynamic path's latency to Cloudflare is not constantly bad, it switches for days at a time. Per-day numbers: [data/history.csv](data/history.csv).*

## The whole run in numbers

| | Static IP | Dynamic IP |
|---|---|---|
| Tokyo SDR relay (UDP, what CS2 uses), median / p95 | 33 / 34 ms | 33 / 35 ms |
| Burst jitter to the same target, median of daily p95 | 0.6 ms | 9.8 ms |
| Cloudflare 1.1.1.1, median / p95 / p99 | 3 / 3 / 4 ms | 4 / 37 / 193 ms |
| Cycles with any loss to Cloudflare (about 53,000 each) | 83 | 435 |

- **A static IP does not lower game ping.** The paired difference is 0 ms at the median and 2 ms at p95.
- **Jitter differs a lot.** On 21 of 25 days the dynamic path's daily p95 jitter was at least 3× the static one.
- **The Cloudflare fault is dynamic-only, and it comes and goes:** on 12 of 27 calendar days its daily median was 24 to 25 ms, on the others 3 to 4 ms.

Full tables: [data/stats.en.md](data/stats.en.md) · raw samples: [data/paired-scrubbed.csv](data/paired-scrubbed.csv)

## When it hurts

![Hourly p95 to Cloudflare: the dynamic path is at about 190 to 207 ms from 20:00 to midnight, the static path at 3 to 4 ms all day](docs/img/cf-by-hour.png)

From eight to midnight the dynamic path's p95 sits around 200 ms. To reproduce or refute this you **have to measure in the evening**; daytime data shows none of it.

## The first hypothesis, ruled out by measuring

Server picker, DNS and Wi-Fi were all cleared. Traceroute looked odd only between HiNet (AS3462) and Cloudflare (AS13335), and the first hypothesis was that the traffic was detouring abroad instead of peering locally. Measurement ruled that out: both sessions reach Cloudflare Taipei, and about half of all dynamic-path samples over the run were within 5 ms. The fault is real; the detour explanation does not fit the data.

HiNet lets a dynamic-IP customer apply online for a free static IP: change the dial-up suffix to `@ip.hinet.net` (not the enterprise leased line). Does the route actually get better? Most advice compares today's speed test with a memory of last week. This repo measures both at once instead.

## How it is measured

```mermaid
flowchart LR
  R["router's session<br/>static IP"] --> P["Raspberry Pi probe"]
  D["Pi's own PPPoE<br/>dynamic IP"] --> P
  P -- "ICMP" --> C["Cloudflare 1.1.1.1"]
  P -- "UDP + ICMP" --> S["Tokyo SDR relay"]
```

Same line, same modem, same instant, so a transient hits both and cancels out. The dynamic session is a second PPPoE dialled by the Pi with `nodefaultroute`, kept off the default route. The game path is measured with UDP to an SDR relay, because pinging a DNS resolver does not measure the path a game takes. One cycle is about 40 seconds. Method and traps: [docs/method.md](docs/method.md).

The last 48 hours before the probe was switched off (the dynamic path happened to drop from 24 back to 3 ms):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/chart-dark.en.svg">
  <img alt="Last 48 hours: Cloudflare latency, Tokyo relay latency and share of samples with loss" src="data/chart-light.en.svg">
</picture>

## The jitter a 40-second sample cannot see

What a player feels happens between samples. So from 2026-08-28 every cycle also fired a burst: 50 ICMP echoes per path at 20 pps for 2.5 seconds. In the first morning's snapshot (868 pairs) p95 jitter differed by 20×, and one dynamic burst in 6 had a spike past 60 ms, against one in 868 on the static path. The price: ICMP may not take the same route as the game's UDP. Tables: [docs/jitter.md](docs/jitter.md).

## Same BRAS, different route

Both sessions terminate on the same BRAS: across 105 static and 97 dynamic hop traces the first two hops are identical, and the paths split after that. So the BRAS is not the variable here. The likely explanation is upstream routing or QoS for that dynamic range flipping between good and bad, which is inference; from the customer side I only see the effect. Full tables, and how the fault "moved" on 29 August and was back the next day: [docs/routing.md](docs/routing.md).

## Why Valorant was fine

Riot peers at TPIX and carries traffic on its own Riot Direct network (AS6507), so it never touches that leg to Cloudflare. The probe did **not** measure Valorant; this is an argument from the topology: [docs/valorant.md](docs/valorant.md).

## Limits

- One line, one ISP, one city. Re-run the method; do not copy the conclusion. Another subscriber may land on a different BRAS.
- The relay-to-game-server leg is invisible. In game I saw about 82 ms; the probe sees only the roughly 33 ms to the relay.
- Samples before `2026-08-27 21:02` were taken one path after the other, about 9 s apart.
- Two PCs on one LAN measured 80 ms and 20 ms at the same moment (same account and server). Reported, not measured by the probe; the spread between machines can exceed the spread between account types.
- Whether the fault is periodic was not analysed.

## The hardware detour

Halfway through, the probe host crashed whenever the desk was bumped: root lived on a USB SSD, and a momentary contact fault took the whole system down, losing about 13 hours including an evening peak. That is the gap in the data. The fix is written up in [rpi4-usb-ssd-resilience](https://github.com/Hydr0neFN/rpi4-usb-ssd-resilience).

## Run it yourself

1. Get relay addresses for your region from Valve's `GetSDRConfig` (see [the method](docs/method.md)).
2. Point `scripts/sdrping.py` at one; `Invalid/unknown MsgID 0` back means it works.
3. If your ISP offers a second account type, dial it with `nodefaultroute` and a policy route so it never touches your default path.
4. Run `scripts/probe.sh` under systemd for several days, evenings included.

Shell and standard-library Python only. Unit files, udev rules and install paths: [systemd/README.en.md](systemd/README.en.md).

| Path | What it is |
|---|---|
| `scripts/probe.sh`, `scripts/sdrping.py` | sampling loop; UDP RTT to an SDR relay |
| `scripts/hoptrace.sh`, `scripts/udptrace.py` | hand-rolled tracers, because `mtr` only showed hop 1 on this box |
| `tools/gen_report.py`, `tools/gen_history.py`, `tools/publish.sh` | CSV to charts and tables; pushed hourly during the run, now off |
| `cf-heartbeat/` | a Cloudflare Worker dead-man switch watching the probe host |

## License

MIT. See [LICENSE](LICENSE).
