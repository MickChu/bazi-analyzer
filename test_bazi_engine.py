#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bazi_engine.py 单元测试

测试覆盖：
- 纳音五行查询
- 空亡/旬空计算
- 结构化输出 to_dict() / to_json()
- 四柱排盘（含纳音和空亡）
- 神煞系统(上)：天乙贵人、文昌贵人、太极贵人、学堂词馆
"""

import sys
import os
import json

# 确保可以 import bazi_engine
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bazi_engine import (
    BaziCalculator, BaziAnalyzer, ShenshaCalculator,
    NAYIN, NAYIN_WUXING, XUNKONG,
    TIANGAN, DIZHI, TIANGAN_WUXING,
)


def test_nayin_table():
    """测试：纳音五行表完整性"""
    # 六十甲子应全部覆盖
    for i in range(60):
        gz = TIANGAN[i % 10] + DIZHI[i % 12]
        assert gz in NAYIN, f"缺少 {gz} 的纳音"
        assert NAYIN[gz] in NAYIN_WUXING, f"缺少 {NAYIN[gz]} 的五行"
    print("✅ test_nayin_table: 六十甲子纳音完整覆盖")


def test_get_nayin():
    """测试：get_nayin() 方法"""
    calc = BaziCalculator()
    
    # 甲子乙丑海中金
    result = calc.get_nayin("甲子")
    assert result["nayin"] == "海中金"
    assert result["wuxing"] == "金"

    # 丙午丁未天河水
    result = calc.get_nayin("丙午")
    assert result["nayin"] == "天河水"
    assert result["wuxing"] == "水"

    # 庚申辛酉石榴木
    result = calc.get_nayin("庚申")
    assert result["nayin"] == "石榴木"
    assert result["wuxing"] == "木"

    print("✅ test_get_nayin: 纳音查询正确")


def test_xunkong_table():
    """测试：空亡表完整性"""
    for i in range(60):
        gz = TIANGAN[i % 10] + DIZHI[i % 12]
        assert gz in XUNKONG, f"缺少 {gz} 的空亡"
        assert len(XUNKONG[gz]) == 2, f"{gz} 空亡数据格式错误"
    print("✅ test_xunkong_table: 六十甲子空亡完整覆盖")


def test_get_xunkong():
    """测试：get_xunkong() 方法"""
    calc = BaziCalculator()

    # 甲子旬 → 戌亥空
    for gz in ["甲子", "乙丑", "丙寅", "丁卯", "戊辰", "己巳", "庚午", "辛未", "壬申", "癸酉"]:
        result = calc.get_xunkong(gz)
        assert set(result) == {"戌", "亥"}, f"{gz} 空亡应为戌亥，实际 {result}"

    # 甲寅旬 → 子丑空
    for gz in ["甲寅", "乙卯", "丙辰", "丁巳", "戊午", "己未", "庚申", "辛酉", "壬戌", "癸亥"]:
        result = calc.get_xunkong(gz)
        assert set(result) == {"子", "丑"}, f"{gz} 空亡应为子丑，实际 {result}"

    print("✅ test_get_xunkong: 空亡计算正确")


def test_calculate_sizhu_extended():
    """测试：扩展排盘（含纳音和空亡）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")

    # 基础字段
    assert "year" in sz
    assert "month" in sz
    assert "day" in sz
    assert "hour" in sz

    # 纳音字段
    assert "year_nayin" in sz, "缺少 year_nayin"
    assert "month_nayin" in sz, "缺少 month_nayin"
    assert "day_nayin" in sz, "缺少 day_nayin"
    assert "hour_nayin" in sz, "缺少 hour_nayin"

    for key in ["year_nayin", "month_nayin", "day_nayin", "hour_nayin"]:
        assert "nayin" in sz[key], f"{key} 缺少 nayin"
        assert "wuxing" in sz[key], f"{key} 缺少 wuxing"

    # 空亡字段
    assert "xunkong" in sz, "缺少 xunkong"
    assert isinstance(sz["xunkong"], list)
    assert len(sz["xunkong"]) == 2, f"空亡应为2个，实际 {len(sz['xunkong'])}"

    print(f"✅ test_calculate_sizhu_extended: 扩展排盘正常")
    print(f"   1990-06-15 12:00 男")
    print(f"   年柱: {sz['year']} 纳音: {sz['year_nayin']['nayin']}")
    print(f"   月柱: {sz['month']} 纳音: {sz['month_nayin']['nayin']}")
    print(f"   日柱: {sz['day']} 纳音: {sz['day_nayin']['nayin']}")
    print(f"   时柱: {sz['hour']} 纳音: {sz['hour_nayin']['nayin']}")
    print(f"   空亡: {sz['xunkong']}")


def test_to_dict():
    """测试：to_dict() 结构化输出"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    result = az.to_dict()

    # 验证顶层结构
    assert "命盘总览" in result
    assert "十神分析" in result
    assert "五行力量" in result
    assert "旺衰分析" in result
    assert "格局分析" in result
    assert "大运" in result

    # 验证命盘总览
    mp = result["命盘总览"]
    for pillar in ["年柱", "月柱", "日柱", "时柱"]:
        assert pillar in mp
        assert "干支" in mp[pillar]
        assert "纳音" in mp[pillar]
        assert "藏干" in mp[pillar]

    # 日柱标记
    assert mp["日柱"]["日主"] is True

    # 空亡
    assert "空亡" in mp
    assert len(mp["空亡"]) == 2

    # 旺衰
    assert "评分" in result["旺衰分析"]
    assert "结果" in result["旺衰分析"]

    # 格局
    assert "格局" in result["格局分析"]
    assert "喜用神" in result["格局分析"]
    assert "忌神" in result["格局分析"]
    assert "策略" in result["格局分析"]

    print("✅ test_to_dict: 结构化输出完整")


def test_to_json():
    """测试：to_json() JSON 输出"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    json_str = az.to_json()
    data = json.loads(json_str)

    assert "命盘总览" in data
    assert "十神分析" in data
    assert "旺衰分析" in data

    # 验证可以二次序列化
    json_str2 = az.to_json(indent=4)
    assert len(json_str2) > len(json_str)  # indent=4 应该有更多空白

    print("✅ test_to_json: JSON 输出正常")
    print(f"   JSON 长度: {len(json_str)} 字符")


