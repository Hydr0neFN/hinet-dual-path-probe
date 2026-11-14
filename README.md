[English](README.en.md) · **繁體中文**

# 中華電信 CS2 爆 Ping：浮動制與固定制對照

同一條 HiNet 線路上，用一台 Raspberry Pi 同時對浮動制與固定制做 A/B，量的是 CS2 實際走的 UDP 路徑。

> **量測已於 2026-09-21 結束。** 探針與每小時自動發布都已停用。探針在量測期間每小時重新產生一次數據，數字停在最後一輪，資料集就此定稿：`2026-08-26 11:55:50` → `2026-09-21 01:40:11`，共 **106,748 筆樣本**（每條路徑 53,375 筆，即 53,375 組配對），橫跨 27 天。以下圖表與數據皆為最終版本，不再變動。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/chart-dark.svg">
  <img alt="兩條 ISP 路徑同時量測的延遲與封包遺失時序圖" src="data/chart-light.svg">
</picture>

完整數據（最終版）：**[data/stats.md](data/stats.md)** · 原始樣本：[data/paired-scrubbed.csv](data/paired-scrubbed.csv)

**一句話：** 去申請固網，差很多（因人而異）。本文由 Claude 撰寫。

## 一張表看懂

| | |
|---|---|
| 問題 | 線路沒人用，CS2 的 ping 卻會無預警飆到 200 ms。ISP 提供免費換固定 IP，但換了路由會不會真的變好，老實量出來並不簡單。 |
| 我做了什麼 | 用一台主機同時量兩種帳號，另外寫了一支走 SDR relay 的 UDP RTT 工具，量 CS2 實際走的路徑。 |
| 結果 | 遊戲路徑中位數兩邊都約 34 ms（配對差值 ≈ 0 ms）；浮動制 jitter p95 差 20 倍；Cloudflare 中位數 3 ms vs 24 ms，尖峰時段飆破 200 ms。 |
| 技術 | shell、只用標準函式庫的 Python、systemd、PPPoE policy routing、Raspberry Pi、Cloudflare Worker |
| 狀態 | 量測已於 2026-09-21 結束；探針與自動發布停用；資料集定稿。 |

## 運作方式

```
  same line, same CPE, same instant
  router (static IP) ─────┐
                          ├──> Raspberry Pi probe
  Pi PPPoE (dynamic IP) ──┘        │
                                   ├─ ICMP ──> 1.1.1.1 (Cloudflare)
                                   └─ UDP ───> Tokyo SDR relay (CS2)
```

兩條路徑同時開著：一條是 router 原本的對外連線，另一條是 Pi 自己撥的 PPPoE session，加上 `nodefaultroute`，不會碰到預設路由。每一輪都在同一瞬間量兩邊，線路一時的突發兩邊一起吃到，對照時就抵銷掉了。遊戲路徑是用 UDP 打 SDR relay 量的；ping DNS resolver 量不到遊戲走的路。`tools/gen_report.py` 把樣本變成圖表與 `data/stats.md`。

## 問題

線路明明沒其他人用，CS2 的 ping 卻會無預警飆到 200 ms。server picker、DNS、Wi-Fi 都排查過，都不是問題。用 traceroute 追，其他路段都正常，問題只出在 HiNet（AS3462）與 Cloudflare（AS13335）之間；當時的推測是流量沒走本地互連、被繞去國外。這個推測沒撐過實測：兩條 session 都打到 Cloudflare 台北，浮動制還有四分之一的時間是 3 ms。故障是真的，第一個解釋是錯的。

HiNet 的非固定制可以線上免費申請一組固定 IP，撥號帳號後綴改成 `@ip.hinet.net` 就生效，這跟企業用的固定制專線是兩回事。問題就來了：換了固定 IP，路由真的會變好嗎？這件事要老實地驗證出乎意料地難，網路上大部分心得文，都是拿今天測出來的數字去跟自己上週憑感覺的印象比。這個 repo 改成同時量兩邊；做法寫在 [docs/method.zh-TW.md](docs/method.zh-TW.md)。

## 數據說了什麼

完整數據（最終版）：[data/stats.md](data/stats.md)。

