# -*- coding: utf-8 -*-
"""批量生成脉冲电源文章：读取 titles_10000.txt，为每条标题生成一篇结构化文章。

用法：
  python3 _src/bulk_articles.py --date 2026-12-27
  python3 _src/bulk_articles.py --titles _src/data/titles_10000.txt --out _src/data/bulk.json --limit 100 --start 1

产物 _src/data/bulk.json 由 build.py 自动并入资讯列表（与 daily.json 并列，不改动每日 10 篇机制）。
"""
import argparse
import datetime
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

# 产品词：优先匹配更长的修饰词，避免只识别出泛化的“脉冲电源”
PRODUCT_MODS = [
    "高压", "大功率", "大电流", "高频", "纳秒", "微秒", "毫秒", "双极性", "单极性",
    "可编程", "固态", "水冷", "风冷", "模块化", "防爆油浸", "防爆", "实验室", "方波",
    "换向", "数控", "高精度", "恒压", "恒流", "智能", "窄脉冲", "脉冲",
]
PRODUCTS = [p + "脉冲电源" for p in PRODUCT_MODS if p != "脉冲"] + ["脉冲发生器", "脉冲电源"]

SCENES = [
    "有机废水降解", "工业废水处理", "电化学合成", "电化学加工", "电火花加工", "电解水制氢",
    "水消毒", "臭氧制备", "真空镀膜", "电池测试", "电沉积", "五金电镀", "精密电镀", "表面处理",
    "医疗器械", "电渗析", "等离子刻蚀", "等离子清洗", "等离子喷涂", "等离子体", "脉冲磁场",
    "电磁发射", "微弧氧化", "硬质阳极氧化", "阳极氧化", "电解抛光", "电镀", "电絮凝",
    "磁控溅射", "离子镀", "激光泵浦", "激光打标", "激光清洗", "激光焊接", "加速器", "电子束",
    "离子注入", "半导体", "静电喷涂", "静电纺丝", "静电分选", "静电植绒", "OLED",
    "脱硫脱硝", "污泥处理", "空气净化", "油烟净化", "静电除尘", "电池化成", "锂电池测试",
    "超级电容", "光伏电池", "脉冲充磁", "电磁成形", "金属表面强化", "材料表面改性",
    "碳纤维", "石墨烯", "臭氧发生", "水处理", "消毒", "焊接", "清洗",
]

CAT_RULES = [
    ("运维问答", ["故障", "维修", "保养", "维护", "常见问题", "排查", "安全操作", "操作培训", "调试", "验收", "交期", "售后"]),
    ("基础原理", ["工作原理", "是什么", "区别", "拓扑", "组成", "波形分类", "基础"]),
    ("参数解读", ["参数", "计算", "频率选择", "脉冲宽度", "波形", "时序", "脉冲串", "控制", "恒流", "恒压",
                  "冷却方式", "散热", "绝缘", "电磁兼容", "输出电缆", "保护功能", "并联扩容", "容量", "能效"]),
    ("选型指南", ["选型", "品牌", "价格", "报价", "成本", "投资回报", "询价", "国产替代", "进口对比", "厂家",
                  "配置清单", "定制方案", "方案模板", "技术方案", "系统集成", "性价比"]),
    ("工艺应用", ["应用", "工艺", "工程实践", "案例", "赋能", "实验方法", "数据采集", "性能对比", "工艺优化",
                  "节能改造", "工艺参数窗口", "配置方案", "设置"]),
]

OPENERS = [
    "围绕“{title}”，需要先把工艺目标翻译成电源参数，再谈机型与配置。",
    "在{scene}项目中，“{title}”往往不是单一设备问题，而是负载、波形与现场接口的系统匹配问题。",
    "“{title}”是近期咨询中出现频率较高的问题，下面按工况、参数、实施与验收四个层面展开。",
    "针对{scene}的现场条件，{product}的选型不能只看铭牌功率，还要同时校核峰值、占空比与冷却。",
    "如果正在推进{scene}产线或实验平台改造，“{title}”可以从负载特性与能量时间分配两个维度切入。",
    "从工程落地角度看，{product}在{scene}中的表现取决于波形质量、保护阈值与接口匹配。",
    "“{title}”涉及的参数较多，本文给出可直接用于技术交流的规划口径和配置清单。",
    "面向{scene}应用，{product}需要回答三个问题：输出什么波形、峰值与平均电流如何匹配、如何散热与保护。",
]

