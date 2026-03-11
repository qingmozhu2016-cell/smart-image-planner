#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart Image Planner — 广告文案智能配图方案生成器
================================================
根据文案内容和用途描述，自动匹配选图方法并生成配图方案。
支持单张、多张、九宫格、文字画等多种版式。

Usage:
    python smart_image_planner.py                        # 交互模式
    python smart_image_planner.py --copy "文案" --usage "用途"  # 命令行模式
    python smart_image_planner.py --json                 # 输出 JSON 格式
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ═══════════════════════════════════════════════════════════════════════════════
# 数据模型
# ═══════════════════════════════════════════════════════════════════════════════

class Mood(Enum):
    PASSION = "激情"
    WARM = "温暖"
    RATIONAL = "理性"
    URGENT = "紧迫"
    HUMOR = "幽默"
    PREMIUM = "高级"
    CALM = "平静"
    INSPIRING = "励志"


class Industry(Enum):
    FMCG = "快消"
    TECH = "科技"
    FINANCE = "金融"
    BEAUTY = "美妆"
    EDUCATION = "教育"
    FOOD = "餐饮"
    AUTO = "汽车"
    REALESTATE = "地产"
    HEALTH = "健康"
    FASHION = "时尚"
    TRAVEL = "旅游"
    ENTERTAINMENT = "娱乐"
    OTHER = "其他"


class BrandTone(Enum):
    LUXURY = "高端奢华"
    YOUTHFUL = "年轻活力"
    PROFESSIONAL = "专业可信"
    WARM = "温暖亲和"
    TECH_FUTURE = "科技未来"
    NATURAL = "自然健康"
    OTHER = "其他"


class UsageScene(Enum):
    WECHAT_MOMENTS = "朋友圈广告"
    WECHAT_ARTICLE = "公众号头图"
    FEED_AD = "信息流广告"
    ECOMMERCE = "电商主图"
    POSTER = "品牌海报"
    XIAOHONGSHU = "小红书帖子"
    SOCIAL_MEDIA = "社交媒体帖子"
    PRODUCT_PAGE = "产品详情页"
    OTHER = "其他"


@dataclass
class ImageMethod:
    """选图方法"""
    name: str
    core_principle: str
    applicable_scenes: list[str]
    mood_tags: list[str]
    key_points: list[str]
    caution: str


@dataclass
class LayoutTemplate:
    """版式模板"""
    name: str
    code: str  # A-G
    num_images: int | str
    description: str
    sub_styles: list[str]
    best_methods: list[str]
    applicable_scenes: list[str]


@dataclass
class CopyAnalysis:
    """文案分析结果"""
    text: str
    char_count: int
    keywords: list[str]
    mood: str
    industry: str
    length_category: str  # 标题/短文案/中文案/长文案/超长文案


@dataclass
class ImagePlan:
    """配图方案"""
    plan_name: str
    rating: int  # 1-5 星
    layout: str
    layout_desc: str
    image_directions: list[str]
    color_suggestion: str
    style_reference: str
    text_overlay: str
    execution_tips: str


@dataclass
class PlanReport:
    """完整方案报告"""
    analysis: CopyAnalysis
    usage: str
    brand_tone: str
    primary_plan: ImagePlan
    alternate_plans: list[ImagePlan]


# ═══════════════════════════════════════════════════════════════════════════════
# 知识库
# ═══════════════════════════════════════════════════════════════════════════════