def test_backward_compat():
    """测试：向后兼容性 — 不带纳音/空亡的旧数据仍可正常工作"""
    old_data = {
        "year": "庚午",
        "month": "壬午",
        "day": "辛亥",
        "hour": "甲午",
        "yuejian": "午",
        "dayun": [],
        "dayun_direction": "顺排",
    }
    az = BaziAnalyzer(old_data)

    # to_dict 不应崩溃
    result = az.to_dict()
    assert "命盘总览" in result

    # to_json 不应崩溃
    json_str = az.to_json()
    assert isinstance(json_str, str)

    print("✅ test_backward_compat: 向后兼容性正常")


# ============================================================
# v1.1.1 神煞系统（上）测试
# ============================================================

def test_tianyi_guiren():
    """测试：天乙贵人日干/年干双查"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    sc = ShenshaCalculator(sz)

    result = sc.tianyi_guiren()
    assert "日干查" in result
    assert "年干查" in result
    assert "贵人地支" in result
    assert "所在柱位" in result
    assert isinstance(result["贵人地支"], list)

    # 1990年6月15日12时 男: 年庚午, 月壬午, 日辛亥, 时甲午
    # 日干辛: 天乙贵人在寅/午
    # 年干庚: 天乙贵人在丑/未
    assert "午" in result["贵人地支"], f"日干辛应有贵人午，实际: {result['贵人地支']}"

    print(f"✅ test_tianyi_guiren: 天乙贵人计算正常")
    print(f"   日干辛: 贵人地支 {result['贵人地支']}")
    print(f"   日干查: {result['日干查']}")
    print(f"   年干查: {result['年干查']}")


def test_tianyi_table():
    """测试：天乙贵人表完整性 — 十天干全覆盖"""
    from bazi_engine import TIANGAN
    for gan in TIANGAN:
        assert gan in ShenshaCalculator._TIANYI, f"缺少 {gan} 天乙贵人"
        zhi_list = ShenshaCalculator._TIANYI[gan]
        assert len(zhi_list) == 2, f"{gan} 天乙贵人应为2个，实际 {len(zhi_list)}"
    print("✅ test_tianyi_table: 天乙贵人表完整覆盖十天干")


def test_wenchang_xueren():
    """测试：文昌贵人日干查"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1984, 2, 4, 8, "男")
    sc = ShenshaCalculator(sz)

    result = sc.wenchang_xueren()
    assert "文昌地支" in result
    assert "所在柱位" in result
    assert "有文昌" in result

    # 1984年2月4日8时 男: 年癸亥, 月乙丑, 日戊辰, 时丙辰
    # 日干戊: 文昌在申
    assert result["文昌地支"] == "申", f"日干戊文昌应为申，实际: {result['文昌地支']}"

    print(f"✅ test_wenchang_xueren: 文昌贵人计算正常")
    print(f"   日干戊: 文昌在{result['文昌地支']}, 有文昌={result['有文昌']}")


def test_wenchang_table():
    """测试：文昌贵人表完整性"""
    for gan in TIANGAN:
        assert gan in ShenshaCalculator._WENCHANG, f"缺少 {gan} 文昌"
        assert ShenshaCalculator._WENCHANG[gan] in DIZHI, \
            f"{gan} 文昌地支不在十二地支中"
    print("✅ test_wenchang_table: 文昌贵人表完整")


def test_taiji_guiren():
    """测试：太极贵人日干/年干双查"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    sc = ShenshaCalculator(sz)

    result = sc.taiji_guiren()
    assert "日干查" in result
    assert "年干查" in result
    assert "贵人地支" in result

    # 日干辛: 太极在寅/亥
    # 年干庚: 太极在寅/亥
    assert "寅" in result["贵人地支"] or "亥" in result["贵人地支"], \
        f"日干辛太极应有寅或亥，实际: {result['贵人地支']}"

    print(f"✅ test_taiji_guiren: 太极贵人计算正常")
    print(f"   日干辛: 太极地支 {result['贵人地支']}")
    print(f"   日干查: {result['日干查']}")


def test_taiji_table():
    """测试：太极贵人表完整性"""
    for gan in TIANGAN:
        assert gan in ShenshaCalculator._TAIJI, f"缺少 {gan} 太极贵人"
    # 戊己应有四季(4个)
    for gan in ["戊", "己"]:
        assert len(ShenshaCalculator._TAIJI[gan]) == 4, \
            f"{gan} 太极贵人应为4个(四季)，实际 {len(ShenshaCalculator._TAIJI[gan])}"
    print("✅ test_taiji_table: 太极贵人表完整")


def test_xuetang_ciguan():
    """测试：学堂词馆日干查"""
    calc = BaziCalculator()
    # 日干甲 → 学堂亥, 词馆寅
    sz = calc.calculate_sizhu(1984, 2, 2, 8, "男")
    sc = ShenshaCalculator(sz)

    result = sc.xuetang_ciguan()
    assert "学堂" in result
    assert "词馆" in result
    assert "所在地支" in result["学堂"]
    assert "有学堂" in result["学堂"]
    assert "有词馆" in result["词馆"]

    print(f"✅ test_xuetang_ciguan: 学堂词馆计算正常")
    print(f"   学堂: {result['学堂']}")
    print(f"   词馆: {result['词馆']}")


def test_xuetang_ciguan_table():
    """测试：学堂词馆表完整性"""
    for gan in TIANGAN:
        assert gan in ShenshaCalculator._XUETANG, f"缺少 {gan} 学堂"
        assert ShenshaCalculator._XUETANG[gan] in DIZHI, \
            f"{gan} 学堂地支不在十二地支中"
        assert gan in ShenshaCalculator._CIGUAN, f"缺少 {gan} 词馆"
        assert ShenshaCalculator._CIGUAN[gan] in DIZHI, \
            f"{gan} 词馆地支不在十二地支中"
    print("✅ test_xuetang_ciguan_table: 学堂词馆表完整")


def test_get_shensha_integration():
    """测试：BaziAnalyzer.get_shensha() 集成入口 (v1.1.2 11神煞)"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    result = az.get_shensha()
    assert "详细" in result
    assert "汇总" in result

    detail = result["详细"]
    for name in ["天乙贵人", "文昌贵人", "太极贵人", "学堂词馆",
                 "桃花", "羊刃", "驿马", "华盖", "将星", "孤辰寡宿", "红鸾天喜"]:
        assert name in detail, f"缺少 {name}"
        assert "data" in detail[name], f"{name} 缺少 data"
        assert "吉凶" in detail[name], f"{name} 缺少 吉凶"

    # 验证天乙贵人 data 结构
    ty = detail["天乙贵人"]["data"]
    assert "日干查" in ty
    assert "年干查" in ty

    # 验证汇总
    summary = result["汇总"]
    assert "吉神命中" in summary
    assert "凶煞命中" in summary
    assert "总计" in summary

    print("✅ test_get_shensha_integration: 集成入口正常 (v1.1.2 11神煞)")


