# -*- coding: utf-8 -*-
"""内容合成器：把规划表的结构化事实 + 领域知识 合成为页面 sections。"""
import hashlib
import random
import re

from plan.data_pages import SERIES, INDUSTRIES, SCENES, SCENE_EN, INDUSTRY_EN
from plan.data_tech import ARTICLES, CASES, TOOLS_DOWNLOADS, FAQS, EN_PAGES, MODELS
from know import SERIES_KNOW, CLUSTER_KNOW

SER = {s["code"]: s for s in SERIES}
SER_BY_NAME = {s["name"]: s for s in SERIES}
IND = {i["cluster"]: i for i in INDUSTRIES}
IND_BY_CODE = {i["code"]: i for i in INDUSTRIES}
SCN = {s["code"]: s for s in SCENES}
SCN_BY_NAME = {s["name"]: s for s in SCENES}


def rng(*seed):
    return random.Random(int(hashlib.md5("|".join(str(x) for x in seed).encode()).hexdigest()[:8], 16))


def slug_of(url):
    return [x for x in url.strip("/").split("/") if x][-1]


def series_slug(s):
    return slug_of(s["url"])


def scene_slug(sc):
    return slug_of(sc["url"])


def model_series(m):
    return SER_BY_NAME[m["series"]]


# 系列短名（用于链接文字）
def short_series(name):
    return name


# ------------------------------------------------------------------ 系列页
def series_sections(s):
    k = SERIES_KNOW[s["code"]]
    slug = series_slug(s)
    m_rows = [["规划档位", "规划型号（占位）", "档位主词"]] + [[m["tier"], m["code"], m["kw"]] for m in MODELS if m["series"] == s["name"]]
    # 相关场景：按 know.scenes 的 slug 匹配规划表场景
    sc_links = []
    for scn in k["scenes"]:
        for sc in SCENES:
            if sc["url"].rstrip("/").endswith("/" + scn) and sc not in sc_links:
                sc_links.append(sc)
    for sc in SCENES:
        if sc["name"] == s["name"] and sc not in sc_links:
            sc_links.append(sc)
    sc_html = "".join('<a class="kw-tag" href="%s">%s</a>　' % (sc["url"], sc["name"]) for sc in sc_links[:14])
    secs = [
        ("产品概述", [("p-lead", k["ov"][0]), ("p", k["ov"][1])]),
        ("技术参数", [("table", k["spec"]),
                  ("p", "上表为规划参考范围，纹波、精度、效率、功率因数等指标的测试条件在订货技术协议中约定；出厂随货提供满载老化与测试记录。")]),
        ("系列档位与型号", [("table2", m_rows), ("p", "型号编码与档位为规划占位，发布前由技术部按现行命名规则逐项核定；具体档位以技术协议与选型确认为准。")]),
        ("工作原理与设计要点", [("p", "围绕「%s」，%s" % (s["name"], k["ov"][0].split("，", 1)[-1])),
                         ("ul", k["feat"])]),
        ("典型应用场景", [("p", "该系列主要面向以下工艺场景，点击可查看对应场景的推荐波形、参数窗口与配置："),
                    ("html", '<p style="line-height:2.2">' + sc_html + "</p>"),
                    ("p", s["focus"])]),
        ("选型要点", [("ol", k["pts"])]),
        ("相关资料", [("p", "更多原理、计算与故障处理内容见下方“相关技术文章”，或访问技术中心；需要按工况给出配置建议时，可提交电压、电流、频率、脉宽/占空比、波形与冷却条件。")]),
        ("常见问题", [("faq", k["faqs"])]),
    ]
    return secs


# ------------------------------------------------------------------ 型号页
def model_sections(m, s):
    k = SERIES_KNOW[s["code"]]
    tiers = [x for x in MODELS if x["series"] == s["name"]]
    peers = [x for x in tiers if x["code"] != m["code"]]
    spec = [("所属系列", s["name"]), ("规划档位", m["tier"]), ("规划型号", m["code"]), ("档位主词", m["kw"]),
            ("系列参数范围", k["spec"][0][1])]
    secs = [
        ("型号定位", [("p-lead", "%s（%s）是%s系列的规划档位之一，面向「%s」相关搜索与选型需求。" % (m["code"], m["tier"], s["name"], m["kw"])),
                  ("p", k["ov"][0])]),
        ("档位参数（规划参考）", [("table", spec), ("p", "本页档位与型号编码为规划占位，参数为系列典型范围，最终以技术协议与出厂试验记录为准。")]),
        ("系列共性技术参数", [("table", k["spec"])]),
        ("适用场景", [("p", s["focus"])]),
        ("同系列其他档位", [("table2", [["档位", "型号（占位）", "主词"]] + [[x["tier"], x["code"], x["kw"]] for x in (tiers if len(tiers) <= 5 else [m] + peers[:5])])]),
        ("选型提示", [("ul", k["pts"][:3])]),
        ("常见问题", [("faq", k["faqs"][:2])]),
    ]
    return secs


