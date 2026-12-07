#!/usr/bin/env python3
"""YouTube編集案件の候補を集めてスコア順のレポートと応募文の下書きを出す。
応募の送信は行わない（規約上・品質上、本人が確認して送る）。
使い方:
  python3 jobwatch.py            # クラウドワークスを検索して out/ にレポート出力
  python3 jobwatch.py --file X   # 保存済みHTML/テキストを解析（テスト用）
"""
import argparse, html, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
UA = "Mozilla/5.0 (jobwatch personal use)"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")

def strip(s):
    s = re.sub(r"<(script|style).*?</\1>", " ", s, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()

def extract_price(text):
    """『8,000円』『1本あたり1万円』等から本数単価らしき最大値を円で返す。"""
    vals = []
    for m in re.finditer(r"([\d,]+(?:\.\d+)?)\s*(万)?\s*円", text):
        n = float(m.group(1).replace(",", "") or 0)
        vals.append(int(n * (10000 if m.group(2) else 1)))
    return max(vals) if vals else None

def score(job, cfg):
    t = job["text"]
    if not any(w.lower() in t.lower() for w in cfg["must_have_any"]):
        return None, ["YouTube記載なし"]
    s, why = 0, []
    p = extract_price(t)
    job["price"] = p
    if p is not None:
        if p >= cfg["min_price_per_video"]:
            s += 3; why.append(f"単価{p:,}円")
        else:
            s -= 3; why.append(f"単価低め{p:,}円")
    for w in cfg["boost_words"]:
        if w in t: s += 1; why.append(f"+{w}")
    for w in cfg["avoid_words"]:
        if w in t: s -= 3; why.append(f"-{w}")
    if "募集は終了" in t or "募集終了" in t or "終了しました" in t:
        return None, ["募集終了"]
    return s, why

def draft(job, cfg):
    p = cfg["profile"]
    return (f"はじめまして、{p['name']}です。\n"
            f"「{job['title']}」を拝見し、ぜひお手伝いしたくご連絡しました。\n\n"
            f"・使用ソフト：{p['tools']}\n・納期目安：{p['turnaround']}\n・連絡手段：{p['contact']}\n\n"
            "テスト動画では、カット・テロップ・BGM/SE・サムネイル案まで含めて"
            "ご提示の参考動画に近い雰囲気で仕上げます。\n"
            "継続的に運用をご一緒できればと考えています。ご検討をお願いいたします。\n"
            "【要確認：実績URLと、案件固有の一文を追記してから送信】")

def parse_listing(raw):
    jobs, seen = [], set()
    for m in re.finditer(r'href="(/public/jobs/(\d+))"[^>]*>(.*?)</a>', raw, flags=re.S):
        jid, title = m.group(2), strip(m.group(3))
        if jid in seen or not title: continue
        seen.add(jid)
        jobs.append({"id": jid, "title": title, "url": "https://crowdworks.jp" + m.group(1)})
    return jobs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--file"); ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    jobs = []
    if a.file:
        raw = Path(a.file).read_text()
        for j in parse_listing(raw) or [{"id": "local", "title": "local", "url": a.file}]:
            j["text"] = strip(raw); jobs.append(j)
    else:
        found = {}
        for kw in cfg["search_keywords"]:
            url = "https://crowdworks.jp/public/jobs/search?" + urllib.parse.urlencode({"keyword": kw, "order": "new"})
            try:
                for j in parse_listing(fetch(url)): found[j["id"]] = j
            except Exception as e:
                print(f"検索失敗 {kw}: {e}", file=sys.stderr)
            time.sleep(2)  # 相手サーバーへの配慮
        for j in found.values():
            try: j["text"] = strip(fetch(j["url"]))
            except Exception as e: print(f"詳細失敗 {j['url']}: {e}", file=sys.stderr); continue
            jobs.append(j); time.sleep(2)
    ranked = []
    for j in jobs:
        s, why = score(j, cfg)
        if s is not None: j["score"], j["why"] = s, why; ranked.append(j)
    ranked.sort(key=lambda j: -j["score"])
    out = ["# 案件候補（スコア順）\n"]
    for j in ranked[:a.top]:
        out += [f"## [{j['score']}] {j['title']}", j["url"], "根拠: " + ", ".join(j["why"]),
                "\n```\n" + draft(j, cfg) + "\n```\n"]
    p = ROOT / "out" / "report.md"; p.write_text("\n".join(out))
    print(f"{len(ranked)}件を評価 → {p}")

if __name__ == "__main__":
    main()
