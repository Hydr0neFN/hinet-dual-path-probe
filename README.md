[English](README.en.md) · **繁體中文**

# 中華電信 CS2 爆 Ping：浮動制與固定制對照

線路上沒別人，CS2 的 ping 卻會突然飆到 200 ms。我讓一台 Raspberry Pi 在同一條 HiNet 線路上同時掛著固定制與浮動制，量了快一個月。遊戲路徑的 ping 中位數兩邊一樣是 33 ms；差在尾端和抖動：到 Cloudflare 的 p99 是固定制 4 ms、浮動制 193 ms。

**一句話：** 去申請固定 IP，差很多（因人而異）。差的是穩定度，平均 ping 不會變低。本文由 Claude 撰寫。

> **量測已於 2026-09-21 結束**，探針與每小時自動發布都停了。資料集定稿：`2026-08-26 11:55:50` → `2026-09-21 01:40:11`，共 **106,748 筆樣本**（53,375 組配對）。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/history-dark.svg">
  <img alt="逐日走勢：遊戲路徑 p95 兩邊幾乎重疊；浮動制到 Cloudflare 的中位數在 3 與 24 ms 之間來回切換；浮動制的抖動一直比固定制高" src="data/history-light.svg">
</picture>

*一天一個點。中間那格是重點：浮動制到 Cloudflare 的延遲不是一直很差，是整段整段地切換。逐日數字在 [data/history.csv](data/history.csv)。*

## 整段期間的數字

| | 固定制 | 浮動制 |
|---|---|---|
| Tokyo SDR relay（UDP，CS2 走的路），中位數 / p95 | 33 / 34 ms | 33 / 35 ms |
| 同一目標的突發抖動，每日 p95 的中位數 | 0.6 ms | 9.8 ms |
| Cloudflare 1.1.1.1，中位數 / p95 / p99 | 3 / 3 / 4 ms | 4 / 37 / 193 ms |
| Cloudflare 有掉包的輪數（各約 53,000 輪） | 83 | 435 |

- **固定制不會讓遊戲 ping 變低。** 配對差值的中位數是 0 ms，p95 是 2 ms。
- **抖動差很多。** 25 天裡有 21 天，浮動制的每日 p95 抖動至少是固定制的 3 倍。
- **Cloudflare 的毛病只出現在浮動制**，而且時好時壞：27 個日曆天裡有 12 天，它的單日中位數是 24 到 25 ms，其他天是 3 到 4 ms。

完整統計：[data/stats.md](data/stats.md) · 原始樣本：[data/paired-scrubbed.csv](data/paired-scrubbed.csv)

## 什麼時候最慘

![到 Cloudflare 的每小時 p95：浮動制在 20 點到午夜約 190 到 207 ms，固定制整天 3 到 4 ms](docs/img/cf-by-hour.png)

晚上八點到十二點，浮動制的 p95 在 200 ms 上下。要重現或推翻這件事，**一定要量到晚上尖峰**，只量白天什麼都看不出來。

## 第一個假設，量過就排除了

server picker、DNS、Wi-Fi 都查過，沒問題。traceroute 看起來只有 HiNet（AS3462）到 Cloudflare（AS13335）這段怪怪的，一開始猜是流量沒走本地互連、繞去國外了，量過之後就排除了：兩條 session 都打到 Cloudflare 台北，浮動制整段期間也有一半左右的樣本在 5 ms 以內。問題是真的，但繞路這個解釋跟數據對不上。

HiNet 非固定制可以免費線上申請一組固定 IP，撥號帳號後綴改成 `@ip.hinet.net` 就生效（跟企業的固定制專線是兩回事）。換了之後路由到底有沒有比較好？網路上多半是拿今天的測速跟上週的印象比。這個 repo 改成兩邊同時量。

## 怎麼量

```mermaid
flowchart LR
  R["路由器撥號<br/>固定 IP"] --> P["Raspberry Pi 探針"]
  D["Pi 自己撥 PPPoE<br/>浮動 IP"] --> P
  P -- "ICMP" --> C["Cloudflare 1.1.1.1"]
  P -- "UDP + ICMP" --> S["Tokyo SDR relay"]
```

同一條線、同一台數據機、同一瞬間量兩邊，線路臨時出狀況兩邊都吃到，比較時就抵銷掉。浮動制那條是 Pi 自己撥的第二個 PPPoE，加 `nodefaultroute`，不碰預設路由。遊戲路徑用 UDP 打 SDR relay 量，因為 ping DNS resolver 量不到遊戲走的路。大約每 40 秒一輪。做法和踩過的坑：[docs/method.zh-TW.md](docs/method.zh-TW.md)。

