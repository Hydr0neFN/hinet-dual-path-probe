**English** · [繁體中文](routing.zh-TW.md)

# Same BRAS, different route

A recurring objection to a comparison like this is: *you just happened to land on a good BRAS, and
someone else would get the opposite result.* That is worth taking seriously, and this setup can answer
part of it — because both sessions turn out to terminate on the same one.

The line carries two simultaneous PPPoE sessions: the static account on the ISP's own modem, the
dynamic account dialled by the Raspberry Pi. Same copper, same CPE, same instant. Across 105 static and
97 dynamic hop traces, the first IP hop off each session is identical, and so is the hop after it:

| | Static | Dynamic |
|---|---|---|
| LAN gateway | 192.168.1.1 | — (the Pi dials PPPoE itself) |
| First hop off PPPoE | 168.95.98.254 (105/105) | 168.95.98.254 (97/97) |
| Next hop, toward Tokyo | 168.95.95.118 | 168.95.95.118 |
| Next hop, toward 1.1.1.1 | 168.95.94.134 | 168.95.94.134 |
| **Two past the BRAS, Tokyo** | 220.128.8.234 (103) | 220.128.9.210 (63) / 220.128.8.210 (29) |
| **Two past the BRAS, 1.1.1.1** | 220.128.8.142 (101) | 220.128.8.178 (60) / 220.128.8.150 (29) |

Identical until two hops past the BRAS, then they split, and stay split.

Cloudflare's own `/cdn-cgi/trace` endpoint, queried three times per session, reports `colo=TPE loc=TW`
on both. Both sessions reach Cloudflare Taipei. Neither leaves the country.

Which makes the spread the interesting part. This table is an **early snapshot** (~3,500 samples per path, the
first days of the run); the final figures are in [`data/stats.en.md`](../data/stats.en.md), where the dynamic
median is 4 ms and its p95 37 ms.

| | p25 | median | p95 | p99 | max |
|---|---|---|---|---|---|
| Static IP | 3 ms | 3 ms | 3 ms | 4 ms | 38 ms |
| Dynamic IP | **3 ms** | 24 ms | 202 ms | 212 ms | 229 ms |

The dynamic path's p25 is 3 ms. A quarter of the time it is exactly as fast as the static one, to the
same colo, over the same BRAS. It is not a longer road. Per day, the share of sub-5 ms samples runs
24.5% on 08-26, 7.1% on 08-27 and 46.6% on 08-28 — every day has both states, so this is not a one-off
route change that stuck. By hour it is 0% from midnight through 10:00, about 60% from 12:00 to 13:00,
and from 21:00 to 23:00 the median sits above 200 ms.

Same BRAS, same destination colo, and a floor the dynamic path demonstrably reaches — what is left is
the upstream routing or QoS state applied to that IP range, flipping between a good mode and a bad one.
That is an inference, not a measurement: this probe sits on the customer side and can see the effect,
never the policy.

What it does settle is narrow but real: **for this comparison, the BRAS is not the variable.** What it
does not settle is the wider objection — another subscriber may land on a different BRAS entirely, and
nothing here speaks to that.

## 2026-08-29 update: the fault moved

*It did not stay that way. From 08-30 the dynamic path's daily median was 24 to 25 ms again, and over the whole
run that happened on 12 of 27 days ([`data/history.csv`](../data/history.csv)).*

The dynamic path's Cloudflare penalty is gone. Its median dropped from 24 ms to 8 ms, which is now
exactly what the static path measures.

That is not the good news it looks like. Over the same 51 paired samples (00:00–00:34) the static path
went the other way — 3 ms to 8 ms — and the jitter on both rose together, from 0.43 ms and 0.69 ms to
3.86 ms each. Latency to the Tokyo relay rose about 5 ms on both. The gap closed because both paths fell
to the same level, not because one of them recovered.

Walking the path hop by hop puts the source in one place. The LAN gateway measures an mdev of 0.062 ms,
so nothing local is responsible. The jitter starts at 168.95.94.134, the first hop past the BRAS, and it
is the same on both sessions across two rounds:

| Target | Static, round 1 / 2 | Dynamic, round 1 / 2 |
|---|---|---|
| 168.95.94.134 (first hop past the BRAS) | 3.64 / 4.05 ms | 3.90 / 3.73 ms |
| Tokyo relay | 3.82 / 3.81 ms | 4.36 / 4.18 ms |

That hop is shared — the two sessions do not diverge until two hops past the BRAS. So the fault did not
end, it moved. It used to sit *after* the split, which is why only the dynamic account paid for it. It
now sits *before* the split, where neither account can avoid it.

One thing this cannot tell you is whether the original problem is periodic. This paragraph was written
3.5 days into the measurement, when the window was shorter than the roughly weekly cycle the problem had
been reported on, and less than one period is not enough to say a period has ended. The final dataset
runs to 26 days, but the question was not revisited here.

**Two PCs, one LAN, 80 ms and 20 ms.** On the same day, two machines wired to the same LAN, on the same
account, in the same game on the same server, at the same moment, sat at 80 ms and 20 ms. That is a
reported observation, not something this probe measured, and it belongs here as a caveat rather than a
result. Every shared hop above is identical for both machines, so nothing in the shared path accounts
for a 4× difference; what is left is per-client relay selection or path assignment. Which is worth
sitting with: **the spread between two machines on one line can be wider than the spread between the two
account types.** Anyone promising that a static IP will fix your ping is skipping past that.