def test_to_dict_with_shensha():
    """测试：to_dict() 包含完整11神煞数据"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    result = az.to_dict()
    assert "神煞" in result, "to_dict 应包含 神煞 字段"
    shensha = result["神煞"]
    assert "详细" in shensha
    assert "汇总" in shensha
    detail = shensha["详细"]
    for name in ["天乙贵人", "文昌贵人", "太极贵人", "学堂词馆",
                 "桃花", "羊刃", "驿马", "华盖", "将星", "孤辰寡宿", "红鸾天喜"]:
        assert name in detail, f"to_dict 神煞缺少 {name}"

    print("✅ test_to_dict_with_shensha: to_dict 包含完整11神煞数据")


def test_shensha_summary_accuracy():
    """测试：神煞汇总命中判定精确（v1.2.2 修复参考地支误判）

    1990-06-15 12:00 男命：日干辛、年干庚，四支午未未午。
    - 天乙贵人：日干查（午）命中、年干查（未）命中 → 应命中
    - 太极贵人：日干辛查寅亥，四支均无 → 不应命中
    - 华盖：日支未查未 → 应命中

    修复前 `贵人地支` 非空列表被误判为命中，导致太极贵人错误入列。
    """
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    summary = az.get_shensha()["汇总"]
    assert "天乙贵人" in summary["吉神命中"]
    assert "华盖" in summary["吉神命中"]
    assert "太极贵人" not in summary["吉神命中"], \
        "太极贵人四支无寅亥，不应命中"
    assert summary["总计"] == len(summary["吉神命中"]) + \
        len(summary["中性命中"]) + len(summary["凶煞命中"])

    print("✅ test_shensha_summary_accuracy: 神煞汇总判定精确（参考地支不再误判）")


# ============================================================
# v1.1.3 胎元 + 命宫 测试
# ============================================================

def test_taiyuan():
    """测试：get_taiyuan() 胎元计算"""
    calc = BaziCalculator()

    # 胎元 = 月干顺推一位 + 月支顺推三位
    assert calc.get_taiyuan("甲子") == "乙卯", "甲子月胎元应为乙卯"
    assert calc.get_taiyuan("丙寅") == "丁巳", "丙寅月胎元应为丁巳"
    assert calc.get_taiyuan("庚申") == "辛亥", "庚申月胎元应为辛亥"
    # 边界：癸亥月 → 甲寅（天干地支均回环）
    assert calc.get_taiyuan("癸亥") == "甲寅", "癸亥月胎元应为甲寅"

    print("✅ test_taiyuan: 胎元计算正确（月干+1、月支+3）")


def test_minggong():
    """测试：get_minggong() 命宫计算（月支起子时逆数至生时）"""
    calc = BaziCalculator()

    # 甲子月甲子时 → 命宫在子
    assert calc.get_minggong("甲子", "甲子") == "子", "子月子时命宫应为子"
    # 丙寅月甲午时 → 命宫在申
    assert calc.get_minggong("丙寅", "甲午") == "申", "寅月午时命宫应为申"
    # 子月丑时 → 命宫在亥（逆数一位）
    assert calc.get_minggong("甲子", "乙丑") == "亥", "子月丑时命宫应为亥"

    print("✅ test_minggong: 命宫计算正确（月支起子逆数至生时）")


def test_calculate_sizhu_with_taiyuan_minggong():
    """测试：扩展排盘包含胎元/命宫及纳音"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")

    # 字段存在性
    assert "taiyuan" in sz, "缺少 taiyuan"
    assert "minggong" in sz, "缺少 minggong"
    assert "taiyuan_nayin" in sz, "缺少 taiyuan_nayin"
    assert "minggong_nayin" in sz, "缺少 minggong_nayin"

    # 干支格式（2字符）
    assert len(sz["taiyuan"]) == 2
    assert len(sz["minggong"]) == 2

    # 1990-06-15 12时 男（v1.3.0 起月柱按节气精确为壬午）:
    # 月柱壬午 → 胎元癸酉；命宫戊子
    assert sz["taiyuan"] == "癸酉", f"月柱壬午胎元应为癸酉，实际 {sz['taiyuan']}"
    assert sz["minggong"] == "戊子", f"命宫应为戊子，实际 {sz['minggong']}"

    # 纳音
    assert sz["taiyuan_nayin"]["nayin"] == "剑锋金"
    assert sz["minggong_nayin"]["nayin"] == "霹雳火"

    print(f"✅ test_calculate_sizhu_with_taiyuan_minggong: 排盘含胎元命宫")
    print(f"   胎元: {sz['taiyuan']} ({sz['taiyuan_nayin']['nayin']})")
    print(f"   命宫: {sz['minggong']} ({sz['minggong_nayin']['nayin']})")