LEAD_SECOND = [
    "本文结合{scene}常见负载，给出{product}的规划参数窗口，并围绕{focus}说明实施步骤与验收建议。参数为规划参考，具体项目按负载与工况由技术部复核。",
    "下面从{scene}的工艺诉求出发，梳理{product}的选型边界，并围绕{focus}给出配置与调试要点。",
    "内容分为工况需求、参数窗口、实施要点和验收运维四部分，重点说明{focus}在{scene}中的落地方法。",
    "本文用一张参数表把{product}的电压、电流、频率、脉宽与冷却方式讲清，并补充{focus}的现场注意事项。",
]

STEPS = [
    "先确认负载性质与等效参数：阻性、容性、感性或电弧/等离子体负载对输出回路、保护与线缆的要求不同；记录负载尺寸、工作制与现场环境温度。",
    "再确定波形与时间参数：按工艺目标选择单极性、双极性换向或多段脉冲串，明确频率、脉宽与占空比范围，并保留连续可调余量。",
    "然后核算峰值与平均电流：按“平均电流 = 峰值电流 × 占空比”联动校核，峰值用于器件、母排与线缆，平均值用于发热与电源容量。",
    "最后确认冷却、保护与控制接口：按平均功率与安装环境选风冷或水冷，列出过流、过压、打火、过热、缺相与冷却联锁要求，并约定通讯协议。",
]

CHECKS = [
    "验收时建议把波形、频率、脉宽/占空比、峰值与平均电流、冷却条件、保护动作和测量方法写入技术协议，并约定测试点与探头带宽。",
    "上线后按批次记录关键参数、报警记录与工艺结果，用数据判断是电源参数、负载变化还是现场干扰引起的波动。",
    "日常维护重点关注进风口/滤网、输出端子紧固、冷却水水温流量水质以及接地与屏蔽，不要短接温度或流量联锁。",
    "涉及产线接入时先做单机空载与假负载测试，再带实际负载小批量验证，确认保护阈值与恢复策略不会影响上下游设备。",
]

RISKS = [
    "常见误区是只看平均功率而忽略峰值电流：低占空比时峰值可能是平均值的数倍，器件与线缆必须按峰值校核。",
    "另一个误区是把频率、脉宽、占空比分开调：三者满足“占空比 = 频率 × 脉宽”，调整时需同步核算温升与单脉冲能量。",
    "现场故障不一定来自电源本体：输出线过长、接地不良、负载打火或通讯参数不匹配都可能表现为报警或波形异常。",
    "不要盲目调高保护阈值或旁路联锁；应先记录报警代码与工况，再按空载、假负载、实际负载的顺序逐段排查。",
]


def pick_scene(title):
    # 最长匹配优先（例如“有机废水降解”优先于“水处理”）
    for s in sorted(SCENES, key=len, reverse=True):
        if s in title:
            return s
    m = re.search(r"(?:用|在|于)([\u4e00-\u9fffA-Za-z0-9]{1,8})(?:中|的|工艺|应用|场景)", title)
    return m.group(1) if m else "工业现场"


def pick_product(title):
    for p in sorted(PRODUCTS, key=len, reverse=True):
        if p in title:
            return p
    m = re.search(r"([\u4e00-\u9fffA-Za-z0-9]{1,8}脉冲电源)", title)
    return m.group(1) if m else "脉冲电源"


def pick_focus(title):
    # 取冒号/竖线/问号后的焦点词，没有则取标题中除去产品与场景的核心片段
    for sep in ("：", "｜", ":"):
        if sep in title:
            part = title.split(sep, 1)[1].strip()
            if part:
                return part[:24]
    if "？" in title:
        return title.split("？", 1)[1].strip()[:24] or title.split("？", 1)[0][:18]
    return title[:24]


def pick_cat(title):
    for cat, words in CAT_RULES:
        if any(w in title for w in words):
            return cat
    return "行业资讯"


