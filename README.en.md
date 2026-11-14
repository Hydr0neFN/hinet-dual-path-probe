**English** · [繁體中文](README.md)

# CHT Static vs. Dynamic IP Ping Comparison for CS2

A concurrent A/B of two HiNet account types on the same line, measured from one Raspberry Pi on the UDP path CS2 actually uses.

> **The measurement ended on 2026-09-21.** The probe and the hourly auto-publish are both disabled. The probe regenerated the data hourly while it ran, so the numbers end at its last cycle, and the dataset is final: `2026-08-26 11:55:50` → `2026-09-21 01:40:11`, **106,748 samples** (53,375 per path, i.e. 53,375 pairs) across 27 days. Every chart and number below is the final version and will not change again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/chart-dark.en.svg">
  <img alt="Latency and packet loss over time on two ISP paths measured simultaneously" src="data/chart-light.en.svg">
</picture>

Full numbers, final: **[data/stats.en.md](data/stats.en.md)** · raw samples: [data/paired-scrubbed.csv](data/paired-scrubbed.csv)

**TL;DR:** get the static-IP plan — it makes a real difference (your line may differ). The prose in this repository was written by Claude.

## At a glance

| | |
|---|---|
| Problem | CS2 ping spikes to 200 ms on an idle line. The ISP offers a free static-IP switch, but whether that changes the route is hard to measure honestly. |
| What I built | A single-host A/B that measures both account types at the same instant, with a UDP RTT tool for the SDR path CS2 uses. |
| Result | Game-path median ~34 ms on both accounts (paired delta ≈ 0 ms); jitter p95 20× worse on dynamic; Cloudflare median 3 ms vs 24 ms, past 200 ms at peak. |
| Stack | shell, stdlib Python, systemd, PPPoE policy routing, Raspberry Pi, Cloudflare Worker |
| Status | Measurement ended 2026-09-21; probe and auto-publish disabled; dataset frozen. |

## How it works

```
  same line, same CPE, same instant
  router (static IP) ─────┐
                          ├──> Raspberry Pi probe
  Pi PPPoE (dynamic IP) ──┘        │
                                   ├─ ICMP ──> 1.1.1.1 (Cloudflare)
                                   └─ UDP ───> Tokyo SDR relay (CS2)
```

Both paths are up at once: the router's normal connection, and a second PPPoE session the Pi dials with `nodefaultroute` and keeps off the default route. Every loop measures both at the same instant, so a transient on the line hits both and cancels out. The game path is measured with UDP to an SDR relay, not ICMP to a DNS resolver. `tools/gen_report.py` turns the samples into the charts and `data/stats.en.md`.

## The problem

CS2 was spiking to 200 ms on an otherwise idle connection. Server picker, DNS and Wi-Fi were all wrong. Traceroute pointed at the leg between HiNet (AS3462) and Cloudflare (AS13335), where the hops looked wrong in a way the rest of the path did not; the first theory was that traffic was detouring internationally instead of peering locally. That theory did not survive being measured: both accounts reach Cloudflare's Taipei colo, and the dynamic one is at 3 ms a quarter of the time. The fault was real; the first explanation was wrong.

The ISP offers a free switch from a dynamic-IP account to a static-IP one — the dial-up suffix becomes `@ip.hinet.net`, and this is not an enterprise leased line. The obvious question is whether that actually changes the route. It is surprisingly hard to answer honestly: most advice online compares a speed test today against a memory of last week. This repo measures both at once instead; the method is in [docs/method.md](docs/method.md).

## What the data says

Final figures: [data/stats.en.md](data/stats.en.md).

| | Static IP | Dynamic IP |
|---|---|---|
| **Game path** (Tokyo SDR relay, UDP) | median ~34 ms | median ~34 ms — **paired delta ≈ 0 ms** |
| Game path p95 | flat, ≈ the median | wanders 38–52 ms |
| **Cloudflare 1.1.1.1** | 3 ms, unwavering | 24 ms baseline, **200 ms+ under evening load, with packet loss** |

- **The static IP does not lower game ping.** The median difference on the actual game transport is zero.
- **It does remove jitter.** The static path's p95 equals its median hour after hour; the dynamic path's does not.
- **The Cloudflare fault only exists on the dynamic path.** It is not a detour: both reach Cloudflare Taipei, and the dynamic path is at 3 ms a quarter of the time. Route quality to that one destination flips on one pool and not the other.

### Day to day

The chart above is a rolling 48-hour window, the last 48 hours before the probe was switched off. A quiet day looked identical to the one before it, so the auto-publish produced no commit and the repo looked stalled. The daily rollup below is one point per day for the whole measurement; the per-day numbers are in [data/history.csv](data/history.csv), one row per day, so the commit diff is readable on its own. The last day (2026-09-21) only covers up to 01:40, when the probe was stopped, so it holds fewer samples than a full day.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/history-dark.en.svg">
  <img alt="Daily rollup of game-path p95 and Cloudflare median for both ISP paths" src="data/history-light.en.svg">