# ------------------------------------------------------------------ 行业簇页
def industry_sections(ind):
    cl = CLUSTER_KNOW[ind["cluster"]]
    scs = [sc for sc in SCENES if sc["cluster"] == ind["cluster"]]
    sc_html = "".join('<a class="kw-tag" href="%s">%s</a>　' % (sc["url"], sc["name"]) for sc in scs)
    secs = [
        ("行业簇工艺总览", [("p-lead", cl["intro"][0]), ("p", cl["intro"][1]), ("p", "本行业簇：%s。" % ind["overview"])]),
        ("脉冲电源在工艺中的作用", [("p", cl["role"])]),
        ("下挂场景导航（%d 个）" % len(scs), [("html", '<p style="line-height:2.1">' + sc_html + "</p>")]),
        ("共性工况难点", [("ul", [x for x in ind["pain"].split("、") if x]), ("p", "推荐系列组合：%s。各场景页给出对应的波形与参数窗口。" % ind["series_combo"])]),
        ("常用脉冲波形与参数窗口", [("table", cl["params"])]),
        ("工艺对策", [("ul", cl["measures"])]),
        ("常见问题", [("faq", cl["faqs"])]),
    ]
    return secs, scs


# ------------------------------------------------------------------ 场景页
def scene_sections(sc):
    cl = CLUSTER_KNOW[sc["cluster"]]
    ind = IND[sc["cluster"]]
    scene = sc["scene"]
    ser_names = [x.strip() for x in sc["series"].replace("、", " ").split() if x.strip()]
    links = []
    for n in ser_names:
        for s in SERIES:
            if n in s["name"] or (n == "固态" and "固态" in s["name"]):
                if s["name"] not in links:
                    links.append(s["name"])
    if not links:
        links = [s["name"] for s in SERIES[:2]]
    row = [[n, SER_BY_NAME[n]["focus"].split("；")[0]] for n in links if n in SER_BY_NAME]
    pains = [x for x in sc["pain"].split("、") if x]
    measures = cl["measures"]
    pair_rows = [["工艺痛点", "应对方向"]]
    for i, p in enumerate(pains):
        pair_rows.append([p, measures[i % len(measures)]])
    faq = [
        ("%s工艺为什么适合用脉冲电源？" % scene, "%s%s 选用脉冲供电后，可通过频率、脉宽与占空比调节单脉冲能量与弛豫时间，兼顾效率与工艺质量。" % (cl["role"], "针对%s，" % scene)),
        ("%s用脉冲电源时，参数窗口怎么定？" % scene, "规划参考：%s；%s。实际参数需按设备尺寸、材料/工件与产能现场调试确认。" % (sc["wave"], sc["params"])),
        ("%s场景最该关注哪些指标？" % scene, "工艺痛点集中在：%s。选型与验收时建议把这些指标写入技术协议并约定测试条件。" % sc["pain"]),
    ]
    secs = [
        ("工艺概述", [("p-lead", cl["intro"][0]), ("p", "在%s工艺中，%s主要解决：%s。" % (scene, sc["name"], sc["pain"]))]),
        ("脉冲电源在%s中的作用" % scene, [("p", cl["role"]), ("p", "本页面向「%s」类需求：推荐波形为 %s；规划参数窗口：%s；推荐系列：%s。" % (sc["name"], sc["wave"], sc["params"], sc["series"]))]),
        ("推荐波形与参数窗口（规划参考）", [("table2", [["项目", "规划参考"], ["推荐波形 / 模式", sc["wave"]], ["参数窗口", sc["params"]], ["关注痛点", sc["pain"]], ["推荐系列", sc["series"]], ["所属行业簇", sc["cluster"]]]),
                                  ("p", "以上为同类工艺的通用参考区间，具体项目按负载（槽体/极板/工件/气体）与产能核定，发布前须由技术部确认。")]),
        ("推荐系列与配置", [("table2", [["推荐系列", "定位"]] + row), ("p", "上述系列可单机使用，也可与成套装置（脉冲电源柜/控制柜/测试台）组合交付。")]),
        ("工艺痛点与对策", [("p", "本场景关注痛点：%s。对应工艺对策：%s" % (sc["pain"], cl["role"])), ("ul", measures)]),
        ("常见问题", [("faq", faq)]),
    ]
    return secs, links


