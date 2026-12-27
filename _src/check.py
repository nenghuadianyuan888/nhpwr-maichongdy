# -*- coding: utf-8 -*-
"""站点自检（SEO/GEO/结构化数据/内链/资源）：python3 check.py [--root DIR]"""
import os, sys, re, json, argparse
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOMAIN = "https://maichongdy.nhpwr.com"

RE_TITLE = re.compile(r"<title>(.*?)</title>", re.S)
RE_DESC = re.compile(r'<meta name="description" content="(.*?)"', re.S)
RE_CANON = re.compile(r'<link rel="canonical" href="(.*?)"')
RE_H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
RE_IMG = re.compile(r'<img[^>]*>')
RE_A = re.compile(r'<a[^>]+href="([^"]+)"')
RE_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    pages = []
    for dp, dn, fn in os.walk(root):
        if any(x in dp for x in ("/_src", "/.git", "/assets", "/_build")):
            continue
        for f in fn:
            if f.endswith(".html"):
                pages.append(os.path.join(dp, f))
    pages.sort()
    errs, warns = [], []
    titles = Counter(); descs = Counter()
    missing_alt = 0; imgs = 0; a_total = 0; a_bad = []
    ld_types = Counter(); ld_bad = []
    no_banner = []; no_cs = []; no_ai = []; no_h1 = []; no_canon = []
    urlset = set()
    for p in pages:
        rel = "/" + os.path.relpath(p, root).replace(os.sep, "/")
        url = rel[:-10] if rel.endswith("index.html") else rel
        urlset.add(url)
        h = open(p, encoding="utf-8").read()
        t = RE_TITLE.search(h); d = RE_DESC.search(h); c = RE_CANON.search(h)
        if not t or not t.group(1).strip():
            errs.append("无 title: " + url)
        else:
            titles[t.group(1).strip()] += 1
            if len(t.group(1).strip()) > 70 and not url.startswith("/en/"):
                warns.append("title 偏长(%d): %s" % (len(t.group(1).strip()), url))
        if not d or len(d.group(1).strip()) < 20:
            errs.append("无/短 description: " + url)
        else:
            descs[d.group(1).strip()] += 1
        if not c:
            no_canon.append(url)
        elif c.group(1) != DOMAIN + url and url != "/404.html":
            errs.append("canonical 不一致: %s -> %s" % (url, c.group(1)))
        if not RE_H1.search(h):
            no_h1.append(url)
        if 'class="banner' not in h and 'class="hero"' not in h:
            no_banner.append(url)
        if "float-cs" not in h:
            no_cs.append(url)
        if "ai-index" not in h:
            no_ai.append(url)
        for m in RE_IMG.finditer(h):
            tag = m.group(0)
            ms = re.search(r'src="([^"]+)"', tag)
            if not ms:
                continue
            src = ms.group(1)
            imgs += 1
            if src.startswith("/"):
                fp = os.path.join(root, src.lstrip("/"))
                if not os.path.exists(fp):
                    errs.append("图片缺失: %s in %s" % (src, url))
            if 'alt="' not in tag:
                missing_alt += 1
        for m in RE_A.finditer(h):
            href = m.group(1)
            a_total += 1
            if href.startswith(("http", "mailto:", "tel:", "#", "javascript:")):
                continue
            if href.startswith("/"):
                path = href.split("#")[0].split("?")[0]
                if path.endswith("/"):
                    fp = os.path.join(root, path.lstrip("/"), "index.html")
                else:
                    fp = os.path.join(root, path.lstrip("/"))
                if not os.path.exists(fp) and path not in ("/sitemap.xml", "/rss.xml", "/llms.txt", "/robots.txt", "/llms-en.txt", "/sitemap-en.xml"):
                    a_bad.append((url, href))
        for m in RE_LD.finditer(h):
            try:
                o = json.loads(m.group(1))
                ld_types[o.get("@type")] += 1
            except Exception as e:
                ld_bad.append((url, str(e)))
    for name, lst in (("无 canonical", no_canon), ("无 H1", no_h1), ("无 banner/hero", no_banner), ("无客服飘窗", no_cs), ("无 AI 索引页脚", no_ai)):
        if lst:
            errs.append("%s: %d 页，例：%s" % (name, len(lst), lst[:5]))
    if ld_bad:
        errs.append("JSON-LD 解析失败: %d，例：%s" % (len(ld_bad), ld_bad[:3]))
    if a_bad:
        errs.append("站内死链: %d，例：%s" % (len(a_bad), a_bad[:8]))
    dup_t = [(k, v) for k, v in titles.items() if v > 1]
    dup_d = [(k, v) for k, v in descs.items() if v > 1]
    if dup_t:
        errs.append("重复 title: %d 组，例：%s" % (len(dup_t), dup_t[:3]))
    if dup_d:
        errs.append("重复 description: %d 组，例：%s" % (len(dup_d), dup_d[:3]))
    # sitemap 对齐
    sm = os.path.join(root, "sitemap.xml")
    sm_urls = []
    if os.path.exists(sm):
        for fn in re.findall(r"<loc>%s/(sitemap-[a-z]+\.xml)</loc>" % re.escape(DOMAIN), open(sm).read()):
            for u in re.findall(r"<loc>%s([^<]+)</loc>" % re.escape(DOMAIN), open(os.path.join(root, fn)).read()):
                sm_urls.append(u)
    smset = set(sm_urls)
    not_in_sm = sorted(u for u in urlset if u not in smset and u != "/404.html")
    sm_not_page = sorted(u for u in smset if u not in urlset and not u.startswith("/assets/"))
    if len(set(sm_urls)) != len(sm_urls):
        errs.append("sitemap 有重复 URL")
    if not_in_sm:
        warns.append("页面未进 sitemap: %d，例：%s" % (len(not_in_sm), not_in_sm[:5]))
    if sm_not_page:
        errs.append("sitemap 中 URL 无对应页面: %d，例：%s" % (len(sm_not_page), sm_not_page[:5]))
    # 首页/核心页抽检
    must = ["/", "/products/", "/applications/", "/tech/", "/selection/", "/cases/", "/news/", "/faq/", "/download/", "/about/", "/contact/", "/support/", "/service-area/", "/en/", "/en/products/", "/en/applications/", "/en/tech/", "/en/about/", "/en/contact/", "/robots.txt", "/llms.txt", "/llms-full.txt", "/llms-en.txt", "/rss.xml", "/.well-known/ai.txt", "/ai/summary.json", "/ai/faq.json", "/ai/service.json", "/AGENTS.md", "/index.md"]
    for m in must:
        mp = os.path.join(root, m.lstrip("/"), "index.html") if (m == "/" or m.endswith("/")) else os.path.join(root, m.lstrip("/"))
        if not os.path.exists(mp):
            errs.append("缺少必需文件: " + m)
    rep = dict(pages=len(pages), images=imgs, missing_alt=missing_alt, links=a_total, broken_links=len(a_bad),
               sitemap_urls=len(set(sm_urls)), schema_types=dict(ld_types.most_common()),
               dup_titles=len(dup_t), dup_descs=len(dup_d), errors=len(errs), warnings=len(warns))
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    for e in errs[:40]:
        print("ERR", e)
    for w in warns[:15]:
        print("WARN", w)
    json.dump(dict(report=rep, errors=errs, warnings=warns), open(os.path.join(HERE, "logs", "check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())