IMAGE_METHODS: list[ImageMethod] = [
    ImageMethod(
        name="3B选图原则",
        core_principle="Beauty（美女）、Baby（婴儿）、Beast（动物）是人类视觉注意力的天然锚点",
        applicable_scenes=["信息流广告", "社交媒体帖子", "快消品广告", "朋友圈广告"],
        mood_tags=["吸引力", "亲和力", "好奇心"],
        key_points=[
            "Beauty: 适合美妆、时尚、生活方式类品牌",
            "Baby: 适合母婴、教育、保险、家庭类品牌",
            "Beast: 适合宠物、户外、环保类品牌",
        ],
        caution="3B元素必须与品牌/产品有逻辑关联，不能强行嫁接",
    ),
    ImageMethod(
        name="文字主视觉法",
        core_principle="将文案直接变成画面的一部分，用字体设计让文字既是信息也是视觉锤",
        applicable_scenes=["品牌主视觉", "品牌海报", "公众号头图", "APP启动页"],
        mood_tags=["冲击力", "识别度", "记忆点"],
        key_points=[
            "把主题口号与图形元素融合在一张画面中",
            "字体选择要与品牌调性匹配",
            "文字的形状、颜色、材质就是主要视觉元素",
        ],
        caution="核心口号控制在7字以内效果最佳",
    ),
    ImageMethod(
        name="色彩心理学选图法",
        core_principle="不同色彩唤起不同情绪和联想，选图时让图片主色调与品牌调性一致",
        applicable_scenes=["所有类型广告"],
        mood_tags=["情绪引导", "品牌调性", "视觉统一"],
        key_points=[
            "红色: 热情/紧迫感/食欲 → 餐饮、促销",
            "蓝色: 专业/安全/冷静 → 科技、金融、医疗",
            "绿色: 自然/健康/信任 → 有机食品、环保",
            "黑色: 奢华/力量/高端 → 汽车、奢侈品",
            "黄色: 乐观/温暖/注意力 → 快消、儿童",
        ],
        caution="先确定主色调方向再筛选同色系素材图片",
    ),
    ImageMethod(
        name="故事性选图法",
        core_principle="带有故事暗示的照片能让读者产生好奇心，进而继续阅读文案（大卫·奥格威）",
        applicable_scenes=["品牌故事广告", "公益广告", "长文案广告", "公众号头图"],
        mood_tags=["好奇心", "代入感", "叙事张力"],
        key_points=[
            "选择有动作瞬间或悬念感的图片",
            "画面中应有未完成的动作或即将发生的事件暗示",
            "孩子喝到干净水的喜悦 > 一瓶静止的矿泉水",
        ],
        caution="故事暗示要与文案内容呼应，形成图文接力",
    ),
    ImageMethod(
        name="情感共鸣选图法",
        core_principle="用目标受众熟悉的场景、文化符号和生活方式来选图，在情感层面产生共振",
        applicable_scenes=["节日营销", "本地化广告", "生活方式品牌", "朋友圈广告"],
        mood_tags=["归属感", "怀旧", "认同"],
        key_points=[
            "用受众感兴趣的事物拨动情感和弦",
            "注意文化差异：同一符号在不同地区含义不同",
            "追求真实而非标签化的情感表达",
        ],
        caution="避免刻板印象，深入了解受众的文化背景",
    ),
    ImageMethod(
        name="简单直白选图法",
        core_principle="碎片化阅读时代用户停留不超过3秒，选图应一眼看懂",
        applicable_scenes=["信息流广告", "电商主图", "朋友圈广告", "短视频封面"],
        mood_tags=["清晰", "高效", "直击重点"],
        key_points=[
            "一图一信息，最短时间抓住重点",
            "去掉多余信息，只保留核心视觉元素",
            "高档化妆品广告只放一张吸引人的图片加品牌名",
        ],
        caution="简单不等于简陋，画面品质和构图仍需精致",
    ),
    ImageMethod(
        name="风格统一选图法",
        core_principle="长期使用统一风格的配图形成品牌的视觉记忆和视觉人格",
        applicable_scenes=["品牌长期运营", "公众号/社交媒体账号", "系列广告"],
        mood_tags=["一致性", "信任感", "专业度"],
        key_points=[
            "确定品牌的视觉风格指南",
            "每期内容保持同一风格的配图",
            "允许在框架内微创新",
        ],
        caution="风格统一不等于一成不变",
    ),
    ImageMethod(
        name="对比与层次选图法",
        core_principle="通过画面的明暗对比和信息层次来引导视线",
        applicable_scenes=["需要叠加文字的广告图", "海报", "Banner", "品牌海报"],
        mood_tags=["层次感", "专业度", "可读性"],
        key_points=[
            "明暗对比：深色背景配浅色文字，反之亦然",
            "确定核心信息作为焦点，次要信息辅助",
            "留白空间：避免堆砌，给画面呼吸感",
        ],
        caution="对比度需在手机小屏幕上也能清晰辨认",
    ),
    ImageMethod(
        name="原创差异化选图法",
        core_principle="雷同图片容易让消费者品牌混淆，原创性是品牌辨识度的核心",
        applicable_scenes=["品牌升级", "竞争激烈品类", "高端品牌", "品牌海报"],
        mood_tags=["独特性", "记忆点", "品牌专属"],
        key_points=[
            "尽可能使用原创摄影或定制插画",
            "对现成素材进行二次处理使其专属",
            "建立品牌专属的视觉符号系统",
        ],
        caution="原创不等于怪异，仍需遵循基本视觉美学原则",
    ),
    ImageMethod(
        name="A/B测试选图法",
        core_principle="用数据说话，同一文案搭配不同风格图片投放，观察效果差异",
        applicable_scenes=["效果广告", "电商推广", "信息流投放"],
        mood_tags=["数据驱动", "科学验证", "持续优化"],
        key_points=[
            "测试维度：人物vs产品、暖色vs冷色、特写vs全景",
            "每次只改变一个变量确保结果可归因",
            "积累数据建立品类选图经验库",
        ],
        caution="需要足够样本量，小规模测试结果可能不可靠",
    ),
]

