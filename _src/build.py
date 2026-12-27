# -*- coding: utf-8 -*-
"""脉冲电源垂直站（maichongdy.nhpwr.com）静态生成器：中文根目录 + /en 英文站。
用法：python3 build.py [--out DIR] [--today YYYY-MM-DD]
输出默认写到工程根目录（_src 的上一级），保留 .git/.github/_src/CNAME 等。
"""
import os, sys, re, json, html, math, datetime, argparse, shutil, hashlib
from collections import OrderedDict
from jinja2 import Environment, FileSystemLoader, select_autoescape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "plan"))
import gen as G
from plan.data_pages import SERIES, INDUSTRIES, SCENES
from plan.data_tech import ARTICLES, CASES, TOOLS_DOWNLOADS, FAQS, MODELS, SCHEDULE

DOMAIN = "https://maichongdy.nhpwr.com"
TPL = os.path.join(HERE, "templates")
ASSETS = os.path.join(HERE, "assets")
DATA = os.path.join(HERE, "data")
LOGS = os.path.join(HERE, "logs")
OUT_DEFAULT = os.path.dirname(HERE)
TODAY = datetime.date(*[int(x) for x in (os.environ.get("NH_TODAY") or datetime.date.today().isoformat()).split("-")])
KEEP = (".git", ".github", "_src", "_build", ".gitignore", "CNAME", ".nojekyll", "README.md", "indexnow-key.txt")
DAILY_TARGET = 10
HOME_TITLE = "能华机电 | 脉冲电源_高压/大功率/高频/纳秒脉冲电源定制"
HOME_DESC = "济南能华机电（能华机电）脉冲电源厂家：高压、大功率、大电流、高频、纳秒、微秒、双极性、可编程、固态、水冷、模块化、防爆与实验室脉冲电源，17 大系列、50 个规划档位、8 个行业方案、47 个工艺场景；按负载与波形定制，参数可写入技术协议。"
HOME_FAQS = [
    ("脉冲电源怎么选型？需要确认哪些参数？", "按“负载 → 波形 → 电压电流 → 冷却与接口”四步选型：先确认负载类型、尺寸与等效参数，再定单极性/双极性或多段脉冲串与频率、脉宽、占空比，再按“平均电流 = 峰值电流 × 占空比”核算峰值与平均电流，最后确认风冷/水冷、保护联锁与通讯接口。"),
    ("高压脉冲电源和大功率脉冲电源有什么区别？", "高压脉冲电源侧重输出电压等级与绝缘、脉冲变压器和放电负载匹配，常见 kV 级输出；大功率脉冲电源侧重平均功率与连续运行散热，常见 kW–MW 级。选型时两者都要同时校核峰值电流、占空比和单脉冲能量。"),
    ("脉冲电源可以按工况定制吗？", "可以。能华机电按负载与工况定制波形、电压、电流、频率、脉宽、占空比、极性、冷却方式与控制接口；项目启动前提供负载类型、工作制、环境条件和验收口径，参数可写入技术协议。"),
    ("纳秒脉冲电源适合哪些应用？", "纳秒脉冲电源以纳秒级上升沿和窄脉宽输出高压脉冲，适合 DBD 等离子体、等离子体刻蚀、电化学加工、电火花加工、材料表面处理与加速器等对上升沿和单脉冲能量敏感的场景。"),
    ("选型时需要提供哪些现场条件？", "请提供负载类型与尺寸、额定/峰值电压电流、频率、脉宽或占空比、波形与极性、工作制、环境温度、粉尘/腐蚀性气体、供电容量、安装空间以及 PLC/上位机接口要求，便于给出配置与报价区间。"),
]

CO = dict(name="济南能华机电设备有限公司", short="能华机电", tel="0531-68684888", mobile="18766446695",
          whatsapp="+86 187 6644 6695", email="18766446695@163.com", addr="济南市高新区联合财富广场1号楼1506",
          hours="周一至周六 8:30–18:00")
ECO = dict(co="Jinan Nenghua Electromechanical Equipment Co., Ltd.", short="Nenghua", tel="+86 531 6868 4888",
           mobile="+86 187 6644 6695", whatsapp="+86 187 6644 6695", email="18766446695@163.com",
           addr="Rm 1506, Bldg 1, United Fortune Plaza, High-tech Zone, Jinan, China", hours="Mon–Sat 8:30–18:00 GMT+8")

GROUPS = [
    ("电压与能量", "HIGH VOLTAGE & POWER", "power", "kV 级高压、MW 级大功率与 kA 级大电流，以及毫秒级大能量输出。",
     ["high-voltage", "high-power", "high-current", "millisecond"]),
    ("频率与脉宽", "FREQUENCY & PULSE WIDTH", "wave", "kHz–MHz 高频与纳秒/微秒窄脉宽输出，以及配套的脉冲发生器/触发同步源。",
     ["high-frequency", "nanosecond", "microsecond", "pulse-generator"]),
    ("极性与控制", "POLARITY & CONTROL", "ctrl", "单极性、双极性换向、可编程多段波形与固态开关堆叠方案。",
     ["bipolar", "unipolar", "programmable", "solid-state"]),
    ("结构与冷却", "COOLING & STRUCTURE", "struct", "风冷/水冷、模块化机架、防爆油浸与实验室小功率机型。",
     ["water-cooled", "modular", "explosion-proof", "lab"]),
    ("成套系统", "SYSTEMS", "system", "脉冲电源柜、控制柜、测试台与老化台等成套装置的集成与交付。",
     ["systems"]),
]
TECH_SUBS = OrderedDict([
    ("basics", ("基础原理", "/tech/basics/", "tech-basics", "定义与组成、波形分类、拓扑原理与基础概念。")),
    ("selection", ("参数与选型", "/tech/selection/", "tech-selection", "峰值/平均电流计算、功率估算、按工况选系列的方法。")),
    ("process", ("工艺应用", "/tech/process/", "tech-process", "电镀、微弧氧化、等离子体、水处理、电池等工艺的电源应用。")),
    ("maintenance", ("故障维护与标准", "/tech/maintenance/", "tech-maintenance", "现场故障排查、保养、安全与验收口径。")),
])
SUB_SLUG = {"基础原理": "basics", "参数与选型": "selection", "工艺应用": "process", "故障维护与标准": "maintenance"}
FAQ_GROUPS = OrderedDict()
EN_SLUGS = ["high-voltage", "high-frequency", "high-power", "bipolar", "unipolar", "nanosecond", "microsecond",
            "programmable", "modular", "pulse-generator", "solid-state"]
EN_SHORT = {
    "plating-surface": "Pulse plating, hard anodizing, micro-arc oxidation and electropolishing. Bipolar and high-frequency pulse power supplies for dense, uniform coatings.",
    "plasma-coating": "DBD plasma, plasma cleaning/etching/spraying, HiPIMS magnetron sputtering, PVD coating — nanosecond, microsecond and bipolar supplies.",
    "water-environment": "Electrocoagulation, electro-oxidation, ozone generation, flue gas treatment and electrostatic precipitator pulse power supplies.",
    "energy-battery": "Battery formation, lithium battery testing, supercapacitor charging, hydrogen production and photovoltaic cell pulse power supplies.",
    "laser-research": "Laser pumping, marking, cleaning, welding, accelerator, electron beam, ion implantation and semiconductor pulse power supplies.",
    "ecm-edm": "Microsecond and nanosecond pulse power supplies for electrochemical machining and EDM, with controllable single-pulse energy.",
}
EN_IND_CODES = [("plating-surface", "H01"), ("plasma-coating", "H03"), ("water-environment", "H04"),
                ("energy-battery", "H05"), ("laser-research", "H07"), ("ecm-edm", "H02")]


def esc(s):
    return html.escape(str(s), quote=True)


def jd(o):
    return json.dumps(o, ensure_ascii=False)