def hnum(s, mod=10000):
    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16) % mod


def specs(product, h):
    """按产品词给出规划参考参数（非承诺值，文章内均注明以技术协议为准）。"""
    is_hv = any(k in product for k in ("高压", "纳秒", "微秒", "防爆"))
    is_ms = "毫秒" in product
    is_hf = "高频" in product or "纳秒" in product
    is_hi_i = any(k in product for k in ("大电流", "大功率"))
    if is_hv:
        voltage = "%d–%d kV" % (5 + h % 20, 30 + h % 90)
    elif "实验室" in product or "恒压" in product or "恒流" in product:
        voltage = "%d–%d V" % (24 + h % 48, 200 + h % 800)
    else:
        voltage = "%d–%d V" % (48 + h % 120, 600 + h % 1800)
    if is_hi_i:
        current = "%d–%d A" % (200 + h % 500, 1500 + h % 4000)
    elif is_hv:
        current = "%d–%d A" % (1 + h % 10, 20 + h % 180)
    else:
        current = "%d–%d A" % (10 + h % 60, 120 + h % 800)
    if is_ms:
        freq = "%d–%d Hz" % (1 + h % 20, 100 + h % 900)
        width = "%d–%d ms" % (1 + h % 5, 10 + h % 40)
    elif "纳秒" in product:
        freq = "%d–%d kHz" % (1 + h % 10, 50 + h % 150)
        width = "%d–%d ns" % (20 + h % 80, 200 + h % 300)
    elif is_hf:
        freq = "%d–%d kHz" % (10 + h % 40, 100 + h % 400)
        width = "%d–%d μs" % (2 + h % 10, 100 + h % 400)
    else:
        freq = "%d–%d kHz" % (1 + h % 10, 20 + h % 80)
        width = "%d–%d μs" % (5 + h % 20, 200 + h % 800)
    duty = "%d%%–%d%%" % (5 + h % 15, 45 + h % 40)
    power = "%d–%d kW" % (2 + h % 30, 30 + h % 280)
    cooling = "水冷（可选风冷）" if (is_hi_i or h % 3 == 0) else "风冷（大功率可选水冷）"
    wave = "双极性/换向方波" if ("双极性" in product or "换向" in product) else (
        "方波/矩形波（可编程多段）" if "可编程" in product else "方波/矩形波")
    control = "触摸屏 + RS485/Modbus" if h % 2 == 0 else "模拟量 + RS485/Modbus（可选以太网）"
    return dict(voltage=voltage, current=current, freq=freq, width=width, duty=duty,
                power=power, cooling=cooling, wave=wave, control=control)