# ------------------------------------------------------------------ 技术文章
def _article_ctx(a):
    text = " ".join([a["kw"], a["title"], a["direction"]])
    s = None
    for key, nm in [("高压", "高压脉冲电源"), ("大功率", "大功率脉冲电源"), ("大电流", "大电流脉冲电源"), ("高频", "高频脉冲电源"),
                    ("纳秒", "纳秒脉冲电源"), ("微秒", "微秒脉冲电源"), ("毫秒", "毫秒脉冲电源"), ("双极性", "双极性脉冲电源"),
                    ("单极性", "单极性脉冲电源"), ("可编程", "可编程脉冲电源"), ("固态", "固态脉冲电源"), ("水冷", "水冷脉冲电源"),
                    ("模块化", "模块化脉冲电源"), ("脉冲发生器", "脉冲发生器"), ("防爆", "防爆油浸脉冲电源"), ("油浸", "防爆油浸脉冲电源"),
                    ("实验室", "实验室小功率脉冲电源"), ("小功率", "实验室小功率脉冲电源")]:
        if key in text:
            s = SER_BY_NAME.get(nm)
            break
    sc = None
    for x in SCENES:
        kwshort = x["scene"]
        if kwshort and len(kwshort) >= 2 and kwshort in text:
            sc = x
            break
    return s, sc


def _pick(r, pool, **kw):
    t = pool[r.randrange(len(pool))]
    return t.format(**kw)


SUB_BASIC = "基础原理"
SUB_SELECT = "参数与选型"
SUB_PROCESS = "工艺应用"
SUB_MAINT = "故障维护与标准"