def test_to_dict_with_taiyuan_minggong():
    """测试：to_dict() 包含胎元/命宫字段（干支/藏干/纳音/十神）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    result = az.to_dict()
    mp = result["命盘总览"]

    # 命盘总览含胎元/命宫
    assert "胎元" in mp, "命盘总览缺少胎元"
    assert "命宫" in mp, "命盘总览缺少命宫"

    for name in ["胎元", "命宫"]:
        fu = mp[name]
        for key in ["干支", "天干", "地支", "五行", "阴阳", "藏干", "纳音", "十神"]:
            assert key in fu, f"{name} 缺少 {key}"
        assert fu["干支"], f"{name} 干支为空"
        assert fu["纳音"].get("nayin"), f"{name} 纳音为空"
        assert isinstance(fu["藏干"], list) and len(fu["藏干"]) > 0, f"{name} 藏干为空"
        assert fu["十神"], f"{name} 十神为空"

    # 十神分析含胎元/命宫
    tg = result["十神分析"]["天干十神"]
    assert "胎元干" in tg
    assert "命宫干" in tg
    dg = result["十神分析"]["地支藏干十神"]
    assert "胎元支" in dg
    assert "命宫支" in dg

    # 1990-06-15 日主辛，胎元干癸、命宫干戊
    # 注：十神沿用代码库现有约定（印/食伤阴阳判定，将在 v1.3.2 统一修正）
    assert tg["胎元干"] == "伤官", f"胎元干癸应为伤官，实际 {tg['胎元干']}"
    assert tg["命宫干"] == "偏印", f"命宫干戊应为偏印，实际 {tg['命宫干']}"

    print("✅ test_to_dict_with_taiyuan_minggong: to_dict 包含胎元命宫完整信息")


def test_taiyuan_minggong_backward_compat():
    """测试：旧数据（无胎元/命宫）to_dict 不崩溃"""
    old_data = {
        "year": "庚午",
        "month": "壬午",
        "day": "辛亥",
        "hour": "甲午",
        "yuejian": "午",
        "dayun": [],
        "dayun_direction": "顺排",
    }
    az = BaziAnalyzer(old_data)
    result = az.to_dict()

    mp = result["命盘总览"]
    assert mp["胎元"]["干支"] == ""
    assert mp["命宫"]["干支"] == ""

    print("✅ test_taiyuan_minggong_backward_compat: 旧数据兼容正常")


# ============================================================
# v1.1.4 身宫 + 五行力量加权量化评分 测试
# ============================================================

def test_shengong():
    """测试：get_shengong() 身宫计算（月支起子时顺数至生时）"""
    calc = BaziCalculator()

    # 子月子时 → 身宫在子
    assert calc.get_shengong("甲子", "甲子") == "子", "子月子时身宫应为子"
    # 子月丑时 → 身宫在丑（顺数一位）
    assert calc.get_shengong("甲子", "乙丑") == "丑", "子月丑时身宫应为丑"
    # 寅月午时 → 身宫在申（寅+午顺数）
    assert calc.get_shengong("丙寅", "甲午") == "申", "寅月午时身宫应为申"
    # 与命宫对照：子月丑时命宫在亥（逆数）、身宫在丑（顺数）
    assert calc.get_minggong("甲子", "乙丑") == "亥", "子月丑时命宫应为亥"

    print("✅ test_shengong: 身宫计算正确（月支起子顺数至生时）")


def test_calculate_sizhu_with_shengong():
    """测试：扩展排盘包含身宫及纳音"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")

    assert "shengong" in sz, "缺少 shengong"
    assert "shengong_nayin" in sz, "缺少 shengong_nayin"
    assert len(sz["shengong"]) == 2

    # 1990-06-15 12时 男（v1.3.0 起月柱壬午）: 月柱壬午、时柱甲午 → 身宫戊子
    assert sz["shengong"] == "戊子", f"身宫应为戊子，实际 {sz['shengong']}"
    assert sz["shengong_nayin"]["nayin"] == "霹雳火"

    print(f"✅ test_calculate_sizhu_with_shengong: 排盘含身宫")
    print(f"   身宫: {sz['shengong']} ({sz['shengong_nayin']['nayin']})")


def test_to_dict_with_shengong():
    """测试：to_dict() 包含身宫字段（干支/藏干/纳音/十神）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    result = az.to_dict()
    mp = result["命盘总览"]
    assert "身宫" in mp, "命盘总览缺少身宫"

    sg = mp["身宫"]
    for key in ["干支", "天干", "地支", "五行", "阴阳", "藏干", "纳音", "十神"]:
        assert key in sg, f"身宫缺少 {key}"
    assert sg["干支"] == "戊子"
    assert sg["纳音"]["nayin"] == "霹雳火"
    assert isinstance(sg["藏干"], list) and len(sg["藏干"]) > 0
    assert sg["十神"]

    # 十神分析含身宫
    tg = result["十神分析"]["天干十神"]
    assert "身宫干" in tg
    assert tg["身宫干"] == "偏印", f"身宫干戊应为偏印，实际 {tg['身宫干']}"
    dg = result["十神分析"]["地支藏干十神"]
    assert "身宫支" in dg

    print("✅ test_to_dict_with_shengong: to_dict 包含身宫完整信息")


def test_get_wuxing_score():
    """测试：get_wuxing_score() 五行力量加权量化评分"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    result = az.get_wuxing_score()
    for key in ["得分", "占比", "最强五行", "最弱五行", "明细"]:
        assert key in result, f"缺少 {key}"

    score = result["得分"]
    for wx in ["金", "木", "水", "火", "土"]:
        assert wx in score, f"缺少 {wx}"

    # 1990-06-15 庚午 壬午 辛未 甲午：火最旺、水最弱
    assert abs(score["金"] - 2.0) < 0.01, f"金得分应为2.0，实际 {score['金']}"
    assert abs(score["木"] - 1.3) < 0.01, f"木得分应为1.3，实际 {score['木']}"
    assert abs(score["水"] - 1.0) < 0.01, f"水得分应为1.0，实际 {score['水']}"
    assert abs(score["火"] - 5.1) < 0.01, f"火得分应为5.1，实际 {score['火']}"
    assert abs(score["土"] - 2.8) < 0.01, f"土得分应为2.8，实际 {score['土']}"
    assert result["最强五行"] == "火"
    assert result["最弱五行"] == "水"

    # 占比总和约 100
    assert abs(sum(result["占比"].values()) - 100.0) < 1.0

    print("✅ test_get_wuxing_score: 五行加权得分正确")
    print(f"   得分: {score}")
    print(f"   最强: {result['最强五行']}, 最弱: {result['最弱五行']}")