class Builder:
    def __init__(self, today=None):
        self.today = today or TODAY
        self.env = Environment(loader=FileSystemLoader(TPL), autoescape=select_autoescape(["html"]),
                               trim_blocks=True, lstrip_blocks=True)
        self.urls = []
        self.pages = 0
        self.out = OUT_DEFAULT
        self._setup()

    # -------------------------------------------------------------- data
    def _setup(self):
        self.series = SERIES
        self.ser_by_slug = {G.series_slug(s): s for s in SERIES}
        self.ser_by_name = {s["name"]: s for s in SERIES}
        self.inds = INDUSTRIES
        self.ind_by_cluster = {i["cluster"]: i for i in INDUSTRIES}
        self.scenes = SCENES
        self.scenes_by_cluster = OrderedDict((i["cluster"], []) for i in INDUSTRIES)
        for sc in SCENES:
            self.scenes_by_cluster[sc["cluster"]].append(sc)
        self.models = [dict(m, slug=G.slug_of(m["url"])) for m in MODELS]
        self.models_by_series = OrderedDict((s["name"], []) for s in SERIES)
        for m in self.models:
            self.models_by_series[m["series"]].append(m)
        self.tech = ARTICLES
        self.tech_by_sub = OrderedDict((k, []) for k in TECH_SUBS)
        for a in self.tech:
            self.tech_by_sub[SUB_SLUG[a["sub"]]].append(a)
        self.cases = [dict(code=c[0], name=c[1], scene=c[2], config=c[3], link=c[4], priority=c[5],
                           slug=c[0].lower(), url="/cases/%s/" % c[0].lower()) for c in CASES]
        self.faqs = FAQS
        for grp, q, a, place, pri in FAQS:
            FAQ_GROUPS.setdefault(grp, []).append((q, G.faq_expand((grp, q, a, place, pri))[0]))
        self.regions = json.load(open(os.path.join(DATA, "regions.json"), encoding="utf-8"))
        self.daily = []
        for fn in ("daily.json", "bulk.json"):
            dj = os.path.join(DATA, fn)
            if os.path.exists(dj):
                try:
                    self.daily.extend(json.load(open(dj, encoding="utf-8")))
                except Exception as e:
                    sys.stderr.write("warn: skip %s: %s\n" % (fn, e))
        for d in self.daily:
            d["url"] = "/news/%s/" % d["slug"]
            d["cat_name"] = d.get("cat", "每日技术资讯")
            d["excerpt"] = d.get("excerpt") or (d.get("lead") or "")[:96]
        self.news = sorted(self.daily, key=lambda x: (x["date"], x["slug"]), reverse=True)
        self.news_by_cat = {}
        for _n in self.news:
            self.news_by_cat.setdefault(_n["cat_name"], []).append(_n)

    # -------------------------------------------------------------- ctx
    def stat(self):
        return dict(updated=self.today.strftime("%Y-%m-%d"), pages="@@PAGES@@", sitemap_files=6,
                    sitemap_date=self.today.strftime("%Y-%m-%d"), schema_types=10,
                    indexnow=self._indexnow_status(), llms="已发布",
                    content_date=self.today.strftime("%Y-%m-%d"), products="17", en_products="11",
                    tech="%d" % len(self.tech), news="%d" % len(self.news), rss="已启用",
                    series="%d" % len(SERIES), series_max="50", industries="%d" % len(INDUSTRIES),
                    scenes="%d" % len(SCENES), daily=str(DAILY_TARGET), faq="%d" % len(FAQS))

    def _indexnow_status(self):
        p = os.path.join(LOGS, "indexnow.json")
        if os.path.exists(p):
            try:
                d = json.load(open(p))
                return "%s 已推送 %s 条" % (d.get("date", ""), d.get("count", ""))
            except Exception:
                pass
        return "待推送"

    def _en_nav(self):
        cats = [dict(url="/en/products/%s/" % G.series_slug(s), name=G.EN_SERIES[s["code"]][0]) for s in SERIES if G.series_slug(s) in EN_SLUGS]
        apps = [dict(url="/en/applications/%s/" % sl, name=G.EN_IND[code][0]) for sl, code in EN_IND_CODES]
        return cats, apps

    def base_ctx(self, **kw):
        nav_product_sub = [dict(url=s["url"], name=s["name"]) for s in SERIES[:12]] + [dict(url="/products/", name="全部系列（17）")]
        nav_app_sub = [dict(url=i["url"], name=i["cluster"]) for i in INDUSTRIES]
        nav_tech_sub = [dict(url="/tech/", name="技术中心")] + [dict(url=v[1], name=v[0]) for v in TECH_SUBS.values()]
        nav_more_sub = [dict(url="/support/", name="服务支持"), dict(url="/faq/", name="常见问题"),
                        dict(url="/download/", name="资料下载"), dict(url="/service-area/", name="服务区域"),
                        dict(url="/selection/", name="选型中心")]
        en_cats, en_apps = self._en_nav()
        ctx = dict(co=CO, eco=ECO, base="", site_url=DOMAIN, year=self.today.year,
                   nav_product_sub=nav_product_sub, nav_app_sub=nav_app_sub, nav_tech_sub=nav_tech_sub,
                   nav_more_sub=nav_more_sub, nav_apps=nav_app_sub, foot_cats=nav_product_sub[:8],
                   nav_cats=en_cats, stat=self.stat(), jsonld=[], keywords="", alt_en="", alt_zh=DOMAIN + "/",
                   en_url="/en/", nav_on="", og_type="website", year_note="")
        ctx.update(kw)
        if ctx.get("canonical", "").startswith(DOMAIN + "/en/"):
            ctx["foot_cats"] = en_cats
        if not kw.get("alt_zh"):
            ctx["alt_zh"] = ctx.get("canonical", DOMAIN + "/")
        if not kw.get("alt_en") and kw.get("canonical"):
            c = kw["canonical"].replace(DOMAIN, "")
            if c == "/":
                ctx["alt_en"] = DOMAIN + "/en/"
            elif c.startswith("/products/") or c.startswith("/applications/") or c.startswith("/tech/"):
                ctx["alt_en"] = DOMAIN + "/en" + c
        return ctx

    def render(self, tpl, path, **ctx):
        cr = ctx.get("crumb")
        if cr:
            ctx["crumb"] = [dict(name=x[0], url=x[1]) if isinstance(x, (tuple, list)) else (x if isinstance(x, dict) else dict(name=x, url="")) for x in cr]
        htmls = self.env.get_template(tpl).render(**self.base_ctx(**ctx))
        htmls = re.sub(r"<!--(?!\[if).*?-->", "", htmls, flags=re.S)
        htmls = re.sub(r"\n[ \t]+", "\n", htmls)
        htmls = re.sub(r">\n+<", "><", htmls)
        full = os.path.join(self.out, path.lstrip("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(htmls)
        self.pages += 1
        return htmls

    def add(self, url, pri=0.6, freq="weekly", lastmod=None):
        self.urls.append((url, lastmod or self.today.strftime("%Y-%m-%d"), pri, freq))

    # -------------------------------------------------------------- JSON-LD
    def ld_org(self):
        return jd({"@context": "https://schema.org", "@type": "Organization", "@id": DOMAIN + "/#org",
                   "name": "能华机电", "legalName": CO["name"],
                   "alternateName": ["济南能华机电设备有限公司", "Nenghua Pulse Power", "Jinan Nenghua Electromechanical Equipment Co., Ltd."],
                   "description": HOME_DESC,
                   "url": DOMAIN + "/", "logo": DOMAIN + "/assets/logo.svg", "telephone": CO["tel"], "email": CO["email"],
                   "address": {"@type": "PostalAddress", "streetAddress": CO["addr"], "addressLocality": "济南市",
                               "addressRegion": "山东省", "addressCountry": "CN"},
                   "contactPoint": [{"@type": "ContactPoint", "telephone": CO["mobile"], "contactType": "sales",
                                     "areaServed": ["CN", "Worldwide"], "availableLanguage": ["zh-CN", "en"]}],
                   "knowsAbout": ["脉冲电源", "高压脉冲电源", "大功率脉冲电源", "高频脉冲电源", "纳秒脉冲电源", "双极性脉冲电源", "可编程脉冲电源",
                                  "Pulse power supply", "High voltage pulse power supply", "Bipolar pulse power supply", "Nanosecond pulse power supply"]})

    def ld_web(self, en=False):
        if en:
            return jd({"@context": "https://schema.org", "@type": "WebSite", "@id": DOMAIN + "/en/#site", "url": DOMAIN + "/en/",
                       "name": "Nenghua Pulse Power", "inLanguage": "en", "publisher": {"@id": DOMAIN + "/#org"}})
        return jd({"@context": "https://schema.org", "@type": "WebSite", "@id": DOMAIN + "/#site", "url": DOMAIN + "/",
                   "name": "能华机电", "alternateName": [CO["name"] + " · 脉冲电源"], "description": HOME_DESC,
                   "inLanguage": "zh-CN", "publisher": {"@id": DOMAIN + "/#org"}})

    def ld_homepage(self):
        return jd({"@context": "https://schema.org", "@type": "WebPage", "@id": DOMAIN + "/#webpage", "url": DOMAIN + "/",
                   "name": "能华机电 | 脉冲电源，按波形与工况定参数", "description": HOME_DESC, "inLanguage": "zh-CN",
                   "isPartOf": {"@id": DOMAIN + "/#site"}, "about": {"@id": DOMAIN + "/#org"},
                   "dateModified": self.today.isoformat(),
                   "author": {"@type": "Organization", "@id": DOMAIN + "/#author", "name": "能华机电技术部", "url": DOMAIN + "/about/"},
                   "publisher": {"@id": DOMAIN + "/#org"}})

    def ld_home_article(self):
        if not self.news:
            return ""
        a = self.news[0]
        return jd({"@context": "https://schema.org", "@type": "NewsArticle",
                   "headline": a["title"], "description": (a.get("excerpt") or a.get("lead") or "")[:200],
                   "url": DOMAIN + a["url"], "image": DOMAIN + "/assets/img/hero-hall.webp",
                   "datePublished": a["date"], "dateModified": a["date"],
                   "author": {"@type": "Organization", "@id": DOMAIN + "/#author", "name": "能华机电技术部", "url": DOMAIN + "/about/"},
                   "publisher": {"@id": DOMAIN + "/#org"},
                   "isPartOf": {"@id": DOMAIN + "/#site"}})

    def ld_crumb(self, items):
        return jd({"@context": "https://schema.org", "@type": "BreadcrumbList",
                   "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + u} for i, (n, u) in enumerate(items)]})

    def ld_faq(self, faqs, en=False):
        return jd({"@context": "https://schema.org", "@type": "FAQPage",
                   "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})

    def ld_product(self, name, desc, url, img, props, en=False):
        return jd({"@context": "https://schema.org", "@type": "Product", "name": name, "description": desc, "url": DOMAIN + url,
                   "image": DOMAIN + "/assets/img/p/" + img + ".webp", "category": "Pulse Power Supply" if en else "脉冲电源",
                   "brand": {"@type": "Brand", "name": "Nenghua"}, "manufacturer": {"@id": DOMAIN + "/#org"},
                   "additionalProperty": [{"@type": "PropertyValue", "name": k, "value": v} for k, v in props]})

    def ld_article(self, title, desc, url, date, cat="技术文章", en=False, typ="TechArticle"):
        author = "Nenghua Technical Team" if en else "能华机电技术部"
        return jd({"@context": "https://schema.org", "@type": typ, "headline": title, "description": desc, "url": DOMAIN + url,
                   "datePublished": date, "dateModified": date, "inLanguage": "en" if en else "zh-CN",
                   "author": {"@type": "Organization", "@id": DOMAIN + "/#author", "name": author, "url": DOMAIN + ("/en/about/" if en else "/about/")},
                   "publisher": {"@id": DOMAIN + "/#org"}, "image": DOMAIN + "/assets/img/hero-hall.webp", "articleSection": cat})

    # -------------------------------------------------------------- helpers
    def ser_card(self, s):
        k = G.SERIES_KNOW[s["code"]]
        return dict(url=s["url"], img=G.series_slug(s), name=s["name"], tag=k["tag"], note=k["tag"], desc=k["tag"])

    def tech_for(self, text, n=6, exclude=None):
        out = []
        for t in self.tech:
            if exclude and t["url"] == exclude:
                continue
            hay = t["title"] + t["kw"] + t["direction"]
            if any(tok and len(tok) >= 2 and tok in hay for tok in text):
                out.append(dict(url=t["url"], title=t["title"]))
            if len(out) >= n:
                break
        if len(out) < n:
            for t in self.tech:
                if t["url"] == exclude or any(o["url"] == t["url"] for o in out):
                    continue
                out.append(dict(url=t["url"], title=t["title"]))
                if len(out) >= n:
                    break
        return out

    def news_for(self, n, count=4):
        pool = self.news_by_cat.get(n.get("cat_name", ""), self.news)
        if len(pool) <= 1:
            pool = self.news
        start = int(hashlib.md5(n["slug"].encode()).hexdigest()[:8], 16) % max(1, len(pool))
        out = []
        for k in range(len(pool)):
            x = pool[(start + k) % len(pool)]
            if x["slug"] == n["slug"]:
                continue
            out.append(dict(url=x["url"], title=x["title"]))
            if len(out) >= count:
                break
        return out

    # -------------------------------------------------------------- home
    def build_home(self):
        order = {"P0": 0, "P1": 1, "P2": 2}
        prods = sorted([self.ser_card(s) | dict(priority=s["priority"]) for s in SERIES], key=lambda x: (order.get(x["priority"], 3),))
        for p in prods:
            p["group"] = next((g[0] for g in GROUPS if p["url"].endswith("/%s/" % g[0]) or G.slug_of(p["url"]) in g[4]), "")
            p["group"] = next((g[0] for g in GROUPS if G.slug_of(p["url"]) in g[4]), "")
        self.home_prods = [p for p in prods if p["url"]]
        apps = []
        for i in INDUSTRIES:
            k = G.CLUSTER_KNOW[i["cluster"]]
            apps.append(dict(url=i["url"], name=i["h1"], stat="%d 个场景" % len(self.scenes_by_cluster[i["cluster"]]),
                             desc=i["overview"]))
        self.home_apps = apps
        tech_cats = [dict(slug=k, name=v[0], url=v[1], img=v[2], count=len(self.tech_by_sub[k]), desc=v[3]) for k, v in TECH_SUBS.items()]
        cases = []
        for c in self.cases[:6]:
            sc = next((x for x in SCENES if x["scene"] in c["scene"] or c["scene"] in x["scene"]), None)
            cases.append(dict(ind=c["scene"], title=c["name"], url=c["url"], desc=c["config"], power=c["priority"],
                              pol=(sc["wave"] if sc else "脉冲电源"), slug=c["slug"]))
        jsonld = [self.ld_org(), self.ld_web(), self.ld_homepage(), self.ld_home_article(), self.ld_faq(HOME_FAQS)]
        self.render("home.html", "index.html", title=HOME_TITLE, desc=HOME_DESC,
                    keywords="脉冲电源,脉冲电源厂家,高压脉冲电源,大功率脉冲电源,高频脉冲电源,纳秒脉冲电源,双极性脉冲电源,可编程脉冲电源",
                    canonical=DOMAIN + "/", og_image="/assets/img/hero-hall.webp", nav_on="home", jsonld=jsonld,
                    products=self.home_prods[:12], groups=[dict(anchor=g[2], name=g[0]) for g in GROUPS], apps=apps,
                    tech_cats=tech_cats, cases=cases, case_total=len(self.cases), news=self.news[:6],
                    home_faqs=HOME_FAQS)
        self.add("/", 1.0, "daily")

    # -------------------------------------------------------------- products
    def _product_groups(self):
        out = []
        for gname, gen_, anchor, gdesc, slugs in GROUPS:
            cats = []
            for sl in slugs:
                s = self.ser_by_slug[sl]
                k = G.SERIES_KNOW[s["code"]]
                cats.append(dict(url=s["url"], img=sl, name=s["name"], desc=k["tag"], tag=s["priority"]))
            out.append(dict(name=gname, en=gen_, anchor=anchor, desc=gdesc, cats=cats))
        return out

    def build_products(self):
        groups = self._product_groups()
        self.render("products.html", "products/index.html", h1="脉冲电源产品中心：17 大系列",
                    title="脉冲电源产品中心_高压/大功率/高频/纳秒/双极性/可编程脉冲电源_能华机电",
                    desc="能华机电脉冲电源产品中心：按电压与能量、频率与脉宽、极性与控制、结构与冷却、成套系统五组，覆盖高压、大功率、大电流、高频、纳秒、微秒、毫秒、双极性、单极性、可编程、固态、水冷、模块化、脉冲发生器、成套装置、实验室与防爆 17 个脉冲电源系列。",
                    keywords="脉冲电源产品,脉冲电源系列,高压脉冲电源,大功率脉冲电源,高频脉冲电源,双极性脉冲电源,可编程脉冲电源",
                    canonical=DOMAIN + "/products/", og_image="/assets/img/b/products.webp", nav_on="products",
                    b_img="products", crumb=[("首页", "/"), ("产品中心", "")], b_sub="17 个脉冲电源系列：按“负载 → 波形 → 电压电流 → 冷却与接口”四步选型，参数可写入技术协议。",
                    b_meta=["17 大系列", "50 个规划档位", "参数按工况核定"], groups=groups, total=len(SERIES),
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("产品中心", "/products/")])])
        self.add("/products/", 0.9, "weekly")
        for s in SERIES:
            self._series_page(s)
            for m in self.models_by_series[s["name"]]:
                self._model_page(m, s)

    def _series_page(self, s):
        slug = G.series_slug(s)
        k = G.SERIES_KNOW[s["code"]]
        ms = self.models_by_series[s["name"]]
        secs = G.series_sections(s)
        faqs = k["faqs"]
        crumb = [("首页", "/"), ("产品中心", "/products/"), (s["name"], "")]
        wall = DOMAIN + s["url"]
        jsonld = [self.ld_org(), self.ld_web(), self.ld_crumb(crumb),
                  self.ld_product(s["name"], k["ov"][0], s["url"], slug, k["spec"][:6]),
                  self.ld_faq(faqs)]
        idx = [i for i, x in enumerate(self.series) if x["code"] == s["code"]][0]
        near = [self.ser_card(x) for x in self.series if x["code"] != s["code"]][:3]
        self.render("doc.html", "%sindex.html" % s["url"].lstrip("/"),
                    title=s["title"], desc=k["ov"][0][:140], keywords=s["variants"],
                    canonical=wall, og_type="product", og_image="/assets/img/b/%s.webp" % slug, nav_on="products",
                    crumb=crumb, h1=s["name"], b_sub=k["tag"], b_img=slug,
                    b_meta=[s["priority"] + " 系列", "%d 个规划档位" % len(ms), "参数可写入技术协议"],
                    keybox=dict(text=k["ov"][0], facts=["%s：%s" % (a, b) for a, b in k["spec"][:4]]),
                    sections=secs, side_params=k["spec"][:6],
                    side_list=dict(title="同系列档位（规划）", items=[dict(url=m["url"], name=m["tier"], count=m["code"]) for m in ms]),
                    kw_list=[dict(kw=v, url=(ms[0]["url"] if i == 0 and ms else "/selection/")) for i, v in enumerate(s["variants"].split("、")) if v],
                    kw_title="相关搜索与选型入口", related_cards=near, related_title="相关脉冲电源系列",
                    related_news=self.tech_for([s["name"].replace("脉冲电源", ""), k["tag"].split(" ")[0]], 6),
                    jsonld=jsonld)
        self.add(s["url"], 0.9, "weekly")

    def _model_page(self, m, s):
        k = G.SERIES_KNOW[s["code"]]
        secs = G.model_sections(m, s)
        crumb = [("首页", "/"), ("产品中心", "/products/"), (s["name"], s["url"]), (m["code"], "")]
        jsonld = [self.ld_org(), self.ld_web(), self.ld_crumb(crumb),
                  self.ld_product("%s %s" % (m["kw"], m["code"]), "%s %s：%s；%s" % (m["kw"], m["code"], k["tag"], k["ov"][0][:70]),
                                  m["url"], G.series_slug(s), [("系列", s["name"]), ("档位", m["tier"]), ("型号", m["code"])]),
                  self.ld_faq(k["faqs"][:2])]
        peers = [x for x in self.models_by_series[s["name"]] if x["code"] != m["code"]]
        self.render("doc.html", "%sindex.html" % m["url"].lstrip("/"),
                    title="%s_%s %s_济南能华机电" % (m["kw"], m["code"], m["tier"]),
                    desc="%s %s：%s系列规划档位，%s。参数以技术协议为准。" % (m["code"], m["kw"], s["name"], k["tag"]),
                    keywords="%s,%s,%s" % (m["kw"], m["code"], s["name"]),
                    canonical=DOMAIN + m["url"], og_type="product", og_image="/assets/img/b/%s.webp" % G.series_slug(s), nav_on="products",
                    crumb=crumb, h1="%s %s" % (m["kw"], m["code"]), b_sub="%s · %s" % (s["name"], k["tag"]), b_img=G.series_slug(s),
                    b_meta=["规划档位 " + m["tier"], m["priority"], "参数以技术协议为准"],
                    keybox=dict(text="%s（%s）属于%s系列（%s），规划定位：%s。" % (m["code"], m["tier"], s["name"], s["priority"], m["kw"]),
                                facts=["系列定位：%s" % k["tag"], "参数范围：%s" % k["spec"][0][1], "型号编码为规划占位，发布前由技术部核定"]),
                    sections=secs, side_params=[("系列", s["name"]), ("文档型号", m["code"]), ("规划档位", m["tier"])],
                    side_list=dict(title="同系列其他档位", items=[dict(url=x["url"], name=x["tier"], count=x["code"]) for x in (peers or self.models_by_series[s["name"]])]),
                    related_cards=[self.ser_card(s)] + [self.ser_card(x) for x in self.series if x["code"] != s["code"]][:2],
                    related_title="相关脉冲电源系列", related_news=self.tech_for([s["name"].replace("脉冲电源", ""), m["kw"].replace(" ", "")], 5),
                    jsonld=jsonld)
        self.add(m["url"], 0.7, "monthly")

    # -------------------------------------------------------------- applications
    def build_apps(self):
        groups = []
        hubs = []
        for i in INDUSTRIES:
            cl = i["cluster"]
            k = G.CLUSTER_KNOW[cl]
            scs = self.scenes_by_cluster[cl]
            cards = [dict(url=sc["url"], img=k["img"], name=sc["name"], desc="%s｜%s" % (sc["wave"], sc["params"]), priority=sc["priority"]) for sc in scs]
            groups.append(dict(anchor=G.slug_of(i["url"]), en=k["en"], name=i["h1"], url=i["url"], overview=i["overview"], scenes=cards))
            hubs.append(dict(url=i["url"], h1=i["h1"], overview=i["overview"], count=len(scs)))
        self.render("apps.html", "applications/index.html", h1="脉冲电源解决方案：8 大行业簇，47 个工艺场景",
                    title="脉冲电源解决方案_电镀/等离子体/水处理/电池/脉冲磁场/激光应用_能华机电",
                    desc="按 8 大行业簇、47 个工艺场景整理的脉冲电源解决方案：电镀与表面处理、电化学与电火花加工、等离子体与镀膜、环保与水处理、新能源与电池、脉冲磁场与材料、激光与高能科研、静电应用；每个场景给出推荐波形、参数窗口、推荐系列与工艺对策。",
                    keywords="脉冲电源应用,脉冲电镀电源,微弧氧化电源,等离子体脉冲电源,电絮凝脉冲电源,脉冲充磁电源,激光脉冲电源",
                    canonical=DOMAIN + "/applications/", og_image="/assets/img/b/applications.webp", nav_on="apps",
                    b_img="applications", crumb=[("首页", "/"), ("解决方案", "")],
                    b_sub="按工艺给波形与参数窗口：每个场景页给出推荐波形、参数窗口、推荐系列、工艺痛点与对策。",
                    b_meta=["8 大行业簇", "47 个工艺场景", "参数为规划参考区间"], hubs=hubs, groups=groups,
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("解决方案", "/applications/")])])
        self.add("/applications/", 0.9, "weekly")
        for i in INDUSTRIES:
            self._industry_page(i)
        for sc in SCENES:
            self._scene_page(sc)

    def _industry_page(self, ind):
        cl = ind["cluster"]
        k = G.CLUSTER_KNOW[cl]
        secs, scs = G.industry_sections(ind)
        crumb = [("首页", "/"), ("解决方案", "/applications/"), (ind["h1"], "")]
        faqs = k["faqs"]
        cards = [self.ser_card(self.ser_by_name[n]) for n in self.ser_by_name if n.replace("脉冲电源", "") in ind["series_combo"] or n in ind["series_combo"]]
        jsonld = [self.ld_org(), self.ld_web(), self.ld_crumb(crumb), self.ld_faq(faqs)]
        self.render("doc.html", "%sindex.html" % ind["url"].lstrip("/"),
                    title=ind["title"], desc=("%s：%s。%s" % (ind["h1"], ind["overview"], k["intro"][0]))[:150],
                    keywords="%s,%s脉冲电源,脉冲电源方案" % (ind["h1"], cl),
                    canonical=DOMAIN + ind["url"], og_image="/assets/img/b/%s.webp" % k["img"], nav_on="apps",
                    crumb=crumb, h1=ind["h1"], b_sub=ind["overview"], b_img=k["img"],
                    b_meta=["行业簇方案", "%d 个工艺场景" % len(scs), ind["priority"]],
                    keybox=dict(text=k["intro"][0], facts=["推荐系列组合：%s" % ind["series_combo"], "工艺痛点：%s" % ind["pain"], "下挂 %d 个场景页" % len(scs)]),
                    sections=secs, side_list=dict(title="本行业簇场景", items=[dict(url=sc["url"], name=sc["scene"], count=sc["priority"]) for sc in scs]),
                    related_cards=cards[:3] or [self.ser_card(self.series[0])], related_title="推荐脉冲电源系列",
                    related_news=self.tech_for([ind["h1"].replace("脉冲电源", ""), ind["series_combo"].split("、")[0]], 6), jsonld=jsonld)
        self.add(ind["url"], 0.9, "weekly")

    def _scene_page(self, sc):
        secs, links = G.scene_sections(sc)
        ind = self.ind_by_cluster[sc["cluster"]]
        k = G.CLUSTER_KNOW[sc["cluster"]]
        crumb = [("首页", "/"), ("解决方案", "/applications/"), (ind["h1"], ind["url"]), (sc["name"], "")]
        faqs = secs[-1][1][0][1]
        cards = [self.ser_card(self.ser_by_name[n]) for n in links if n in self.ser_by_name]
        jsonld = [self.ld_org(), self.ld_web(), self.ld_crumb(crumb), self.ld_faq(faqs)]
        self.render("doc.html", "%sindex.html" % sc["url"].lstrip("/"),
                    title="%s_%s脉冲电源_波形与参数窗口_能华机电" % (sc["name"], sc["scene"]),
                    desc=("%s：推荐波形 %s；参数窗口 %s；推荐系列 %s。" % (sc["name"], sc["wave"], sc["params"], sc["series"]))[:150],
                    keywords="%s,%s脉冲电源,%s脉冲电源应用" % (sc["name"], sc["scene"], sc["scene"]),
                    canonical=DOMAIN + sc["url"], og_image="/assets/img/b/%s.webp" % k["img"], nav_on="apps",
                    crumb=crumb, h1=sc["name"], b_sub="%s · %s" % (sc["cluster"], sc["wave"]), b_img=k["img"],
                    b_meta=["行业簇：" + sc["cluster"], sc["priority"], "波形：" + sc["wave"]],
                    keybox=dict(text="%s：推荐波形 %s；参数窗口 %s；推荐系列 %s。" % (sc["name"], sc["wave"], sc["params"], sc["series"]),
                                facts=["关注痛点：%s" % sc["pain"], "推荐系列：%s" % sc["series"], "所属行业簇：%s" % sc["cluster"]]),
                    sections=secs, side_params=[("推荐波形", sc["wave"]), ("参数窗口", sc["params"]), ("推荐系列", sc["series"])],
                    side_list=dict(title="同行业簇其他场景", items=[dict(url=x["url"], name=x["scene"], count=x["priority"]) for x in self.scenes_by_cluster[sc["cluster"]]]),
                    kw_list=[dict(kw=sc["name"], url=sc["url"]), dict(kw="%s脉冲电源" % sc["scene"], url=sc["url"]),
                             dict(kw=sc["series"].split("、")[0] + "脉冲电源", url="/products/")],
                    kw_title="相关搜索词",
                    related_cards=cards[:3] or [self.ser_card(self.series[0])], related_title="推荐脉冲电源系列",
                    related_news=self.tech_for([sc["scene"], sc["wave"].split(" ")[0]], 6), jsonld=jsonld)
        self.add(sc["url"], 0.8, "weekly")

    # -------------------------------------------------------------- tech
    def build_tech(self):
        crumb = [("首页", "/"), ("技术中心", "")]
        tabs = [dict(name="全部", url="/tech/", count=len(self.tech), on=True)] + [dict(name=v[0], url=v[1], count=len(self.tech_by_sub[k]), on=False) for k, v in TECH_SUBS.items()]
        self.render("list.html", "tech/index.html", h1="脉冲电源技术中心",
                    title="脉冲电源技术中心_原理/选型计算/工艺应用/故障维护_能华机电",
                    desc="脉冲电源技术文章 101 篇：基础原理、参数与选型、工艺应用、故障维护与标准 4 个栏目，讲清波形、峰值与平均电流、功率估算、按工况选系列与现场故障处理。",
                    keywords="脉冲电源原理,脉冲电源选型,脉冲电源参数,脉冲电源故障,脉冲电源维修",
                    canonical=DOMAIN + "/tech/", og_image="/assets/img/b/tech.webp", nav_on="tech", b_img="tech", crumb=crumb,
                    b_sub="基础原理 · 参数与选型 · 工艺应用 · 故障维护与标准：每篇给出结论、计算式或参数表。",
                    b_meta=["4 个栏目", "%d 篇技术文章" % len(self.tech)], tabs=tabs, total=len(self.tech),
                    items=[dict(url=a["url"], title=a["title"], cat_name=a["sub"], kw=a["kw"], excerpt="%s：%s" % (a["kw"], a["direction"])) for a in self.tech],
                    side_nav=[dict(name="技术中心", url="/tech/", count=len(self.tech))] + [dict(name=v[0], url=v[1], count=len(self.tech_by_sub[k])) for k, v in TECH_SUBS.items()],
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("技术中心", "/tech/")])])
        self.add("/tech/", 0.9, "daily")
        for k, v in TECH_SUBS.items():
            name, url, img, desc = v
            arts = self.tech_by_sub[k]
            tabs2 = [dict(name="全部", url="/tech/", count=len(self.tech), on=False)] + [dict(name=TECH_SUBS[x][0], url=TECH_SUBS[x][1], count=len(self.tech_by_sub[x]), on=(x == k)) for x in TECH_SUBS]
            self.render("list.html", "%sindex.html" % url.lstrip("/"), h1="脉冲电源%s" % name,
                        title="脉冲电源%s_%s文章_能华机电" % (name, name),
                        desc="脉冲电源%s栏目：%s 共 %d 篇专题文章。" % (name, desc, len(arts)),
                        keywords="脉冲电源%s,脉冲电源技术" % name, canonical=DOMAIN + url, og_image="/assets/img/b/%s.webp" % img,
                        nav_on="tech", b_img=img, crumb=[("首页", "/"), ("技术中心", "/tech/"), (name, "")],
                        b_sub=desc, b_meta=[name, "%d 篇文章" % len(arts)], tabs=tabs2, total=len(arts),
                        items=[dict(url=a["url"], title=a["title"], cat_name=a["sub"], kw=a["kw"], excerpt="%s：%s" % (a["kw"], a["direction"])) for a in arts],
                        side_nav=[dict(name="技术中心", url="/tech/", count=len(self.tech))] + [dict(name=TECH_SUBS[x][0], url=TECH_SUBS[x][1], count=len(self.tech_by_sub[x])) for x in TECH_SUBS],
                        jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("技术中心", "/tech/"), (name, url)])])
            self.add(url, 0.8, "weekly")
        for i, a in enumerate(self.tech):
            self._article_page(a, i)

    def _article_page(self, a, idx):
        lead, secs = G.article_sections(a)
        sub = a["sub"]
        k = SUB_SLUG[sub]
        sname, scname = None, None
        try:
            s_, sc_ = G._article_ctx(a)
            sname = s_["name"] if s_ else None
            scname = sc_["name"] if sc_ else None
        except Exception:
            pass
        faqs = secs[-1][1][0][1]
        crumb = [("首页", "/"), ("技术中心", "/tech/"), (sub, TECH_SUBS[k][1]), (a["title"], "")]
        cards = []
        if sname and sname in self.ser_by_name:
            cards.append(self.ser_card(self.ser_by_name[sname]))
        if scname and scname in G.SCN_BY_NAME:
            sc = G.SCN_BY_NAME[scname]
            for n in [x.strip() for x in sc["series"].replace("、", " ").split()]:
                for s in SERIES:
                    if n in s["name"] and s["name"] not in [c["name"] for c in cards]:
                        cards.append(self.ser_card(s))
        if not cards:
            cards = [self.ser_card(self.series[idx % len(self.series)]), self.ser_card(self.series[(idx + 3) % len(self.series)])]
        nxt = self.tech[idx + 1] if idx + 1 < len(self.tech) else self.tech[0]
        prv = self.tech[idx - 1]
        related = [dict(url=x["url"], title=x["title"]) for x in self.tech if x["code"] != a["code"] and x["sub"] == sub][:6]
        rel_news = [dict(url=nxt["url"], title="下一篇：" + nxt["title"]), dict(url=prv["url"], title="上一篇：" + prv["title"])] + \
                   [dict(url=x["url"], title=x["title"]) for x in self.tech if x["code"] != a["code"] and x["sub"] != sub][:4]
        date = (self.today - datetime.timedelta(days=(len(self.tech) - idx) // 3)).isoformat()
        self.render("doc.html", "%sindex.html" % a["url"].lstrip("/"),
                    title=a["title"] + "_济南能华机电", desc=(lead or secs[0][1][0][1])[:140],
                    keywords="%s,%s,%s" % (a["kw"], sub, "脉冲电源"),
                    canonical=DOMAIN + a["url"], og_type="article", og_image="/assets/img/b/%s.webp" % TECH_SUBS[k][2], nav_on="tech",
                    crumb=crumb, h1=a["title"], b_sub="%s · %s" % (sub, a["direction"]), b_img=TECH_SUBS[k][2],
                    b_meta=[sub, a["priority"] + " 文章", "更新 " + date],
                    keybox=dict(text=lead, facts=["主题：%s" % a["kw"], "适用范围：%s" % a["direction"], "所属栏目：%s" % sub]),
                    sections=secs, side_list=dict(title="本栏目其他文章", items=[dict(url=x["url"], name=x["code"], count=x["kw"]) for x in self.tech_by_sub[k][:12]]),
                    kw_list=[dict(kw=a["kw"], url=a["url"]), dict(kw=sub, url=TECH_SUBS[k][1]), dict(kw="脉冲电源", url="/products/")],
                    kw_title="相关搜索词",
                    related_cards=cards[:3], related_title="相关脉冲电源系列",
                    related_news=rel_news, related_news_title="相关技术资料",
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb(crumb), self.ld_faq(faqs),
                            self.ld_article(a["title"], (lead or "")[:150], a["url"], date, "脉冲电源" + sub)])
        self.add(a["url"], 0.7, "weekly", date)

    # -------------------------------------------------------------- cases
    def build_cases(self):
        crumb = [("首页", "/"), ("案例中心", "")]
        items = []
        for c in self.cases:
            sc = next((x for x in SCENES if x["scene"] in c["scene"] or c["scene"] in x["scene"]), None)
            c["ind"] = c["scene"]
            c["scene_obj"] = sc
            items.append(dict(url=c["url"], title=c["name"], cat_name=c["scene"], kw=c["link"],
                              excerpt="配置思路：%s；推荐系列：%s。" % (c["config"], c["link"])))
        self.render("list.html", "cases/index.html", h1="脉冲电源案例中心",
                    title="脉冲电源案例_电镀/微弧氧化/等离子体/水处理/电池配置案例_能华机电",
                    desc="%d 个脉冲电源典型配置案例：按行业与工况整理，给出工况难点、方案配置、预期效果与可复用经验，覆盖电镀、微弧氧化、电解抛光、等离子体、水处理、电池、脉冲磁场、激光与高能等。" % len(self.cases),
                    keywords="脉冲电源案例,脉冲电镀电源案例,微弧氧化电源案例,等离子体电源案例",
                    canonical=DOMAIN + "/cases/", og_image="/assets/img/b/cases.webp", nav_on="cases", b_img="cases", crumb=crumb,
                    b_sub="按行业与工况组织的典型配置参考：工况难点 → 方案配置 → 预期效果 → 可复用经验。",
                    b_meta=["%d 个案例" % len(self.cases), "配置参考"], tabs=[], total=len(self.cases), items=items,
                    side_nav=[dict(name="全部案例", url="/cases/", count=len(self.cases))] + [dict(name=i["cluster"], url=i["url"], count=len(self.scenes_by_cluster[i["cluster"]])) for i in INDUSTRIES],
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("案例中心", "/cases/")])])
        self.add("/cases/", 0.8, "weekly")
        for c in self.cases:
            secs, faqs = G.case_sections((c["code"], c["name"], c["scene"], c["config"], c["link"], c["priority"]))
            sc = c["scene_obj"]
            img = G.CLUSTER_KNOW[sc["cluster"]]["img"] if sc else "case-generic"
            crumb = [("首页", "/"), ("案例中心", "/cases/"), (c["name"], "")]
            cards = [self.ser_card(self.ser_by_name[n]) for n in self.ser_by_name if n in c["link"]][:3] or [self.ser_card(self.series[0])]
            self.render("doc.html", "%sindex.html" % c["url"].lstrip("/"),
                        title="%s_脉冲电源配置案例_能华机电" % c["name"],
                        desc="%s：%s。工况难点与方案配置参考。" % (c["name"], c["config"])[:150],
                        keywords="%s,%s脉冲电源,脉冲电源案例" % (c["name"], c["scene"]),
                        canonical=DOMAIN + c["url"], og_type="article", og_image="/assets/img/b/%s.webp" % img, nav_on="cases",
                        crumb=crumb, h1=c["name"], b_sub="%s · %s" % (c["scene"], c["link"]), b_img=img,
                        b_meta=["案例 " + c["code"], c["priority"], c["scene"]],
                        keybox=dict(text="%s：%s。" % (c["name"], c["config"]), facts=["行业：%s" % c["scene"], "配置思路：%s" % c["link"], "备注：案例数据以真实项目脱敏记录替换后发布"]),
                        sections=secs, side_params=[("行业", c["scene"]), ("推荐系列", c["link"])],
                        kw_list=[dict(kw=x.strip(), url="/products/") for x in c["link"].split("→") if x.strip()],
                        kw_title="涉及脉冲电源系列",
                        related_cards=cards[:3], related_title="案例涉及的脉冲电源系列",
                        related_news=self.tech_for([c["scene"], c["link"].split("→")[0].replace("脉冲电源", "")], 6),
                        jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb(crumb), self.ld_faq(faqs),
                                self.ld_article(c["name"], c["config"], c["url"], self.today.isoformat(), "脉冲电源案例", typ="Article")])
            self.add(c["url"], 0.7, "monthly")

    # -------------------------------------------------------------- news
    def build_news(self):
        crumb = [("首页", "/"), ("新闻资讯", "")]
        per = 48
        items = [dict(url=n["url"], title=n["title"], cat_name=n["cat_name"], kw=n.get("kw", ""), excerpt=n["excerpt"], date=n["date"]) for n in self.news]
        pages = max(1, math.ceil(len(items) / per))
        for i in range(pages):
            url = "/news/" if i == 0 else "/news/page/%d/" % (i + 1)
            chunk = items[i * per:(i + 1) * per]
            pager = None
            if pages > 1:
                pager = dict(prev=(None if i == 0 else ("/news/" if i == 1 else "/news/page/%d/" % i)),
                             next=(None if i == pages - 1 else "/news/page/%d/" % (i + 2)),
                             pages=[dict(n=j + 1, url=("/news/" if j == 0 else "/news/page/%d/" % (j + 1)), cur=(j == i)) for j in range(pages)])
            self.render("list.html", ("news/index.html" if i == 0 else "news/page/%d/index.html" % (i + 1)),
                        h1=("脉冲电源新闻资讯：行业动态与每日技术资讯" if i == 0 else "脉冲电源新闻资讯（第 %d 页）" % (i + 1)),
                        title=("脉冲电源新闻资讯_行业动态/选型指南/工艺应用/运维问答_能华机电" if i == 0 else "脉冲电源新闻资讯_第%d页_能华机电" % (i + 1)),
                        desc=("能华机电脉冲电源资讯：行业动态、技术前沿、选型指南、工艺应用与运维问答，每天更新 %d 篇脉冲电源干货，支持 RSS 订阅。" % DAILY_TARGET
                              if i == 0 else
                              "能华机电脉冲电源资讯第 %d 页：行业动态、技术前沿、选型指南、工艺应用与运维问答，每天更新 %d 篇脉冲电源干货。" % (i + 1, DAILY_TARGET)),
                        keywords="脉冲电源资讯,脉冲电源新闻,脉冲电源技术文章",
                        canonical=DOMAIN + url, og_image="/assets/img/b/news.webp", nav_on="news", b_img="news", crumb=crumb,
                        b_sub="行业动态、技术前沿、选型指南、工艺应用与运维问答；每天 %d 篇更新，支持 RSS 订阅。" % DAILY_TARGET,
                        b_meta=["每日更新 %d 篇" % DAILY_TARGET, "%d 篇资讯" % len(items)], tabs=[], total=len(items), items=chunk, pager=pager,
                        side_nav=[dict(name="GEO / AI 摘要", url="/llms.txt", count=""), dict(name="全量资讯索引", url="/llms-full.txt", count=""), dict(name="RSS 订阅", url="/rss.xml", count=""), dict(name="Sitemap", url="/sitemap.xml", count="")],
                        side_title="订阅与索引", side_note="栏目里的参数为规划参考区间，具体项目按负载与工况核定。",
                        jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("新闻资讯", "/news/")])])
            self.add(url, 0.8 if i == 0 else 0.3, "daily")
        for n in self.news:
            self._news_page(n)

    def _banner(self, img):
        d = os.path.join(ASSETS, "img", "b")
        if os.path.exists(os.path.join(d, "%s.webp" % img)):
            return img
        return "daily"

    def _news_page(self, n):
        secs = []
        for h, paras in n.get("sections", []):
            blocks = []
            for p in paras:
                if isinstance(p, str) and p.startswith("TABLE:"):
                    blocks.append(("table2", json.loads(p[6:])))
                else:
                    blocks.append(("p", p))
            secs.append((h, blocks))
        if n.get("faq"):
            secs.append(("常见问题", [("faq", [tuple(x) for x in n["faq"]])]))
        crumb = [("首页", "/"), ("新闻资讯", "/news/"), (n["title"], "")]
        faqs = [tuple(x) for x in n.get("faq", [])] or [("脉冲电源怎么选型？", "按“负载 → 波形 → 电压电流 → 冷却与接口”四步：先确认负载类型与尺寸，再定波形与频率/脉宽，再算峰值与平均电流，最后确定冷却与控制接口。")]
        cards = []
        kws = [n.get("kw", ""), n.get("cat", ""), n.get("title", "")]
        for sc_ in self.scenes:
            if sc_["scene"] and sc_["scene"] in " ".join(kws):
                for nm_ in [x.strip() for x in sc_["series"].replace("、", " ").split() if x.strip()]:
                    for s_ in self.series:
                        if nm_ in s_["name"] and s_ not in [self.ser_by_name[c["name"]] for c in cards]:
                            cards.append(self.ser_card(s_))
                break
        for s_ in self.series:
            short = s_["name"].replace("脉冲电源", "")
            if short and any(short in k or (short == "成套装置" and "成套" in k) for k in kws):
                cards.append(self.ser_card(s_))
        if len(cards) < 3:
            r0 = int(hashlib.md5(n["slug"].encode()).hexdigest()[:4], 16)
            for j in range(3 - len(cards)):
                c = self.ser_card(self.series[(r0 + j * 3) % len(self.series)])
                if c["name"] not in [x["name"] for x in cards]:
                    cards.append(c)
        cards = cards[:3]
        self.render("doc.html", "%sindex.html" % n["url"].lstrip("/"),
                    title=n["title"] + "_济南能华机电", desc=n.get("excerpt", "")[:140], keywords="%s,脉冲电源" % n.get("kw", "脉冲电源"),
                    canonical=DOMAIN + n["url"], og_type="article", og_image="/assets/img/b/%s.webp" % self._banner(n.get("img", "daily")), nav_on="news",
                    crumb=crumb, h1=n["title"], b_sub="%s · %s" % (n["cat_name"], n["date"]), b_img=self._banner(n.get("img", "daily")),
                    b_meta=[n["cat_name"], n["date"], "作者：能华机电技术部", "关键词：" + n.get("kw", "脉冲电源")],
                    keybox=dict(text=n.get("lead", ""), facts=["关键词：%s" % n.get("kw", ""), "栏目：%s" % n["cat_name"], "作者：能华机电技术部", "更新：%s" % n["date"]]),
                    sections=secs, kw_list=[dict(kw=n.get("kw", "脉冲电源"), url="/selection/"), dict(kw="脉冲电源", url="/products/")],
                    kw_title="相关搜索词", related_cards=cards, related_title="相关脉冲电源系列",
                    related_news=self.news_for(n, 4) + self.tech_for([n.get("kw", ""), n.get("cat", "")], 2),
                    related_news_title="相关资讯与延伸阅读",
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb(crumb), self.ld_faq(faqs),
                            self.ld_article(n["title"], n.get("excerpt", "")[:150], n["url"], n["date"], n["cat_name"], typ="NewsArticle")])
        self.add(n["url"], 0.6, "monthly", n["date"])

    # -------------------------------------------------------------- static pages
    def build_static(self):
        # 选型中心（计算器）
        calc = open(os.path.join(HERE, "templates", "_calc.html"), encoding="utf-8").read() if os.path.exists(os.path.join(HERE, "templates", "_calc.html")) else ""
        sel_secs = [
            ("怎么用选型中心", [("p-lead", "按“负载 → 波形 → 电压电流 → 冷却与接口”四步完成初步选型：先用下方计算器估算峰值电流与功率，再按工艺选波形与系列。"),
                          ("ol", ["确认负载性质（阻性/容性/感性/电弧等离子体）与尺寸", "确定波形与极性（单极性/双极性/换向）",
                                  "输入平均电流与占空比，估算峰值电流与平均功率", "按功率与工况选冷却（风冷/水冷）与系列", "把结果发给工程师复核并写入技术协议"])]),
            ("在线计算器：峰值电流 / 平均电流 / 功率估算", [("html", calc)]),
            ("按工况选系列的对照表", [("table2", [["工况特征", "优先系列", "理由"],
                                          ["kV 级高压、放电/等离子体/静电除尘/加速器", "高压脉冲电源", "耐压绝缘、脉冲变压器、打火保护与快速去场"],
                                          ["大能量、连续运行、微弧氧化/电絮凝/臭氧", "大功率脉冲电源", "模块并联均流、热管理、效率与功率因数"],
                                          ["低电压、kA 级电流、电镀/电铸/充磁", "大电流脉冲电源", "低回路阻抗、水冷母排、并联均流"],
                                          ["kHz–MHz 高频调制、微弧氧化/脉冲电镀", "高频脉冲电源", "IGBT/SiC 高频拓扑、EMI 滤波"],
                                          ["ns 级窄脉宽、等离子体/电火花/激光", "纳秒脉冲电源", "固态 Marx/LTD、同轴低感输出"],
                                          ["μs 级平顶、电镀/电化学/微弧氧化", "微秒脉冲电源", "平顶度与重复精度"],
                                          ["需要反向脉冲整平/清洁", "双极性脉冲电源", "正反向幅值/脉宽独立可设"],
                                          ["多段配方、产线通讯", "可编程脉冲电源", "多段程序、RS485/Modbus/以太网"],
                                          ["科研/教学小功率", "实验室小功率脉冲电源", "调节细、波形灵活、台式/机架"],
                                          ["大功率连续运行/高温现场", "水冷脉冲电源 / 模块化脉冲电源", "水冷散热密度高、N+1 冗余"]])]),
            ("选型前请准备的参数", [("ul", ["负载类型与尺寸（槽体/极板/工件/线圈/等离子体发生器）", "额定与峰值电压、电流",
                                    "频率、脉宽与占空比范围", "波形与极性（单极性/双极性换向/多段程序）",
                                    "工作制（连续/断续）与冷却条件", "控制接口与联锁保护要求，验收指标与测试条件"])]),
            ("常见问题", [("faq", [("知道平均电流和占空比，怎么算峰值电流？", "峰值电流 = 平均电流 ÷ 占空比。例如平均 100 A、占空比 40%，峰值 250 A；选型时再按 10%–20% 预留余量。"),
                              ("只知道功率，能不能选型？", "功率只是结果。同样的功率，不同电压电流组合对应的拓扑、器件与冷却完全不同，至少还要给出电压与电流水平（或负载等效电阻）。"),
                              ("选型中心算完还要找厂家吗？", "建议把计算结果与工况发给能华工程师复核：计算器用于初步估算，最终配置、参数与报价以技术协议为准。")])]),
        ]
        self.render("doc.html", "selection/index.html", h1="脉冲电源选型中心：峰值电流、功率估算与按工况选系列",
                    title="脉冲电源选型中心_峰值电流/功率估算/按工艺选波形_能华机电",
                    desc="脉冲电源在线选型：输入平均电流与占空比即可估算峰值电流与平均功率，按工况选系列对照表与选型准备清单，帮助工程师完成第一步选型。",
                    keywords="脉冲电源选型,脉冲电源计算,峰值电流计算,脉冲电源功率估算",
                    canonical=DOMAIN + "/selection/", og_image="/assets/img/b/selection.webp", nav_on="selection", b_img="selection",
                    crumb=[("首页", "/"), ("选型中心", "")], b_sub="四步选型 + 在线计算器：峰值/平均电流换算、功率估算与按工况选系列。",
                    b_meta=["在线计算器", "四步选型法", "参数可写入技术协议"],
                    keybox=dict(text="脉冲电源选型：先确认负载与波形，再用 峰值电流 = 平均电流 ÷ 占空比 换算峰值，按平均功率 × (1.1–1.2) 估算容量，最后确定冷却与控制接口。",
                                facts=["占空比 = 频率 × 脉宽", "峰值电流 = 平均电流 ÷ 占空比", "余量建议 10%–20%"]),
                    sections=sel_secs, side_list=dict(title="热门脉冲电源系列", items=[dict(url=s["url"], name=s["name"], count=s["priority"]) for s in SERIES[:8]]),
                    related_cards=[self.ser_card(self.series[0]), self.ser_card(self.series[1]), self.ser_card(self.series[7])],
                    related_title="常用选型系列", related_news=self.tech_for(["选型", "峰值", "功率估算", "占空比"], 6),
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("选型中心", "/selection/")]),
                            self.ld_faq(sel_secs[-1][1][0][1])])
        self.add("/selection/", 0.9, "weekly")

        # 服务支持
        sup_secs = [
            ("服务内容", [("p-lead", "从工况沟通、选型计算、方案设计到出厂检验、安装调试、培训与备件，提供脉冲电源全流程技术支持。"),
                       ("table2", [["阶段", "内容", "交付物"], ["售前选型", "工况与负载分析、峰值/平均电流核算、系列推荐", "选型建议书 / 报价区间"],
                                   ["方案设计", "拓扑、冷却、机柜与接口设计，联锁与保护方案", "电气方案图 / 技术协议"],
                                   ["生产与检验", "来料检验、装配、调试、满载老化与出厂试验", "检验与老化记录、合格证、说明书"],
                                   ["安装调试", "现场或远程指导安装、上电、空载/带载调试", "调试记录 / 验收报告"],
                                   ["培训与运维", "操作、参数设置、日常保养与故障处理培训", "培训资料 / 维护手册"],
                                   ["质保与备件", "质保期内维修与故障响应，常用模块备件供应", "质保卡 / 备件清单"]])]),
            ("服务方式与响应", [("ul", ["技术咨询：电话 %s、手机/微信 %s、WhatsApp %s、邮箱 %s。" % (CO["tel"], CO["mobile"], CO["whatsapp"], CO["email"]),
                                  "远程支持：通过电话、微信或远程协助判断报警与波形问题。",
                                  "现场服务：按项目需要安排工程师到场调试与培训。",
                                  "备件供应：功率模块、控制板、驱动板等常用件常备库存。",
                                  "非标定制：按负载、波形、冷却与接口要求进行非标设计。"])]),
            ("交付与验收口径", [("p", "交付与验收条款以双方签订的技术协议与合同为准。验收通常包括：外观与铭牌核对、绝缘与接地、空载输出电压/波形、带载电流/电压与精度、保护与联锁动作、通讯接口测试；老化与测试记录随货提供。")]),
            ("常见问题", [("faq", [("你们能按我的负载定制吗？", "可以。请提供负载类型与尺寸、电压电流、频率与脉宽/占空比、波形、冷却条件与使用环境，我们按工况给出配置方案与非标设计。"),
                              ("售后故障怎么处理？", "先记录报警代码与工况，电话/微信联系我们的工程师远程判断；需要现场处理的按约定安排。日常可按手册清理滤网、检查端子与冷却水路。"),
                              ("质保多久、备件怎么买？", "质保期与备件清单以合同与技术协议为准，常用功率模块与控制板可单独订购。")])]),
        ]
        self.render("doc.html", "support/index.html", h1="服务支持：从选型到运维的全流程技术支持",
                    title="脉冲电源服务支持_选型/方案/调试/培训/备件/售后_能华机电",
                    desc="能华机电脉冲电源服务支持：售前选型核算、方案设计、生产与出厂检验、安装调试、培训、质保与备件供应，提供电话、微信、WhatsApp 与邮箱多渠道技术支持。",
                    keywords="脉冲电源售后,脉冲电源服务,脉冲电源维修,脉冲电源调试",
                    canonical=DOMAIN + "/support/", og_image="/assets/img/b/support.webp", nav_on="support", b_img="support",
                    crumb=[("首页", "/"), ("服务支持", "")], b_sub="售前选型 → 方案设计 → 出厂检验 → 安装调试 → 培训 → 质保与备件。",
                    b_meta=["全流程技术支持", "常用模块备件库存"],
                    sections=sup_secs, side_list=dict(title="快速入口", items=[dict(url="/selection/", name="选型中心", count=""), dict(url="/download/", name="资料下载", count=""), dict(url="/faq/", name="常见问题", count=""), dict(url="/contact/", name="联系我们", count="")]),
                    related_cards=[self.ser_card(self.series[1]), self.ser_card(self.series[11]), self.ser_card(self.series[14])],
                    related_title="推荐系列", related_news=self.tech_for(["故障", "保养", "维修", "维护", "标准"], 6),
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("服务支持", "/support/")]), self.ld_faq(sup_secs[-1][1][0][1])])
        self.add("/support/", 0.7, "monthly")

        # 服务区域
        city_html = '<div style="display:flex;flex-wrap:wrap;gap:8px;line-height:2">' + "".join(
            '<a class="kw-tag" href="/contact/">%s脉冲电源</a>' % esc(c) for c in self.regions) + "</div>"
        area_secs = [
            ("服务范围概览", [("p-lead", "以济南为总部，面向全国 %d 个省市地区提供脉冲电源的选型报价、方案设计、生产交付、调试培训与售后支持；海外通过 WhatsApp 与邮件提供英文技术支持。" % len(self.regions)),
                           ("p", "脉冲电源属于按工况定制的工业电源，交付方式为：远程沟通工况 → 选型与报价 → 技术协议 → 生产与出厂检验 → 发货 → 远程/现场调试。下面按地区列出常用搜索入口，均可直达联系页面。")]),
            ("覆盖地区（%d 个）" % len(self.regions), [("html", city_html)]),
            ("交付与响应方式", [("ul", ["总部：济南市高新区联合财富广场1号楼1506，可预约到厂参观与样机测试。",
                                  "发货：按合同约定方式发货，随货提供检验记录、合格证、说明书与质保卡。",
                                  "调试：支持电话/微信/视频远程指导，重大项目按约定安排工程师到场。",
                                  "培训：提供操作、参数设置、保养与故障处理培训资料。", "备件：常用功率模块、控制板、驱动板等常备库存。"]),
                           ("p", "提示：页面中的地区词为服务范围说明，具体项目以工况确认后的技术协议为准。")]),
            ("常见问题", [("faq", [("外地项目怎么沟通和调试？", "先通过电话、微信、WhatsApp 或邮件沟通工况与参数，方案与报价确认后签订技术协议；调试优先远程指导，需要时按约定安排工程师到场。"),
                              ("可以到厂参观或做样机测试吗？", "可以。可预约到济南公司/车间参观，并提供负载或样机做带载验证，具体安排与销售工程师确认。")])]),
        ]
        self.render("doc.html", "service-area/index.html", h1="服务区域：面向全国的脉冲电源选型与交付",
                    title="脉冲电源服务区域_全国省市地区选型报价与交付_能华机电",
                    desc="能华机电脉冲电源服务区域：以济南为总部，覆盖全国 %d 个省市地区，提供脉冲电源选型报价、方案设计、生产交付、调试培训与售后支持。" % len(self.regions),
                    keywords="脉冲电源,脉冲电源厂家,脉冲电源定制,地区脉冲电源",
                    canonical=DOMAIN + "/service-area/", og_image="/assets/img/b/service-area.webp", nav_on="service", b_img="service-area",
                    crumb=[("首页", "/"), ("服务区域", "")], b_sub="济南总部 + 全国 %d 个省市地区服务覆盖，远程选型与调试为主、现场服务按约。" % len(self.regions),
                    b_meta=["%d 个覆盖地区" % len(self.regions), "全国交付"],
                    sections=area_secs, side_list=dict(title="快速入口", items=[dict(url="/contact/", name="联系我们", count=""), dict(url="/selection/", name="选型中心", count=""), dict(url="/support/", name="服务支持", count="")]),
                    related_cards=[self.ser_card(self.series[0]), self.ser_card(self.series[1]), self.ser_card(self.series[3])],
                    related_title="常用脉冲电源系列",
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("服务区域", "/service-area/")]), self.ld_faq(area_secs[-1][1][0][1])])
        self.add("/service-area/", 0.6, "monthly")

        # FAQ
        groups = []
        for gi, (gname, qas) in enumerate(FAQ_GROUPS.items()):
            groups.append(dict(name=gname, anchor="g%d" % (gi + 1), qas=qas))
        tabs = [dict(name="基础认知", url="/faq/#g1", count=0)]
        self.render("faq.html", "faq/index.html", h1="脉冲电源常见问题（FAQ）",
                    title="脉冲电源常见问题FAQ_选型/价格/波形/交期/售后_能华机电",
                    desc="脉冲电源常见问题 %d 组：基础认知、价格与交期、选型与参数、波形与技术、交付与售后，按问题给出直接答案，并链接到对应的技术文章与系列页。" % len(FAQS),
                    keywords="脉冲电源常见问题,脉冲电源价格,脉冲电源选型,脉冲电源波形",
                    canonical=DOMAIN + "/faq/", og_image="/assets/img/b/faq.webp", nav_on="faq", b_img="faq",
                    b_sub="按主题整理 %d 组高频问答：每个答案给出结论与下一步阅读入口。" % len(FAQS),
                    b_meta=["%d 组问答" % len(FAQS), "%d 个分类" % len(groups)], total=len(FAQS), groups=groups,
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("常见问题", "/faq/")]),
                            self.ld_faq([qa for g in groups for qa in g["qas"]])])
        self.add("/faq/", 0.8, "monthly")

        # 资料下载
        dl_rows = [["类别", "编号", "名称", "说明", "承载页"]]
        for cat, code, name, desc, page, pri in TOOLS_DOWNLOADS:
            dl_rows.append([cat, code, name, desc, page])
        dl_secs = [
            ("资料清单", [("p-lead", "以下为可提供的技术资料与选型工具：%d 项，涵盖选型工具、样本资料与交付文件。资料获取请联系销售工程师，或到对应页面查看。" % len(TOOLS_DOWNLOADS)),
                       ("table2", dl_rows),
                       ("p", "说明：资料中的参数为规划参考，最终以订货技术协议与出厂试验记录为准；涉及图纸与程序的资料按项目授权提供。")]),
            ("获取方式", [("ul", ["选型工具（ST 系列）：见选型中心在线计算器。", "样本与说明书（DL 系列）：请联系销售工程师获取最新版本。",
                              "交付文件：检验记录、合格证、说明书、质保卡随货提供，电气图纸按项目交付。"])]),
        ]
        self.render("doc.html", "download/index.html", h1="资料下载：脉冲电源选型工具与技术资料",
                    title="脉冲电源资料下载_选型工具/规格书/说明书/检验文件_能华机电",
                    desc="脉冲电源资料下载：峰值/平均电流换算器、功率估算器、按工艺选波形向导、产品规格书、电气图纸、操作维护手册、出厂检验与老化记录、选型评估表等 %d 项。" % len(TOOLS_DOWNLOADS),
                    keywords="脉冲电源资料,脉冲电源说明书,脉冲电源选型表,脉冲电源手册",
                    canonical=DOMAIN + "/download/", og_image="/assets/img/b/download.webp", nav_on="download", b_img="download",
                    crumb=[("首页", "/"), ("资料下载", "")], b_sub="选型工具、规格书、图纸、手册与检验文件清单。",
                    b_meta=["%d 项资料" % len(TOOLS_DOWNLOADS), "按需获取"],
                    sections=dl_secs, side_list=dict(title="快速入口", items=[dict(url="/selection/", name="选型中心", count=""), dict(url="/contact/", name="联系我们", count=""), dict(url="/support/", name="服务支持", count="")]),
                    related_cards=[self.ser_card(self.series[0]), self.ser_card(self.series[1]), self.ser_card(self.series[7])],
                    related_title="热门系列",
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("资料下载", "/download/")])])
        self.add("/download/", 0.7, "monthly")

        # 关于我们
        about_secs = [
            ("公司简介", [("p-lead", "%s位于%s，是脉冲电源与工业特种电源的研发、制造与系统集成商。" % (CO["name"], CO["addr"])),
                       ("p", "公司围绕脉冲电源的“功率变换 + 波形控制 + 保护与冷却”三个核心，形成高压、大功率、大电流、高频、纳秒、微秒、毫秒、双极性、单极性、可编程、固态、水冷、模块化、脉冲发生器、成套装置、实验室与防爆油浸 17 大系列，服务电镀与表面处理、电化学与电火花加工、等离子体与镀膜、环保与水处理、新能源与电池、脉冲磁场与材料、激光与高能科研、静电应用 8 大行业簇。"),
                       ("p", "我们能做的不是“卖一台标准机”，而是按负载与工况给出参数：负载决定拓扑，波形决定工艺效果，电压电流决定容量，冷却与接口决定现场能不能用好。")]),
            ("我们能提供什么", [("table2", [["能力", "内容"], ["选型与核算", "按负载与波形核算峰值/平均电流、功率与余量，给出系列与配置建议"],
                                          ["非标设计", "按电压、电流、频率、脉宽、波形、冷却、结构与接口要求进行非标设计"],
                                          ["制造与检验", "来料检验、装配、调试、满载老化与出厂试验，记录随货交付"],
                                          ["成套集成", "脉冲电源柜、控制柜、测试台、老化台等成套装置的设计与集成"],
                                          ["技术支持", "远程与现场调试、培训、质保与备件供应"]])]),
            ("质量与试验", [("ul", ["出厂做空载与带载试验：输出电压/电流、波形、频率与脉宽、保护与联锁动作。",
                                 "老化试验：按功率等级做满载/高温老化并记录。", "关键器件（IGBT/SiC、电容、脉冲变压器）按降额原则选用。",
                                 "水冷机型做水温、流量、压力联锁测试。", "检验与老化记录随货提供，参数验收口径写入技术协议。"])]),
            ("联系我们", [("table", [("公司名称", CO["name"]), ("地址", CO["addr"]), ("电话", CO["tel"]), ("手机/微信", CO["mobile"]),
                                  ("WhatsApp", CO["whatsapp"]), ("邮箱", CO["email"]), ("时间", CO["hours"])])]),
        ]
        self.render("doc.html", "about/index.html", h1="关于能华：脉冲电源研发制造与按工况定制",
                    title="关于能华_脉冲电源厂家_济南能华机电设备有限公司",
                    desc="济南能华机电设备有限公司：脉冲电源研发制造与系统集成商，17 大脉冲电源系列、8 大行业簇 47 个工艺场景，按负载与工况定制脉冲电源，参数可写入技术协议。",
                    keywords="脉冲电源厂家,脉冲电源生产厂家,济南脉冲电源,能华机电",
                    canonical=DOMAIN + "/about/", og_image="/assets/img/b/about.webp", nav_on="about", b_img="about",
                    crumb=[("首页", "/"), ("关于我们", "")], b_sub="%s · 脉冲电源研发制造与系统集成" % CO["name"],
                    b_meta=["17 大系列", "8 大行业簇", "47 个工艺场景"],
                    keybox=dict(text="%s：%s，专注脉冲电源研发制造与系统集成，按“负载 → 波形 → 电压电流 → 冷却与接口”四步选型定制。" % (CO["name"], CO["addr"]),
                                facts=["地址：%s" % CO["addr"], "电话：%s / %s（微信同号）" % (CO["tel"], CO["mobile"]), "英文名：Jinan Nenghua Electromechanical Equipment Co., Ltd."]),
                    sections=about_secs, side_list=dict(title="快速入口", items=[dict(url="/contact/", name="联系我们", count=""), dict(url="/products/", name="产品中心", count=""), dict(url="/applications/", name="解决方案", count="")]),
                    related_cards=[self.ser_card(self.series[0]), self.ser_card(self.series[1]), self.ser_card(self.series[3])], related_title="核心系列",
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("关于我们", "/about/")])])
        self.add("/about/", 0.7, "monthly")

        # 联系我们
        form = open(os.path.join(HERE, "templates", "_contact.html"), encoding="utf-8").read() if os.path.exists(os.path.join(HERE, "templates", "_contact.html")) else ""
        for k_, v_ in CO.items():
            form = form.replace("{{ co.%s }}" % k_, str(v_))
        contact_secs = [
            ("联系方式", [("table", [("公司名称", CO["name"]), ("地址", CO["addr"]), ("电话", CO["tel"]), ("手机/微信", CO["mobile"]),
                                  ("WhatsApp", CO["whatsapp"]), ("邮箱", CO["email"]), ("服务时间", CO["hours"])])]),
            ("提交工况，获取选型与报价区间", [("html", form)]),
            ("咨询前建议准备", [("ul", ["负载类型与尺寸（槽体/极板/工件/线圈/等离子体发生器）", "额定与峰值电压、电流", "频率、脉宽与占空比范围",
                                  "波形与极性要求", "冷却条件与现场环境", "控制接口与验收要求"])]),
            ("常见问题", [("faq", [("多久能回复？", "工作日 30 分钟内响应选型咨询，WhatsApp 与邮件在一个工作日内回复。"),
                              ("能直接给价格吗？", "脉冲电源按工况定制，价格取决于电压、电流、频率、波形、冷却与结构配置；提供参数后可给出报价区间，最终以正式报价与技术协议为准。")])]),
        ]
        self.render("doc.html", "contact/index.html", h1="联系我们：获取脉冲电源选型方案与报价区间",
                    title="脉冲电源厂家联系方式_选型咨询与报价_济南能华机电",
                    desc="联系济南能华机电获取脉冲电源选型方案与报价区间：电话 %s，手机/微信 %s，WhatsApp %s，邮箱 %s，地址 %s。工作日 30 分钟内响应。" % (CO["tel"], CO["mobile"], CO["whatsapp"], CO["email"], CO["addr"]),
                    keywords="脉冲电源厂家联系方式,脉冲电源报价,脉冲电源选型咨询,脉冲电源价格",
                    canonical=DOMAIN + "/contact/", og_image="/assets/img/b/contact.webp", nav_on="contact", b_img="contact",
                    crumb=[("首页", "/"), ("联系我们", "")], b_sub="提供负载与工况参数，30 分钟内给出选型建议与报价区间。",
                    b_meta=["电话 " + CO["tel"], "手机/微信 " + CO["mobile"], CO["hours"]],
                    keybox=dict(text="%s · %s；电话 %s；手机/微信 %s；WhatsApp %s；邮箱 %s。" % (CO["name"], CO["addr"], CO["tel"], CO["mobile"], CO["whatsapp"], CO["email"]),
                                facts=["工作日 30 分钟内响应选型咨询", "支持中文 / English", "可预约到厂参观与样机测试"]),
                    sections=contact_secs, side_list=dict(title="常见问题", items=[dict(url="/faq/", name="脉冲电源 FAQ", count=""), dict(url="/selection/", name="选型中心", count="")]),
                    jsonld=[self.ld_org(), self.ld_web(), self.ld_crumb([("首页", "/"), ("联系我们", "/contact/")]),
                            jd({"@context": "https://schema.org", "@type": "ContactPage", "url": DOMAIN + "/contact/", "name": "联系能华机电", "mainEntity": {"@id": DOMAIN + "/#org"}}),
                            self.ld_faq(contact_secs[-1][1][0][1])])
        self.add("/contact/", 0.8, "monthly")

    # -------------------------------------------------------------- EN
    def build_en(self):
        cats, apps = self._en_nav()
        items = []
        for sl in EN_SLUGS:
            s = self.ser_by_slug[sl]
            nm, desc, url = G.EN_SERIES[s["code"]]
            items.append(dict(url=url, img=sl, name=nm, desc=desc, meta=s["priority"] + " · " + s["name"]))
        self.render("en_list.html", "en/products/index.html", h1="Pulse Power Supply Products",
                    title="Pulse Power Supply Products | High Voltage, High Frequency, Bipolar, Nanosecond | Nenghua",
                    desc="Nenghua pulse power supply product lines: high voltage, high frequency, high power, bipolar, unipolar, nanosecond, microsecond, programmable, modular, pulse generator and solid-state pulse power supplies.",
                    canonical=DOMAIN + "/en/products/", og_image="/assets/img/b/products.webp", nav_on="products", b_img="products",
                    crumb=[("Home", "/en/"), ("Products", "")], b_sub="11 pulse power supply product lines: sized from the load — load → waveform → voltage & current → cooling & interface.",
                    b_meta=["11 product lines", "OEM / custom", "Parameters agreed in the technical agreement"], items=items,
                    note="<h2>How to choose</h2><p>Start from the load: resistive, capacitive, inductive or arc/plasma. Then define waveform and polarity, calculate peak and average values (peak = average ÷ duty cycle), add 10–20% margin, and confirm cooling (air or water) and control interface (RS485 / Modbus / Ethernet / analog). Send your load data and we reply with a configuration and price range within one working day.</p>",
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb([("Home", "/en/"), ("Products", "/en/products/")])])
        self.add("/en/products/", 0.8, "weekly")

        for sl in EN_SLUGS:
            self._en_series(sl)
        for sl, code in EN_IND_CODES:
            self._en_industry(sl, code)
        # /en/applications/
        self.render("en_list.html", "en/applications/index.html", h1="Pulse Power Supply Applications",
                    title="Pulse Power Supply Applications | Plating, Plasma, Water, Battery, Laser | Nenghua",
                    desc="Pulse power supply applications: pulse plating, hard anodizing, micro-arc oxidation, electropolishing, ECM & EDM, DBD plasma, HiPIMS magnetron sputtering, electrocoagulation, ozone generation, battery formation, pulse magnetizing, laser pumping and electrostatic applications.",
                    canonical=DOMAIN + "/en/applications/", og_image="/assets/img/b/applications.webp", nav_on="apps", b_img="applications",
                    crumb=[("Home", "/en/"), ("Applications", "")], b_sub="Six industry clusters with recommended waveforms, parameter windows and matching product lines.",
                    b_meta=["6 industry pages", "10+ processes", "Sized from the load"],
                    items=[dict(url="/en/applications/%s/" % sl, img=G.CLUSTER_KNOW[G.IND_BY_CODE[code]["cluster"]]["img"],
                                name=G.EN_IND[code][0], desc=EN_SHORT[sl], meta="%d processes · process guide" % len(self.scenes_by_cluster[G.IND_BY_CODE[code]["cluster"]])) for sl, code in EN_IND_CODES],
                    note="<h2>Not listed?</h2><p>Tell us the process and the load: size, voltage and current (peak and average), frequency, pulse width or duty cycle, waveform and cooling conditions. We size from the load and reply within one working day.</p>",
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb([("Home", "/en/"), ("Applications", "/en/applications/")])])
        self.add("/en/applications/", 0.8, "weekly")

        # /en/tech/ + 5 articles
        arts = G.EN_ARTICLES
        self.render("en_list.html", "en/tech/index.html", h1="Pulse Power Supply Knowledge & Guides",
                    title="Pulse Power Supply Working Principle, Selection Guide & Applications | Nenghua",
                    desc="Pulse power supply technical guides: working principle, pulse vs DC, selection guide in 5 steps, applications and price guide.",
                    canonical=DOMAIN + "/en/tech/", og_image="/assets/img/b/tech.webp", nav_on="tech", b_img="tech",
                    crumb=[("Home", "/en/"), ("Tech", "")], b_sub="Working principle, selection guide, pulse vs DC, applications and price guide.",
                    b_meta=["%d guides" % len(arts)], items=[],
                    note="".join('<h2><a href="/en/tech/%s/">%s</a></h2><p>%s</p>' % (a[0], esc(a[1]), esc(a[2])) for a in arts),
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb([("Home", "/en/"), ("Tech", "/en/tech/")])])
        self.add("/en/tech/", 0.7, "monthly")
        for slug_, title_, kw_, paras in arts:
            secs = [("Key points", [("ul", paras)]), ("How to move forward", [("p", "Send the load type and size, peak and average voltage and current, frequency, pulse width or duty cycle, waveform and cooling conditions. Nenghua engineers reply with a configuration, a datasheet and a price range within one working day.")])]
            self.render("en_doc.html", "en/tech/%s/index.html" % slug_, h1=title_, title=title_ + " | Nenghua Pulse Power",
                        desc=paras[0][:150], canonical=DOMAIN + "/en/tech/%s/" % slug_, og_type="article", og_image="/assets/img/b/tech.webp", nav_on="tech",
                        crumb=[("Home", "/en/"), ("Tech", "/en/tech/"), (title_, "")], b_sub="Pulse power supply guide · " + kw_, b_img="tech",
                        b_meta=["Guide", "Nenghua Pulse Power"],
                        sections=secs, related=self._en_cards(3), related_news=None,
                        jsonld=[self.ld_org(), self.ld_web(True), self.ld_article(title_, paras[0][:150], "/en/tech/%s/" % slug_, self.today.isoformat(), "Guide", en=True)])
            self.add("/en/tech/%s/" % slug_, 0.6, "monthly")

        # /en/about/ & /en/contact/
        about = [
            ("Who we are", [("p-lead", "Jinan Nenghua Electromechanical Equipment Co., Ltd. is a manufacturer of pulse power supplies based in Jinan, China.", ),
                            ("p", "We design and build high voltage, high power, high current, high frequency, nanosecond, microsecond, bipolar, unipolar, programmable, solid-state, water-cooled, modular, laboratory and explosion-proof pulse power supplies, plus pulse generators and turnkey cabinets."),
                            ("p", "We size from the load: load → waveform → voltage & current → cooling & interface. Every parameter is agreed in the technical agreement, and test records ship with every unit.")]),
            ("What we deliver", [("ul", ["Sizing and calculation: peak / average current, power and margin from your load and waveform",
                                          "Custom design: voltage, current, frequency, pulse width, waveform, cooling, enclosure and interface",
                                          "Manufacturing and factory testing: burn-in and test records shipped with each unit",
                                          "Turnkey systems: pulse power cabinets, control cabinets, test benches and burn-in racks",
                                          "Support: remote and on-site commissioning, training, warranty and spare parts"])]),
            ("Contact", [("p", "Tel %s · Mobile/WhatsApp %s · Email %s · %s" % (ECO["tel"], ECO["mobile"], ECO["email"], ECO["addr"]))]),
        ]
        self.render("en_doc.html", "en/about/index.html", h1="About Nenghua Pulse Power", title="About Nenghua | Pulse Power Supply Manufacturer in China",
                    desc="Jinan Nenghua Electromechanical Equipment Co., Ltd. — pulse power supply manufacturer: high voltage, high power, high frequency, nanosecond, bipolar, programmable and turnkey pulse power systems.",
                    canonical=DOMAIN + "/en/about/", og_image="/assets/img/b/about.webp", nav_on="about",
                    crumb=[("Home", "/en/"), ("About", "")], b_sub="Pulse power supply manufacturer · Jinan, China", b_img="about",
                    b_meta=["17 product series", "8 industry clusters", "Custom-built"],
                    sections=about, related=self._en_cards(3), related_news=None,
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb([("Home", "/en/"), ("About", "/en/about/")])])
        self.add("/en/about/", 0.6, "monthly")

        contact = [
            ("Request a quote", [("p-lead", "Send us the load data — load type and size, peak and average voltage and current, frequency, pulse width or duty cycle, waveform, cooling conditions and destination port. We reply within one working day."),
                                 ("ul", ["Tel: %s" % ECO["tel"], "Mobile / WhatsApp: %s" % ECO["mobile"], "Email: %s" % ECO["email"], "Address: %s" % ECO["addr"], "Hours: %s" % ECO["hours"]])]),
            ("FAQ", [("faq", [("How fast do you reply?", "We reply to sizing inquiries within one working day via email or WhatsApp."),
                              ("Can you customize?", "Yes. Pulse power supplies are built to the load: voltage, current, frequency, pulse width, waveform, cooling and interface are configured per project."),
                              ("What do you need to quote?", "Load type and size, peak and average voltage/current, frequency, pulse width or duty cycle, waveform, cooling conditions and destination port.")])]),
        ]
        self.render("en_doc.html", "en/contact/index.html", h1="Contact Nenghua Pulse Power", title="Contact Nenghua | Get a Pulse Power Supply Quote",
                    desc="Contact Jinan Nenghua for a pulse power supply configuration and price range: Tel %s, Mobile/WhatsApp %s, Email %s." % (ECO["tel"], ECO["mobile"], ECO["email"]),
                    canonical=DOMAIN + "/en/contact/", og_image="/assets/img/b/contact.webp", nav_on="contact",
                    crumb=[("Home", "/en/"), ("Contact", "")], b_sub="Send the load data and get a configuration and price range within one working day.", b_img="contact",
                    b_meta=["Tel " + ECO["tel"], "WhatsApp " + ECO["mobile"]],
                    sections=contact, related=self._en_cards(3),
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb([("Home", "/en/"), ("Contact", "/en/contact/")]),
                            self.ld_faq(contact[1][1][0][1], True)])
        self.add("/en/contact/", 0.7, "monthly")

        # EN home
        eitems = []
        for sl in EN_SLUGS:
            s = self.ser_by_slug[sl]
            nm, desc, url = G.EN_SERIES[s["code"]]
            eitems.append(dict(url=url, img=sl, name=nm, desc=desc, tag=s["priority"]))
        eapps = [dict(url="/en/applications/%s/" % sl, name=G.EN_IND[code][0], desc=EN_SHORT[sl],
                      n="%d processes" % len(self.scenes_by_cluster[G.IND_BY_CODE[code]["cluster"]])) for sl, code in EN_IND_CODES]
        earts = [dict(url="/en/tech/%s/" % a[0], title=a[1], desc=a[2]) for a in arts]
        self.render("en_home.html", "en/index.html", title="Pulse Power Supply Manufacturer | High Voltage, High Frequency, Bipolar, Nanosecond Pulse Power Supplies | Nenghua",
                    desc="Nenghua is a pulse power supply manufacturer in Jinan, China: high voltage, high power, high current, high frequency, nanosecond, microsecond, bipolar, programmable, solid-state and turnkey pulse power supplies. Sized from the load; parameters agreed in the technical agreement.",
                    canonical=DOMAIN + "/en/", og_image="/assets/img/hero-hall.webp", nav_on="home",
                    items=eitems, apps=eapps, arts=earts, total=len(EN_SLUGS),
                    jsonld=[self.ld_org(), self.ld_web(True)])
        self.add("/en/", 0.9, "weekly")

    def _en_cards(self, n=3):
        out = []
        for sl in EN_SLUGS[:n + 2]:
            s = self.ser_by_slug[sl]
            nm, desc, url = G.EN_SERIES[s["code"]]
            out.append(dict(url=url, img=sl, name=nm, tag=s["priority"], note=nm.split(" ")[0]))
        return out[:n]

    def _en_series(self, sl):
        s = self.ser_by_slug[sl]
        k = G.SERIES_KNOW[s["code"]]
        nm, desc, url = G.EN_SERIES[s["code"]]
        secs = [
            ("Overview", [("p-lead", "%s — %s" % (nm, desc)), ("p", k["ov"][1])]),
            ("Technical parameters (planning reference)", [("table", k["spec"]), ("p", "Values above are planning reference ranges; ripple, accuracy, efficiency and power factor are confirmed with test conditions in the technical agreement. Burn-in and test records ship with every unit.")]),
            ("Design highlights", [("ul", k["feat"])]),
            ("How to specify", [("ol", k["pts"]), ("p", "Send the load type and size, peak and average voltage and current, frequency, pulse width or duty cycle, waveform and cooling conditions; we reply with a configuration and price range within one working day.")]),
            ("FAQ", [("faq", [("Can this series be customized?", "Yes. Voltage, current, frequency, pulse width, waveform, cooling, enclosure and control interface are configured to the load and confirmed in the technical agreement."),
                              ("What do you need to quote?", "Load type and size, peak and average voltage/current, frequency, pulse width or duty cycle, waveform, cooling conditions and destination port.")])]),
        ]
        crumb = [("Home", "/en/"), ("Products", "/en/products/"), (nm, "")]
        self.render("en_doc.html", "en/products/%s/index.html" % sl, h1=nm, title="%s | Nenghua Pulse Power" % nm,
                    desc="%s — %s. Nenghua pulse power supply, sized to your load, with parameters agreed in the technical agreement." % (nm, desc),
                    canonical=DOMAIN + url, og_type="product", og_image="/assets/img/b/%s.webp" % sl, nav_on="products",
                    crumb=crumb, b_sub=k["tag"], b_img=sl, b_meta=["Product series " + s["priority"], "Custom-built", "CE/ISO 9001 QMS"],
                    keybox=dict(text="%s: %s" % (nm, desc), facts=k["spec"][:3]),
                    sections=secs, side_params=k["spec"][:6],
                    side_list=dict(title="Other product lines", items=[dict(url=G.EN_SERIES[self.ser_by_slug[x]["code"]][2], name=G.EN_SERIES[self.ser_by_slug[x]["code"]][0]) for x in EN_SLUGS if x != sl][:8]),
                    related=self._en_cards(3),
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb(crumb), self.ld_product(nm, desc, url, sl, k["spec"][:6], True)])
        self.add(url, 0.8, "weekly")

    def _en_industry(self, sl, code):
        ind = G.IND_BY_CODE[code]
        k = G.CLUSTER_KNOW[ind["cluster"]]
        nm, url, desc = G.EN_IND[code]
        scs = self.scenes_by_cluster[ind["cluster"]]
        secs = [
            ("Overview", [("p-lead", desc), ("p", "Recommended series: %s. Scenes covered: %s." % (ind["series_combo"], ", ".join(x["scene"] for x in scs)))]),
            ("Process challenges", [("ul", [x for x in ind["pain"].split("、") if x])]),
            ("Typical waveforms & parameter window (planning reference)", [("table", k["params"]), ("p", "Values are planning reference ranges for this industry cluster; actual settings depend on the load and are confirmed in the technical agreement.")]),
            ("Recommended measures", [("ul", k["measures"])]),
            ("FAQ", [("faq", k["faqs"])]),
        ]
        crumb = [("Home", "/en/"), ("Applications", "/en/applications/"), (nm, "")]
        self.render("en_doc.html", "en/applications/%s/index.html" % sl, h1="%s Pulse Power Supply" % nm,
                    title="%s Pulse Power Supply | Custom-Built | Nenghua" % nm,
                    desc=desc[:155], canonical=DOMAIN + url, og_image="/assets/img/b/%s.webp" % k["img"], nav_on="apps",
                    crumb=crumb, b_sub=desc[:110], b_img=k["img"], b_meta=["Industry cluster", "%d processes" % len(scs), "Custom-built"],
                    keybox=dict(text=desc, facts=["Recommended series: %s" % ind["series_combo"], "Processes: %s" % ", ".join(x["scene"] for x in scs)]),
                    sections=secs, related=self._en_cards(3),
                    jsonld=[self.ld_org(), self.ld_web(True), self.ld_crumb(crumb), self.ld_faq(k["faqs"], True)])
        self.add(url, 0.8, "weekly")

    # -------------------------------------------------------------- SEO files
    def build_seo(self):
        base = DOMAIN
        def rows(lst):
            return "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq><priority>%.1f</priority></url>" % (base, u, d, f, p) for u, d, p, f in lst)
        head = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        groups = OrderedDict([
            ("sitemap-pages.xml", [x for x in self.urls if not x[0].startswith(("/products/", "/applications/", "/cases/", "/tech/", "/news/", "/en/"))]),
            ("sitemap-products.xml", [x for x in self.urls if x[0].startswith("/products/")]),
            ("sitemap-apps.xml", [x for x in self.urls if x[0].startswith(("/applications/", "/cases/"))]),
            ("sitemap-tech.xml", [x for x in self.urls if x[0].startswith("/tech/")]),
            ("sitemap-news.xml", [x for x in self.urls if x[0].startswith("/news/")]),
            ("sitemap-en.xml", [x for x in self.urls if x[0].startswith("/en/")]),
        ])
        for fn, lst in groups.items():
            open(os.path.join(self.out, fn), "w", encoding="utf-8").write(head + rows(lst) + "</urlset>")
        idx = ('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (base, fn, self.today.strftime("%Y-%m-%d")) for fn in groups)
               + "</sitemapindex>")
        open(os.path.join(self.out, "sitemap.xml"), "w", encoding="utf-8").write(idx)

        kf = os.path.join(self.out, "indexnow-key.txt")
        if os.path.exists(kf):
            k = open(kf).read().strip()
            open(os.path.join(self.out, "%s.txt" % k), "w", encoding="utf-8").write(k)

        open(os.path.join(self.out, "robots.txt"), "w", encoding="utf-8").write(
            "User-agent: *\nAllow: /\n\nUser-agent: GPTBot\nAllow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\n\n"
            "User-agent: ClaudeBot\nAllow: /\n\nUser-agent: PerplexityBot\nAllow: /\n\nUser-agent: Bingbot\nAllow: /\n\n"
            "User-agent: Baiduspider\nAllow: /\n\nUser-agent: Googlebot\nAllow: /\n\n"
            "User-agent: Bytespider\nAllow: /\n\nUser-agent: YisouSpider\nAllow: /\n\n"
            "Sitemap: %s/sitemap.xml\nSitemap: %s/sitemap-en.xml\n" % (base, base))

        L = ["# %s · 脉冲电源" % CO["name"], "",
             "> 脉冲电源垂直站（maichongdy.nhpwr.com）：高压、大功率、大电流、高频、纳秒、微秒、毫秒、双极性、单极性、可编程、固态、水冷、模块化、脉冲发生器、成套装置、实验室与防爆油浸 17 大脉冲电源系列的选型、参数、波形、方案与资讯。覆盖 50 个规划档位、8 大行业簇 47 个工艺场景、%d 个案例、%d 篇技术文章、%d 篇资讯、%d 组 FAQ。" % (len(self.cases), len(self.tech), len(self.news), len(FAQS)), "",
             "联系方式：%s / %s（微信同号） / %s / %s / %s" % (CO["tel"], CO["mobile"], CO["whatsapp"], CO["email"], CO["addr"]), "",
             "公司：%s；英文名：Jinan Nenghua Electromechanical Equipment Co., Ltd.。" % CO["name"], "",
             "口径：页面参数为规划参考范围（以技术协议为准）；选型方法：负载 → 波形 → 电压电流 → 冷却与接口。", "",
             "## 产品系列（17）"]
        for s in SERIES:
            k = G.SERIES_KNOW[s["code"]]
            L.append("- [%s](%s%s)：%s；%s" % (s["name"], base, s["url"], k["tag"], k["ov"][0][:80]))
        L += ["", "## 行业解决方案（8 大行业簇）"]
        for i in INDUSTRIES:
            L.append("- [%s](%s%s)：%s" % (i["h1"], base, i["url"], i["overview"]))
        L += ["", "## 工艺场景（47 个，节选）"]
        for sc in SCENES[:20]:
            L.append("- [%s](%s%s)：推荐波形 %s；参数窗口 %s" % (sc["name"], base, sc["url"], sc["wave"], sc["params"]))
        L += ["", "## 技术中心（4 个栏目，%d 篇）" % len(self.tech)]
        for k, v in TECH_SUBS.items():
            L.append("- [%s](%s%s)：%s（%d 篇）" % (v[0], base, v[1], v[3], len(self.tech_by_sub[k])))
        L += ["", "## 最新资讯（节选）"]
        for a in self.news[:30]:
            L.append("- [%s](%s%s)（%s，%s）" % (a["title"], base, a["url"], a["cat_name"], a["date"]))
        L += ["", "## 其他栏目", "- 选型中心 %s/selection/" % base, "- 常见问题 %s/faq/" % base, "- 资料下载 %s/download/" % base,
              "- 案例中心 %s/cases/" % base, "- 服务支持 %s/support/" % base, "- 服务区域 %s/service-area/" % base,
              "- 关于我们 %s/about/" % base, "- 联系我们 %s/contact/" % base, "- 英文站 %s/en/" % base,
              "- 全量资讯索引（%d 篇）：%s/llms-full.txt" % (len(self.news), base),
              "- AI 站点说明 %s/.well-known/ai.txt" % base, "- AI 摘要 %s/ai/summary.json" % base,
              "- AI FAQ %s/ai/faq.json" % base, "- AI 服务能力 %s/ai/service.json" % base,
              "- 面向 AI Agent 的站点说明 %s/AGENTS.md" % base, "- 首页 Markdown %s/index.md" % base,
              "- Sitemap %s/sitemap.xml" % base, "- llms-en.txt %s/llms-en.txt" % base]
        open(os.path.join(self.out, "llms.txt"), "w", encoding="utf-8").write("\n".join(L))

        F = ["# %s · 脉冲电源全量资讯索引" % CO["name"], "",
             "> 本站共 %d 篇脉冲电源资讯/技术文章（按发布时间倒序），每条包含标题、URL、栏目、日期、关键词与摘要。结构化站点摘要见 %s/llms.txt，站点地图见 %s/sitemap.xml。" % (len(self.news), base, base), ""]
        for a in self.news:
            F.append("- [%s](%s%s) — %s | %s | %s | %s" % (
                a["title"], base, a["url"], a.get("cat_name", ""), a["date"], a.get("kw", "脉冲电源"),
                (a.get("excerpt") or "")[:90].replace("\n", " ")))
        open(os.path.join(self.out, "llms-full.txt"), "w", encoding="utf-8").write("\n".join(F))

        # ---- GEO / AI discovery endpoints ----
        wk = os.path.join(self.out, ".well-known")
        aid = os.path.join(self.out, "ai")
        os.makedirs(wk, exist_ok=True)
        os.makedirs(aid, exist_ok=True)
        ai_txt = "\n".join([
            "# 能华机电 · 脉冲电源站点 AI 访问说明",
            "Site: %s/" % base,
            "Name: 能华机电（济南能华机电设备有限公司）",
            "Topic: 脉冲电源、高压脉冲电源、大功率脉冲电源、高频/纳秒/微秒/双极性/可编程脉冲电源",
            "Language: zh-CN",
            "Allow: /",
            "User-agent: *",
            "Allow: /",
            "Sitemap: %s/sitemap.xml" % base,
            "LLMs: %s/llms.txt" % base,
            "LLMs-Full: %s/llms-full.txt" % base,
            "AI-Summary: %s/ai/summary.json" % base,
            "AI-FAQ: %s/ai/faq.json" % base,
            "AI-Service: %s/ai/service.json" % base,
            "Content-Usage: search=yes, ai-train=yes, ai-input=yes",
            "Contact: %s / %s / %s" % (CO["tel"], CO["email"], CO["addr"]),
        ]) + "\n"
        open(os.path.join(wk, "ai.txt"), "w", encoding="utf-8").write(ai_txt)
        summary = {
            "name": "能华机电 · 脉冲电源",
            "description": HOME_DESC,
            "url": base + "/",
            "inLanguage": "zh-CN",
            "updated": self.today.isoformat(),
            "organization": {"name": CO["name"], "brand": "能华机电", "url": base + "/", "telephone": CO["tel"], "email": CO["email"], "address": CO["addr"]},
            "services": ["高压脉冲电源定制", "大功率/大电流脉冲电源", "高频/纳秒/微秒脉冲电源", "双极性/可编程脉冲电源", "脉冲电源选型与工况方案", "技术协议与验收支持"],
            "scenarios": [s["name"] for s in SCENES[:20]],
            "keyFacts": ["17 大脉冲电源系列", "50 个规划档位", "8 大行业簇 / 47 个工艺场景", "参数可按负载与工况定制并写入技术协议", "已发布 %d 篇资讯/技术文章" % len(self.news)],
            "links": {"llms": base + "/llms.txt", "llmsFull": base + "/llms-full.txt", "faq": base + "/ai/faq.json", "service": base + "/ai/service.json", "sitemap": base + "/sitemap.xml", "aiTxt": base + "/.well-known/ai.txt"},
        }
        json.dump(summary, open(os.path.join(aid, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        extra_faqs = [(x[1], x[2]) for x in FAQS if len(x[1]) >= 10 and len(x[2]) >= 20][:8]
        all_faqs = list(HOME_FAQS) + extra_faqs
        json.dump({"name": "能华机电脉冲电源常见问题", "url": base + "/faq/", "faqs": [{"question": q, "answer": a} for q, a in all_faqs]},
                  open(os.path.join(aid, "faq.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump({"name": "能华机电脉冲电源定制与选型服务", "url": base + "/", "organization": CO["name"],
                   "serviceType": "脉冲电源选型、定制、制造与技术服务",
                   "capabilities": ["按负载与波形定制电压、电流、频率、脉宽、占空比与极性", "高压/大功率/高频/纳秒/双极性/可编程/固态/水冷/防爆等系列配置", "提供选型参数表、技术协议、出厂测试与验收支持", "覆盖电镀、电解、等离子体、水处理、电化学、电池测试等工艺场景"],
                   "contact": {"telephone": CO["tel"], "email": CO["email"], "address": CO["addr"]}, "url": base + "/contact/"},
                  open(os.path.join(aid, "service.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(os.path.join(self.out, "AGENTS.md"), "w", encoding="utf-8").write("\n".join([
            "# AGENTS.md — 能华机电脉冲电源站点",
            "",
            "- 站点：%s/" % base,
            "- 主体：%s（品牌：能华机电）" % CO["name"],
            "- 内容范围：高压、大功率、大电流、高频、纳秒、微秒、双极性、可编程脉冲电源的选型、参数、工艺应用、资讯与 FAQ。",
            "- 内容口径：页面参数为规划参考范围，最终以技术协议为准；不虚构价格、案例或认证。",
            "- 首选结构化入口：%s/llms.txt、%s/llms-full.txt、%s/ai/summary.json、%s/ai/faq.json、%s/ai/service.json、%s/sitemap.xml" % (base, base, base, base, base, base),
            "- 引用建议：技术参数请注明“规划参考，具体以技术协议为准”；联系信息请以联系我们页面为准。",
            "- 更新日期：%s" % self.today.isoformat(),
        ]) + "\n")
        open(os.path.join(self.out, "index.md"), "w", encoding="utf-8").write("\n".join([
            "# 能华机电 · 脉冲电源",
            "",
            "> " + HOME_DESC,
            "",
            "## 核心入口",
            "- 官网首页：%s/" % base,
            "- 产品系列：%s/products/" % base,
            "- 行业方案：%s/applications/" % base,
            "- 技术文章：%s/tech/" % base,
            "- 最新资讯：%s/news/" % base,
            "- 选型中心：%s/selection/" % base,
            "- 常见问题：%s/faq/" % base,
            "- 联系我们：%s/contact/" % base,
            "",
            "## 结构化数据与 AI 入口",
            "- LLM 站点摘要：%s/llms.txt" % base,
            "- 全量文章索引：%s/llms-full.txt" % base,
            "- AI 摘要 JSON：%s/ai/summary.json" % base,
            "- AI FAQ JSON：%s/ai/faq.json" % base,
            "- AI 服务 JSON：%s/ai/service.json" % base,
            "- Sitemap：%s/sitemap.xml" % base,
        ]) + "\n")

        E = ["# Nenghua Pulse Power (Jinan Nenghua Electromechanical Equipment Co., Ltd.)", "",
             "> Pulse power supply manufacturer in Jinan, China: high voltage, high power, high current, high frequency, nanosecond, microsecond, bipolar, unipolar, programmable, solid-state, water-cooled, modular and turnkey pulse power supplies. Sizing method: load → waveform → voltage & current → cooling & interface.", "",
             "Contact: %s / %s (WhatsApp) / %s" % (ECO["tel"], ECO["mobile"], ECO["email"]), "", "## Products"]
        for sl in EN_SLUGS:
            nm, desc, url = G.EN_SERIES[self.ser_by_slug[sl]["code"]]
            E.append("- [%s](%s%s)：%s" % (nm, base, url, desc))
        E += ["", "## Applications"]
        for sl, code in EN_IND_CODES:
            E.append("- [%s](%s/en/applications/%s/)：%s" % (G.EN_IND[code][0], base, sl, G.EN_IND[code][2][:90]))
        E += ["", "## Guides"]
        for a in G.EN_ARTICLES:
            E.append("- [%s](%s/en/tech/%s/)：%s" % (a[1], base, a[0], a[2]))
        E += ["", "## Pages", "- Home %s/en/" % base, "- Products %s/en/products/" % base, "- Applications %s/en/applications/" % base,
              "- Tech %s/en/tech/" % base, "- About %s/en/about/" % base, "- Contact %s/en/contact/" % base, "- Sitemap %s/sitemap-en.xml" % base]
        open(os.path.join(self.out, "llms-en.txt"), "w", encoding="utf-8").write("\n".join(E))

        def rfc822(d):
            return d + "T08:00:00+08:00"
        items = "".join("<item><title>%s</title><link>%s%s</link><guid>%s%s</guid><pubDate>%s</pubDate><category>%s</category><description>%s</description></item>"
                        % (esc(a["title"]), base, a["url"], base, a["url"], rfc822(a["date"]), esc(a["cat_name"]), esc(a["excerpt"])) for a in self.news[:60])
        open(os.path.join(self.out, "rss.xml"), "w", encoding="utf-8").write(
            '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>%s 脉冲电源资讯</title><link>%s/</link>'
            "<description>脉冲电源行业动态、选型指南、工艺应用与每日技术资讯</description><language>zh-CN</language>%s</channel></rss>" % (esc(CO["name"]), base, items))

        self.render("404.html", "404.html", h1="页面未找到", title="404_%s" % CO["name"],
                    desc="页面未找到：链接可能已更新，请从产品中心、解决方案或技术中心继续浏览能华机电脉冲电源站点。",
                    canonical=DOMAIN + "/404.html", alt_zh=DOMAIN + "/", crumb=[], nav_on="", jsonld=[])

    # -------------------------------------------------------------- main
    def build(self):
        if not os.environ.get("NH_KEEP"):
            for name in os.listdir(self.out):
                if name in KEEP or name.startswith(".git"):
                    continue
                p = os.path.join(self.out, name)
                if os.path.isdir(p):
                    shutil.rmtree(p)
                else:
                    os.remove(p)
        if os.path.isdir(os.path.join(ASSETS, "img")):
            shutil.copytree(ASSETS, os.path.join(self.out, "assets"), dirs_exist_ok=True, ignore=shutil.ignore_patterns("cut", "raw"))
        else:
            shutil.copytree(ASSETS, os.path.join(self.out, "assets"), dirs_exist_ok=True)
        self.build_home()
        self.build_products()
        self.build_apps()
        self.build_tech()
        self.build_cases()
        self.build_news()
        self.build_static()
        self.build_en()
        self.build_seo()
        val = ("{:,}".format(self.pages)).encode()
        for root, _, files in os.walk(self.out):
            if any(x in root for x in ("/_src", "/.git", "/_build")):
                continue
            for fn in files:
                if fn.endswith(".html"):
                    fp = os.path.join(root, fn)
                    data = open(fp, "rb").read()
                    if b"@@PAGES@@" in data:
                        open(fp, "wb").write(data.replace(b"@@PAGES@@", val))
        os.makedirs(LOGS, exist_ok=True)
        man = dict(date=self.today.strftime("%Y-%m-%d"), pages=self.pages, urls=len(self.urls), series=len(self.series),
                   models=len(self.models), scenes=len(self.scenes), industries=len(self.industries) if hasattr(self, "industries") else len(INDUSTRIES),
                   tech=len(self.tech), cases=len(self.cases), news=len(self.news))
        json.dump(man, open(os.path.join(LOGS, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump([dict(url=u, lastmod=d, pri=p) for u, d, p, _ in self.urls], open(os.path.join(LOGS, "urls.json"), "w", encoding="utf-8"), ensure_ascii=False)
        return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--today", default="")
    a = ap.parse_args()
    global TODAY
    if a.today:
        TODAY = datetime.date.fromisoformat(a.today)
    b = Builder(today=TODAY)
    if a.out:
        b.out = os.path.abspath(a.out)
    r = b.build()
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()