LAYOUT_TEMPLATES: list[LayoutTemplate] = [
    LayoutTemplate(
        name="单张大图",
        code="A",
        num_images=1,
        description="1张主图，宽幅或方形",
        sub_styles=["产品特写", "场景氛围", "人物情感", "纯视觉冲击"],
        best_methods=["简单直白选图法", "3B选图原则", "色彩心理学选图法"],
        applicable_scenes=["公众号头图", "朋友圈广告", "品牌海报", "信息流广告", "电商主图", "社交媒体帖子"],
    ),
    LayoutTemplate(
        name="双图对比",
        code="B",
        num_images=2,
        description="2张图，左右或上下对比排列",
        sub_styles=["Before/After效果对比", "痛点/方案对比", "产品/场景搭配"],
        best_methods=["故事性选图法", "对比与层次选图法"],
        applicable_scenes=["信息流广告", "电商主图", "产品详情页"],
    ),
    LayoutTemplate(
        name="三图叙事",
        code="C",
        num_images=3,
        description="3张图，按时间线或逻辑线排列",
        sub_styles=["时间线（过去→现在→未来）", "流程线（原料→制作→成品）", "递进线（问题→方案→效果）"],
        best_methods=["故事性选图法", "情感共鸣选图法"],
        applicable_scenes=["品牌故事广告", "信息流广告", "公众号头图", "产品详情页"],
    ),
    LayoutTemplate(
        name="四图矩阵",
        code="D",
        num_images=4,
        description="4张图，2×2网格排列",
        sub_styles=["多角度展示", "多场景演示", "多功能展示"],
        best_methods=["风格统一选图法", "色彩心理学选图法"],
        applicable_scenes=["电商主图", "产品详情页", "小红书帖子"],
    ),
    LayoutTemplate(
        name="六图长卷",
        code="E",
        num_images=6,
        description="6张图，2×3或3×2网格",
        sub_styles=["品牌画册", "步骤教程", "产品图鉴"],
        best_methods=["风格统一选图法", "故事性选图法"],
        applicable_scenes=["产品详情页", "小红书帖子", "品牌故事广告"],
    ),
    LayoutTemplate(
        name="九宫格",
        code="F",
        num_images=9,
        description="9张图，3×3网格排列",
        sub_styles=["拼图式（拼成一张完整大图）", "主题式（一个主题的9个切面）", "混搭式（产品+场景+细节+文字混合）", "日历式（按时间节点排列）"],
        best_methods=["风格统一选图法", "色彩心理学选图法", "情感共鸣选图法"],
        applicable_scenes=["朋友圈广告", "小红书帖子", "社交媒体帖子"],
    ),
    LayoutTemplate(
        name="文字画",
        code="G",
        num_images="0-1",
        description="以文字排版为主体的视觉图",
        sub_styles=["纯文字排版", "文字+底纹", "文字+图形", "3D文字"],
        best_methods=["文字主视觉法", "对比与层次选图法", "色彩心理学选图法"],
        applicable_scenes=["品牌海报", "公众号头图", "社交媒体帖子"],
    ),
]

# 匹配规则表
LENGTH_TO_LAYOUTS: dict[str, list[str]] = {
    "标题": ["文字画", "单张大图", "九宫格"],
    "短文案": ["单张大图", "双图对比", "文字画"],
    "中文案": ["三图叙事", "四图矩阵", "单张大图"],
    "长文案": ["六图长卷", "九宫格", "四图矩阵"],
    "超长文案": ["九宫格", "六图长卷", "三图叙事"],
}

SCENE_TO_LAYOUTS: dict[str, list[str]] = {
    "朋友圈广告": ["单张大图", "九宫格"],
    "公众号头图": ["单张大图", "文字画"],
    "信息流广告": ["单张大图", "三图叙事"],
    "电商主图": ["单张大图", "四图矩阵"],
    "品牌海报": ["单张大图", "文字画"],
    "小红书帖子": ["九宫格", "四图矩阵"],
    "社交媒体帖子": ["单张大图", "九宫格"],
    "产品详情页": ["六图长卷", "九宫格"],
    "其他": ["单张大图", "三图叙事"],
}