def test_wuxing_score_weight_rules():
    """测试：五行加权规则（天干1、本气1、中气0.6、余气0.3、月令1.5）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)
    result = az.get_wuxing_score()
    details = result["明细"]

    # 明细总数：4天干 + 9藏干 + 1月令 = 14（月支午藏2干，日支未藏3干）
    assert len(details) == 14, f"明细应为14条，实际 {len(details)}"
    assert any("+1.0" in d for d in details), "缺少本气权重1.0"
    assert any("+0.6" in d for d in details), "缺少中气权重0.6"
    assert any("+0.3" in d for d in details), "缺少余气权重0.3"
    assert any("+1.5" in d for d in details), "缺少月令权重1.5"
    assert any("月令" in d for d in details), "缺少月令加成明细"

    print("✅ test_wuxing_score_weight_rules: 加权规则正确（1/0.6/0.3/1.5）")


def test_shengong_wuxing_backward_compat():
    """测试：旧数据（无身宫）to_dict 不崩溃且加权得分正常"""
    old_data = {
        "year": "庚午",
        "month": "壬午",
        "day": "辛亥",
        "hour": "甲午",
        "yuejian": "午",
        "dayun": [],
        "dayun_direction": "顺排",
    }
    az = BaziAnalyzer(old_data)
    result = az.to_dict()

    assert result["命盘总览"]["身宫"]["干支"] == ""
    assert "加权得分" in result["五行力量"]
    assert "得分" in result["五行力量"]["加权得分"]

    print("✅ test_shengong_wuxing_backward_compat: 旧数据兼容正常")


def test_analyze_liunian():
    """测试：analyze_liunian() 流年概览（天干十神 + 地支冲合）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    # 1990-06-15 12时 男: 日主辛金、日支未、月支午。
    # 2026 丙午年：丙火克辛金（正官）；午与日支未六合；午与月支午同（伏吟，不计冲合）。
    item = az.analyze_liunian(2026)
    assert item["年份"] == 2026
    assert item["干支"] == "丙午"
    assert item["十神"] == "正官", f"丙午年十神应为正官，实际 {item['十神']}"
    assert item["日支关系"] == "日支六合"
    assert "日支未合" in item["命局冲合"]
    assert "月支未合" not in item["命局冲合"]  # 月支为午，与流年午非合

    # 与日支无冲合的年份
    item2 = az.analyze_liunian(2028)
    assert item2["干支"] == "戊申"
    assert item2["日支关系"] == "无冲合"

    print("✅ test_analyze_liunian: 流年概览（十神 + 冲合）正确")


def test_get_liunian_overview():
    """测试：get_liunian_overview() 流年概览列表（含虚岁）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    overview = az.get_liunian_overview(2026, count=3)
    assert len(overview) == 3
    assert overview[0]["年份"] == 2026
    assert overview[0]["虚岁"] == 37  # 2026 - 1990 + 1
    assert overview[2]["年份"] == 2028

    # to_dict() 应包含流年概览
    result = az.to_dict()
    assert "流年概览" in result
    assert len(result["流年概览"]) >= 3

    print("✅ test_get_liunian_overview: 流年概览列表（含虚岁）正确")


def test_dayun_data():
    """测试：大运数据 8 步、每步含干支与起止年龄"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")

    assert "dayun" in sz and len(sz["dayun"]) == 8
    for dy in sz["dayun"]:
        assert len(dy["ganzhi"]) == 2
        assert dy["start_age"] < dy["end_age"]

    print("✅ test_dayun_data: 大运数据 8 步完整")


# ============================================================
# v1.3.0 节气精确化 + 大运起运年龄精确计算 测试
# ============================================================

def test_get_jieqi_datetime():
    """测试：get_jieqi_datetime() 精确节气时刻（误差 < 1 小时）"""
    from datetime import datetime, timedelta
    calc = BaziCalculator()

    # 2024 立春：官方约 2024-02-04 16:26（北京时间）
    lichun = calc.get_jieqi_datetime(2024, "立春")
    ref_lichun = datetime(2024, 2, 4, 16, 26, 0)
    assert abs((lichun - ref_lichun).total_seconds()) < 3600, f"立春偏差过大: {lichun}"

    # 2024 冬至：官方约 2024-12-21 17:20（北京时间）
    dongzhi = calc.get_jieqi_datetime(2024, "冬至")
    ref_dongzhi = datetime(2024, 12, 21, 17, 20, 0)
    assert abs((dongzhi - ref_dongzhi).total_seconds()) < 3600, f"冬至偏差过大: {dongzhi}"

    # 缓存：同一节气应返回同一时刻
    assert calc.get_jieqi_datetime(2024, "立春") == lichun

    # 未知节气名应抛 ValueError
    try:
        calc.get_jieqi_datetime(2024, "不存在")
        assert False, "未知节气应抛 ValueError"
    except ValueError:
        pass

    print("✅ test_get_jieqi_datetime: 节气精确计算（误差<1小时）")
    print(f"   2024 立春: {lichun}")
    print(f"   2024 冬至: {dongzhi}")


def test_determine_year_ganzhi():
    """测试：determine_year_ganzhi() 以立春为年柱分界"""
    calc = BaziCalculator()

    # 立春（2024-02-04 16:17）前出生 → 癸卯年（2023）
    assert calc.determine_year_ganzhi(2024, 2, 3, 12) == "癸卯", \
        f"立春前应为癸卯年，实际 {calc.determine_year_ganzhi(2024, 2, 3, 12)}"
    # 立春后出生 → 甲辰年（2024）
    assert calc.determine_year_ganzhi(2024, 2, 5, 12) == "甲辰", \
        f"立春后应为甲辰年，实际 {calc.determine_year_ganzhi(2024, 2, 5, 12)}"

    print("✅ test_determine_year_ganzhi: 年柱以立春精确分界")