def article_sections(a):
    kw, title, sub, direction = a["kw"], a["title"], a["sub"], a["direction"]
    r = rng(a["code"], kw)
    s, sc = _article_ctx(a)
    sname = s["name"] if s else "脉冲电源"
    sk = SERIES_KNOW[s["code"]] if s else None
    scname = sc["scene"] if sc else None
    fill = dict(kw=kw, s=sname, sc=scname or "相关工艺", d=direction)

    if sub == SUB_BASIC:
        lead = _pick(r, [
            "围绕「{kw}」，本文先给结论，再拆解原理、关键参数与常见误区，内容可直接用于选型沟通与技术协议。".format(**fill),
            "「{kw}」是脉冲电源选型与使用中的基础问题。下面从定义、工作链路、关键参数三个层面讲清楚。".format(**fill),
            "要理解「{kw}」，把它放回脉冲电源的完整链路里看最清楚：储能、开关、波形整形、负载匹配，四件事缺一不可。".format(**fill),
        ])
        bullets = [
            "核心对象：%s；本文讨论的边界是「%s」。" % (sname, kw),
            "脉冲电源与直流电源的差别在于“时间维度”：按设定频率、脉宽与占空比输出脉冲，峰值高于平均值。",
            "选型落点：先确认波形与极性，再算电压/电流/频率/占空比与冷却。",
        ]
        pr1 = _pick(r, [
            "从电能变换角度看，脉冲电源的主链路是：输入整流与功率因数校正 → 储能/直流母线 → 功率开关（IGBT、SiC 或晶闸管）→ 隔离变换 → 输出整形与滤波 → 负载。控制器按给定波形生成触发/PWM 信号，并对电流、电压做闭环。",
            "脉冲电源可以理解为“按时间整形输出的功率变换器”：它先把输入交流变成直流母线，再由开关器件按设定的频率、脉宽与占空比斩波/逆变，经变压隔离与输出整形后加到负载上。",
            "脉冲电源的基本构成包括主电路、储能单元、功率开关、控制与驱动、采样与保护、冷却系统。主电路决定能否输出所需电压电流；储能与开关决定单脉冲能量与上升沿；控制决定波形精度与重复性。",
        ])
        pr2 = ("针对「%s」，工程上要抓住三个量：峰值（决定器件耐压与绝缘）、平均值（决定发热与容量）、单脉冲能量（决定工艺效果）。"
               "峰值为平均值除以占空比，因此同样的平均电流，占空比越小，峰值越高、对器件与母排的要求越大。" % kw)
        steps = ["确定负载性质：阻性、容性、感性或电弧/等离子体负载，决定拓扑与保护。",
                 "确定波形与极性：方波、矩形波、梯形波，单极性或双极性。",
                 "确定频率、脉宽/占空比与上升沿要求。",
                 "核算峰值与平均电压/电流，选择功率等级与冷却方式。",
                 "确定控制接口（面板/模拟量/RS485/Modbus/以太网）与联锁保护。",
                 "约定验收口径：波形实测方法、纹波/精度测试条件、老化时长。"]
        table = [["参数", "含义", "为什么重要"], ["峰值电压 / 峰值电流", "脉冲期间的瞬时最大值", "决定器件耐压、绝缘与线缆截面"],
                 ["平均电压 / 平均电流", "一个周期内的平均值", "决定发热、电源容量与工艺速率"], ["重复频率", "每秒脉冲数（Hz）", "与脉宽共同决定占空比与单脉冲能量"],
                 ["脉冲宽度", "单个脉冲持续时间", "影响单脉冲能量、热积累与放电稳定性"], ["占空比", "脉宽×频率", "占空比越小峰值越高、平均越小"],
                 ["上升沿 / 下降沿", "脉冲边沿变化时间", "影响放电起始、过冲与加工精度"], ["单脉冲能量", "一个脉冲的能量", "决定工艺效果（沉积、放电、蚀除等）"]]
        wrong = ["只看平均功率不看峰值：小占空比时峰值可能是平均的十倍以上。",
                 "把频率与脉宽混为一谈：占空比 = 频率 × 脉宽，两者共同决定波形。",
                 "忽略负载性质：容性负载要限峰值电流，电弧负载要快速打火保护，感性负载要能量回馈。",
                 "不写测试条件：纹波、精度、上升沿必须在约定测点与带宽下测量。"]
        faq = [("用一句话说清「%s」？" % kw, "它就是研究脉冲电源在时间上如何输出：按设定的频率、脉宽、占空比与极性输出脉冲，并用峰值/平均值/单脉冲能量三个量去描述它。"),
               ("和我的选型有什么关系？", "理解它会直接影响你给厂家的参数清单：波形、频率、脉宽/占空比、峰值与平均电压电流、负载性质、冷却与验收口径，缺一项报价就可能不准。"),
               ("下一步该看什么？", "建议继续阅读技术中心的「参数与选型」栏目，或用选型中心估算峰值/平均电流与功率，再把工况发给能华工程师复核。")]
        secs = [("先说结论", [("ul", bullets)]), ("一、%s的原理拆解" % kw, [("p", pr1), ("p", pr2)]),
                ("二、脉冲电源的工作链路", [("ol", steps)]), ("三、关键参数对照表", [("table2", table)]),
                ("四、常见误区", [("ul", wrong)]), ("常见问题", [("faq", faq)])]
        return lead, secs

    if sub == SUB_SELECT:
        lead = _pick(r, [
            "「{kw}」的关键不是背公式，而是知道每个公式管哪个参数、哪些条件要在技术协议里写清楚。本文给出计算口径、对照表与核对清单。".format(**fill),
            "围绕「{kw}」，本文把“工艺需求 → 电源参数 → 系列与配置”的推导过程一次讲清，并附可直接对照的参数表。".format(**fill),
            "很多选型分歧来自口径不一致。本文用「{kw}」这件事把峰值、平均、占空比、频率与余量的关系理顺。".format(**fill),
        ])
        bullets = ["核心结论：先确定平均电流与占空比，再算峰值；先确定负载电压，再留余量选电压等级。",
                   "余量建议：电流/电压留 10%–20%，高温、高海拔或长期连续运行再适当加大。",
                   "把频率、脉宽、占空比、波形、冷却、通讯与验收口径写入技术协议。"]
        formulas = [["物理量", "计算式", "说明"], ["占空比 D", "D = 频率 × 脉冲宽度", "例如 1kHz、400μs → D=40%"],
                    ["峰值电流 Iₚ", "Iₚ = 平均电流 ÷ 占空比", "平均 100A、D=40% → 峰值 250A"], ["平均电流 Iₐ", "Iₐ = 峰值电流 × 占空比", "用于核算电源容量与发热"],
                    ["平均功率 P", "P ≈ 平均电压 × 平均电流（或按波形积分）", "按连续工作制校核温升"], ["单脉冲能量 E", "E ≈ 峰值功率 × 脉宽", "决定工艺效果（放电/沉积/蚀除）"]]
        comp = [["工况特征", "优先系列", "理由"], ["kV 级高压、放电/等离子体", "高压脉冲电源", "耐压绝缘、打火保护"],
                ["大能量、连续运行", "大功率脉冲电源", "模块并联均流、热管理"], ["低电压、kA 级电流", "大电流脉冲电源", "低回路阻抗、水冷母排"],
                ["高频调制（kHz–MHz）", "高频脉冲电源", "IGBT/SiC 高频拓扑"], ["需要反向脉冲整平", "双极性脉冲电源", "正反向幅值/脉宽独立可设"],
                ["配方管理、通讯接入", "可编程脉冲电源", "多段程序、RS485/Modbus/以太网"], ["台式科研小功率", "实验室小功率脉冲电源", "调节细、波形灵活"]]
        checklist = ["工艺类型与工件/负载尺寸（槽体、极板、磁场线圈、等离子体发生器等）", "需要的波形、极性、频率、脉宽/占空比可调范围",
                     "额定与峰值电压、电流，以及工作制（连续/断续）", "冷却条件（风冷/水冷、水温水量）与现场环境",
                     "控制接口与联锁保护要求", "验收指标与测试条件，以及交期与质保"]
        faq = [("选型时最常见的错误是什么？", "只给平均电流不给占空比/频率，或只给功率不给电压电流。缺少这些参数，峰值电流、容量与冷却都算不准。"),
               ("余量留多少合适？", "常规按 10%–20% 预留；高温环境、长期满载、频繁启停或负载波动大的工况适当加大，并与厂家核算温升。"),
               ("要不要选可编程？", "工艺配方多、需要产线对接或数据记录时建议可编程；固定单一工艺选普通机型即可。")]
        secs = [("先说结论", [("ul", bullets)]), ("一、先把需求翻译成参数", [("p", "无论「%s」最终落到哪一款型号，选型都可以按四步走：负载 → 波形 → 电压电流 → 冷却与接口。负载决定拓扑，波形决定工艺效果，电压电流决定容量，冷却与接口决定现场能不能用好。" % kw)]),
                ("二、必会的五个计算式", [("table2", formulas), ("p", "计算得出的峰值与平均功率要和厂家确认：峰值决定器件与线缆，平均值决定发热与容量。")]),
                ("三、按工况选系列的对照表", [("table2", comp)]),
                ("四、选型核对清单", [("ol", checklist)]), ("常见问题", [("faq", faq)])]
        return lead, secs

    if sub == SUB_PROCESS:
        lead = _pick(r, [
            "「{kw}」属于工艺应用问题：先看工艺对电源的要求，再看参数窗口与推荐配置。本文按“工艺要求 → 波形参数 → 系列配置”组织。".format(**fill),
            "围绕「{kw}」，本文把这类工艺的电源配置逻辑讲清楚，给出规划参数窗口与选型建议，便于工艺与设备人员沟通。".format(**fill),
            "在{sc}这类工艺里，电源选对了事半功倍。本文用「{kw}」这个具体问题，说明波形、参数窗口与配置的搭配方法。".format(**fill),
        ])
        bullets = ["工艺决定波形：是否需要反向脉冲、是否要高频或高压。", "参数窗口决定容量：频率、脉宽/占空比、电压电流要一起算。",
                   "配置看现场：冷却、通讯联锁、柜体形态与验收口径。"]
        req = _pick(r, [
            "这类工艺通常要求电源长期稳定运行、具备打火/过流保护与配方管理；对镀层/膜层质量敏感的，还要关注波形的平顶度与重复精度。",
            "工艺端最关心三件事：效果（镀层/膜层/去除率/净化率）、稳定性（批次一致性）与成本（能耗、添加剂/电极消耗）。电源侧对应的是波形、精度与效率。",
            "从电源角度看，这类工艺的关键诉求是：能量可控、波形可调、保护可靠、可接入产线。",
        ])
        if sc:
            wave, params, pain, ser = sc["wave"], sc["params"], sc["pain"], sc["series"]
        else:
            wave, params, pain, ser = "方波 / 矩形波 / 双极性换向脉冲", "按工艺定制电压、电流、频率与脉宽", "效率与一致性", "可编程脉冲电源"
        table = [["项目", "规划参考"], ["推荐波形", wave], ["频率范围", params], ["工艺痛点", pain], ["推荐系列", ser], ["冷却方式", "风冷 / 水冷（按平均功率）"]]
        conf = ["电源容量按平均电流与峰值电流共同校核，预留 10%–20% 余量。",
                "按工艺阶段选程序：预镀/成膜/整平可配置多段程序（选可编程系列）。",
                "需要反向整平/清洁的工艺选双极性；水冷适合大功率与连续运行。",
                "完成联调与工艺验证后再验收，关键指标写入技术协议。"]
        faq = [("这类工艺一定要用脉冲电源吗？", "当工艺对镀层/膜层致密度、均匀性、附着均匀性或放电稳定性有要求时，脉冲电源可以多一个“时间维度”的可调手段；如果工艺单一且直流已满足，也可用直流供电。"),
               ("参数窗口怎么落地？", "先用规划窗口做样机/小试，按实测效果再收敛到量产参数，并把最终参数存成配方。"),
               ("怎么评估投资回报？", "从良率提升、添加剂/电极消耗下降、能耗与产能提升几方面做改造前后对比，通常按 3–12 个月回收期评估。")]
        secs = [("先说结论", [("ul", bullets)]), ("一、%s工艺对电源的要求" % (scname or "此类"), [("p", req)]),
                ("二、推荐波形与参数窗口", [("table2", table), ("p", "以上为规划参考，具体项目按负载尺与产能核定。")]),
                ("三、推荐配置与系列", [("p", "推荐系列：%s。可单机使用，也可与脉冲电源柜/控制柜/测试台等成套交付，并接入产线 PLC/DCS。" % ser), ("ul", conf)]),
                ("四、落地步骤", [("ol", ["提供工艺类型、负载尺寸与产能要求", "给出波形/频率/脉宽/电压电流的初步目标", "厂家核算并给出配置与报价区间", "小试或样机验证，确定配方与验收指标", "批量交付与现场调试"])]),
                ("常见问题", [("faq", faq)])]
        return lead, secs

    # 故障维护与标准
    lead = _pick(r, [
        "「{kw}」属于运维与验收问题。本文按“现象 → 原因 → 处理 → 预防”的顺序给出速查表与步骤，便于现场快速定位。".format(**fill),
        "现场遇到「{kw}」时，先不要急着换板子。下面按常见现象列原因与处理步骤，再给出预防保养与标准口径。".format(**fill),
        "围绕「{kw}」，本文整理了现场最常见的故障现象、可能原因、处理步骤与验收口径，可直接作为运维培训材料。".format(**fill),
    ])
    bullets = ["先看报警与波形，再查负载与接线，最后才怀疑功率单元。", "大多数“故障”源于负载变化、接线松动、散热不良或参数设置不当。", "处理完要做记录，并把参数与备件信息归档以便复盘。"]
    rows = [["现象", "可能原因", "处理步骤"],
            ["过流 / 短路报警", "负载击穿、打火；输出线碰壳；参数设定过大", "断电检查负载与电缆绝缘；确认参数；复位后空载试机"],
            ["过热报警", "风道堵塞、风扇故障、冷却水流量/水温异常", "清理滤网、检查风扇与水路；降额运行；确认环境温度"],
            ["无输出或电压低", "输入缺相、软启动未完成、给定信号异常", "查进线三相电压；看 HMI 报警与给定；检查通讯/模拟量接线"],
            ["波形畸变 / 过冲大", "输出线过长、接地不良、负载等效电容或电感大", "缩短输出线、做屏蔽接地；换低感接法；必要时加输出滤波"],
            ["电流不稳定 / 摆动", "PID 参数不匹配、负载变化、采样干扰", "重新自整定/调整环路参数；检查采样屏蔽与接地；确认负载工况"],
            ["通讯中断", "波特率/地址不匹配、干扰、屏蔽层未接地", "核对通讯参数；通讯线远离动力线并单端接地；加终端电阻"]]
    steps = ["记录报警代码、发生时机与工况（负载、温度、参数）。", "断电验电，检查进线、输出电缆、接地与负载绝缘。",
             "看 HMI/上位机历史记录与波形，确认是电源问题还是负载问题。", "在安全前提下空载/轻载试机，逐项恢复参数排除。",
             "无法现场解决时，提供型号、报警记录与现场照片联系厂家。"]
    std = ("验收与维护建议：出厂提供检验与老化记录；安装后做绝缘、接地与联锁试验；每季度清理滤网、检查端子与紧固度；"
           "长期停用前断电放电、防潮存放。相关安全要求（接地、防触电、绝缘耐压）按现行国家标准与现场安全规程执行。")
    faq = [("报警后能反复复位继续运行吗？", "不建议。复位只清除报警，未排除根因反复启动可能扩大故障。先按速查表排查，必要时停机上电测试。"),
           ("自己拆机维修会影响质保吗？", "涉及功率单元与主回路的拆修建议由厂家或有资质人员操作，以免影响质保与安全；日常可自行做滤网清理、端子检查等保养。"),
           ("怎么判断是电源还是负载问题？", "断开负载空载测试看电压波形是否正常，再接假负载（电阻箱/测试台）观察电流；若空载/假负载正常而带载异常，多半在负载或匹配。")]
    secs = [("先说结论", [("ul", bullets)]), ("一、常见现象与原因速查表", [("table2", rows)]),
            ("二、现场排查步骤", [("ol", steps)]), ("三、预防与保养", [("ul", ["按周期清理风道与滤网，确认风扇运转正常", "水冷机型检查水温、流量、压力与水质", "定期检查功率端子与母排紧固、有无变色发热痕迹", "按手册做绝缘与接地测试", "参数与配方做备份，记录每次变更"])]),
            ("四、标准与验收口径", [("p", std)]), ("常见问题", [("faq", faq)])]
    return lead, secs


