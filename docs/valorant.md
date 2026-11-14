**English** · [繁體中文](valorant.zh-TW.md)

# Why Valorant is unaffected by this

On the same line, on the same evening, Valorant was usually fine while CS2 was spiking. That is not luck
— the two companies hand traffic to the internet in fundamentally different ways.

| | CS2 (Valve SDR) | Valorant (Riot) |
|---|---|---|
| Transport network | Steam Datagram Relay, reaching relays over public transit | **Riot Direct** (AS6507), Riot's own private backbone |
| Ingress in Taiwan | depends on relay choice and whatever BGP is doing | a PoP at **TPIX** (Taipei Internet Exchange), peering directly with local ISPs |
| Does gameplay traffic touch Cloudflare | possibly — that is the fault this project found | **No.** Cloudflare only appears at the web/auth layer |
| Server location | depends on the relay (this project measures Tokyo) | Hong Kong / Tokyo / Singapore, reached over Riot's own backbone |

The crux: **HiNet's route to Cloudflare Taipei flips between a good and a bad state on the dynamic IP
range** (see above), so that leg is only as good as whichever state it happens to be in — while **Riot
lands in Taipei at TPIX**, so packets leave HiNet straight into Riot Direct and stay on Riot's own
network to Hong Kong or Tokyo. One path is exposed to that instability; the other never touches it.

> **Scope, stated plainly**: this probe does **not** measure Valorant. The above explains why the fault
> mechanism structurally cannot reach it — it is not a measurement result.

Worth adding: Valorant *did* go visibly unstable once during this investigation. The cause turned out to
be **Steam downloading a game in the background and saturating the uplink** — nothing to do with routing.
Stopping the download fixed it. **The same symptom in the same game can have completely different causes.
Measure first.**