def test_determine_yuejian_precise():
    """测试：determine_yuejian_precise() 以节气精确分界月建"""
    calc = BaziCalculator()

    # 芒种（2024-06-05 11:59）前 → 巳月；后 → 午月
    assert calc.determine_yuejian_precise(2024, 6, 4, 12) == "巳", \
        f"芒种前应为巳月，实际 {calc.determine_yuejian_precise(2024, 6, 4, 12)}"
    assert calc.determine_yuejian_precise(2024, 6, 6, 12) == "午", \
        f"芒种后应为午月，实际 {calc.determine_yuejian_precise(2024, 6, 6, 12)}"

    # 立春前 → 丑月；后 → 寅月
    assert calc.determine_yuejian_precise(2024, 2, 3, 12) == "丑", \
        f"立春前应为丑月，实际 {calc.determine_yuejian_precise(2024, 2, 3, 12)}"
    assert calc.determine_yuejian_precise(2024, 2, 5, 12) == "寅", \
        f"立春后应为寅月，实际 {calc.determine_yuejian_precise(2024, 2, 5, 12)}"

    print("✅ test_determine_yuejian_precise: 月建以节气精确分界")


def test_calculate_qiyun_age():
    """测试：calculate_qiyun_age() 起运年龄（距节天数÷3，精确到月）"""
    calc = BaziCalculator()

    # 1990-06-15 12时 男（庚午阳年男 → 顺排，距下个节「小暑」约 22.21 天）
    qiyun = calc.calculate_qiyun_age(1990, 6, 15, 12, "男")
    assert qiyun["方向"] == "顺排"
    assert qiyun["节气"] == "小暑"
    assert qiyun["岁"] == 7, f"起运岁应为7，实际 {qiyun['岁']}"
    assert qiyun["虚岁"] == 8, f"起运虚岁应为8，实际 {qiyun['虚岁']}"
    assert 0 <= qiyun["月"] < 12, f"起运月应在0-11，实际 {qiyun['月']}"
    assert 20 < qiyun["距节天数"] < 24, f"距节天数应约22天，实际 {qiyun['距节天数']}"

    # 阴年女命也应顺排（阴年女顺排、阳年女逆排）
    # 1991 辛未（阴年）女 → 顺排
    qiyun2 = calc.calculate_qiyun_age(1991, 6, 15, 12, "女")
    assert qiyun2["方向"] == "顺排", f"阴年女应顺排，实际 {qiyun2['方向']}"
    # 阳年女命逆排
    qiyun3 = calc.calculate_qiyun_age(1990, 6, 15, 12, "女")
    assert qiyun3["方向"] == "逆排", f"阳年女应逆排，实际 {qiyun3['方向']}"

    print("✅ test_calculate_qiyun_age: 起运年龄精确计算（距节÷3）")
    print(f"   1990-06-15 男: {qiyun}")