SCENE_TO_METHODS: dict[str, list[str]] = {
    "朋友圈广告": ["3B选图原则", "简单直白选图法", "情感共鸣选图法"],
    "公众号头图": ["文字主视觉法", "风格统一选图法", "色彩心理学选图法"],
    "信息流广告": ["3B选图原则", "故事性选图法", "A/B测试选图法"],
    "电商主图": ["简单直白选图法", "色彩心理学选图法", "对比与层次选图法"],
    "品牌海报": ["文字主视觉法", "原创差异化选图法", "色彩心理学选图法"],
    "小红书帖子": ["3B选图原则", "情感共鸣选图法", "风格统一选图法"],
    "社交媒体帖子": ["简单直白选图法", "3B选图原则", "情感共鸣选图法"],
    "产品详情页": ["故事性选图法", "对比与层次选图法", "风格统一选图法"],
    "其他": ["简单直白选图法", "色彩心理学选图法", "故事性选图法"],
}

TONE_TO_METHODS: dict[str, list[str]] = {
    "高端奢华": ["原创差异化选图法", "对比与层次选图法"],
    "年轻活力": ["3B选图原则", "色彩心理学选图法"],
    "专业可信": ["简单直白选图法", "风格统一选图法"],
    "温暖亲和": ["情感共鸣选图法", "故事性选图法"],
    "科技未来": ["文字主视觉法", "对比与层次选图法"],
    "自然健康": ["色彩心理学选图法", "情感共鸣选图法"],
    "其他": ["简单直白选图法", "色彩心理学选图法"],
}

TONE_TO_COLORS: dict[str, str] = {
    "高端奢华": "黑/金/深紫",
    "年轻活力": "橙/黄/亮蓝",
    "专业可信": "蓝/深灰/白",
    "温暖亲和": "暖黄/粉/米白",
    "科技未来": "深蓝/银/渐变紫",
    "自然健康": "绿/棕/米白",
    "其他": "根据文案情绪选择",
}

# 行业关键词映射
INDUSTRY_KEYWORDS: dict[str, list[str]] = {
    "快消": ["零食", "饮料", "日用", "洗护", "食品", "超市", "便利", "囤货", "日化"],
    "科技": ["AI", "人工智能", "数据", "算法", "科技", "智能", "数字", "互联网", "软件", "硬件", "芯片", "手机", "电脑"],
    "金融": ["理财", "投资", "基金", "股票", "保险", "银行", "贷款", "信用", "支付", "金融", "财富", "收益"],
    "美妆": ["护肤", "美白", "精华", "面膜", "口红", "化妆", "彩妆", "美妆", "防晒", "保湿", "抗衰"],
    "教育": ["学习", "课程", "培训", "考试", "老师", "学生", "知识", "成长", "教育", "升学"],
    "餐饮": ["美食", "咖啡", "茶", "餐厅", "烘焙", "甜品", "火锅", "小吃", "厨房", "食材", "菜谱"],
    "汽车": ["汽车", "驾驶", "SUV", "电车", "试驾", "车型", "油耗", "动力"],
    "地产": ["房子", "楼盘", "户型", "装修", "买房", "租房", "物业", "地产"],
    "健康": ["健康", "养生", "运动", "健身", "瑜伽", "跑步", "减肥", "营养", "维生素"],
    "时尚": ["穿搭", "时尚", "潮流", "单品", "搭配", "衣服", "鞋", "包", "配饰", "OOTD"],
    "旅游": ["旅游", "旅行", "酒店", "景点", "攻略", "出行", "度假", "民宿"],
    "娱乐": ["电影", "音乐", "游戏", "综艺", "明星", "演唱会", "音乐节", "直播"],
}

# 情绪关键词映射
MOOD_KEYWORDS: dict[str, list[str]] = {
    "激情": ["激情", "疯狂", "爆", "热血", "燃", "嗨", "冲", "超级", "极致", "挑战"],
    "温暖": ["温暖", "陪伴", "守护", "家", "爱", "关怀", "温馨", "幸福", "亲情"],
    "理性": ["专业", "数据", "研究", "分析", "报告", "精准", "高效", "科学"],
    "紧迫": ["限时", "仅剩", "最后", "抢", "秒杀", "错过", "倒计时", "紧急", "立即"],
    "幽默": ["哈哈", "笑", "搞笑", "段子", "有趣", "好玩", "沙雕", "反差"],
    "高级": ["匠心", "致敬", "经典", "传承", "奢华", "尊享", "限定", "甄选", "品鉴"],
    "平静": ["安静", "岁月", "慢", "静", "禅", "简约", "自在", "淡", "从容"],
    "励志": ["梦想", "坚持", "突破", "勇气", "不凡", "改变", "可能", "未来", "前行"],
}