| | 固定制（Static IP） | 浮動制（Dynamic IP） |
|---|---|---|
| **遊戲路徑**（Tokyo SDR relay, UDP） | 中位數 ~34 ms | 中位數 ~34 ms — **配對差值 ≈ 0 ms** |
| 遊戲路徑 p95 | 穩定走平，幾乎貼齊中位數 | 在 38–52 ms 之間浮動 |
| **Cloudflare 1.1.1.1** | 3 ms，極度穩定 | 平常 24 ms，**傍晚尖峰滿載時飆破 200 ms 且伴隨封包遺失** |

- **固定制不會讓遊戲 ping 變低。** 遊戲實際走的 transport 上，中位數差距是 0。
- **但 jitter 真的消掉了。** 固定制的 p95 可以連續好幾個小時貼齊中位數，浮動制做不到。
- **Cloudflare 的問題只發生在浮動制。** 這不是繞路：兩邊都打到 Cloudflare 台北，浮動制還有四分之一的時間是 3 ms。差別在連往同一個台北目的地時，上游的路由品質會在快慢狀態之間翻動。

### 逐日走勢

上面那張主圖是滾動 48 小時視窗，停在探針關掉前的最後 48 小時。量測期間遇到沒什麼變化的一天，圖會跟前一天一模一樣，自動發布也就不會產生任何 commit，讓 repo 看起來像停擺。下面的每日彙整是一天一個資料點，涵蓋整段量測期間；逐日數據在 [data/history.csv](data/history.csv)，一天一列，光看 commit diff 就懂，不必開圖。最後一天（2026-09-21）只記錄到 01:40 探針停止為止，樣本數比其他整天少。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="data/history-dark.svg">
  <img alt="兩條 ISP 路徑逐日彙整的遊戲路徑 p95 與 Cloudflare 中位數" src="data/history-light.svg">
</picture>

## 45 秒取樣看不到的抖動

主探針每 45 秒取樣一次，玩家感覺到的跳動發生在兩次取樣之間，中位數或 p95 回答不了「會不會跳」。所以探針之後每輪都多打一次高頻突發——每條路徑 50 個 ICMP、20 pps、2.5 秒——記錄 `jit_mdev` 與 `jit_max`。2026-08-28 上午的快照（868 組配對突發，約 9.5 小時）裡，p95 抖動差 20 倍，而且**浮動制每 6 次突發就有 1 次含有超過 60 ms 的尖峰，固定制 868 次裡只有 1 次**。完整表格與 ICMP 的取捨：[docs/jitter.zh-TW.md](docs/jitter.zh-TW.md)。

## 同一台 BRAS，不同的路由

兩條 session 連上的是同一台 BRAS：105 筆固定制與 97 筆浮動制的逐跳 trace 裡，第一個 IP hop 完全相同，下一跳也一樣。要到 BRAS 之後第二跳才分家，之後就沒再合流。Cloudflare 的 `/cdn-cgi/trace` 兩邊都回報 `colo=TPE loc=TW`，流量沒有出國。浮動制仍有四分之一的時間是 3 ms，所以 24 ms 中位數不是繞遠路——剩下的是上游對這個 IP 段的路由或 QoS 狀態在好壞之間翻動。這個答案只對這條線路成立，別的用戶可能分到不同的 BRAS。完整表格與 2026-08-29 更新：[docs/routing.zh-TW.md](docs/routing.zh-TW.md)。

## 為什麼 Valorant 不受影響

同一條線、同一個時段，CS2 飆高時 Valorant 往往完全正常。Riot 在 TPIX 與本地 ISP 直接對接，流量交給自建的 Riot Direct（AS6507）；浮動 IP 段到 Cloudflare 台北的路由會在好壞之間翻動，CS2 會踩到這段，Valorant 根本碰不到。探針**沒有**實際量測 Valorant；上面這段只是從架構推論，沒有實測數據。更多：[docs/valorant.zh-TW.md](docs/valorant.zh-TW.md)。

## 限制與未解的問題

