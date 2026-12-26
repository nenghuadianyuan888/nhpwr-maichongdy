# -*- coding: utf-8 -*-
"""IndexNow 推送（Bing / Yandex / Seznam / Naver 等共享）：
  python3 indexnow.py --root <站点根> [--state 状态文件] [--urls urls.json] [--date YYYY-MM-DD] [--only-new daily_new.json] [--all] [--dry-run]
  - key 从 <root>/indexnow-key.txt 读取，keyLocation = https://<host>/<key>.txt
  - 默认推送 lastmod == date 的 URL + 入口页（/、/news/、/news/[当日slug]、sitemap.xml）
  - 若传 --only-new：只推送日志 daily_new.json 里当日新增文章（每日定时任务用）
"""
import os, sys, json, argparse, urllib.request, urllib.error, datetime

HOST = "maichongdy.nhpwr.com"
END = "https://api.indexnow.org/indexnow"
UA = "Mozilla/5.0 (compatible; nhpwr-indexnow/1.0; +https://maichongdy.nhpwr.com/)"


def post(batch, key, host=HOST):
    body = json.dumps({"host": host, "key": key, "keyLocation": "https://%s/%s.txt" % (host, key), "urlList": batch}).encode("utf-8")
    req = urllib.request.Request(END, data=body, headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return "ERR:%s" % e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--state", default="")
    ap.add_argument("--urls", default="")
    ap.add_argument("--date", default="")
    ap.add_argument("--only-new", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--batch", type=int, default=500)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    date = a.date or datetime.date.today().isoformat()
    state_path = a.state or os.path.join(root, "_src", "logs", "indexnow_state.json")
    urls_path = a.urls or os.path.join(root, "_src", "logs", "urls.json")
    key = open(os.path.join(root, "indexnow-key.txt")).read().strip()
    base = "https://%s" % HOST
    state = {"submitted": []}
    if os.path.exists(state_path):
        try:
            state = json.load(open(state_path, encoding="utf-8"))
        except Exception:
            pass
    done = set(state.get("submitted", []))
    picks = []
    if a.only_new:
        dn = json.load(open(os.path.join(root, "_src", "logs", "daily_new.json"), encoding="utf-8"))
        for sl in dn.get("slugs", []):
            u = base + "/news/%s/" % sl
            if u not in done:
                picks.append(u)
        for extra in ("/news/", "/sitemap.xml", "/sitemap-news.xml", "/rss.xml"):
            u = base + extra
            if u not in done and u not in picks:
                picks.append(u)
    else:
        items = json.load(open(urls_path, encoding="utf-8"))
        for it in items:
            u = base + it["url"]
            if not a.all and it["lastmod"] != date:
                continue
            if u in done:
                continue
            picks.append(u)
        for extra in ("/", "/news/", "/products/", "/applications/", "/tech/", "/sitemap.xml", "/llms.txt"):
            u = base + extra
            if u not in done and u not in picks:
                picks.append(u)
    if a.dry_run:
        print("dry-run: would submit %d urls (date=%s)" % (len(picks), date))
        return 0
    total, codes = 0, []
    for i in range(0, len(picks), a.batch):
        b = picks[i:i + a.batch]
        code = post(b, key)
        codes.append(code)
        if code in (200, 202):
            total += len(b)
            done.update(b)
    state["submitted"] = sorted(done)
    state["last"] = {"date": date, "count": total, "codes": codes}
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    json.dump(state, open(state_path, "w", encoding="utf-8"), ensure_ascii=False)
    log = os.path.join(root, "_src", "logs", "indexnow.json")
    if total or not os.path.exists(log):
        json.dump({"date": date, "count": len(done), "last_count": total, "codes": codes}, open(log, "w", encoding="utf-8"), ensure_ascii=False)
    print("indexnow submitted:", total, "codes:", codes)
    return 0 if all(c in (200, 202) for c in codes) or not picks else 1


if __name__ == "__main__":
    sys.exit(main())