def test_dayun_uses_precise_qiyun():
    """测试：大运起运年龄采用精确起运虚岁（而非固定 3+10n）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")

    assert "qiyun" in sz, "缺少 qiyun 字段"
    assert sz["qiyun"]["虚岁"] == 8
    assert sz["dayun"][0]["start_age"] == 8, \
        f"首步大运起运年龄应为8，实际 {sz['dayun'][0]['start_age']}"
    assert sz["dayun"][1]["start_age"] == 18

    print("✅ test_dayun_uses_precise_qiyun: 大运起运年龄采用精确虚岁")


def test_dayun_dizhi_mod_fix():
    """测试：逆排大运地支回环取模修复（%12 而非 %10）"""
    calc = BaziCalculator()
    # 阳年女命逆排：首步大运地支应为月支前一位
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "女")
    # 月支午，逆排首步大运地支应为巳
    assert sz["dayun"][0]["ganzhi"][1] == "巳", \
        f"逆排首步地支应为巳，实际 {sz['dayun'][0]['ganzhi']}"

    print("✅ test_dayun_dizhi_mod_fix: 逆排大运地支回环正确")


def _mk(day_gan, day_zhi, year, month, hour, yuejian):
    """构造命盘字典辅助函数（供从格测试使用）"""
    return {"day": (day_gan, day_zhi), "year": year, "month": month,
            "hour": hour, "yuejian": yuejian}


def test_analyze_congge_zhuanwang():
    """测试：五专旺格（润下/炎上/曲直/从革/稼穑）"""
    cases = [
        ("壬", "子", "润下格"),   # 水专旺
        ("丙", "午", "炎上格"),   # 火专旺
        ("甲", "寅", "曲直格"),   # 木专旺
        ("庚", "申", "从革格"),   # 金专旺
        ("戊", "戌", "稼穑格"),   # 土专旺
    ]
    for gan, zhi, expected in cases:
        wx = {"壬": "水", "丙": "火", "甲": "木", "庚": "金", "戊": "土"}[gan]
        # 全盘同一五行：四柱干支皆为该行
        # 用该行的比劫地支即可（本气同五行）
        sizhu = _mk(gan, zhi, (gan, zhi), (gan, zhi), (gan, zhi), zhi)
        r = BaziAnalyzer(sizhu).analyze_congge()
        assert r["是否从格"] is True, f"{gan} 应成专旺格"
        assert r["格局"] == expected, f"{gan}({wx}) 应判为 {expected}，实际 {r['格局']}"
    print("✅ test_analyze_congge_zhuanwang: 五专旺格判定正确")


def test_analyze_congge_congwang():
    """测试：从旺格（比劫成势、无官杀）"""
    # 甲木日主：三柱木 + 一柱火（食伤），无金（官杀）
    sizhu = _mk("甲", "寅", ("甲", "寅"), ("丙", "午"), ("甲", "寅"), "寅")
    r = BaziAnalyzer(sizhu).analyze_congge()
    assert r["是否从格"] is True
    assert r["格局"] == "从旺格"
    assert set(r["喜用神"]) == {"木", "水"}
    print("✅ test_analyze_congge_congwang: 从旺格判定正确")


def test_analyze_congge_congqiang():
    """测试：从强格（印比两旺、印重于比劫）"""
    # 甲木日主：印（水）重于比劫（木）
    sizhu = _mk("甲", "寅", ("壬", "子"), ("壬", "子"), ("壬", "子"), "子")
    r = BaziAnalyzer(sizhu).analyze_congge()
    assert r["是否从格"] is True
    assert r["格局"] == "从强格"
    print("✅ test_analyze_congge_congqiang: 从强格判定正确")


def test_analyze_congge_congsha():
    """测试：从杀格（官杀独旺）"""
    # 甲木日主：满盘金（官杀）
    sizhu = _mk("甲", "寅", ("庚", "申"), ("庚", "申"), ("庚", "申"), "申")
    r = BaziAnalyzer(sizhu).analyze_congge()
    assert r["是否从格"] is True
    assert r["格局"] == "从杀格"
    assert set(r["喜用神"]) == {"土", "金"}  # 财生官杀
    print("✅ test_analyze_congge_congsha: 从杀格判定正确")


def test_analyze_congge_conger():
    """测试：从儿格（食伤独旺）"""
    # 甲木日主：满盘火（食伤）
    sizhu = _mk("甲", "寅", ("丙", "午"), ("丙", "午"), ("丙", "午"), "午")
    r = BaziAnalyzer(sizhu).analyze_congge()
    assert r["是否从格"] is True
    assert r["格局"] == "从儿格"
    assert set(r["喜用神"]) == {"火", "土"}  # 食伤生财
    print("✅ test_analyze_congge_conger: 从儿格判定正确")


def test_analyze_congge_congcai():
    """测试：从财格（财星独旺）"""
    # 甲木日主：满盘土（财）
    sizhu = _mk("甲", "寅", ("戊", "戌"), ("戊", "戌"), ("戊", "戌"), "戌")
    r = BaziAnalyzer(sizhu).analyze_congge()
    assert r["是否从格"] is True
    assert r["格局"] == "从财格"
    assert set(r["喜用神"]) == {"火", "土"}
    print("✅ test_analyze_congge_congcai: 从财格判定正确")


def test_analyze_congge_congshi():
    """测试：从势格（财官食伤混杂、无单一主导）"""
    # 甲木日主：金火土各半，混杂无主导
    sizhu = _mk("甲", "寅", ("庚", "申"), ("丙", "午"), ("戊", "戌"), "申")
    r = BaziAnalyzer(sizhu).analyze_congge()
    assert r["是否从格"] is True
    assert r["格局"] == "从势格"
    print("✅ test_analyze_congge_congshi: 从势格判定正确")


def test_analyze_congge_normal():
    """测试：非从格（正常命局按扶抑取用）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    r = BaziAnalyzer(sz).analyze_congge()
    assert r["是否从格"] is False
    assert r["格局"] == "非从格"
    assert r["从格类型"] == "非从格"
    print("✅ test_analyze_congge_normal: 非从格判定正确")


def test_to_dict_with_congge():
    """测试：to_dict() 集成从格判定字段"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    d = BaziAnalyzer(sz).to_dict()
    assert "从格判定" in d["格局分析"], "to_dict 格局分析缺少从格判定"
    cg = d["格局分析"]["从格判定"]
    assert "是否从格" in cg
    assert "格局" in cg
    assert "喜用神" in cg
    print("✅ test_to_dict_with_congge: to_dict 已集成从格判定")


# ============================================================
# v1.3.2 调候用神 + 流年深度分析 测试
# ============================================================

def test_get_tiaohou_yongsh():
    """测试：get_tiaohou_yongsh() 调候用神查表（日干×月令）"""
    cases = [
        ("甲", "寅", ["丙", "癸"]),        # 春初甲木，寒木向阳
        ("乙", "巳", ["癸"]),               # 孟夏乙木，喜水润泽
        ("庚", "巳", ["壬", "丙"]),          # 孟夏庚金，火旺喜壬水丙火
        ("壬", "子", ["戊", "丙"]),          # 仲冬壬水，寒水喜戊土丙火
        ("戊", "辰", ["甲", "丙", "癸"]),     # 季春戊土，疏土暖土润土
    ]
    for gan, yuejian, expected in cases:
        sizhu = _mk(gan, yuejian, (gan, yuejian), (gan, yuejian), (gan, yuejian), yuejian)
        r = BaziAnalyzer(sizhu).get_tiaohou_yongsh()
        assert r["日干"] == gan
        assert r["月令"] == yuejian
        assert r["调候用神"] == expected, \
            f"{gan}日{yuejian}月 应为 {expected}，实际 {r['调候用神']}"
        assert set(r["调候五行"]) == set(TIANGAN_WUXING[g] for g in expected)
    print("✅ test_get_tiaohou_yongsh: 调候用神查表正确")


def test_tiaohou_table_complete():
    """测试：调候用神表完整覆盖 10 天干 × 12 月令"""
    for gan in TIANGAN:
        for zhi in DIZHI:
            sizhu = _mk(gan, zhi, (gan, zhi), (gan, zhi), (gan, zhi), zhi)
            r = BaziAnalyzer(sizhu).get_tiaohou_yongsh()
            assert r["调候用神"], f"缺少 {gan}日 {zhi}月 的调候用神"
            for g in r["调候用神"]:
                assert g in TIANGAN, f"{gan}日{zhi}月 调候用神含非法天干 {g}"
    print("✅ test_tiaohou_table_complete: 10×12 调候表完整覆盖")


def test_analyze_liunian_deep():
    """测试：analyze_liunian_deep() 深度流年分析结构"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    az = BaziAnalyzer(sz)

    r = az.analyze_liunian_deep(2026)
    assert r["年份"] == 2026
    assert r["干支"] == "丙午"
    assert r["天干"]["十神"] == "正官"  # 丙火克辛金 → 正官
    assert isinstance(r["天干"]["作用"], list) and len(r["天干"]["作用"]) >= 1
    assert isinstance(r["地支"]["作用"], list)
    assert isinstance(r["岁运并临"], bool)
    assert isinstance(r["天克地冲"], list)
    assert r["综合断语"]
    print("✅ test_analyze_liunian_deep: 深度流年分析结构正确")