def make_article(idx, title, date, used_slugs):
    h = hnum(title)
    product = pick_product(title)
    scene = pick_scene(title)
    focus = pick_focus(title)
    cat = pick_cat(title)
    sp = specs(product, h)
    slug = "bulk-%05d" % idx
    while slug in used_slugs:
        slug += "x"
    used_slugs.add(slug)

    opener = OPENERS[h % len(OPENERS)].format(title=title, scene=scene, product=product, focus=focus)
    second = LEAD_SECOND[(h // 7) % len(LEAD_SECOND)].format(
        title=title, scene=scene, product=product, focus=focus)
    lead = opener + second

    sec1 = [
        ["%s在%s中的工况需求" % (product, scene), [
            opener,
            "%s的工艺目标通常可以拆成三层：一是波形与极性满足%s的反应/加工/测试要求；二是峰值与平均电流在负载变化时保持稳定；三是保护与联锁能覆盖打火、过流、过热与冷却异常。围绕“%s”，建议先把这三层要求写成参数清单，再与电源厂家确认边界。" % (product, scene, title),
            "从现场条件看，%s还可能受到供电容量、环境温度、粉尘/腐蚀性气体、输出线长度与安装空间的影响。%s在方案阶段一并确认这些条件，可以减少后期改线与降额运行。" % (scene, focus),
        ]],
        ["关键参数窗口与配置参考", [
            "%s在%s场景下的规划参考如下（表中数值为通用区间，发布前须由技术部按实际负载、材料/工件与产能复核）：" % (product, scene),
            "TABLE:" + json.dumps([
                ["参数项", "规划参考", "选型说明"],
                ["输出/峰值电压", sp["voltage"], "按负载击穿电压、工艺电压与绝缘余量确定"],
                ["输出/峰值电流", sp["current"], "按峰值校核器件、母排与输出线缆；平均电流用于发热核算"],
                ["重复频率", sp["freq"], "结合%s工艺节拍与弛豫时间确定" % scene],
                ["脉宽", sp["width"], "与频率、占空比联动设置，满足“占空比 = 频率 × 脉宽”"],
                ["占空比范围", sp["duty"], "低占空比时注意峰值电流抬升与单脉冲能量"],
                ["平均功率", sp["power"], "按平均电压×平均电流估算并预留 10%–20% 余量"],
                ["推荐波形", sp["wave"], "以工艺结果为准，可编程机型支持多段配方"],
                ["冷却方式", sp["cooling"], "按平均功率、环境温度与连续工作制选择"],
                ["控制接口", sp["control"], "与产线 PLC/上位机接口及联锁要求匹配"],
            ], ensure_ascii=False),
            "需要强调的是，峰值电流 = 平均电流 ÷ 占空比，单脉冲能量近似为峰值功率 × 脉宽；平均功率决定发热与散热，单脉冲能量影响工艺效果，两者要同时校核。"
        ]],
        ["围绕“%s”的实施与调试要点" % focus, [
            "第一步：" + STEPS[0],
            "第二步：" + STEPS[1],
            "第三步：" + STEPS[2],
            "第四步：" + STEPS[3],
            "针对“%s”的具体目标，可把上述步骤整理成一份参数确认表：负载条件、波形/极性、电压电流范围、频率/脉宽/占空比、冷却条件、保护阈值、通讯协议与验收方法，逐项与供应商确认。" % focus,
        ]],
        ["验收、运维与风险提示", [
            CHECKS[(h + 0) % len(CHECKS)],
            CHECKS[(h + 1) % len(CHECKS)],
            RISKS[(h + 2) % len(RISKS)],
            RISKS[(h + 3) % len(RISKS)],
        ]],
    ]

    faq = [
        ["%s在%s场景下如何确定容量？" % (product, scene),
         "先按工艺给出平均电压与平均电流，得到平均功率并预留 10%%–20%% 余量；再按占空比反算峰值电流（峰值 = 平均 ÷ 占空比），用峰值校核器件、母排与线缆。本文规划参考：电压 %s、电流 %s、平均功率 %s，最终以技术协议为准。" % (sp["voltage"], sp["current"], sp["power"])],
        ["%s在%s中怎么验收？" % (product, scene),
         "建议在技术协议中约定波形、频率、脉宽/占空比、峰值与平均电流、冷却条件、保护动作和测量方法，并写明测试点与探头带宽；%s可作为验收记录的一部分。" % focus],
    ]

    excerpt = title + "：围绕" + scene + "工况梳理" + focus + "，给出参数窗口、配置建议与验收要点。"
    return dict(slug=slug, id=slug, date=date, cat=cat, kw="%s %s" % (product, scene),
                title=title, img="daily", lead=lead, excerpt=excerpt,
                sections=sec1, faq=faq)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles", default=os.path.join(DATA, "titles_10000.txt"))
    ap.add_argument("--out", default=os.path.join(DATA, "bulk.json"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="0=全部；生成时用于试跑，例如 100")
    a = ap.parse_args()
    raw = open(a.titles, encoding="utf-8").read().splitlines()
    titles = [x.strip() for x in raw if x.strip()]
    uniq = []
    seen = set()
    for t in titles:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    if len(uniq) != len(titles):
        print("WARN duplicate titles skipped: %d" % (len(titles) - len(uniq)))
    lo = max(1, a.start)
    hi = len(uniq) if not a.limit else min(len(uniq), a.start + a.limit - 1)
    used = set()
    out = []
    for i in range(lo, hi + 1):
        out.append(make_article(i, uniq[i - 1], a.date, used))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(dict(out=a.out, count=len(out), start=lo, end=hi, date=a.date), ensure_ascii=False))


if __name__ == "__main__":
    main()