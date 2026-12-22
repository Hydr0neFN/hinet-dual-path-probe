[English](method.md) · **繁體中文**

# 這套量測是怎麼做的

這份資料之所以能用，關鍵只有兩點：兩種帳號在同一瞬間一起量，而且量的是遊戲實際走的路徑。這兩件事都很容易做錯，以下分別說明。

## 1. 先後測量沒有意義

換個帳號型態、重測一次、比較前後——這樣量到的其實是你哪時候測的，跟你改了什麼無關。ISP 偶發的線路異常本來就會自己好，大家卻很容易把功勞記到最後動的那項設定上。這個實驗一開始也是這樣做，當下還很有把握地下了結論；結果隔天數據直接打臉，證明那個結論是錯的。

解法：**讓同一台主機同時拿到兩種連線**。第一條走 router 原本的對外連線；第二條由 Pi 自己用 PPPoE 撥號，加上 `nodefaultroute`，確保它不會變成系統預設 gateway，只能靠 policy routing 規則轉發。每一輪同時對兩條路徑發包，外在網路不管有什麼突發干擾，兩邊都會一起吃到，對照時就抵銷掉了。

> **勘誤，順便提醒想照抄這套架構的人：** `probe.sh` 最初的版本是一前一後量兩條路徑（分別 8.6 秒與 10.4 秒），兩筆資料卻都蓋上迴圈剛開始的時間戳。CSV 看起來像同時採樣，實際上差了約 9 秒。`2026-08-27 21:02` 之前的樣本都有這個時間差。9 秒遠不足以解釋 Cloudflare 的現象（動輒持續數小時、高達 20 倍的延遲差距），但硬說這是嚴格同步確實誇大了；log 裡偷懶共用 timestamp，真的很常自己騙自己。

```sh
# /etc/ppp/peers/<name>
nodefaultroute          # 量測用的 session 絕對不能變成系統預設路由

# /etc/ppp/ip-up.d/50measure   （$1=介面 $4=本地 IP $6=ipparam）
[ "$6" = "measure" ] || exit 0
ip route replace default dev "$1" table 200      # <- 少了這行，上面那條規則什麼也不會做
ip rule del priority 200 2>/dev/null
ip rule add from "$4" lookup 200 priority 200
```

**兩邊缺一不可**：`ip rule` 負責把「來源 IP 是第二個 session」的封包導進 table 200，`ip route` 才是告訴 table 200 封包要往哪個介面丟。只設 rule 沒設 route，Linux 查表找不到路就會 fallback 回 main table，結果就是不知不覺把同一條路徑連續測了兩次——我第一次嘗試就是這樣整批數據報廢。

這台 Pi 不是 router，平常也不跑家裡的日常流量。它只是多掛一個 PPPoE session，讓兩條路徑能在同一個基準點公平對照。

## 2. ping 1.1.1.1 量到的不是你遊戲在走的路

跑在 Valve **Steam Datagram Relay（SDR）** 架構上的遊戲，傳輸走的是往 relay 送的 UDP 封包；ping DNS resolver 用的 ICMP 是另一回事。兩者在骨幹網路上走的實體路徑很可能完全不同（router 算 ECMP 是拿 5-tuple 做 hash，連兩條不同的 UDP flow 都可能分流）。ping Cloudflare 頂多只能反映連到 Cloudflare 的品質，對遊戲連線狀況沒有代表性。

**實用小技巧：SDR relay 其實會回應隨便打進遊戲 port 的 UDP 垃圾封包。** 只要對 relay 的 `27015–27060` 送 32 bytes 隨機 payload，它就會回：

```
Invalid/unknown MsgID 0
```

這樣就完成了一次完整的 round trip，而且走的是遊戲實際採用的傳輸通道。開個一般 socket 就能送，完全不需要打開遊戲，也不用引進任何 client library。[`scripts/sdrping.py`](../scripts/sdrping.py) 就是用這個原理寫的，會輸出 `avg_rtt,loss`。

**重要限制：RTT 數據可靠，封包遺失率不能拿來用。** SDR relay 會靜默丟棄部分無效封包——發送間隔不管是 0.12 秒、0.35 秒還是 0.8 秒，都有 16–33% 的封包收不到回應，但同一時間 RTT 一直穩穩落在 33.2–33.5 ms。

當初因為三種間隔的未回應比例差不多，誤以為 relay 本來就不保證回應垃圾封包；後來的新實測推翻了這個推論——其實就是 rate limiting。

2026-08-28 用同一台探針、同一個 relay（`45.121.184.27:27023`）掃描發送速率：

| 發送速率 | 測試時長 | 送出 | 收到回應 |
|---|---|---|---|
| 1 pps | 12 秒 | 12 | 9 |
| 2 pps | 24 秒 | 24 | 9 |
| 5 pps | 60 秒 | 60 | 13 |
| 10 pps | 120 秒 | 120 | 12 |
| 20 pps | 240 秒 | 240 | 12 |

關鍵觀察：**不管送多快、送多久，收到的回應數量都卡在 9～13 之間。** 這是典型的 token bucket 機制：只有一點突發額度（大約 10 個），用完之後補充速度極慢（大約每秒 0.05～0.1 個）。

這也解釋了為什麼原本 0.12 / 0.35 / 0.8 秒三種間隔看起來「比例差不多」——那三種其實都是在 40 秒週期裡送 8 個封包的短突發，全部落在 bucket 容量內，所以看不出差別。

**所以這支工具只能拿來量延遲（RTT），絕對不能當成封包遺失率的指標。**

relay 清單可以直接從 Valve 官方的 endpoint 抓：

```
https://api.steampowered.com/ISteamApps/GetSDRConfig/v1/?appid=730
```