def test_analyze_liunian_deep_tianke_dichong():
    """测试：天克地冲判定（流年天干克日干 + 流年地支冲日支）"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")  # 辛未日
    az = BaziAnalyzer(sz)
    # 1997 丁丑：丁火克辛金（天克），丑冲未（地冲）→ 天克地冲日柱
    r = az.analyze_liunian_deep(1997)
    assert r["干支"] == "丁丑"
    assert "日柱" in r["天克地冲"], \
        f"1997丁丑应天克地冲日柱，实际 {r['天克地冲']}"
    print("✅ test_analyze_liunian_deep_tianke_dichong: 天克地冲判定正确")


def test_analyze_liunian_deep_suiyunbinglin():
    """测试：岁运并临判定（流年干支 == 大运干支）"""
    data = _mk("甲", "子", ("甲", "子"), ("丙", "午"), ("甲", "子"), "子")
    data["birth_year"] = 1970
    data["dayun"] = [{"ganzhi": "庚午", "start_age": 20, "end_age": 29}]
    # 1990 庚午年，虚岁 1990-1970+1=21，正处庚午大运 → 岁运并临
    r = BaziAnalyzer(data).analyze_liunian_deep(1990)
    assert r["干支"] == "庚午"
    assert r["岁运并临"] is True
    print("✅ test_analyze_liunian_deep_suiyunbinglin: 岁运并临判定正确")


def test_get_comprehensive_yongsh():
    """测试：get_comprehensive_yongsh() 调候+扶抑 综合用神推荐"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    r = BaziAnalyzer(sz).get_comprehensive_yongsh()
    assert "扶抑用神" in r and "调候用神" in r
    assert "综合用神" in r and isinstance(r["综合用神"], list)
    assert "综合忌神" in r and "取用原则" in r and "说明" in r
    # 非从格命局：综合用神应包含扶抑用神
    for wx in r["扶抑用神"]["xishen"]:
        assert wx in r["综合用神"], f"综合用神应包含扶抑用神 {wx}"
    print("✅ test_get_comprehensive_yongsh: 综合用神推荐正确")


def test_to_dict_with_tiaohou_liunian_deep():
    """测试：to_dict() 集成调候用神/综合用神/流年深度分析"""
    calc = BaziCalculator()
    sz = calc.calculate_sizhu(1990, 6, 15, 12, "男")
    d = BaziAnalyzer(sz).to_dict()
    assert "调候用神" in d["格局分析"], "格局分析缺少调候用神"
    assert "综合用神" in d["格局分析"], "格局分析缺少综合用神"
    assert "调候用神" in d["格局分析"]["综合用神"]
    assert "流年深度分析" in d, "to_dict 缺少流年深度分析"
    deep = d["流年深度分析"]
    assert "天克地冲" in deep and "岁运并临" in deep
    print("✅ test_to_dict_with_tiaohou_liunian_deep: to_dict 已集成新功能")


if __name__ == "__main__":
    print("=" * 60)
    print("bazi_engine.py 单元测试 — v1.1.0 新增功能")
    print("=" * 60)
    print()

    tests = [
        test_nayin_table,
        test_get_nayin,
        test_xunkong_table,
        test_get_xunkong,
        test_calculate_sizhu_extended,
        test_to_dict,
        test_to_json,
        test_backward_compat,
        # v1.1.1 神煞系统（上）
        test_tianyi_table,
        test_tianyi_guiren,
        test_wenchang_table,
        test_wenchang_xueren,
        test_taiji_table,
        test_taiji_guiren,
        test_xuetang_ciguan_table,
        test_xuetang_ciguan,
        test_get_shensha_integration,
        test_to_dict_with_shensha,
        # v1.2.2 神煞汇总命中判定修复
        test_shensha_summary_accuracy,
        # v1.1.3 胎元 + 命宫
        test_taiyuan,
        test_minggong,
        test_calculate_sizhu_with_taiyuan_minggong,
        test_to_dict_with_taiyuan_minggong,
        test_taiyuan_minggong_backward_compat,
        # v1.1.4 身宫 + 五行力量加权评分
        test_shengong,
        test_calculate_sizhu_with_shengong,
        test_to_dict_with_shengong,
        test_get_wuxing_score,
        test_wuxing_score_weight_rules,
        test_shengong_wuxing_backward_compat,
        # v1.2.3 大运 + 流年概览
        test_analyze_liunian,
        test_get_liunian_overview,
        test_dayun_data,
        # v1.3.0 节气精确化 + 大运起运年龄精确计算
        test_get_jieqi_datetime,
        test_determine_year_ganzhi,
        test_determine_yuejian_precise,
        test_calculate_qiyun_age,
        test_dayun_uses_precise_qiyun,
        test_dayun_dizhi_mod_fix,
        # v1.3.1 从格判定
        test_analyze_congge_zhuanwang,
        test_analyze_congge_congwang,
        test_analyze_congge_congqiang,
        test_analyze_congge_congsha,
        test_analyze_congge_conger,
        test_analyze_congge_congcai,
        test_analyze_congge_congshi,
        test_analyze_congge_normal,
        test_to_dict_with_congge,
        # v1.3.2 调候用神 + 流年深度分析
        test_get_tiaohou_yongsh,
        test_tiaohou_table_complete,
        test_analyze_liunian_deep,
        test_analyze_liunian_deep_tianke_dichong,
        test_analyze_liunian_deep_suiyunbinglin,
        test_get_comprehensive_yongsh,
        test_to_dict_with_tiaohou_liunian_deep,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"💥 {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print()
    print("=" * 60)
    print(f"结果: {passed}/{passed+failed} 通过, {failed} 失败")
    print("=" * 60)

    sys.exit(0 if failed == 0 else 1)