</picture>

## The jitter a 45-second probe cannot see

The main probe samples every 45 seconds; a player feels what happens between samples, so a median or p95 cannot answer "does it bounce". Every cycle also fired a short high-rate burst — 50 ICMP echoes per path at 20 pps for 2.5 seconds — and recorded `jit_mdev` and `jit_max`. In the 2026-08-28 morning snapshot (868 paired bursts, about 9.5 hours), the p95 jitter differed by 20×, and **one dynamic burst in 6 contains a spike past 60 ms, against one in 868 on the static path**. Full tables and the ICMP trade-off: [docs/jitter.md](docs/jitter.md).

## Same BRAS, different route

Both sessions terminate on the same BRAS: across 105 static and 97 dynamic hop traces, the first IP hop is identical, and so is the next. They split two hops past the BRAS and stay split. Cloudflare's `/cdn-cgi/trace` reports `colo=TPE loc=TW` for both, so neither leaves the country. The dynamic path still reaches 3 ms a quarter of the time, so the 24 ms median is not a longer road — what is left is upstream routing or QoS state flipping between a good and a bad mode. That answer covers this line only; another subscriber may land on a different BRAS. Full tables and the 2026-08-29 update: [docs/routing.md](docs/routing.md).

## Why Valorant is unaffected

Valorant was usually fine on the same line while CS2 was spiking. Riot lands in Taipei at TPIX and carries the traffic on Riot Direct (AS6507), its own backbone; the dynamic IP range's route to Cloudflare Taipei flips between good and bad, so CS2 is exposed to that leg and Valorant never touches it. The probe does **not** measure Valorant — this is a structural explanation, not a result. More: [docs/valorant.md](docs/valorant.md).

## Limits and open items

- The relay→game-server leg is invisible here. Of ~82 ms observed in-game, the probe sees ~33 ms. A clean probe during a bad game points at that leg.
- One line, one ISP, one city. This is a method you can re-run, not a general claim about static IPs.
- Both sessions share a BRAS, so it is not a variable here — but that says nothing about subscribers on a different one.
- The final dataset is 26 days and **53,375 paired samples** (106,748 one-sided); one night was lost to an unrelated hardware failure (see below).
- Two PCs on the same LAN measured 80 ms and 20 ms at the same moment, same account and server. That was a reported observation, not a probe measurement; the shared path was identical, so it points at per-client relay selection. The spread between two machines can be wider than between account types.
- Whether the original fault is periodic was not settled: the note was written 3.5 days in, against a roughly weekly cycle, and the question was not revisited on the 26-day dataset.

## Repo layout

| Path | What it is |
|---|---|
| `scripts/probe.sh` | the sampling loop: both paths, every ~45 s, one CSV row each |
| `scripts/sdrping.py` | UDP RTT against a Steam Datagram Relay — the interesting bit |
| `scripts/hoptrace.sh` | hop-by-hop trace via plain `ping -t`, for when `mtr` is broken |
| `scripts/udptrace.py` | UDP traceroute matching returned ICMP by source port |
| `tools/gen_report.py` | CSV → charts + stats, stdlib only, runs on the Pi |
| `tools/publish.sh` | regenerate and push; ran hourly on a timer during the measurement, now disabled |
| `cf-heartbeat/` | a Cloudflare Worker dead-man switch for the probe host |
| `systemd/` | the actual unit files, udev rules and PPPoE hooks, with install paths |
| `docs/` | deeper notes: the method, jitter, routing and Valorant |

`mtr` is unusable on this box in both ICMP and UDP modes (hop 1, then `???` forever), hence the hand-rolled tracers. If yours works, use it.

## Build / run

1. Get relay addresses for your region from Valve's `GetSDRConfig` endpoint (see [docs/method.md](docs/method.md)).
2. Point `scripts/sdrping.py` at one and confirm you get `Invalid/unknown MsgID 0` back.
3. If your ISP offers a second account type, dial it with `nodefaultroute` + a policy route so it never touches your default path.
4. Run `scripts/probe.sh` under systemd and leave it alone for several days, **including evenings** — off-peak data will tell you nothing.

The whole thing is a few hundred lines of shell and stdlib Python on hardware that was already running. Unit files, udev rules and install paths: [systemd/README.en.md](systemd/README.en.md).

## The hardware detour

Halfway through, the probe host started crashing whenever the desk was bumped. Root lived on a USB SSD, so a momentary contact glitch killed the whole OS — and took 13 hours of peak-hour data with it, which is the gap in the chart.

The fix, and the three bugs found while proving it, live in **[rpi4-usb-ssd-resilience](https://github.com/Hydr0neFN/rpi4-usb-ssd-resilience)**: root moved to the SD card, the SSD became a `nofail` mount, and a recovery ladder brings it back in 22 seconds without human hands. Relevant to anyone running a Pi on a USB SSD with a Realtek RTL9210 bridge.

## License

MIT. See [LICENSE](LICENSE).