# ------------------------------------------------------------------ 案例
def case_sections(c):
    code, name, scene, config, link, pri = c
    sc = None
    for x in SCENES:
        if x["scene"] == scene or x["scene"] in scene or scene in x["scene"]:
            sc = x
            break
    cl = CLUSTER_KNOW[sc["cluster"]] if sc else CLUSTER_KNOW["电镀与表面处理"]
    ser_names = [x.strip() for x in re.sub(r"[→、，]", " ", link).split() if x.strip()]
    s0 = None
    for s in SERIES:
        if s["name"] in link:
            s0 = s
            break
    secs = [
        ("项目背景", [("p-lead", "%s：属于%s类工况，按「%s」的配置思路规划。" % (name, scene, link)),
                  ("p", "该案例为规划选题，项目数据需以真实项目实测记录（脱敏后）替换发布；下列配置与指标为同类工况的参考区间，用于技术沟通时对照。")]),
        ("工况难点", [("ul", [x for x in (sc["pain"] if sc else "效率与一致性").split("、") if x]), ("p", cl["intro"][1])]),
        ("方案配置", [("p", config), ("p", "推荐波形：%s；参数窗口：%s；推荐系列：%s。" % (sc["wave"] if sc else "方波/双极性", sc["params"] if sc else "按工况", sc["series"] if sc else link))]),
        ("预期效果（参考）", [("ul", ["按工况选型后，工艺质量与批次一致性预计改善，具体幅度以改造前后实测数据为准。", "按额定工况运行，保护与联锁动作可靠；关键参数记录可追溯。", "冷却、防护与现场环境按技术协议核定。"])]),
        ("可复用经验", [("ul", CLUSTER_KNOW[sc["cluster"] if sc else "电镀与表面处理"]["measures"][:3])]),
    ]
    faqs = [("%s改造前要先确认哪些参数？" % scene, "先确认负载规格（槽体/工件/电极）、电压电流范围、频率/脉宽/占空比需求、是否需双极性或可编程，以及现场进线、冷却与安装空间。")]
    if sc:
        faqs.append(("%s选型看什么？" % sc["name"], "推荐波形：%s；%s；推荐系列：%s。" % (sc["wave"], sc["params"], sc["series"])))
    return secs, faqs