# ═══════════════════════════════════════════════════════════════════════════════
# 核心逻辑
# ═══════════════════════════════════════════════════════════════════════════════

def analyze_copy(text: str) -> CopyAnalysis:
    """分析文案内容"""
    char_count = len(text.replace(" ", "").replace("\n", ""))

    # 长度分类
    if char_count <= 10:
        length_cat = "标题"
    elif char_count <= 30:
        length_cat = "短文案"
    elif char_count <= 80:
        length_cat = "中文案"
    elif char_count <= 150:
        length_cat = "长文案"
    else:
        length_cat = "超长文案"

    # 行业判断
    industry = "其他"
    max_score = 0
    for ind, kws in INDUSTRY_KEYWORDS.items():
        score = sum(1 for kw in kws if kw in text)
        if score > max_score:
            max_score = score
            industry = ind

    # 情绪判断
    mood = "理性"
    max_mood_score = 0
    for m, kws in MOOD_KEYWORDS.items():
        score = sum(1 for kw in kws if kw in text)
        if score > max_mood_score:
            max_mood_score = score
            mood = m

    # 关键词提取 — 简单的高频词提取
    keywords = _extract_keywords(text)

    return CopyAnalysis(
        text=text,
        char_count=char_count,
        keywords=keywords[:5],
        mood=mood,
        industry=industry,
        length_category=length_cat,
    )


def _extract_keywords(text: str) -> list[str]:
    """简单关键词提取（无需外部依赖）"""
    # 停用词
    stop_words = set("的了是在有我你他她它们这那个一不也和与或但而为以从到")
    # 用标点分词
    segments = re.split(r'[，。！？、；：\u201c\u201d\u2018\u2019（）\s,.\-!?;:()\[\]{}]', text)
    words = []
    for seg in segments:
        seg = seg.strip()
        if len(seg) >= 2 and not all(c in stop_words for c in seg):
            words.append(seg)

    # 去重保序
    seen = set()
    unique = []
    for w in words:
        if w not in seen:
            seen.add(w)
            unique.append(w)
    return unique


def match_methods(
    analysis: CopyAnalysis,
    usage: str,
    brand_tone: str,
) -> list[tuple[ImageMethod, float]]:
    """匹配选图方法，返回 (方法, 得分) 列表"""
    scores: dict[str, float] = {}

    # 1. 场景维度加分
    scene_methods = SCENE_TO_METHODS.get(usage, SCENE_TO_METHODS["其他"])
    for i, m_name in enumerate(scene_methods):
        scores[m_name] = scores.get(m_name, 0) + (3 - i) * 2  # 越靠前分越高

    # 2. 品牌调性维度加分
    tone_methods = TONE_TO_METHODS.get(brand_tone, TONE_TO_METHODS["其他"])
    for i, m_name in enumerate(tone_methods):
        scores[m_name] = scores.get(m_name, 0) + (2 - i) * 1.5

    # 3. 情绪匹配加分
    mood_method_map = {
        "激情": ["3B选图原则", "色彩心理学选图法"],
        "温暖": ["情感共鸣选图法", "故事性选图法"],
        "理性": ["简单直白选图法", "对比与层次选图法"],
        "紧迫": ["简单直白选图法", "色彩心理学选图法"],
        "幽默": ["3B选图原则", "故事性选图法"],
        "高级": ["原创差异化选图法", "文字主视觉法"],
        "平静": ["情感共鸣选图法", "风格统一选图法"],
        "励志": ["故事性选图法", "文字主视觉法"],
    }
    for m_name in mood_method_map.get(analysis.mood, []):
        scores[m_name] = scores.get(m_name, 0) + 2

    # 4. 如果文案是标题级别，给文字主视觉法加分
    if analysis.length_category == "标题":
        scores["文字主视觉法"] = scores.get("文字主视觉法", 0) + 3

    # 构造结果
    method_map = {m.name: m for m in IMAGE_METHODS}
    result = []
    for m_name, score in sorted(scores.items(), key=lambda x: -x[1]):
        if m_name in method_map:
            result.append((method_map[m_name], score))

    # 确保至少有 3 个方法
    if len(result) < 3:
        for m in IMAGE_METHODS:
            if m.name not in scores:
                result.append((m, 0.5))
            if len(result) >= 5:
                break

    return result[:5]


