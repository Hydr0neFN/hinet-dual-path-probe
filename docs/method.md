**English** · [繁體中文](method.zh-TW.md)

# How the measurement is built

Two properties make this dataset worth having: both accounts are measured at the same instant, and the
game path is measured as the game sees it. Both are easy to get wrong. This page covers what each one
takes.

## 1. Sequential comparison is worthless

Switch the account type, re-run the test, compare. This measures *when you tested*, not *what you
changed* — transient ISP faults clear on their own and get credited to whatever you did last. An earlier
version of this experiment produced a confident conclusion this way. It was wrong, and the next day's
data contradicted it.

The fix: a single host holds **both account types up at once**. The primary path is the router's normal
connection; the second is a PPPoE session dialled by the Pi itself with `nodefaultroute`, kept off the
default route and reachable only through a policy-routing rule. Every loop iteration measures both
**concurrently**, so whatever transient hits the line hits both paths at once and cancels out of the
comparison.

> **Correction, and a warning if you copy this.** The first version of `probe.sh` measured the two paths
> one after the other — 8.6 s and 10.4 s respectively — while stamping both rows with the loop-start
> time. The CSV *looked* simultaneous and was about 9 s apart. Samples before `2026-08-27 21:02` carry
> that offset. It is far too small to explain the Cloudflare result (a 20× difference sustained for
> hours) but it was an overstatement, and a shared timestamp column is a very easy way to fool yourself.

```sh
# /etc/ppp/peers/<name>
nodefaultroute          # the measurement session must never become the system default

# /etc/ppp/ip-up.d/50measure   ($1=iface $4=local IP $6=ipparam)
[ "$6" = "measure" ] || exit 0
ip route replace default dev "$1" table 200      # <- without this the rule does nothing
ip rule del priority 200 2>/dev/null
ip rule add from "$4" lookup 200 priority 200
```

Both halves are needed: the `ip rule` sends traffic *sourced from* the second session to table 200, and
the `ip route` is what gives table 200 somewhere to send it. With only the rule, lookups fall through to
the main table and you silently measure the same path twice — which is exactly the failure that made the
first attempt at this experiment worthless.

The Pi is not a router and does not carry household traffic. It only holds a second session so the two
paths can be compared fairly.

## 2. ICMP to 1.1.1.1 is not the path your game uses

Games on Valve's Steam Datagram Relay send **UDP to a relay**, not ICMP to a DNS resolver. Those can
take different physical links — ECMP hashes on the 5-tuple, so even two UDP flows can diverge. Pinging
Cloudflare tells you about the Cloudflare path and nothing more.

**The useful trick:** an SDR relay replies to a junk UDP datagram on its game port. Send 32 random bytes
to a relay on `27015–27060` and it answers:

```
Invalid/unknown MsgID 0
```

That is a full round trip on the exact transport the game uses, from a plain socket, with no game
running and no client library. [`scripts/sdrping.py`](../scripts/sdrping.py) does this and prints
`avg_rtt,loss`.

**Important limitation: RTT data is reliable, but packet loss is not a usable metric.** SDR relays
silently drop a portion of invalid packets — whether the send interval is set to 0.12 s, 0.35 s, or
0.8 s, 16–33% of packets receive no response, while RTT consistently stays solid at 33.2–33.5 ms.

Initially, because the unresponded ratio appeared similar across all three intervals, it was
misinterpreted as relays simply not guaranteeing responses to garbage packets rather than rate limiting.
However, this assumption has been disproven by new test data — it is indeed rate limiting.

Rate scan results from 2026-08-28 (same probe, same relay `45.121.184.27:27023`):

| Send Rate | Duration | Sent | Responses Received |
|---|---|---|---|
| 1 pps | 12 s | 12 | 9 |
| 2 pps | 24 s | 24 | 9 |
| 5 pps | 60 s | 60 | 13 |
| 10 pps | 120 s | 120 | 12 |
| 20 pps | 240 s | 240 | 12 |

Key observation: **No matter how fast or how long packets are sent, the number of responses received is
always capped between 9 and 13.** This is a classic token bucket mechanism: there is a small initial
burst allowance (around 10 packets), after which the refill rate is extremely slow (roughly 0.05–0.1 per
second).

This also explains why the original 0.12 / 0.35 / 0.8 s intervals showed "similar ratios" — those tests
were short bursts sending 8 packets over a 45-second cycle, which fell entirely within the bucket
capacity, masking any rate-limiting effects.

**Therefore, this tool must only be used to measure latency (RTT), and should never be used as an
indicator of packet loss.**

Relay addresses come from Valve's own endpoint:

```
https://api.steampowered.com/ISteamApps/GetSDRConfig/v1/?appid=730
```
