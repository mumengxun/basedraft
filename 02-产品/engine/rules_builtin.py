#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 内置质检规则库
每条规则都能说清三件事：查什么、为什么、怎么改。
kind 决定引擎如何执行：
  regex / keyword / density / structure / duplicate / citation / glossary / factcheck
"""
from __future__ import annotations

BUILTIN_RULES: list[dict] = [
    # ---------------- 占位残留 ----------------
    dict(id="r_ph_01", name="占位符未替换", category="placeholder", severity="blocker",
         kind="regex", pattern=r"\[(?:待补充|待定|待填写|待确认|此处插入|请补充|TODO|TBD)[^\]]{0,20}\]",
         message="正文里还留着「待补充」类占位符",
         suggestion="把占位内容补全；确实无法确认的，改成明确的待办并注明负责人"),
    dict(id="r_ph_02", name="模板变量残留", category="placeholder", severity="blocker",
         kind="regex", pattern=r"\{\{[^}]{1,40}\}\}|\{[A-Za-z_]{2,30}\}|XX公司|XX项目|某某公司|某某学校",
         message="正文里还留着模板变量或 XX 占位",
         suggestion="替换为真实名称，或删掉整个句子"),
    dict(id="r_ph_03", name="下划线占位", category="placeholder", severity="major",
         kind="regex", pattern=r"[_＿]{3,}|\?{3,}|？{3,}",
         message="出现连续下划线或问号占位",
         suggestion="补齐内容或删除"),
    dict(id="r_ph_04", name="空标题", category="structure", severity="major",
         kind="structure", pattern="empty_section",
         message="有标题但下面没有内容",
         suggestion="补内容，或删掉这个标题"),

    # ---------------- 绝对化用语（广告法第九条） ----------------
    dict(id="r_abs_01", name="绝对化用语·最高级", category="claim", severity="blocker",
         kind="keyword",
         pattern="最好,最佳,最强,最优,最低价,最高级,第一品牌,行业第一,全国第一,全球第一,世界第一,顶级,极致,唯一,独家,首家,首创,填补空白,史无前例,绝无仅有",
         message="使用了广告法禁止的绝对化用语",
         suggestion="换成可举证的相对表述，如「在某某维度位居前列（附数据）」"),
    dict(id="r_abs_02", name="绝对化用语·承诺性", category="claim", severity="blocker",
         kind="keyword", pattern="100%,百分百,零风险,稳赚,暴利,包治百病,永不复发,绝对领先,绝对第一,保证回本",
         message="出现带有承诺性质的绝对化表述，法律风险高",
         suggestion="改为过程承诺，如「按 90 天陪跑计划交付，阶段目标见附件」"),
    dict(id="r_abs_03", name="过度保证", category="claim", severity="major",
         kind="keyword", pattern="保证,绝对,永久,彻底解决,根治,包过,保过",
         message="出现过度保证类表述",
         suggestion="改为「在我们的服务范围内」「根据已有案例」等限定表述"),
    dict(id="r_abs_04", name="排名类断言", category="claim", severity="major",
         kind="regex", pattern=r"(行业|市场|全国|全球|业内|赛道)(第一|领先|唯一|最大|最强)",
         message="对排名/地位的断言缺少依据",
         suggestion="补充数据来源与统计口径，或改为「据某某报告」"),

    # ---------------- 隐私与敏感信息 ----------------
    dict(id="r_pv_01", name="手机号泄露", category="privacy", severity="blocker",
         kind="regex", pattern=r"(?<!\d)1[3-9]\d{9}(?!\d)",
         message="正文含完整手机号",
         suggestion="改为 138****8888，或移到单独的权限文档"),
    dict(id="r_pv_02", name="身份证号泄露", category="privacy", severity="blocker",
         kind="regex", pattern=r"(?<!\d)\d{17}[\dXx](?![\dA-Za-z])",
         message="正文含身份证号",
         suggestion="删除，或仅保留后四位"),
    dict(id="r_pv_03", name="银行卡号泄露", category="privacy", severity="blocker",
         kind="regex", pattern=r"(?<!\d)(6222|6217|6228|6214|6225|6210)\d{11,15}(?!\d)",
         message="正文含银行卡号",
         suggestion="删除，或仅保留后四位"),
    dict(id="r_pv_04", name="邮箱泄露", category="privacy", severity="major",
         kind="regex", pattern=r"[A-Za-z0-9._%+-]+@(?!example\.|test\.)[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
         message="正文含真实邮箱地址",
         suggestion="改为 contact@ 公共邮箱，或做脱敏"),
    dict(id="r_pv_05", name="详细地址", category="privacy", severity="major",
         kind="regex", pattern=r"[\u4e00-\u9fa5]{2,8}(路|街|大道|巷)\d{1,4}号",
         message="正文含可定位到门牌的具体地址",
         suggestion="改为「某某区某某商圈」，具体地址放合同附件"),
    dict(id="r_pv_06", name="私人联系方式", category="privacy", severity="major",
         kind="regex", pattern=r"(微信|VX|vx|QQ)[：:\s]{0,2}[A-Za-z0-9_-]{5,}|(电话|手机)[：:\s]{0,2}\d{3,4}[-—]\d{4}[-—]?\d{0,4}",
         message="正文含私人联系方式",
         suggestion="改为官方客服渠道"),

    # ---------------- 数字与事实 ----------------
    dict(id="r_num_01", name="数字与事实库冲突", category="number", severity="blocker",
         kind="factcheck", pattern="",
         message="文中数字与事实库登记的口径不一致",
         suggestion="以事实库为准；若事实已更新，请先更新条目再改稿"),
    dict(id="r_num_02", name="百分比缺少基数", category="number", severity="minor",
         kind="regex", pattern=r"增长了?\s*\d+(\.\d+)?%",
         message="增长百分比未说明对比基期",
         suggestion="补成「同比增长 X%（对比 2025 年同期）」"),
    dict(id="r_num_03", name="金额单位缺失", category="number", severity="minor",
         kind="regex", pattern=r"(?<![万亿千百十\d.])\d{4,}(?![万亿千百十元块%家个所人天年月日号次台套件条])",
         message="出现大额数字但缺少单位",
         suggestion="补上「元/万元/亿元」等单位"),

    # ---------------- 来源与引用 ----------------
    dict(id="r_src_01", name="断言缺少来源", category="source", severity="major",
         kind="citation", pattern="",
         message="出现「据…显示/统计/报道」但同段没有出处",
         suggestion="补上机构名 + 年份，或改成「我们的观察」"),
    dict(id="r_src_02", name="模糊消息源", category="source", severity="minor",
         kind="keyword", pattern="据悉,业内人士,有关专家,相关部门,权威人士,内部消息",
         message="使用了无法核实的模糊消息源",
         suggestion="换成具名来源，或删掉这句"),
    dict(id="r_src_03", name="引用格式不完整", category="source", severity="minor",
         kind="regex", pattern=r"《[^》]{2,40}》(?!\s*[（(]?\s*(19|20)\d{2})",
         message="引用了文献/报告但没有标注年份",
         suggestion="补成《报告名》（2026）"),

    # ---------------- 术语与口径 ----------------
    dict(id="r_term_01", name="术语写法不一致", category="term", severity="minor",
         kind="glossary", pattern="",
         message="术语写法与术语表不一致",
         suggestion="按术语表统一写法，全文替换"),

    # ---------------- AI 味 ----------------
    dict(id="r_ai_01", name="黑话密度过高", category="aitd", severity="major",
         kind="density",
         pattern="赋能,抓手,闭环,颗粒度,拉通,对齐,沉淀,复用,组合拳,护城河,底层逻辑,顶层设计,方法论,范式,跃迁,生态位,降本增效,提质增效,全链路,强心智",
         message="互联网黑话密度过高，读起来像模板",
         suggestion="每个黑话换成具体动作或具体对象，例如「赋能」→「给店长做 3 天培训」"),
    dict(id="r_ai_02", name="AI 套路句式", category="aitd", severity="major",
         kind="regex",
         pattern=r"在当今[^。]{0,14}的(时代|背景下)|随着[^。]{0,24}的(不断|快速|迅猛)?(发展|普及|推进)|值得注意的是|综上所述|不难发现|众所周知|在这个[^。]{0,10}的时代",
         message="出现典型 AI 套路开场/过渡句",
         suggestion="直接删掉这句，从事实开始写"),
    dict(id="r_ai_03", name="三段式排比", category="aitd", severity="minor",
         kind="regex", pattern=r"首先[^。]{2,40}。{0,2}(其次|然后)[^。]{2,40}。{0,2}(最后|最终)",
         message="「首先/其次/最后」式结构，信息密度低",
         suggestion="改成并列的三条结论，每条带一个证据"),
    dict(id="r_ai_04", name="形容词堆砌", category="aitd", severity="minor",
         kind="regex", pattern=r"([\u4e00-\u9fa5]{2,4}的){4,}",
         message="连续四个以上「…的」修饰，句子发虚",
         suggestion="砍掉一半形容词，留最具体的一个"),

    # ---------------- 结构与排版 ----------------
    dict(id="r_st_01", name="段落过长", category="structure", severity="minor",
         kind="structure", pattern="paragraph_len:420",
         message="单段超过 420 字，阅读负担重",
         suggestion="按语义拆成 2～3 段，或改成要点列表"),
    dict(id="r_st_02", name="长文无小标题", category="structure", severity="major",
         kind="structure", pattern="no_heading:700",
         message="全文超过 700 字却没有任何小标题",
         suggestion="每 300～400 字加一个小标题，让读者能跳读"),
    dict(id="r_st_03", name="列表符号混用", category="structure", severity="minor",
         kind="structure", pattern="list_mix",
         message="同一篇里混用了 -、•、1. 等多种列表符号",
         suggestion="统一用一种：无序用「-」，有序用「1.」"),
    dict(id="r_st_04", name="超长句", category="structure", severity="minor",
         kind="structure", pattern="sentence_len:85",
         message="存在超过 85 字的长句",
         suggestion="在转折处断句，一句话只讲一件事"),

    # ---------------- 标点 ----------------
    dict(id="r_pu_01", name="中英混排缺空格", category="punct", severity="minor",
         kind="structure", pattern="cjk_latin_space",
         message="中文与英文/数字之间缺少空格（超过 8 处）",
         suggestion="统一加半角空格，如「用 Claude 写方案」"),
    dict(id="r_pu_02", name="连续感叹号", category="punct", severity="minor",
         kind="regex", pattern=r"[!！]{2,}",
         message="连续感叹号，情绪过载",
         suggestion="留一个，或改成句号"),
    dict(id="r_pu_03", name="中文句子里用半角标点", category="punct", severity="minor",
         kind="structure", pattern="halfwidth_in_cjk",
         message="中文句子中混用半角逗号/句号",
         suggestion="改为全角「，」「。」"),
    dict(id="r_pu_04", name="重复词", category="punct", severity="minor",
         kind="regex", pattern=r"([\u4e00-\u9fa5]{2,3})\1",
         message="出现叠字/重复词",
         suggestion="删掉重复的那个"),

    # ---------------- 重复与空话 ----------------
    dict(id="r_du_01", name="段落重复", category="duplication", severity="minor",
         kind="duplicate", pattern="0.72",
         message="相邻两段内容高度重复",
         suggestion="保留信息更密的一段"),
    dict(id="r_em_01", name="空话套话", category="empty", severity="info",
         kind="keyword", pattern="高度重视,持续优化,全面提升,进一步加强,有效推进,扎实推进,全力保障,狠抓落实,再上新台阶",
         message="出现无信息量的套话",
         suggestion="换成具体动作、具体数字或具体时间"),
    dict(id="r_em_02", name="模糊限定", category="empty", severity="info",
         kind="keyword", pattern="一定程度,相对来说,某种程度上,不少,若干,一定程度上",
         message="模糊限定词让结论失去力度",
         suggestion="给出具体范围或比例"),
]


def rule_rows() -> list[tuple]:
    out = []
    for r in BUILTIN_RULES:
        out.append((
            r["id"], r["name"], r["category"], r["severity"], r["kind"],
            r["pattern"], r["message"], r["suggestion"], 1, 1,
        ))
    return out