def match_layouts(
    analysis: CopyAnalysis,
    usage: str,
    methods: list[tuple[ImageMethod, float]],
) -> list[tuple[LayoutTemplate, float]]:
    """匹配版式方案"""
    scores: dict[str, float] = {}

    # 1. 场景维度
    scene_layouts = SCENE_TO_LAYOUTS.get(usage, SCENE_TO_LAYOUTS["其他"])
    for i, l_name in enumerate(scene_layouts):
        scores[l_name] = scores.get(l_name, 0) + (3 - i) * 2.5

    # 2. 文案长度维度
    length_layouts = LENGTH_TO_LAYOUTS.get(analysis.length_category, LENGTH_TO_LAYOUTS["短文案"])
    for i, l_name in enumerate(length_layouts):
        scores[l_name] = scores.get(l_name, 0) + (3 - i) * 2

    # 3. 方法兼容性加分
    method_names = [m.name for m, _ in methods[:3]]
    layout_map = {lt.name: lt for lt in LAYOUT_TEMPLATES}
    for lt in LAYOUT_TEMPLATES:
        compatibility = sum(1 for bm in lt.best_methods if bm in method_names)
        scores[lt.name] = scores.get(lt.name, 0) + compatibility * 1.5

    result = []
    for l_name, score in sorted(scores.items(), key=lambda x: -x[1]):
        if l_name in layout_map:
            result.append((layout_map[l_name], score))

    return result[:4]


def generate_image_directions(
    layout: LayoutTemplate,
    method: ImageMethod,
    analysis: CopyAnalysis,
    brand_tone: str,
) -> list[str]:
    """为每张图生成选图方向"""
    directions = []
    keywords = "、".join(analysis.keywords[:3]) if analysis.keywords else "核心概念"
    num = layout.num_images if isinstance(layout.num_images, int) else 1

    if layout.code == "A":  # 单张大图
        if method.name == "3B选图原则":
            directions.append(f"一张融合3B元素（与'{keywords}'相关的人物/婴儿/动物形象）的场景图，画面有吸引力且与品牌调性一致")
        elif method.name == "文字主视觉法":
            directions.append(f"将核心文案做成视觉主体，用字体设计/3D造型表现'{keywords}'的概念")
        elif method.name == "故事性选图法":
            directions.append(f"一张带有动作瞬间或悬念感的画面，暗示与'{keywords}'相关的故事")
        else:
            directions.append(f"一张清晰传达'{keywords}'核心信息的图片，风格与{brand_tone}调性一致")

    elif layout.code == "B":  # 双图对比
        directions.append(f"图1: 展示问题/使用前的场景（与'{keywords}'的痛点相关）")
        directions.append(f"图2: 展示解决方案/使用后的效果（突出'{keywords}'的价值）")

    elif layout.code == "C":  # 三图叙事
        kw_list = analysis.keywords[:3] if len(analysis.keywords) >= 3 else analysis.keywords + ["核心价值"]
        directions.append(f"图1: 起点/背景 — 展示'{kw_list[0]}'的起源或问题")
        directions.append(f"图2: 过程/转折 — 展示'{kw_list[1] if len(kw_list) > 1 else kw_list[0]}'的变化")
        directions.append(f"图3: 结果/高潮 — 展示'{kw_list[2] if len(kw_list) > 2 else kw_list[0]}'的最终呈现")

    elif layout.code == "D":  # 四图矩阵
        for i in range(4):
            directions.append(f"图{i+1}: 从不同角度/场景展示'{keywords}'的第{i+1}个侧面")

    elif layout.code == "E":  # 六图长卷
        for i in range(6):
            directions.append(f"图{i+1}: '{keywords}'品牌故事的第{i+1}个篇章")

    elif layout.code == "F":  # 九宫格
        directions.append(f"中心图: '{keywords}'的核心视觉（产品主图或品牌标识）")
        directions.append("四角图: 4个使用场景或产品细节")
        directions.append("四边图: 补充信息（文字卡片、氛围图、用户评价等）")

    elif layout.code == "G":  # 文字画
        directions.append(f"将文案核心语句做成视觉主体，用字体设计表现'{keywords}'的概念。背景可用纯色/渐变/纹理")

    return directions


