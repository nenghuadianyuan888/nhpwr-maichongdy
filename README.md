# 脉冲电源垂直站 · maichongdy.nhpwr.com

济南能华机电设备有限公司脉冲电源产品站（静态站，GitHub Pages 托管）：中文根目录 + `/en` 英文站。
站点按《脉冲电源网站内容规划表》落地，共 **303 个页面**（中文 + 英文），每天自动新增 10 篇脉冲电源技术资讯并推送搜索引擎。

## 站点结构

| 栏目 | 路径 | 数量 | 说明 |
|---|---|---|---|
| 首页 | `/` | 1 | hero + 信任条 + 产品/行业/技术/案例/资讯/CTA |
| 产品中心 | `/products/` | 1 + 17 系列 + 50 型号 | 5 组：电压与能量 / 频率与脉宽 / 极性与控制 / 结构与冷却 / 成套系统 |
| 解决方案 | `/applications/` | 1 + 8 行业簇 + 47 场景 | 每场景给出推荐波形、参数窗口、推荐系列、痛点与对策 |
| 技术中心 | `/tech/` + 4 子栏目 | 1 + 4 + 101 文章 | 基础原理 / 参数与选型 / 工艺应用 / 故障维护与标准 |
| 案例中心 | `/cases/` | 1 + 24 案例 | 工况难点 → 方案配置 → 预期效果 → 可复用经验 |
| 新闻资讯 | `/news/` | 列表（分页）+ 每日 10 篇 | 行业资讯 / 选型指南 / 工艺应用 / 参数解读 / 运维问答 / 基础原理 |
| 选型中心 | `/selection/` | 1 | 峰值/平均电流换算、功率估算在线计算器 + 按工况选系列对照表 |
| 服务 | `/support/` `/service-area/` `/faq/` `/download/` | 4 | 服务支持、93 个服务区域、40 组 FAQ、12 项资料 |
| 关于 / 联系 | `/about/` `/contact/` | 2 | 公司介绍、询价表单（mailto）+ 微信二维码 |
| 英文站 | `/en/` | 28 | 首页、产品中心 + 11 英文系列页、应用总览 + 6 英文行业页、技术中心 + 5 篇指南、About、Contact |

每个页面都包含：banner（深蓝工业风 + 实拍产品抠图，机柜带「能华机电」铭牌）、JSON-LD 结构化数据（Organization / WebSite / BreadcrumbList / Product / FAQPage / TechArticle / NewsArticle / Article / ContactPage）、AI 摘要 keybox、右侧选型报价 aside、右下角客服飘窗（电话 / 手机·微信 / WhatsApp / 邮箱 + 微信二维码）、页脚 **AI / GEO / SEO 数据索引**（已索引页面、Sitemap、结构化数据类型、IndexNow、llms.txt、内容更新时间、产品/技术/资讯数、RSS、FAQ）。

## 目录

```
maichongdy-site/
├── index.html ... (生成的静态站，GitHub Pages 从这里发布)
├── sitemap.xml + sitemap-*.xml (6 个子 sitemap)  robots.txt  rss.xml
├── llms.txt  llms-en.txt  <indexnow-key>.txt  indexnow-key.txt
├── CNAME  .nojekyll  README.md
├── .github/workflows/daily.yml      每日 10 篇自动发布 + 重建 + IndexNow + 外链队列（GitHub Actions）
└── _src/                            生成器（不参与发布，但随仓库跟踪）
    ├── build.py                     静态生成器（303 页）
    ├── gen.py                       内容合成器（系列/型号/行业/场景/文章/案例）
    ├── know.py                      17 系列 + 8 行业簇知识库（en/tag/spec/ov/feat/pts/faqs/scenes）
    ├── plan/data_pages.py           规划表：17 系列、8 行业簇、47 场景、英文口径
    ├── plan/data_tech.py            规划表：101 技术文章、24 案例、12 资料、40 FAQ、22 英文页、50 型号
    ├── daily.py                     每日 10 篇资讯生成器（幂等，写入 data/daily.json，全站 title/desc 去重）
    ├── indexnow.py                  IndexNow 推送（api.indexnow.org）
    ├── backlinks.py                 免登录目录站外链队列发布器（每日 1 站，状态落盘防重）
    ├── check.py                     自检：死链/图片/alt/title/description/canonical/H1/schema/sitemap
    ├── publish.py                   本地 git 提交推送
    ├── templates/                   Jinja2 模板（base/home/doc/products/apps/list/faq/404/en_*/_calc/_contact）
    ├── assets/                      style.css、logo.svg、img/{p,b,hero-hall,hall-line,wechat-qr}
    └── data/                        daily.json（日更台账）、regions.json（93 地区）
```

