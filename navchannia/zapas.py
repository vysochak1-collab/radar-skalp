# Початковий запас свічок для додатка: той самий формат, що у Zapas (Dzherela.kt). Запускає vypusk.sh.
import concurrent.futures as cf, gzip, json, struct, sys, time, urllib.request
C = "BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT PEPE SUI ENA ARB FET ZEC TAO NEAR WLD".split(); N = 2000; T0 = 1609459200; NAN = float("nan")
end = int(time.time()) // 3600 * 3600; start = end - N * 3600; today = (end - 3600) // 86400; MX = "https://contract.mexc.com/api/v1/contract/kline/"
def get(u):
    for k in range(4):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
        except Exception as e: err = e; time.sleep(1 + k)
    raise err
def coin(c):
    r = [[NAN] * N for _ in range(7)]; d = get(f"{MX}{c}_USDT?interval=Min60&start={start}&end={end}")["data"]
    for i, t in enumerate(d["time"]):
        x = (t - start) // 3600
        if 0 <= x < N:
            for q, k in enumerate(("open", "high", "low", "close", "vol")): r[q][x] = float(d[k][i])
    for k in get(f"https://data-api.binance.vision/api/v3/klines?symbol={c}USDT&interval=1h&limit=1000"):
        x = (k[0] // 1000 - start) // 3600
        if 0 <= x < N: r[5][x] = float(k[5]); r[6][x] = float(k[9])
    assert r[3][-1] == r[3][-1], c + ": немає останньої години"
    d = get(f"{MX}{c}_USDT?interval=Day1&start={(today - 400) * 86400}&end={end}")["data"]; z = [i for i, t in enumerate(d["time"]) if t // 86400 < today]
    return r, [[float(d[k][i]) for i in z] for k in ("high", "low", "close")]
with cf.ThreadPoolExecutor(5) as p: A = list(p.map(coin, C))
b = bytearray(struct.pack(">4i", 0x52534b32, N, len(C), (end - T0) // 3600 - N))
for r, _ in A:
    for q in r: b += struct.pack(f">{N}d", *q)
for _, d in A:
    b += struct.pack(">qi", today, len(d[0]))
    for q in d: b += struct.pack(f">{len(q)}d", *q)
open(sys.argv[1], "wb").write(gzip.compress(bytes(b), 9)); print("запас до", time.strftime("%d.%m %H:%M", time.localtime(end)))