def generate_plan(
    copy_text: str,
    usage: str = "社交媒体帖子",
    brand_tone: str = "其他",
    output_json: bool = False,
) -> str | dict:
    """
    核心函数：生成完整配图方案。

    Args:
        copy_text: 广告文案内容
        usage: 用途场景
        brand_tone: 品牌调性
        output_json: 是否输出JSON格式

    Returns:
        格式化的方案报告字符串，或JSON字典
    """
    # 第一步：文案分析
    analysis = analyze_copy(copy_text)

    # 第二步：匹配方法
    methods = match_methods(analysis, usage, brand_tone)

    # 第三步：匹配版式
    layouts = match_layouts(analysis, usage, methods)

    # 第四步：生成方案
    plans: list[ImagePlan] = []
    color_base = TONE_TO_COLORS.get(brand_tone, "根据文案情绪选择")

    for i, (layout, l_score) in enumerate(layouts[:3]):
        # 为每个版式选择最佳匹配方法
        best_method = methods[0][0]
        for m, _ in methods:
            if m.name in layout.best_methods:
                best_method = m
                break

        directions = generate_image_directions(layout, best_method, analysis, brand_tone)
        rating = max(1, min(5, int(5 - i * 1.2)))

        # 风格参考
        style_map = {
            "激情": "高饱和度、动感构图、鲜艳色彩",
            "温暖": "暖色调胶片感、柔和自然光",
            "理性": "冷色调、几何构图、干净利落",
            "紧迫": "高对比度、红色/橙色突出、紧凑构图",
            "幽默": "明亮活泼、夸张表情、对比反差",
            "高级": "低饱和度、大量留白、精致细节",
            "平静": "淡雅色调、舒展构图、意境留白",
            "励志": "明亮向上、仰角拍摄、天空/远方元素",
        }
        style_ref = style_map.get(analysis.mood, "根据品牌调性选择合适的视觉风格")

        # 文字叠加建议
        if layout.code == "G":
            text_overlay = "文字本身就是主体，用字体大小/粗细/颜色变化创造视觉层次"
        elif layout.code in ("A", "B"):
            text_overlay = "在画面留白处叠加核心文案，字体颜色与背景形成对比"
        else:
            text_overlay = "每张图可配简短标注，整体文案放在首图或尾图"

        # 执行提示
        execution_tips = f"优先使用{best_method.name}的核心原则选图。{best_method.key_points[0]}。{best_method.caution}。"

        plan = ImagePlan(
            plan_name=f"{layout.name} + {best_method.name}",
            rating=rating,
            layout=layout.name,
            layout_desc=layout.description,
            image_directions=directions,
            color_suggestion=f"主色调: {color_base}（基于{brand_tone}调性）",
            style_reference=style_ref,
            text_overlay=text_overlay,
            execution_tips=execution_tips,
        )
        plans.append(plan)

    report = PlanReport(
        analysis=analysis,
        usage=usage,
        brand_tone=brand_tone,
        primary_plan=plans[0] if plans else None,
        alternate_plans=plans[1:] if len(plans) > 1 else [],
    )

    if output_json:
        return _report_to_dict(report)
    return _format_report(report)


def _report_to_dict(report: PlanReport) -> dict:
    """将报告转为字典（JSON输出用）"""
    def plan_to_dict(p: ImagePlan) -> dict:
        return {
            "plan_name": p.plan_name,
            "rating": p.rating,
            "layout": p.layout,
            "layout_desc": p.layout_desc,
            "image_directions": p.image_directions,
            "color_suggestion": p.color_suggestion,
            "style_reference": p.style_reference,
            "text_overlay": p.text_overlay,
            "execution_tips": p.execution_tips,
        }

    return {
        "analysis": {
            "text": report.analysis.text,
            "char_count": report.analysis.char_count,
            "keywords": report.analysis.keywords,
            "mood": report.analysis.mood,
            "industry": report.analysis.industry,
            "length_category": report.analysis.length_category,
        },
        "usage": report.usage,
        "brand_tone": report.brand_tone,
        "primary_plan": plan_to_dict(report.primary_plan) if report.primary_plan else None,
        "alternate_plans": [plan_to_dict(p) for p in report.alternate_plans],
        "checklist": [
            "这张图表达了核心信息吗？",
            "是否干扰了用户注意力？",
            "与品牌调性一致吗？",
            "在手机端清晰吗？",
            "是否有足够的信息层次？",
            "色彩搭配是否和谐？",
        ],
    }