## 本地构建

```bash
cd maichongdy-site
pip install jinja2
python3 _src/daily.py --count 10      # 为今天补 10 篇（同日期幂等）
python3 _src/build.py                 # 生成站点到仓库根目录
python3 _src/check.py                 # 自检，0 error 0 warning 才算通过
python3 -m http.server 8899           # 本地预览 http://127.0.0.1:8899/
python3 _src/publish.py -m "说明"      # git add / commit / push
```

> 图片管线在 `_src/matte.py`（原图抠透明底 → `assets/img/cut/`）与 `_src/gen_assets.py`（合成产品卡 `p/`、banner `b/`、首页 hero 与铭牌）。发布用图全部来自公司实拍图，不用 AI 生成产品图；原图 `_src/raw/` 不入库。

## 部署（GitHub Pages）

1. 仓库：`nenghuadianyuan888/nhpwr-maichongdy`（分支 `main`，Pages 发布 `main` / 根目录）。
2. 仓库根目录已有 `CNAME`（`maichongdy.nhpwr.com`）与 `.nojekyll`。
3. 西部数码 DNS：新增 `maichongdy` 的 CNAME 记录 → `nenghuadianyuan888.github.io`。
4. GitHub → Settings → Pages：Source = Deploy from a branch，Branch = `main` / `(root)`，Custom domain = `maichongdy.nhpwr.com`，勾选 Enforce HTTPS。
5. 首次推送后等待 Pages 构建，验证 `https://maichongdy.nhpwr.com/` 与 `/sitemap.xml`、`/<indexnow-key>.txt` 可访问。

## 每日自动更新（`.github/workflows/daily.yml`）

每天 UTC 23:10（北京时间 07:10）+ 手动 `workflow_dispatch`：
`daily.py`（生成当天 10 篇，写入 `_src/data/daily.json`）→ `build.py`（重建 303+ 页）→ `check.py`（自检）→ `indexnow.py --only-new`（只推当天新增 URL）→ commit & push（触发 GitHub Pages 重建）。

## 搜索引擎与 AI 平台提交

- **IndexNow**：`indexnow.py` 自动推送（Bing / Yandex / Seznam / Naver 共享）；key 文件为仓库根目录 `<key>.txt`。
- **Google Search Console**：`sc-domain:nhpwr.com` 资源 → Sitemaps 提交 `https://maichongdy.nhpwr.com/sitemap.xml`（需账号登录，在本地浏览器操作）。
- **Bing Webmaster**：已验证 `nhpwr.com`，提交同一 sitemap；IndexNow 已覆盖新 URL。
- **国内**：百度搜索资源平台（已验证域）、头条/360/神马等按需提交 sitemap。
- **AI 平台**：`robots.txt` 明确允许 GPTBot、OAI-SearchBot、ClaudeBot、PerplexityBot、Googlebot、Bingbot、Baiduspider、Bytespider、YisouSpider；`llms.txt` / `llms-en.txt` 提供结构化站点摘要。

## 外链自动发布（`_src/backlinks.py`）

只做已认可的 5 个免登录目录站，按队列每天提交 1 个：TerraLink → MeWebLink → ChipJourney → Zearches → DevElif。每个目录站只提交一次，状态记录在 `_src/logs/backlinks_state.json`，全部跑完后空跑不重复提交。

- 手动试跑：`python3 _src/backlinks.py --dry-run --limit 0`（仅校验文案/队列）
- 手动提交指定站：`python3 _src/backlinks.py --site terralink`
- 说明：Zearches 提交后需邮箱验证码并选档期才会发布（脚本记为 `awaiting_email`）；DevElif 可能拒收二级域名。

## 口径声明

页面中的电压/电流/频率/脉宽/效率等为**规划参考范围**，以订货技术协议与出厂试验记录为准；型号编码（如 NH-HV-10）为规划占位，发布前由技术部按现行命名规则核定；案例数据标注为规划选题，需以真实项目脱敏记录替换。页面对外不编造价格与搜索量，不适用极限词。