# ------------------------------------------------------------------ FAQ
def faq_expand(f):
    grp, q, ans, place, pri = f
    tail = {
        "基础认知": "想进一步了解，可查看技术中心的「基础原理」栏目。",
        "价格与交期": "具体价格与交期以工况核定后的正式报价与技术协议为准。",
        "选型与参数": "建议同时提供负载工况与波形要求，或使用选型中心先做估算，再由工程师复核。",
        "波形与技术": "更多波形与参数的计算方法见「技术中心 · 参数与选型」。",
        "交付与售后": "交付、验收与售后条款以双方签订的技术协议与合同为准。",
    }.get(grp, "")
    return ans + (" " + tail if tail else ""), place


# ------------------------------------------------------------------ 英文站
EN_SERIES = {
    "S01": ("High Voltage Pulse Power Supply", "1 kV–150 kV high voltage pulse output; pulse transformer isolation, online arcing protection and fast de-field.", "/en/products/high-voltage/"),
    "S02": ("High Power Pulse Power Supply", "1 kW–1 MW high power pulse output; modular parallel current sharing, air or water cooling.", "/en/products/high-power/"),
    "S03": ("High Current Pulse Power Supply", "kA-class low voltage high current pulse output; copper busbar, water-cooled bus and parallel current sharing.", "/en/products/high-current/"),
    "S04": ("High Frequency Pulse Power Supply", "1 kHz–1 MHz high frequency pulse output; IGBT/SiC topology, EMC filtering and waveform fidelity.", "/en/products/high-frequency/"),
    "S05": ("Nanosecond Pulse Power Supply", "Nanosecond rise time; solid-state Marx / transmission-line topology with coaxial low-inductance output.", "/en/products/nanosecond/"),
    "S06": ("Microsecond Pulse Power Supply", "Microsecond pulse width with flat-top waveform; bipolar and reverse pulse options.", "/en/products/microsecond/"),
    "S07": ("Bipolar Pulse Power Supply", "Programmable positive/negative pulse amplitudes and widths; reverse pulse for leveling and cleaning.", "/en/products/bipolar/"),
    "S08": ("Programmable Pulse Power Supply", "Multi-step waveform recipes, RS485/Modbus, Ethernet and analog control; CC/CV and low-ripple options.", "/en/products/programmable/"),
    "S09": ("Unipolar Pulse Power Supply", "Unidirectional square / rectangular pulse output; simple topology, cost-effective and reliable.", "/en/products/unipolar/"),
    "S10": ("Millisecond Pulse Power Supply", "Millisecond pulse width with large single-pulse energy; magnetizing, electroforming and laser pumping.", "/en/products/millisecond/"),
    "S11": ("Solid State Pulse Power Supply", "Solid-state switch stacking (Marx / LTD); oil-free, long lifetime and high repetition rate.", "/en/products/solid-state/"),
    "S12": ("Water Cooled Pulse Power Supply", "Water-cooled power stage for continuous operation; water temperature, flow and pressure interlock.", "/en/products/water-cooled/"),
    "S13": ("Modular Pulse Power Supply", "Stackable power modules, N+1 redundancy, rack-mount or portable configurations.", "/en/products/modular/"),
    "S14": ("Pulse Generator", "Trigger and synchronization signal source; internal/external trigger, TTL/fiber/coax outputs.", "/en/products/pulse-generator/"),
    "S15": ("Pulse Power Systems & Cabinets", "Turnkey pulse power cabinets, control cabinets, test benches and burn-in racks.", "/en/products/systems/"),
    "S16": ("Laboratory Low-power Pulse Power Supply", "Benchtop / rack-mount low power pulse supply for research and teaching; bipolar and programmable options.", "/en/products/lab/"),
    "S17": ("Explosion-proof & Oil-immersed Pulse Power Supply", "Explosion-proof / oil-immersed construction for harsh, humid, dusty or corrosive environments.", "/en/products/explosion-proof/"),
}

