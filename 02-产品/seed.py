#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 首次启动的示例工作区
一个真实的品牌策略顾问工作场景：3 个客户、33 条上下文、8 张技能卡、5 份历史交付物。
用户第一次打开就能看到"用起来是什么样"，而不是空白。
"""
from __future__ import annotations

from datetime import datetime, timedelta

from db import dumps, new_id, now
from engine.rules_builtin import rule_rows


def _ago(days: int, hour: int = 10) -> str:
    d = datetime.now() - timedelta(days=days)
    return d.replace(hour=hour, minute=(days * 7) % 60, second=0, microsecond=0).strftime("%Y-%m-%d %H:%M:%S")


ITEMS = [
    # ---------------- identity ----------------
    dict(kind="identity", title="我是谁", priority=5, pinned=1, sensitivity="internal",
         tags="身份,背景", source="本人填写", confidence=95,
         body="陈默，品牌策略顾问，从业 10 年。\n"
              "主要服务两类客户：一是教育/教培行业的招商与招生，二是消费品牌的从 0 到 1。\n"
              "擅长把复杂的业务讲成一句人话，再拆成可执行的传播动作。\n"
              "不接：需要承诺效果的项目、需要刷量的项目、需要假数据的项目。"),
    dict(kind="identity", title="我的表达风格", priority=5, pinned=1, sensitivity="internal",
         tags="风格,写作", source="长期实践", confidence=90,
         body="1. 先给结论，再给理由，最后给动作。\n"
              "2. 短句为主，一句话只讲一件事。\n"
              "3. 少用形容词，多用动词和数字。\n"
              "4. 不用「赋能、抓手、闭环、颗粒度」这类词。\n"
              "5. 不确定的事直接说「不确定」，不编。\n"
              "6. 给客户的稿子，必须能被客户直接念出来。"),
    dict(kind="identity", title="我的工作禁忌", priority=4, sensitivity="internal",
         tags="禁区,原则", source="本人填写", confidence=100,
         body="1. 不写没有来源的数据。宁可写「我们的观察」。\n"
              "2. 不承诺效果，只承诺过程与交付物。\n"
              "3. 不用客户的真实客户信息做案例，除非拿到书面授权。\n"
              "4. 不在公开稿里出现手机号、微信号、详细地址。\n"
              "5. 不写「行业第一」这类无法举证的排名。"),

    # ---------------- company ----------------
    dict(kind="company", title="润禾品牌工作室", priority=4, sensitivity="internal",
         tags="组织,简介", source="工作室简介", confidence=95,
         body="5 人小团队，2021 年成立，成都。\n"
              "业务：品牌策略、内容体系、招商传播。\n"
              "累计服务 12 家客户，其中教育行业 7 家。\n"
              "对外统一说法：「我们做的是把生意讲清楚，不是把 PPT 做漂亮。」"),
    dict(kind="company", title="报价与交付周期", priority=3, sensitivity="confidential",
         tags="商务,报价", source="2026 价目表", confidence=90,
         body="品牌全案：8～12 万，4～6 周。\n"
              "招商内容包（文案+短视频脚本+物料）：3.8 万/月，最少签 3 个月。\n"
              "单项策略咨询：3000 元/次，2 小时。\n"
              "付款：5-4-1，签约/中期/交付。\n"
              "注意：报价只对客户决策人说，不在群里发。"),
    dict(kind="company", title="团队分工", priority=3, sensitivity="internal",
         tags="组织,协作", source="内部约定", confidence=95,
         body="陈默：策略、主笔、客户对接。\n"
              "阿哲：视频拍摄与剪辑，负责所有出镜类内容。\n"
              "小林：投放与数据，负责线索成本与转化率。\n"
              "外部：老赵（设计，按项目结算）。\n"
              "约定：所有对外稿，主笔终审后才能发。"),
    dict(kind="company", title="对外统一口径", priority=4, sensitivity="internal",
         tags="口径,合规", source="内部约定", confidence=95,
         body="不承诺效果，只承诺过程。\n"
              "不说「保证招生」，说「按这套内容节奏，过往客户的线索量区间是 X～Y」。\n"
              "不说「最专业」，说「我们只做教育行业，做了 7 年」。\n"
              "遇到客户压价：不降价，减范围。"),

    # ---------------- project 青禾 ----------------
    dict(kind="project", title="青禾教育 · 招商项目", priority=5, pinned=1, sensitivity="confidential",
         tags="客户A,教培,招商", source="项目启动会", confidence=95,
         body="客户：青禾教育，素质教育（编程+科学实验），总部在郑州。\n"
              "当前：23 家直营校区，11 个城市，2026 年开放加盟。\n"
              "本次任务：一套招商内容体系，含招商手册、15 条短视频脚本、落地页文案。\n"
              "目标：Q4 签约 30 家加盟商。\n"
              "决策人：王校长（创始人，58 岁）。"),
    dict(kind="project", title="青禾 · 目标加盟商画像", priority=5, sensitivity="confidential",
         tags="客户A,用户画像", source="20 位现有加盟商访谈", confidence=85,
         body="三四线城市的教培校长，40～55 岁，多为夫妻店。\n"
              "共性焦虑：学科培训收缩后，手里有校区、有老师，但不知道转什么。\n"
              "决策关注点排序：1) 能不能落地 2) 师资怎么解决 3) 多久能回本（但不能承诺）4) 品牌能不能带来生源。\n"
              "他们不信 PPT，信「隔壁县的谁谁谁也做了」。\n"
              "所以内容必须以「同区域真实案例 + 校长本人出镜」为主。"),
    dict(kind="project", title="青禾 · 核心卖点", priority=5, sensitivity="confidential",
         tags="客户A,卖点", source="策略会", confidence=90,
         body="一句话：不是加盟一个品牌，是接入一套已经跑通的校区系统。\n"
              "三个支撑：\n"
              "1. 三店模型：1 家旗舰 + 2 家卫星，把获客成本摊薄。\n"
              "2. 总部陪跑 90 天：开业前 30 天选址招人，开业后 60 天驻校带教。\n"
              "3. 课程每月更新：总部教研 12 人，每月交付 4 个新课包。\n"
              "禁区：不能说「包回本」「稳赚」，不能给具体回本周期数字。"),
    dict(kind="fact", title="青禾 · 加盟政策", priority=5, sensitivity="confidential",
         tags="客户A,政策,数字", source="招商政策 V3（2026-09）", confidence=95,
         body="单店加盟：18.8 万元（含首年课程授权、师资培训、开业物料）。\n"
              "区域代理：68 万元（含 3 家店授权）。\n"
              "保证金：5 万元，合约期满无息退还。\n"
              "抽成：流水的 6%。\n"
              "校验：单店加盟=18.8万元；区域代理=68万元；保证金=5万元；抽成=6%"),
    dict(kind="fact", title="青禾 · 校区规模", priority=4, sensitivity="confidential",
         tags="客户A,数字", source="2026 Q3 运营报表", confidence=95,
         body="直营校区 23 家，覆盖 11 个城市，在读学员 6800 人。\n"
              "2026 年 Q3 同店增长 12%。\n"
              "校验：直营校区=23家；覆盖城市=11个；在读学员=6800人；同店增长=12%"),

    # ---------------- project 山野 ----------------
    dict(kind="project", title="山野咖啡 · 品牌项目", priority=4, sensitivity="internal",
         tags="客户B,咖啡,内容", source="品牌手册", confidence=90,
         body="客户：山野咖啡，成都本地连锁，12 家店。\n"
              "定位：城市山系咖啡，主打「下班后的半小时」。\n"
              "门店多在社区与写字楼交界，客群 25～35 岁上班族。\n"
              "本次任务：小红书内容体系 + 季度主题。"),
    dict(kind="project", title="山野 · 内容调性", priority=4, sensitivity="internal",
         tags="客户B,调性", source="品牌手册", confidence=90,
         body="克制、生活流、不喊口号。\n"
              "不写「治愈」「松弛感」「氛围感」这类被用烂的词。\n"
              "一条笔记只讲一个具体时刻：比如「加班到九点，楼下那杯还是热的」。\n"
              "图片要求：自然光、不摆拍、有人但看不清脸。"),
    dict(kind="fact", title="山野 · 经营数据", priority=4, sensitivity="confidential",
         tags="客户B,数字", source="2026 Q3 经营报表", confidence=90,
         body="12 家店，日均出杯 180 杯，客单价 32 元。\n"
              "Q3 会员复购率 41%。\n"
              "校验：门店=12家；日均出杯=180杯；客单价=32元；复购率=41%"),

    # ---------------- project 远川 ----------------
    dict(kind="project", title="远川科技 · 白皮书项目", priority=4, sensitivity="confidential",
         tags="客户C,工业软件,B2B", source="项目 Brief", confidence=90,
         body="客户：远川科技，工业设备预测性维护 SaaS。\n"
              "客户群：汽车零部件、3C 制造的设备科与生产总监。\n"
              "本次任务：一份 40 页行业白皮书 + 一篇 8000 字长文。\n"
              "要求：所有数据必须有来源和年份，引用格式统一。"),
    dict(kind="fact", title="远川 · 客户与效果", priority=4, sensitivity="confidential",
         tags="客户C,数字,案例", source="客户提供的案例集", confidence=85,
         body="服务 87 家制造业客户。\n"
              "某汽车零部件厂：非计划停机时间下降 37%，数据来自客户 2025 年设备部年报。\n"
              "平均部署周期 6 周。\n"
              "校验：客户数=87家；停机下降=37%；部署周期=6周"),
    dict(kind="decision", title="远川 · 白皮书不外包设计", priority=3, sensitivity="internal",
         tags="客户C,决策", source="10 月项目会", confidence=95,
         body="决定：白皮书用工作室统一模板排版，不外包设计。\n"
              "理由：外包沟通成本高（上一版改了 5 轮），且客户对视觉要求不高，对信息密度要求高。\n"
              "代价：视觉上不会很惊艳，需要在图表上多花时间。\n"
              "复盘时间：12 月中旬。"),

    # ---------------- style ----------------
    dict(kind="style", title="教培招商文案风格", priority=4, sensitivity="internal",
         tags="风格,客户A", source="项目复盘", confidence=90,
         body="用校长听得懂的话。\n"
              "不写「全链路赋能」，写「开业前 30 天，总部派 2 个人驻校」。\n"
              "不写「打造区域标杆」，写「你们县一中旁边那家店，现在周末排到 3 班」。\n"
              "每段不超过 3 行，多用「你」少用「我们」。\n"
              "结尾必须有一个具体动作：扫码、留电话、来看校区。"),
    dict(kind="style", title="长文结构模板", priority=4, sensitivity="internal",
         tags="风格,结构", source="长期实践", confidence=90,
         body="结论先行：第一段就把答案说完。\n"
              "三条论据：每条一个事实 + 一个解释。\n"
              "一个反例：主动说出「什么情况下这套不适用」。\n"
              "行动建议：读者今天能做的第一件事。\n"
              "全文控制在 2500 字以内，超过就拆篇。"),

    # ---------------- fact 通用 ----------------
    dict(kind="fact", title="教培加盟市场规模（待复核）", priority=2, sensitivity="internal",
         tags="行业,数据,待复核", source="多鲸 2025 年报告，二手引用", confidence=55,
         body="据多鲸《2025 素质教育行业报告》，教培加盟市场规模约 1200 亿元。\n"
              "注意：这是二手引用，原始报告未拿到，对外使用前必须复核。\n"
              "校验：市场规模=1200亿元"),
    dict(kind="fact", title="工作室 2026 营收", priority=3, sensitivity="secret",
         tags="经营,数字,机密", source="内部财务报表", confidence=95,
         body="2026 年营收约 380 万元，同比 2025 年增长 22%。\n"
              "人效约 76 万元/人。\n"
              "校验：营收=380万元；增长=22%"),
    dict(kind="fact", title="青禾 · 决策链与沟通偏好", priority=4, sensitivity="confidential",
         tags="客户A,人物,沟通", source="项目记录", confidence=85,
         body="王校长（创始人，58 岁）：最终决策人，最关心「老师能不能留住」，讨厌互联网黑话。\n"
              "赵敏（教务总监）：管课程与师训口径，只认课表和排期。\n"
              "刘磊（加盟总监）：管加盟政策数字，任何报价都要他确认。\n"
              "沟通顺序：先找刘磊核数字，再找赵敏核交付，最后王校长拍板。"),

    # ---------------- decision ----------------
    dict(kind="decision", title="青禾 · 不用数字人口播", priority=5, sensitivity="confidential",
         tags="客户A,决策,内容", source="9 月内容会", confidence=95,
         body="决定：所有招商短视频用「校长本人出镜 + 校区实拍」，不用数字人。\n"
              "理由：目标加盟商不信精致内容，信「真人真校区」。数字人一眼假，反而降低信任。\n"
              "代价：拍摄周期长，王校长时间难约。\n"
              "替代方案：如王校长无法出镜，用现有加盟商出镜，仍不用数字人。"),
    dict(kind="decision", title="山野 · 先做透 3 公里", priority=4, sensitivity="internal",
         tags="客户B,决策", source="8 月策略会", confidence=90,
         body="决定：Q4 不做联名、不做跨城投放，先把每家店 3 公里内的复购做上去。\n"
              "理由：联名带来的是一次性客流，社区店靠的是重复。\n"
              "衡量指标：3 公里内会员占比、月复购次数。"),

    # ---------------- glossary ----------------
    dict(kind="glossary", title="术语：私域", priority=3, sensitivity="internal",
         tags="术语,客户A", source="内部规范", confidence=95,
         body="私域 => 私域流量,私域池,私域运营\n"
              "说明：对外统一写「私域」，指已经加到企业微信的家长社群。"),
    dict(kind="glossary", title="术语：加盟商", priority=3, sensitivity="internal",
         tags="术语,客户A", source="内部规范", confidence=95,
         body="加盟商 => 加盟者,加盟店老板,加盟投资人\n"
              "说明：合同与对外文稿统一用「加盟商」。"),
    dict(kind="glossary", title="术语：预测性维护", priority=3, sensitivity="internal",
         tags="术语,客户C", source="客户C 术语表", confidence=95,
         body="预测性维护 => 预知维护,预测维护,预见性维护\n"
              "说明：远川科技官方写法是「预测性维护」，英文 Predictive Maintenance。"),

    # ---------------- person ----------------
    dict(kind="person", title="王校长 · 青禾创始人", priority=4, sensitivity="confidential",
         tags="人物,客户A", source="多次面谈", confidence=90,
         body="58 岁，师范出身，做了 22 年教育。\n"
              "说话慢，喜欢用比喻。决策靠直觉，但会认真看数据。\n"
              "最在意：「老师能不能留住」「加盟商会不会骂我们」。\n"
              "沟通建议：少讲模式，多讲某个校区的具体故事。"),
    dict(kind="person", title="李总 · 远川市场总监", priority=3, sensitivity="confidential",
         tags="人物,客户C", source="项目会议", confidence=85,
         body="理工背景，做过 8 年设备工程师，转市场 5 年。\n"
              "要求每句话有数据支撑，看到形容词会直接划掉。\n"
              "沟通建议：先给数据表，再给结论，最后才给文案。"),
]


SKILLS = [
    dict(name="招商文案五段式", slug="franchise-copy-5", rating=5, uses=23, minutes_saved=40,
         tags="招商,文案,教培", tools="claude,chatgpt,doubao",
         when_to_use="需要写面向加盟商/代理商的招商文案、招商手册单页、朋友圈长图文案时使用。目标读者是 40 岁以上、有校区但焦虑转型的教培校长。",
         body="## 五段结构\n"
              "1. **一句处境**：写出对方此刻的真实状态，不写行业大势。\n"
              "   例：「手里有一个校区、八个老师，学科课停了，下一步不知道做什么。」\n"
              "2. **一个反常识判断**：打破他现有的解决方案。\n"
              "   例：「问题不是选什么新课，是获客成本已经养不起单店。」\n"
              "3. **一套可验证的方法**：三条，每条都要能被验证。\n"
              "4. **一个同区域案例**：必须是同省、同城市级别，带具体数字。\n"
              "5. **一个低门槛动作**：来看校区 / 加微信领一张表，不要「立即加盟」。\n\n"
              "## 硬约束\n"
              "- 全文不超过 800 字。\n"
              "- 不出现「赋能、闭环、抓手、全链路」。\n"
              "- 不承诺回本周期、不写「稳赚」「零风险」。\n"
              "- 每段不超过 3 行。",
         examples=[dict(input="青禾教育，素质教育加盟，目标三四线教培校长",
                        output="你手里有一个校区，八个老师，学科课停了。…（五段式全文）")]),
    dict(name="家长沟通稿 · 三段共情法", slug="parent-comm-3", rating=4, uses=14, minutes_saved=25,
         tags="教培,沟通,家长", tools="claude,doubao",
         when_to_use="需要写给家长的课程调整说明、涨价通知、退费沟通、孩子问题反馈时使用。核心是降低对抗、保住信任。",
         body="## 三段结构\n"
              "1. **先承认对方的感受**（不解释，先承认）：\n"
              "   「换老师这件事，孩子不适应，您有情绪是正常的。」\n"
              "2. **再给事实与原因**（只讲一个原因，不要罗列）：\n"
              "   「原老师因为家庭原因离职，我们留了她两周做交接。」\n"
              "3. **最后给可选方案**（给两个，不要给一个）：\n"
              "   「A：转到周三班，原老师带完这个月；B：保留学位，我们先安排试听。」\n\n"
              "## 禁忌\n"
              "- 不说「理解您的心情」这种模板话，要具体到事。\n"
              "- 不用「最终解释权归本校所有」。\n"
              "- 不在群里发，一对一私发。",
         examples=[dict(input="家长因为换老师要求退费", output="三段式沟通稿 + 两个可选方案")]),
    dict(name="白皮书章节骨架", slug="whitepaper-skeleton", rating=5, uses=9, minutes_saved=90,
         tags="B2B,白皮书,结构", tools="claude,chatgpt",
         when_to_use="需要从零搭一份 B2B 行业白皮书的目录与每章要点时使用。适用于工业软件、SaaS、企业服务。",
         body="## 骨架\n"
              "1. 行业现状：三个正在发生的变化（每个配一个数据）\n"
              "2. 问题的真正成本：把隐性成本算成钱\n"
              "3. 现有解法的失效：为什么买设备/上系统没解决问题\n"
              "4. 新范式：给出一个可命名的框架（3～4 个模块）\n"
              "5. 实施路径：90 天 / 180 天 / 12 个月\n"
              "6. 案例：2 个，一个成功一个踩坑\n"
              "7. 选型清单：给读者一张可打印的检查表\n\n"
              "## 要求\n"
              "- 每章开头一句话结论。\n"
              "- 所有数据标注来源与年份。\n"
              "- 图表优先于文字。",
         examples=[dict(input="工业设备预测性维护 SaaS", output="7 章骨架 + 每章 3 个要点")]),
    dict(name="小红书生活流笔记", slug="xhs-life-note", rating=4, uses=31, minutes_saved=15,
         tags="小红书,内容,消费", tools="doubao,chatgpt",
         when_to_use="需要为线下门店、餐饮、生活方式品牌写小红书笔记时使用。要求像真人随手写，不像品牌稿。",
         body="## 写法\n"
              "1. 标题：一个具体时刻 + 一个具体地点，不超过 16 字。\n"
              "   例：「加班到九点，楼下那杯还是热的」\n"
              "2. 正文：从进门的第一秒写起，写动作、声音、温度，不写评价。\n"
              "3. 只写一个细节，把它写透。\n"
              "4. 结尾不号召，留一句自己的话。\n\n"
              "## 禁用词\n"
              "治愈、松弛感、氛围感、绝绝子、yyds、宝藏、必冲。\n\n"
              "## 检查\n"
              "读一遍，如果像品牌部写的，重写。",
         examples=[dict(input="社区咖啡店，秋季新品桂花拿铁", output="标题 + 180 字生活流笔记")]),
    dict(name="会议纪要 · 决议三分离", slug="meeting-3split", rating=5, uses=18, minutes_saved=30,
         tags="会议,纪要,协作", tools="claude,workbuddy,doubao",
         when_to_use="需要把一段会议录音转写或杂乱笔记，整理成可直接执行的纪要时使用。核心是把「讨论」和「决定」分开。",
         body="## 输出四块\n"
              "1. **已决定**（3 条以内）：每条必须有主语和时限。\n"
              "   格式：「决定：Q4 不做联名。负责人：陈默。时间：10/15 前出方案。」\n"
              "2. **待定**（含分歧点）：写清谁反对、反对理由。\n"
              "3. **待办**：只有动作，没有观点。\n"
              "4. **风险**：会上提到但没人认领的问题。\n\n"
              "## 规则\n"
              "- 不写「大家一致认为」。\n"
              "- 不美化分歧。\n"
              "- 每块不超过 5 条。",
         examples=[dict(input="一段 40 分钟的季度策略会录音转写", output="四块式纪要")]),
    dict(name="客户提案开场 · 问题-代价-方案", slug="pitch-open", rating=4, uses=11, minutes_saved=35,
         tags="提案,商务,销售", tools="claude,chatgpt",
         when_to_use="需要在客户提案的前 3 页抓住决策人注意力时使用。适合 10 万元以上的项目。",
         body="## 前三页\n"
              "1. **问题页**：用客户自己的话说出他的问题（引用他上次会议的原话）。\n"
              "2. **代价页**：把这个问题换算成钱或时间。\n"
              "   例：「按你们现在的线索成本，每月多花 4.2 万，一年 50 万。」\n"
              "3. **方案页**：一句话说清我们做什么，不解释方法论。\n\n"
              "## 禁忌\n"
              "- 第一页不放公司介绍。\n"
              "- 不放「关于我们」的团队照片。\n"
              "- 不用「一站式解决方案」。",
         examples=[dict(input="青禾教育招商内容体系提案", output="三页开场 + 逐页讲稿")]),
    dict(name="短视频口播 · 15 秒钩子", slug="shortvideo-hook", rating=4, uses=27, minutes_saved=20,
         tags="短视频,口播,获客", tools="doubao,claude",
         when_to_use="需要写 30～60 秒的获客短视频口播稿时使用。前 3 秒必须留人。",
         body="## 结构\n"
              "0-3 秒 钩子：一句反常识或一个具体数字。\n"
              "   「在县城开一家编程校区，最难的不是招生。」\n"
              "3-15 秒 展开：一个具体的人 + 一件具体的事。\n"
              "15-45 秒 方法：三步，每步一句。\n"
              "45-60 秒 动作：一个低门槛动作。\n\n"
              "## 口播要求\n"
              "- 每句不超过 15 字，方便换气。\n"
              "- 不用书面语连接词。\n"
              "- 结尾不要「点赞关注」。",
         examples=[dict(input="青禾招商，目标校长", output="60 秒口播稿 + 分镜提示")]),
    dict(name="数据口径复核清单", slug="data-check", rating=5, uses=7, minutes_saved=45,
         tags="数据,质检,合规", tools="claude,chatgpt,generic",
         when_to_use="任何对外稿件在发布前，用来复核里面出现的每一个数字时使用。",
         body="## 五问\n"
              "1. 这个数字的来源是谁？有没有原始报告？\n"
              "2. 统计口径是什么？（时间范围、地域、样本量）\n"
              "3. 是同比还是环比？基期是哪一期？\n"
              "4. 单位对不对？万/亿、元/美元。\n"
              "5. 这个数字能不能被客户或媒体反过来查证？\n\n"
              "## 处理原则\n"
              "- 五问有一问答不上来，就删掉这个数字，或改成定性描述。\n"
              "- 宁可不写，不写错。",
         examples=[dict(input="一份含 14 个数字的招商手册", output="逐条标注来源与风险等级")]),
]


DELIVERABLES = [
    dict(title="青禾教育 · 招商长图文案 V3", dtype="copy", source_tool="claude", status="draft",
         content=(
             "在当今教育行业快速转型的时代，青禾教育凭借行业第一的课程体系，为加盟商提供一站式解决方案。\n\n"
             "我们深知，每一位校长都高度重视校区的发展。青禾教育将持续优化扶持体系，全面提升加盟校区的运营能力。\n\n"
             "加盟青禾，你将获得：\n"
             "- 单店加盟仅需 16.8 万元，行业最低价\n"
             "- 总部保证 90 天回本\n"
             "- 全国 31 家直营校区成功经验背书\n"
             "- 专属顾问一对一服务，电话 13812345678\n\n"
             "据行业报告显示，素质教育加盟市场前景广阔，预计未来三年将保持高速增长。\n\n"
             "我们承诺：零风险加盟，不赚钱全额退款。\n\n"
             "（备注：[待补充] 具体扶持政策以合同为准）\n"
         )),
    dict(title="山野咖啡 · 秋日桂花拿铁笔记", dtype="copy", source_tool="doubao", status="shipped",
         content=(
             "加班到九点，楼下那杯还是热的\n\n"
             "推门的时候风跟着进来，吧台后面在擦杯子，没抬头，只说了一句「还是老样子？」\n\n"
             "桂花是今年新晒的，装在一个矮玻璃罐里。拿铁端上来，奶泡上浮着一层很细的桂花碎，"
             "闻起来像小时候院子里那棵树。\n\n"
             "坐了二十分钟，隔壁桌的人在改 PPT，键盘声很轻。\n\n"
             "走的时候风小了。\n"
         )),
    dict(title="远川科技 · 白皮书第一章", dtype="doc", source_tool="claude", status="reviewed",
         content=(
             "## 一、非计划停机正在变成制造业最贵的一项支出\n\n"
             "结论：对多数中型制造企业来说，非计划停机的年损失已经超过设备维护预算本身。\n\n"
             "**一个可以算的账**\n\n"
             "一条汽车零部件产线停一小时，直接损失包括：产线人工、订单违约、复机调试。"
             "某汽车零部件厂 2025 年设备部年报显示，该厂全年非计划停机 217 小时，"
             "直接损失约 860 万元。\n\n"
             "**为什么传统点检挡不住**\n\n"
             "人工点检能发现「已经坏了」的问题，发现不了「正在坏」的问题。"
             "轴承的早期磨损在振动频谱上有明显特征，但人耳听不出来。\n\n"
             "**一个反例**\n\n"
             "如果设备总量少于 20 台、且停机损失低于每年 50 万元，上预测性维护系统并不划算，"
             "定期保养反而是更优解。\n\n"
             "**今天能做的第一件事**\n\n"
             "把过去 12 个月的非计划停机记录拉出来，按设备型号排序，找出停机时长最长的三台。\n"
         )),
    dict(title="青禾 · 招商短视频口播 01", dtype="script", source_tool="claude", status="passed",
         content=(
             "在县城开一家编程校区，最难的不是招生。\n\n"
             "我见过一个校长，校区 300 平，八个老师，学科课停掉以后，空了整整半年。\n\n"
             "他后来做的事很简单：把周五晚上腾出来，做了一节免费的科学实验课。\n\n"
             "来了 27 个孩子，转化了 19 个。\n\n"
             "不是课有多好，是那个时间段，家长正好没地方去。\n\n"
             "如果你手里也有一个空着的校区，可以先做这一件事。\n"
         )),
    dict(title="润禾 · 2026 Q3 客户复盘", dtype="doc", source_tool="chatgpt", status="passed",
         content=(
             "## 结论\n\n"
             "Q3 三个客户都完成了阶段目标，但利润被返工吃掉了大约 18%。\n\n"
             "## 三个事实\n\n"
             "1. 青禾项目改了 5 版，其中 3 版是因为口径没说清。\n"
             "2. 山野项目最顺，因为客户决策链只有一个人。\n"
             "3. 远川项目超时 9 天，卡在数据核对。\n\n"
             "## 一个反例\n\n"
             "不是所有客户都值得做深。远川这种理工型客户，方案要短、数据要密，"
             "做太多创意反而是浪费。\n\n"
             "## 下一步\n\n"
             "Q4 所有项目启动会加一页「口径确认表」，客户签字后再动笔。\n"
         )),
]


LEDGER = [
    ("青禾招商长图文案 V3", "claude", 55, "rework", "首版被质检拦下 4 项，改后通过"),
    ("山野秋日笔记 3 篇", "doubao", 40, "success", ""),
    ("远川白皮书第一章", "claude", 120, "success", ""),
    ("青禾短视频口播 01", "claude", 35, "success", ""),
    ("Q3 客户复盘", "chatgpt", 45, "success", ""),
    ("山野 10 月内容日历", "doubao", 30, "success", ""),
    ("青禾加盟商访谈提纲", "claude", 25, "success", ""),
    ("远川竞品资料整理", "kimi", 60, "success", "长文检索很省时间"),
    ("青禾招商手册目录", "claude", 20, "success", ""),
    ("山野门店数据周报", "workbuddy", 15, "success", ""),
    ("远川图表口径核对", "chatgpt", 50, "rework", "发现 3 处单位错误"),
    ("青禾提案前三页", "claude", 40, "success", ""),
]


ACTIVITY = [
    ("review", "质检「青禾教育 · 招商长图文案 V3」，结论：不可交付", ""),
    ("skill", "技能「招商文案五段式」被使用一次", ""),
    ("item", "更新事实条目「青禾 · 加盟政策」", ""),
    ("pack", "保存上下文包「青禾招商 · Claude 版」", ""),
    ("deliver", "「青禾 · 招商短视频口播 01」已签收", ""),
    ("item", "新增决策条目「青禾 · 不用数字人口播」", ""),
    ("review", "质检「润禾 · 2026 Q3 客户复盘」，结论：可交付", ""),
    ("ledger", "记一笔：远川白皮书第一章，节省 120 分钟", ""),
]


def seed_all(conn) -> None:
    ts = now()

    # 规则
    rows = rule_rows()
    conn.executemany(
        "INSERT OR IGNORE INTO rules(id,name,category,severity,kind,pattern,message,suggestion,enabled,builtin,created_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        [r + (ts,) for r in rows],
    )

    # 上下文条目
    ids: list[str] = []
    for i, it in enumerate(ITEMS):
        iid = new_id("itm")
        ids.append(iid)
        conn.execute(
            "INSERT INTO items(id,kind,title,body,tags,scope,sensitivity,status,confidence,source,"
            "pinned,priority,valid_from,valid_to,use_count,created_at,updated_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                iid, it["kind"], it["title"], it["body"], it.get("tags", ""),
                it.get("scope", "personal"), it.get("sensitivity", "internal"),
                it.get("status", "active"), it.get("confidence", 80), it.get("source", ""),
                it.get("pinned", 0), it.get("priority", 3), None, None,
                (len(ITEMS) - i) % 7, _ago(40 - i, 9 + (i % 8)), _ago(40 - i, 9 + (i % 8)),
            ),
        )
        conn.execute(
            "INSERT INTO item_versions(item_id,version,title,body,note,created_at) VALUES(?,?,?,?,?,?)",
            (iid, 1, it["title"], it["body"], "创建", _ago(40 - i, 9 + (i % 8))),
        )

    # 技能
    skill_ids: list[str] = []
    skill_by_slug: dict[str, str] = {}
    for i, s in enumerate(SKILLS):
        sid = new_id("skl")
        skill_ids.append(sid)
        skill_by_slug[s["slug"]] = sid
        conn.execute(
            "INSERT INTO skills(id,name,slug,when_to_use,body,examples,tags,tools,status,version,"
            "rating,uses,minutes_saved,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                sid, s["name"], s["slug"], s["when_to_use"], s["body"], dumps(s["examples"]),
                s["tags"], s["tools"], "active", 1, s["rating"], s["uses"], s["minutes_saved"],
                _ago(60 - i * 5, 14), _ago(60 - i * 5, 14),
            ),
        )
        conn.execute(
            "INSERT INTO skill_versions(skill_id,version,body,note,created_at) VALUES(?,?,?,?,?)",
            (sid, 1, s["body"], "创建", _ago(60 - i * 5, 14)),
        )

    # 交付物 + 质检
    try:
        from engine.review import analyze
        facts = [dict(r) for r in conn.execute("SELECT * FROM items").fetchall()]
        rules = [dict(r) for r in conn.execute("SELECT * FROM rules WHERE enabled=1").fetchall()]
        can_review = True
    except Exception:
        can_review = False
        facts, rules = [], []

    for i, d in enumerate(DELIVERABLES):
        did = new_id("dlv")
        created = _ago(30 - i * 4, 16)
        conn.execute(
            "INSERT INTO deliverables(id,title,dtype,source_tool,content,status,last_score,created_at,updated_at)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (did, d["title"], d["dtype"], d["source_tool"], d["content"], d["status"], None, created, created),
        )
        if can_review:
            res = analyze(d["content"], items=facts, rules=rules, dtype=d["dtype"])
            conn.execute(
                "INSERT INTO reviews(id,deliverable_id,verdict,score,findings,stats,summary,semantic_prompt,created_at)"
                " VALUES(?,?,?,?,?,?,?,?,?)",
                (new_id("rev"), did, res["verdict"], res["score"],
                 dumps(res["findings"]), dumps(res["stats"]),
                 res["summary"], res["semantic_prompt"], created),
            )
            conn.execute("UPDATE deliverables SET last_score=? WHERE id=?", (res["score"], did))

    # 台账（前几条落在本月，保证「本月已省」有数）
    day_offsets = [0, 1, 2, 5, 9, 13, 17, 21, 24, 26, 28, 30]
    skill_map = {
        "青禾招商长图文案 V3": "franchise-copy-5",
        "青禾招商手册目录": "franchise-copy-5",
        "山野秋日笔记 3 篇": "xhs-life-note",
        "山野 10 月内容日历": "xhs-life-note",
        "远川白皮书第一章": "whitepaper-skeleton",
        "青禾短视频口播 01": "shortvideo-hook",
        "远川图表口径核对": "data-check",
        "青禾提案前三页": "pitch-open",
        "Q3 客户复盘": "meeting-3split",
    }
    for i, (task, tool, mins, outcome, note) in enumerate(LEDGER):
        sid = skill_by_slug.get(skill_map.get(task, ""))
        conn.execute(
            "INSERT INTO ledger(id,task,tool,pack_id,skill_id,deliverable_id,minutes_saved,outcome,note,created_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (new_id("led"), task, tool, None, sid, None, mins, outcome, note, _ago(day_offsets[i % len(day_offsets)], 18)),
        )

    # 上下文包
    try:
        from engine.compiler import compile_pack
        pack = compile_pack(
            items=[dict(r) for r in conn.execute("SELECT * FROM items WHERE status='active'").fetchall()],
            purpose="franchise", target="claude", token_budget=3000, scope="personal",
        )
        conn.execute(
            "INSERT INTO packs(id,name,purpose,target,token_budget,tokens_used,item_ids,compiled,notes,created_at,updated_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (new_id("pak"), "青禾招商 · Claude 版", "franchise", "claude", 3000,
             pack["tokens_used"], dumps(pack["selected_ids"]), pack["text"],
             "给青禾项目用的固定开场，含政策口径与禁区", _ago(6, 11), _ago(6, 11)),
        )
    except Exception:
        pass

    # 交接包
    hid = new_id("hof")
    conn.execute(
        "INSERT INTO handoffs(id,title,to_whom,summary,item_ids,deliverable_ids,decisions,todos,created_at)"
        " VALUES(?,?,?,?,?,?,?,?,?)",
        (
            hid, "青禾教育招商项目 · 交接给阿哲", "阿哲",
            "内容策略已完成，进入拍摄阶段。王校长已确认出镜，下周一到周三在郑州拍 6 条。",
            dumps(ids[8:13]),
            dumps([]),
            dumps([
                "不用数字人，全部真人出镜（理由：目标加盟商不信精致内容）",
                "招商政策数字以 V3 为准，单店 18.8 万",
                "不承诺回本周期",
            ]),
            dumps(["确认王校长三天档期", "选定 2 家拍摄校区", "脚本 3/6 待终审"]),
            _ago(4, 15),
        ),
    )
    try:
        from engine import exporters
        hrow = dict(conn.execute("SELECT * FROM handoffs WHERE id=?", (hid,)).fetchone())
        all_items = [dict(r) for r in conn.execute("SELECT * FROM items").fetchall()]
        md = exporters.handoff_to_markdown(hrow, all_items, [])
        conn.execute("UPDATE handoffs SET markdown=? WHERE id=?", (md, hid))
    except Exception:
        pass

    # 活动流
    for i, (kind, msg, ref) in enumerate(ACTIVITY):
        conn.execute(
            "INSERT INTO activity(ts,kind,message,ref) VALUES(?,?,?,?)",
            (_ago(i, 17 - i), kind, msg, ref),
        )
