**English** · [繁體中文](jitter.zh-TW.md)

# The jitter a 40-second sample cannot see

The main probe samples about every 40 seconds. What a player feels happens between two samples, so a median or
a p95 cannot answer "does it bounce".

So every cycle from then on also fired a short high-rate burst: 50 ICMP echoes per path at 20 pps for
2.5 seconds, recorded as two extra columns — `jit_mdev` (the mdev of that burst, i.e. the jitter) and
`jit_max` (the worst RTT inside it).

Why ICMP and not the UDP method used for the game path: the relay rate-limits its replies with a token
bucket, and the reply count caps at 9–13 no matter how fast you send. **The price is that ICMP is not
the game's UDP 5-tuple and may take a different ECMP bucket** — this toolkit cannot have both
properties, so that is said up front rather than buried.

The figures in this section are a snapshot from the morning of 2026-08-28: **868 paired bursts**
(about 9.5 hours) at that point.

The jitter itself, `jit_mdev` (ms):

| | median | p75 | p95 | p99 | max |
|---|---|---|---|---|---|
| Static IP | 0.43 | 0.48 | 0.56 | 0.80 | 2.37 |
| Dynamic IP | 0.77 | 1.07 | 11.12 | 13.05 | 15.99 |

The medians differ by 1.8×; **the p95 differs by 20×**. The static distribution is very nearly a flat
line — its p99 is still 0.80 — while the dynamic one has a long, fat tail.

The worst packet in each burst, `jit_max` (ms):

| | median | p95 | p99 | max | bursts over 60 ms |
|---|---|---|---|---|---|
| Static IP | 34.5 | 35.5 | 38.2 | 64.0 | 1 / 868 |
| Dynamic IP | 37.4 | 79.5 | 94.8 | 113.4 | 146 / 868 |

**One dynamic burst in 6 contains a spike past 60 ms. The static account did it once in 868.**

Paired, at the same instant against the same target: the dynamic path is the jitterier of the two in
**93.4% of cycles (811 / 868)**, with a paired difference of **+0.32 ms** at the median and **+10.63 ms**
at the p95. The point is not the average — it is that nine times in ten the dynamic path is worse, and
when it is worse it is much worse.

Over the whole run (`data/history.csv`, 25 days from 2026-08-28) the median of the daily p95 jitter is 9.8 ms
on the dynamic path and 0.6 ms on the static one, and the dynamic figure is at least 3× the static one on 21
of those days. It was not constant: from 09-08 to 09-11 the dynamic p95 was only 1.4 to 2.4 ms.

The median ping has not moved. The stability has. The daily rollup carries a third panel for this, and
the per-day numbers are in [`data/history.csv`](../data/history.csv).