EN_IND = {
    "H01": ("Plating & Surface Treatment", "/en/applications/plating-surface/",
            "Pulse plating, hard anodizing, micro-arc oxidation and electropolishing. Bipolar and high-frequency pulse power supplies improve coating density, thickness uniformity and throwing power."),
    "H02": ("ECM & EDM", "/en/applications/ecm-edm/",
            "Microsecond and nanosecond pulse power supplies for electrochemical machining and electrical discharge machining, with controllable single-pulse energy for surface quality and precision."),
    "H03": ("Plasma & Coating", "/en/applications/plasma-coating/",
            "DBD plasma, plasma cleaning/etching/spraying, HiPIMS magnetron sputtering, PVD coating and OLED evaporation — nanosecond/microsecond high voltage and bipolar pulse supplies."),
    "H04": ("Water & Environment", "/en/applications/water-environment/",
            "Electrocoagulation, electro-oxidation, ozone generation, flue gas treatment and electrostatic precipitator pulse power supplies for stable, energy-saving operation."),
    "H05": ("Energy & Battery", "/en/applications/energy-battery/",
            "Battery formation, lithium battery testing, supercapacitor charging, hydrogen production and photovoltaic cell pulse power supplies with precise current/voltage control."),
    "H06": ("Pulse Magnetic Field & Materials", "/en/applications/pulse-magnetic/",
            "Pulse magnetizing, electromagnetic forming, electromagnetic launch, pulsed magnetic field and surface strengthening — kA-class pulse power supplies."),
    "H07": ("Laser & High Energy Research", "/en/applications/laser-research/",
            "Laser pumping, marking/cleaning/welding, accelerator, electron beam, ion implantation and semiconductor — high voltage and programmable pulse power supplies."),
    "H08": ("Electrostatic Applications", "/en/applications/electrostatic/",
            "Electrostatic spraying, electrospinning, electrostatic separation and flocking — high voltage DC/pulse supplies with current limiting."),
}