- relay 到遊戲伺服器這段量不到。遊戲內看到約 82 ms，探針只看得到往 relay 的前半段約 33 ms。玩起來很卡但探針數據正常，問題就出在後半段。
- 單一線路、單一 ISP、單一城市。這是一套可以自己拿去跑的方法，不能當成固定 IP 的通則結論。
- 兩條 session 共用同一台 BRAS，所以在這份比較裡它不是變因——但這對分到別台 BRAS 的用戶完全沒有發言權。
- 最終資料集 26 天、**53,375 組配對樣本**（總計 106,748 筆單邊樣本）；其中一晚因無關的硬體故障遺失（見下）。
- 同一個 LAN 上兩台 PC，同一時刻量到 80 ms 與 20 ms，同帳號、同伺服器。這是使用者回報的觀察，探針沒有量到；共用段完全相同，剩下指向每台電腦自己的 relay 選擇。單機之間的差距，可能比兩種帳號之間的差距還大。
- 原本的故障是不是週期性的，這份數據沒有答案：那段寫於量測第 3.5 天，觀測窗比約一週的週期還短，26 天的資料集也沒有重新分析這點。

## 檔案結構

| 路徑 | 內容 |
|---|---|
| `scripts/probe.sh` | 採樣主迴圈：兩條路徑同時量，每約 45 秒各寫一列 CSV |
| `scripts/sdrping.py` | 測量 Steam Datagram Relay 的 UDP RTT（整個專案最核心的部分） |
| `scripts/hoptrace.sh` | 用純 `ping -t` 做逐跳追蹤，當 `mtr` 壞掉時的備用方案 |
| `scripts/udptrace.py` | UDP traceroute，利用來源埠比對回傳的 ICMP |
| `tools/gen_report.py` | 將 CSV 轉為圖表與統計數據，只用標準函式庫，直接跑在 Pi 上 |
| `tools/publish.sh` | 重新產生報表並 push；量測期間由 timer 每小時觸發，現已停用 |
| `cf-heartbeat/` | 部署在 Cloudflare Worker 上的 dead-man switch，用來監控探針主機 |
| `systemd/` | 機器上實際運作的 unit 檔、udev 規則與 PPPoE hook，附安裝路徑說明 |
| `docs/` | 深入說明：量測方法、抖動、路由、Valorant |

這台機器上的 `mtr` 不管切 ICMP 還是 UDP 模式都跑不動（只能看到第一跳，後面全部是 `???`），所以我才自己手刻了幾支 trace 工具。如果你自己的環境 `mtr` 正常，直接用原本的即可。

## 建置與執行

1. 從 Valve 的 `GetSDRConfig` endpoint 取得你所在區域的 relay 位址（見 [docs/method.zh-TW.md](docs/method.zh-TW.md)）。
2. 用 `scripts/sdrping.py` 戳戳看，確認有正常收到 `Invalid/unknown MsgID 0`。
3. 如果你的 ISP 也提供第二種帳號型態，利用 `nodefaultroute` 搭配 policy route 撥號，確保它不會碰到你的預設路徑。
4. 用 systemd 跑 `scripts/probe.sh`，然後放著幾天不要管它（**務必包含晚上尖峰時段**，離峰時段的數據什麼也證明不了）。

整套工具其實就幾百行 shell script 加上只用標準函式庫的 Python，直接掛在一台平常就開著的機器上跑即可。unit 檔、udev 規則與安裝路徑：[systemd/README.md](systemd/README.md)。

## 中途的硬體插曲

實驗做到一半，探針主機只要桌子被稍微碰一下就直接當機。因為 root 整個放在外接 USB SSD 上，接頭只要瞬間接觸不良，整個 OS 就直接掛掉——順便蒸發了 13 小時的尖峰時段數據，圖表上那個斷層就是這樣來的。

完整的修法，以及我在驗證過程中踩到的三個 bug，已獨立整理至專案 **[rpi4-usb-ssd-resilience](https://github.com/Hydr0neFN/rpi4-usb-ssd-resilience)**：root 搬回 SD 卡，SSD 降級成帶有 `nofail` 的資料掛載點，再加一套自動復原機制，斷線時能在 22 秒內自動自救掛載回來，全程不需要人工介入。這套解法適用於所有把 Raspberry Pi 的 root 跑在 Realtek RTL9210 橋接器外接 SSD 上的苦主。

## 授權

MIT，見 [LICENSE](LICENSE)。