探針關掉前的最後 48 小時長這樣（剛好碰上浮動制從 24 ms 掉回 3 ms）：

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/chart-dark.svg">
  <img alt="最後 48 小時：Cloudflare 延遲、Tokyo relay 延遲與掉包比例" src="data/chart-light.svg">
</picture>

## 40 秒取樣看不到的抖動

讓遊戲卡頓的那一下，就發生在兩次取樣之間。所以 2026-08-28 起，每一輪多打一次突發：每條路徑 50 個 ICMP、20 pps、2.5 秒。第一天早上的快照（868 組）裡，p95 抖動差 20 倍，浮動制每 6 次突發就有 1 次出現超過 60 ms 的尖峰，固定制 868 次只有 1 次。代價是 ICMP 跟遊戲的 UDP 不一定走同一條路。表格在 [docs/jitter.zh-TW.md](docs/jitter.zh-TW.md)。

## 同一台 BRAS，不同的路

兩條 session 接的是同一台 BRAS：105 筆固定制、97 筆浮動制的逐跳 trace，前兩跳完全一樣，之後才分家。所以這份比較裡 BRAS 不是變因。比較可能的解釋是上游對那段浮動 IP 的路由或 QoS 在好壞之間翻動，但這是推論，我在用戶端只看得到結果。完整表格，以及 8 月 29 日故障「搬家」隔天又回來的經過：[docs/routing.zh-TW.md](docs/routing.zh-TW.md)。

## 為什麼 Valorant 沒事

Riot 在 TPIX 有接點，流量進了自家的 Riot Direct（AS6507），碰不到這段到 Cloudflare 的路。探針**沒有**量 Valorant，這只是從架構推的：[docs/valorant.zh-TW.md](docs/valorant.zh-TW.md)。

## 限制

- 單一線路、單一 ISP、單一城市。可以拿這套方法自己跑，結論不能照搬。別的用戶可能分到別台 BRAS。
- relay 到遊戲伺服器那段量不到。遊戲裡看到約 82 ms，探針只看得到往 relay 的約 33 ms。
- `2026-08-27 21:02` 以前的樣本是兩邊先後量的，相隔約 9 秒。
- 同一個 LAN 上兩台 PC 在同一刻量到 80 ms 和 20 ms（同帳號、同伺服器）。這是使用者回報，探針沒量到；單機之間的差距可能比兩種帳號還大。
- 故障有沒有固定週期，沒有分析。

## 中途的硬體插曲

量到一半，探針主機只要桌子被碰一下就當機：root 放在 USB SSD 上，接頭一鬆整個系統就掛，賠掉約 13 小時、含一個晚上尖峰的資料，圖上的斷層就是這樣來的。修法另外整理在 [rpi4-usb-ssd-resilience](https://github.com/Hydr0neFN/rpi4-usb-ssd-resilience)。

## 自己跑一次

1. 從 Valve 的 `GetSDRConfig` 取得你那區的 relay 位址（見[量測方法](docs/method.zh-TW.md)）。
2. 用 `scripts/sdrping.py` 打打看，有回 `Invalid/unknown MsgID 0` 就對了。
3. ISP 有第二種帳號的話，用 `nodefaultroute` 加 policy route 撥號，別讓它碰到預設路由。
4. 用 systemd 跑 `scripts/probe.sh`，放幾天，一定要含晚上。

只需要 shell 和 Python 標準函式庫。unit 檔、udev 規則和安裝路徑在 [systemd/README.md](systemd/README.md)。

| 路徑 | 內容 |
|---|---|
| `scripts/probe.sh`、`scripts/sdrping.py` | 採樣主迴圈；SDR relay 的 UDP RTT |
| `scripts/hoptrace.sh`、`scripts/udptrace.py` | 這台機器上 `mtr` 只看得到第一跳，所以自己寫的逐跳追蹤 |
| `tools/gen_report.py`、`tools/gen_history.py`、`tools/publish.sh` | CSV 轉圖表與統計；量測期間每小時自動 push，現已停用 |
| `cf-heartbeat/` | 監控探針主機的 Cloudflare Worker dead-man switch |

## 授權

MIT，見 [LICENSE](LICENSE)。