EN_ARTICLES = [
    ("how-to-choose", "How to Choose a Pulse Power Supply: 5 Steps", "pulse power supply selection guide",
     ["Start from the load: resistive, capacitive, inductive or arc/plasma. The load type decides the topology and protection.",
      "Define the waveform: square, rectangular, trapezoidal, unipolar or bipolar; then frequency, pulse width/duty cycle and rise time.",
      "Calculate peak and average values. Peak = average ÷ duty cycle. Peak determines device voltage rating and cable size; average determines heating and capacity.",
      "Add 10–20% margin and confirm cooling (air or water) and the site conditions.",
      "Write the acceptance criteria, control interface (RS485/Modbus/Ethernet/analog) and interlock requirements into the technical agreement."]),
    ("working-principle", "Pulse Power Supply Working Principle", "pulse power supply working principle",
     ["A pulse power supply converts AC input into a DC bus, then switches it (IGBT/SiC or thyristor) into pulses with a set frequency, pulse width and duty cycle.",
      "The pulse transformer provides voltage conversion and isolation; output shaping and filtering determine overshoot and flat-top quality.",
      "A closed-loop controller regulates current/voltage and generates trigger/PWM signals; protection covers over-current, over-voltage, arcing and overheating."]),
    ("vs-dc", "Pulse Power Supply vs DC Power Supply", "pulse power supply vs dc power supply",
     ["A DC supply outputs continuous, smoothed current; a pulse supply outputs current in pulses defined by frequency, pulse width and duty cycle, so peak current is higher than average.",
      "Pulse output adds a time dimension: grain refinement, better throwing power, controlled single-pulse energy and lower additive consumption in plating; arc suppression and energy saving in ESP; higher ionization in HiPIMS.",
      "Pulse is not a universal replacement: simple single-process loads that are already satisfied by DC do not need it."]),
    ("application", "Pulse Power Supply Applications", "pulse power supply application",
     ["Plating & surface treatment: pulse plating, hard anodizing, micro-arc oxidation, electropolishing.",
      "Plasma & coating: DBD plasma, plasma cleaning/etching, HiPIMS magnetron sputtering, PVD, ion plating.",
      "Water & environment: electrocoagulation, electro-oxidation, ozone generation, electrostatic precipitator.",
      "Energy & battery: battery formation, lithium battery testing, supercapacitor charging, hydrogen production.",
      "Pulse magnetic field, laser pumping, accelerator, ion implantation, electrostatic spraying and electrospinning."]),
    ("price-list", "Pulse Power Supply Price List & Quote Guide", "pulse power supply price list",
     ["Price depends on output voltage, current, frequency, waveform, cooling, control interface and enclosure, not on a single list price.",
      "To get an accurate quotation, send: load type and size, voltage/current (peak and average), frequency, pulse width/duty cycle, polarity, cooling conditions and site environment.",
      "Standard series and custom configurations are both available; lead time depends on power level and customization."]),
]

EN_IND_MAP = {"E15": "H01", "E16": "H03", "E17": "H04", "E18": "H05", "E19": "H07", "E19B": "H02"}