def _format_report(report: PlanReport) -> str:
    """格式化输出报告"""
    a = report.analysis
    stars = lambda n: "★" * n + "☆" * (5 - n)

    lines = []
    lines.append("═" * 55)
    lines.append("📋 配图方案报告")
    lines.append("═" * 55)
    lines.append("")
    lines.append("【文案分析】")
    lines.append(f"  • 文案内容：{a.text}")
    lines.append(f"  • 字数：{a.char_count} 字（{a.length_category}）")
    lines.append(f"  • 情绪基调：{a.mood}")
    lines.append(f"  • 所属行业：{a.industry}")
    lines.append(f"  • 核心关键词：{'、'.join(a.keywords) if a.keywords else '（未提取到）'}")
    lines.append("")
    lines.append(f"【用途场景】{report.usage}")
    lines.append(f"【品牌调性】{report.brand_tone}")

    def _format_plan(plan: ImagePlan, prefix: str) -> list[str]:
        pl = []
        pl.append("")
        pl.append("─" * 55)
        pl.append(f"{prefix}：{plan.plan_name}（推荐指数：{stars(plan.rating)}）")
        pl.append("─" * 55)
        pl.append(f"  版式：{plan.layout_desc}")
        pl.append("  选图方向：")
        for d in plan.image_directions:
            pl.append(f"    • {d}")
        pl.append(f"  色彩建议：{plan.color_suggestion}")
        pl.append(f"  风格参考：{plan.style_reference}")
        pl.append(f"  文字叠加：{plan.text_overlay}")
        pl.append(f"  执行提示：{plan.execution_tips}")
        return pl

    if report.primary_plan:
        lines.extend(_format_plan(report.primary_plan, "🏆 首选方案"))

    for i, plan in enumerate(report.alternate_plans):
        lines.extend(_format_plan(plan, f"📌 备选方案 {i + 1}"))

    lines.append("")
    lines.append("═" * 55)
    lines.append("✅ 自检清单")
    lines.append("═" * 55)
    for item in [
        "这张图表达了核心信息吗？",
        "是否干扰了用户注意力？",
        "与品牌调性一致吗？",
        "在手机端清晰吗？",
        "是否有足够的信息层次？",
        "色彩搭配是否和谐？",
    ]:
        lines.append(f"  □ {item}")
    lines.append("═" * 55)

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# CLI 交互
# ═══════════════════════════════════════════════════════════════════════════════

USAGE_OPTIONS = [
    "朋友圈广告", "公众号头图", "信息流广告", "电商主图",
    "品牌海报", "小红书帖子", "社交媒体帖子", "产品详情页", "其他",
]

TONE_OPTIONS = [
    "高端奢华", "年轻活力", "专业可信", "温暖亲和", "科技未来", "自然健康", "其他",
]


def interactive_mode():
    """交互式模式"""
    print()
    print("═" * 55)
    print("  🎨 广告文案智能配图方案生成器 v1.0")
    print("  Smart Image Planner")
    print("═" * 55)
    print()

    # 输入文案
    print("📝 请输入广告文案（输入空行结束）：")
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)
    copy_text = "\n".join(lines).strip()

    if not copy_text:
        print("❌ 文案不能为空")
        return

    # 选择用途
    print()
    print("📌 请选择用途场景：")
    for i, opt in enumerate(USAGE_OPTIONS, 1):
        print(f"  {i}. {opt}")
    try:
        choice = int(input("请输入编号 [1-9]: ").strip())
        usage = USAGE_OPTIONS[choice - 1]
    except (ValueError, IndexError):
        usage = "社交媒体帖子"
        print(f"  → 默认选择：{usage}")

    # 选择品牌调性
    print()
    print("🎯 请选择品牌调性：")
    for i, opt in enumerate(TONE_OPTIONS, 1):
        print(f"  {i}. {opt}")
    try:
        choice = int(input("请输入编号 [1-7]: ").strip())
        brand_tone = TONE_OPTIONS[choice - 1]
    except (ValueError, IndexError):
        brand_tone = "其他"
        print(f"  → 默认选择：{brand_tone}")

    # 生成方案
    print()
    print("⏳ 正在分析文案并生成配图方案...")
    print()

    result = generate_plan(copy_text, usage, brand_tone)
    print(result)


def main():
    parser = argparse.ArgumentParser(
        description="广告文案智能配图方案生成器 — Smart Image Planner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python smart_image_planner.py
  python smart_image_planner.py --copy "每一杯都是致敬" --usage "公众号头图" --tone "温暖亲和"
  python smart_image_planner.py --copy "限时五折" --usage "信息流广告" --json
        """,
    )
    parser.add_argument("--copy", type=str, help="广告文案内容")
    parser.add_argument("--usage", type=str, default="社交媒体帖子",
                        choices=USAGE_OPTIONS, help="用途场景")
    parser.add_argument("--tone", type=str, default="其他",
                        choices=TONE_OPTIONS, help="品牌调性")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出")

    args = parser.parse_args()

    if args.copy:
        result = generate_plan(args.copy, args.usage, args.tone, output_json=args.json)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(result)
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
