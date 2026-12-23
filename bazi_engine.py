#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
子平命理规则引擎 - 独立模块
包含所有命理计算与分析逻辑，不依赖任何外部服务或API

可被任何程序 import 使用：
    from bazi_engine import BaziCalculator, BaziAnalyzer, get_shishen
"""

import math
from datetime import datetime, timedelta

try:
    import ephem
    _EPHEM_AVAILABLE = True
except ImportError:  # 可选依赖，缺失时回退到低精度天文近似
    ephem = None
    _EPHEM_AVAILABLE = False

# ============================================================
# 基础数据定义
# ============================================================

# 天干
TIANGAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]

# 地支
DIZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 天干五行
TIANGAN_WUXING = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火",
    "戊": "土", "己": "土", "庚": "金", "辛": "金",
    "壬": "水", "癸": "水"
}

# 天干阴阳
TIANGAN_YINYANG = {
    "甲": "阳", "乙": "阴", "丙": "阳", "丁": "阴",
    "戊": "阳", "己": "阴", "庚": "阳", "辛": "阴",
    "壬": "阳", "癸": "阴"
}

# 地支五行
DIZHI_WUXING = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木",
    "辰": "土", "巳": "火", "午": "火", "未": "土",
    "申": "金", "酉": "金", "戌": "土", "亥": "水"
}

# 地支藏干
DIZHI_CANGGAN = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"],
    "卯": ["乙"], "辰": ["戊", "乙", "癸"], "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"], "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"],
    "酉": ["辛"], "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"]
}

# 地支六合
LIUHE = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]

# 地支六冲
LIUCHONG = [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]

# 地支三合
SANHE = {
    "水": ["申", "子", "辰"], "木": ["亥", "卯", "未"],
    "火": ["寅", "午", "戌"], "金": ["巳", "酉", "丑"]
}

# 地支三会
SANHUI = {
    "水": ["亥", "子", "丑"], "木": ["寅", "卯", "辰"],
    "火": ["巳", "午", "未"], "金": ["申", "酉", "戌"]
}

# ============================================================
# 二十四节气（太阳视黄经每15°为一个节气，春分0°起）
# ============================================================

# 节气名 → 太阳黄经（度）
JIEQI_DEG = {
    "春分": 0, "清明": 15, "谷雨": 30, "立夏": 45,
    "小满": 60, "芒种": 75, "夏至": 90, "小暑": 105,
    "大暑": 120, "立秋": 135, "处暑": 150, "白露": 165,
    "秋分": 180, "寒露": 195, "霜降": 210, "立冬": 225,
    "小雪": 240, "大雪": 255, "冬至": 270, "小寒": 285,
    "大寒": 300, "立春": 315, "雨水": 330, "惊蛰": 345,
}

# 十二「节」（月建分界点）→ 对应月建地支（立春建寅、惊蛰建卯……小寒建丑）
JIE_YUEJIAN = [
    ("立春", "寅"), ("惊蛰", "卯"), ("清明", "辰"), ("立夏", "巳"),
    ("芒种", "午"), ("小暑", "未"), ("立秋", "申"), ("白露", "酉"),
    ("寒露", "戌"), ("立冬", "亥"), ("大雪", "子"), ("小寒", "丑"),
]

# 各节气大致公历日期（月, 日），仅用于缩小搜索窗口
JIEQI_APPROX = {
    "春分": (3, 20), "清明": (4, 5), "谷雨": (4, 20), "立夏": (5, 6),
    "小满": (5, 21), "芒种": (6, 6), "夏至": (6, 21), "小暑": (7, 7),
    "大暑": (7, 23), "立秋": (8, 8), "处暑": (8, 23), "白露": (9, 8),
    "秋分": (9, 23), "寒露": (10, 8), "霜降": (10, 23), "立冬": (11, 7),
    "小雪": (11, 22), "大雪": (12, 7), "冬至": (12, 22), "小寒": (1, 6),
    "大寒": (1, 20), "立春": (2, 4), "雨水": (2, 19), "惊蛰": (3, 6),
}

# 北京时间与 UTC 的时差（小时）
_UTC_OFFSET = 8


# 五行生克关系
SHENG_WO = {"水": "金", "木": "水", "火": "木", "土": "火", "金": "土"}   # 生我者
WO_SHENG = {"金": "水", "水": "木", "木": "火", "火": "土", "土": "金"}   # 我生者
KE_WO = {"金": "火", "水": "土", "木": "金", "火": "水", "土": "木"}     # 克我者
WO_KE = {"火": "金", "土": "水", "金": "木", "水": "火", "木": "土"}     # 我克者


# ============================================================
# 十神计算
# ============================================================

def get_shishen(day_gan, target_gan):
    """
    计算十神关系（以日干为中心）

    Args:
        day_gan: 日干天干
        target_gan: 目标天干

    Returns:
        str: 十神名称（比肩/劫财/食神/伤官/偏财/正财/七杀/正官/偏印/正印）
    """
    day_wx = TIANGAN_WUXING[day_gan]
    day_yy = TIANGAN_YINYANG[day_gan]
    target_wx = TIANGAN_WUXING[target_gan]
    target_yy = TIANGAN_YINYANG[target_gan]
    same_yy = (day_yy == target_yy)

    if target_wx == SHENG_WO[day_wx]:
        return "正印" if same_yy else "偏印"
    elif target_wx == WO_SHENG[day_wx]:
        return "伤官" if same_yy else "食神"
    elif target_wx == KE_WO[day_wx]:
        return "七杀" if same_yy else "正官"
    elif target_wx == WO_KE[day_wx]:
        return "偏财" if same_yy else "正财"
    else:
        return "比肩" if same_yy else "劫财"


# ============================================================
# 天文辅助函数（节气精确计算）
# ============================================================

def _datetime_to_jd(dt):
    """naive datetime（北京时间）→ 儒略日(UT)"""
    dt_utc = dt - timedelta(hours=_UTC_OFFSET)
    y, m = dt_utc.year, dt_utc.month
    d = (dt_utc.day + dt_utc.hour / 24.0 + dt_utc.minute / 1440.0
         + dt_utc.second / 86400.0 + dt_utc.microsecond / 86400000000.0)
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def _jd_to_datetime(jd):
    """儒略日(UT) → naive datetime（北京时间）"""
    z = int(jd + 0.5)
    f = jd + 0.5 - z
    if z < 2299161:
        a = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - int(alpha / 4)
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day = b - d - int(30.6001 * e) + f
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    day_int = int(day)
    frac = day - day_int
    total_seconds = int(round(frac * 86400))
    if total_seconds >= 86400:
        total_seconds -= 86400
        day_int += 1
    hour = total_seconds // 3600
    minute = (total_seconds % 3600) // 60
    second = total_seconds % 60
    utc_dt = datetime(year, month, day_int, hour, minute, second)
    return utc_dt + timedelta(hours=_UTC_OFFSET)


def _sun_ecliptic_longitude(jd):
    """太阳视黄经（度，以当日平春分点为基准），jd 为儒略日(UT)"""
    t = (jd - 2451545.0) / 36525.0
    if _EPHEM_AVAILABLE:
        utc_dt = _jd_to_datetime(jd) - timedelta(hours=_UTC_OFFSET)
        sun = ephem.Sun()
        sun.compute(ephem.Date(utc_dt))
        # ephem 的黄经以 J2000.0 平春分点为基准，节气须以当日平春分点量起，
        # 需补回岁差（general precession in longitude），否则约产生 0.33°/百年的系统性偏差（≈8 小时）
        lon_j2000 = math.degrees(float(ephem.Ecliptic(sun).lon))
        precession_deg = (5029.0966 * t + 1.11113 * t * t) / 3600.0
        return (lon_j2000 + precession_deg) % 360.0
    # 低精度天文近似（Meeus 简化），时间误差通常 < 1 小时
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
    m = 357.52911 + 35999.05029 * t - 0.0001537 * t * t
    c = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(math.radians(m))
         + (0.019993 - 0.000101 * t) * math.sin(math.radians(2 * m))
         + 0.000289 * math.sin(math.radians(3 * m)))
    return (l0 + c) % 360.0


def _signed_lon_delta(jd, target_deg):
    """太阳黄经与目标黄经的带符号差（度），用于定位节气"""
    lon = _sun_ecliptic_longitude(jd)
    return ((lon - target_deg + 180.0) % 360.0) - 180.0


# ============================================================
# 四柱排盘计算器
# ============================================================

class BaziCalculator:
    """八字排盘计算器，支持从公历日期计算四柱、大运"""

    BASE_YEAR = 1984  # 甲子年

    def __init__(self):
        self._jieqi_cache = {}

    # --- 年柱 ---
    def get_year_ganzhi(self, year):
        """计算年柱干支"""
        offset = (year - self.BASE_YEAR) % 60
        return TIANGAN[offset % 10] + DIZHI[offset % 12]

    # --- 月柱（五虎遁） ---
    def get_month_ganzhi(self, year_gan, yuejian):
        """
        计算月柱干支

        Args:
            year_gan: 年干（如 '甲'）
            yuejian: 月建地支（如 '寅'）
        """
        _WUHU = {
            "甲": "丙", "己": "丙", "乙": "戊", "庚": "戊",
            "丙": "庚", "辛": "庚", "丁": "壬", "壬": "壬",
            "戊": "甲", "癸": "甲"
        }
        start_idx = TIANGAN.index(_WUHU[year_gan])
        yuejian_idx = DIZHI.index(yuejian)
        # 注意：月干偏移须先对 12 取模（子、丑月在寅之前，否则会错位）
        gan_idx = (start_idx + ((yuejian_idx - 2) % 12)) % 10
        return TIANGAN[gan_idx] + yuejian

    # --- 日柱 ---
    def get_day_ganzhi(self, year, month, day):
        """
        计算日柱干支
        基准日：1900-01-31 = 甲子日
        """
        base = datetime(1900, 1, 31)
        diff = (datetime(year, month, day) - base).days
        offset = diff % 60
        return TIANGAN[offset % 10] + DIZHI[offset % 12]

    # --- 时柱（五鼠遁） ---
    def get_hour_ganzhi(self, day_gan, hour):
        """
        计算时柱干支

        Args:
            day_gan: 日柱干支（如 '甲子'）
            hour: 小时（0-23）
        """
        _WUSHU = {
            "甲": "甲", "己": "甲", "乙": "丙", "庚": "丙",
            "丙": "戊", "辛": "戊", "丁": "庚", "壬": "庚",
            "戊": "壬", "癸": "壬"
        }
        ri_gan = day_gan[0]
        start_idx = TIANGAN.index(_WUSHU[ri_gan])

        if hour == 23 or hour == 0:
            shi_zhi = "子"
        else:
            shi_zhi = DIZHI[((hour + 1) // 2) % 12]

        gan_idx = (start_idx + DIZHI.index(shi_zhi)) % 10
        return TIANGAN[gan_idx] + shi_zhi

    # --- 月建 ---
    def determine_yuejian(self, year, month, day):
        """
        确定月建（按节气简化近似）
        注意：精确节气需天文算法，此为近似值
        """
        _JIEQI_DAY = {
            1: 4, 2: 4, 3: 5, 4: 5, 5: 5, 6: 6,
            7: 7, 8: 7, 9: 7, 10: 8, 11: 7, 12: 6
        }
        _YUEJIAN_BEFORE = {
            1: "丑", 2: "寅", 3: "卯", 4: "辰",
            5: "巳", 6: "午", 7: "未", 8: "申",
            9: "酉", 10: "戌", 11: "亥", 12: "子"
        }
        _YUEJIAN_AFTER = {
            1: "寅", 2: "卯", 3: "辰", 4: "巳",
            5: "午", 6: "未", 7: "申", 8: "酉",
            9: "戌", 10: "亥", 11: "子", 12: "丑"
        }
        if day >= _JIEQI_DAY.get(month, 4):
            return _YUEJIAN_AFTER[month]
        else:
            return _YUEJIAN_BEFORE[month]

    # --- 精确节气 ---
    def get_jieqi_datetime(self, year, jieqi_name):
        """
        计算指定公历年份内某节气的精确时刻（北京时间）

        依据：太阳视黄经每 15° 为一个节气；用 ephem 精确求解（误差秒级），
        无 ephem 时回退到低精度天文近似（误差仍 < 1 小时）。

        Args:
            year: 公历年份
            jieqi_name: 节气名（如 '立春'、'冬至'）

        Returns:
            datetime: 节气精确时刻（naive，北京时间）
        """
        if jieqi_name not in JIEQI_DEG:
            raise ValueError(f"未知节气：{jieqi_name}")
        key = (year, jieqi_name)
        if key in self._jieqi_cache:
            return self._jieqi_cache[key]

        target_deg = JIEQI_DEG[jieqi_name]
        approx_m, approx_d = JIEQI_APPROX[jieqi_name]
        # 从近似日期前 3 天开始，半天步长扫描定位跨越点，再二分求精
        start_dt = datetime(year, approx_m, approx_d, 12, 0, 0) - timedelta(days=3)
        t0 = _datetime_to_jd(start_dt)
        d0 = _signed_lon_delta(t0, target_deg)
        t1 = t0 + 0.5
        while True:
            d1 = _signed_lon_delta(t1, target_deg)
            if d0 < 0 <= d1:
                break
            t0, d0 = t1, d1
            t1 += 0.5
        for _ in range(40):
            mid = (t0 + t1) / 2.0
            if _signed_lon_delta(mid, target_deg) < 0:
                t0 = mid
            else:
                t1 = mid
        result = _jd_to_datetime((t0 + t1) / 2.0)
        self._jieqi_cache[key] = result
        return result

    # --- 精确年柱（立春分界） ---
    def determine_year_ganzhi(self, year, month, day, hour):
        """
        按立春精确时刻确定年柱干支

        依据：年柱以立春为界，立春前出生属上一年干支，立春后属当年干支。
        """
        birth_dt = datetime(year, month, day, hour)
        lichun = self.get_jieqi_datetime(year, "立春")
        effective_year = year if birth_dt >= lichun else year - 1
        return self.get_year_ganzhi(effective_year)

    # --- 精确月建（节令分界） ---
    def determine_yuejian_precise(self, year, month, day, hour):
        """
        按节令精确时刻确定月建地支

        依据：月建以十二「节」为界；收集出生年及上一年共 24 个节令时刻，
        取最近一个不晚于出生时刻的「节」所对应的月建。
        """
        birth_dt = datetime(year, month, day, hour)
        candidates = []
        for jie_name, yuejian in JIE_YUEJIAN:
            candidates.append((self.get_jieqi_datetime(year - 1, jie_name), yuejian))
            candidates.append((self.get_jieqi_datetime(year, jie_name), yuejian))
        passed = [item for item in candidates if item[0] <= birth_dt]
        return max(passed, key=lambda x: x[0])[1]

    # --- 起运年龄 ---
    def calculate_qiyun_age(self, year, month, day, hour, gender):
        """
        根据距节天数÷3 计算起运年龄（精确到几岁几个月）

        规则：阳年男/阴年女顺排，顺数至下一个节；阴年男/阳年女逆排，
        逆数至上一个节。三天折一年，一天折四个月。

        Returns:
            dict: {岁, 月, 虚岁, 距节天数, 节气, 方向}
        """
        year_gan = self.determine_year_ganzhi(year, month, day, hour)[0]
        year_yang = TIANGAN_YINYANG[year_gan] == "阳"
        is_male = gender == "男"
        forward = (year_yang and is_male) or (not year_yang and not is_male)

        birth_dt = datetime(year, month, day, hour)
        if forward:
            jie_times = []
            for jie_name, _ in JIE_YUEJIAN:
                jie_times.append((self.get_jieqi_datetime(year, jie_name), jie_name))
                jie_times.append((self.get_jieqi_datetime(year + 1, jie_name), jie_name))
            target = min([t for t in jie_times if t[0] > birth_dt], key=lambda x: x[0])
            days = (target[0] - birth_dt).total_seconds() / 86400.0
        else:
            jie_times = []
            for jie_name, _ in JIE_YUEJIAN:
                jie_times.append((self.get_jieqi_datetime(year - 1, jie_name), jie_name))
                jie_times.append((self.get_jieqi_datetime(year, jie_name), jie_name))
            target = max([t for t in jie_times if t[0] <= birth_dt], key=lambda x: x[0])
            days = (birth_dt - target[0]).total_seconds() / 86400.0

        qiyun_years = int(days / 3)          # 三天折一年
        remaining_days = days - qiyun_years * 3
        qiyun_months = int(remaining_days * 4)  # 一天折四个月

        return {
            "岁": qiyun_years,
            "月": qiyun_months,
            "虚岁": qiyun_years + 1,
            "距节天数": round(days, 2),
            "节气": target[1],
            "方向": "顺排" if forward else "逆排",
        }

    # --- 胎元 ---
    def get_taiyuan(self, month_ganzhi):
        """
        计算胎元（受胎月份的干支）

        依据：《渊海子平》胎元起法
        胎元 = 月干顺推一位 + 月支顺推三位
        例：月柱甲子 → 胎元乙卯（甲+1=乙，子+3=卯）

        Args:
            month_ganzhi: 月柱干支（如 '甲子'），2字符

        Returns:
            str: 胎元干支（如 '乙卯'）
        """
        gan_idx = TIANGAN.index(month_ganzhi[0])
        zhi_idx = DIZHI.index(month_ganzhi[1])
        return TIANGAN[(gan_idx + 1) % 10] + DIZHI[(zhi_idx + 3) % 12]

    # --- 命宫 ---
    def get_minggong(self, month_ganzhi, hour_ganzhi):
        """
        计算命宫地支

        依据：《渊海子平》《三命通会》命宫起法
        命宫 = 以月支起子时，逆数至生时，所至之支即命宫

        Args:
            month_ganzhi: 月柱干支（如 '甲子'）
            hour_ganzhi: 时柱干支（如 '丙子'）

        Returns:
            str: 命宫地支（如 '子'）
        """
        month_idx = DIZHI.index(month_ganzhi[1])
        hour_idx = DIZHI.index(hour_ganzhi[1])
        return DIZHI[(month_idx - hour_idx) % 12]

    # --- 身宫 ---
    def get_shengong(self, month_ganzhi, hour_ganzhi):
        """
        计算身宫地支

        依据：《三命通会》身宫起法
        身宫 = 以月支起子时，顺数至生时，所至之支即身宫
        （与命宫相对：命宫逆数、身宫顺数）

        Args:
            month_ganzhi: 月柱干支（如 '甲子'）
            hour_ganzhi: 时柱干支（如 '丙子'）

        Returns:
            str: 身宫地支（如 '子'）
        """
        month_idx = DIZHI.index(month_ganzhi[1])
        hour_idx = DIZHI.index(hour_ganzhi[1])
        return DIZHI[(month_idx + hour_idx) % 12]

    # --- 大运 ---
    def calculate_dayun(self, year_gan, month_gan, month_zhi, gender, birth_year,
                        count=8, qiyun_virtual_age=None):
        """
        计算大运

        Args:
            year_gan: 年干
            month_gan: 月干
            month_zhi: 月支
            gender: '男' 或 '女'
            birth_year: 出生年份（用于计算起运年龄）
            count: 大运步数，默认8步
            qiyun_virtual_age: 起运虚岁（由 calculate_qiyun_age 精确计算）
                               缺省时回退到 3+10n 的近似值
        """
        year_yang = TIANGAN_YINYANG[year_gan] == "阳"
        is_male = gender == "男"
        forward = (year_yang and is_male) or (not year_yang and not is_male)

        g_idx = TIANGAN.index(month_gan)
        z_idx = DIZHI.index(month_zhi)
        dayun = []

        for i in range(count):
            step = i + 1
            if forward:
                gi = (g_idx + step) % 10
                zi = (z_idx + step) % 12
            else:
                gi = (g_idx - step) % 10
                zi = (z_idx - step) % 12

            if qiyun_virtual_age is not None:
                start_age = qiyun_virtual_age + i * 10
            else:
                start_age = 3 + i * 10  # 简化近似：实际应按距节天数计算
            dayun.append({
                "ganzhi": TIANGAN[gi] + DIZHI[zi],
                "start_age": start_age,
                "end_age": start_age + 9,
            })

        return dayun, forward

    # --- 完整排盘 ---
    def calculate_sizhu(self, year, month, day, hour, gender):
        """
        从公历日期计算完整四柱命盘

        Args:
            year: 出生年
            month: 出生月（1-12）
            day: 出生日
            hour: 出生时（0-23）
            gender: '男' 或 '女'

        Returns:
            dict: 完整命盘数据
        """
        year_gz = self.determine_year_ganzhi(year, month, day, hour)
        yuejian = self.determine_yuejian_precise(year, month, day, hour)
        month_gz = self.get_month_ganzhi(year_gz[0], yuejian)
        day_gz = self.get_day_ganzhi(year, month, day)
        hour_gz = self.get_hour_ganzhi(day_gz, hour)

        qiyun = self.calculate_qiyun_age(year, month, day, hour, gender)
        dayun, forward = self.calculate_dayun(
            year_gz[0], month_gz[0], month_gz[1], gender, year,
            qiyun_virtual_age=qiyun["虚岁"]
        )

        return {
            "year": year_gz,
            "month": month_gz,
            "day": day_gz,
            "hour": hour_gz,
            "yuejian": yuejian,
            "dayun": dayun,
            "dayun_direction": "顺排" if forward else "逆排",
            "qiyun": qiyun,
        }


# ============================================================
# 命局分析器
# ============================================================

class BaziAnalyzer:
    """
    命局分析器，提供旺衰、格局、喜用神、性格等分析

    Usage:
        calc = BaziCalculator()
        sizhu = calc.calculate_sizhu(1990, 6, 15, 12, "男")
        analyzer = BaziAnalyzer(sizhu)
        ws = analyzer.analyze_wangshuai()
        xy = analyzer.determine_xiyong(ws)
    """

    def __init__(self, sizhu_data):
        """
        Args:
            sizhu_data: BaziCalculator.calculate_sizhu() 的返回值，
                        或包含 year/month/day/hour/yuejian/dayun 的字典
        """
        self.data = sizhu_data
        self.day_gan = sizhu_data["day"][0]
        self.day_zhi = sizhu_data["day"][1]

    # --- 五行分布 ---
    def get_wuxing_distribution(self):
        """统计命局五行分布（仅天干+地支本气，各8个位置）"""
        dist = {"金": 0, "木": 0, "水": 0, "火": 0, "土": 0}
        for gz in [self.data["year"], self.data["month"], self.data["day"], self.data["hour"]]:
            dist[TIANGAN_WUXING[gz[0]]] += 1
            dist[DIZHI_WUXING[gz[1]]] += 1
        return dist

    # --- 十神分布 ---
    def get_shishen_distribution(self):
        """统计十神分布（含地支藏干）"""
        dist = {}
        all_gans = [self.data["year"][0], self.data["month"][0],
                    self.data["day"][0], self.data["hour"][0]]
        for zhi in [self.data["year"][1], self.data["month"][1],
                    self.data["day"][1], self.data["hour"][1]]:
            all_gans.extend(DIZHI_CANGGAN[zhi])
        for gan in all_gans:
            ss = get_shishen(self.day_gan, gan)
            dist[ss] = dist.get(ss, 0) + 1
        return dist

    # --- 旺衰分析 ---
    def analyze_wangshuai(self):
        """
        日主旺衰判断（得令、得地、得势三维评分）

        Returns:
            dict: {score, result, details}
                score: 0-100+ 的旺衰评分
                result: "身强"/"中和偏强"/"中和偏弱"/"身弱"
                details: 评分明细列表
        """
        score = 0
        details = []
        day_wx = TIANGAN_WUXING[self.day_gan]
        yuejian_wx = DIZHI_WUXING[self.data["yuejian"]]

        # 1. 得令（月令）
        if yuejian_wx == day_wx:
            score += 30
            details.append(f"得令：月令{yuejian_wx}与日主同气，+30")
        elif yuejian_wx == SHENG_WO[day_wx]:
            score += 20
            details.append(f"得令：月令{yuejian_wx}生助日主，+20")
        else:
            details.append(f"不得令：月令{yuejian_wx}不助日主")

        # 2. 得地（地支藏干根气）
        for zhi in [self.data["year"][1], self.data["month"][1],
                    self.data["day"][1], self.data["hour"][1]]:
            for gan in DIZHI_CANGGAN[zhi]:
                if gan == self.day_gan:
                    score += 15
                    details.append(f"得地：{zhi}藏干含日主{self.day_gan}，+15")
                elif TIANGAN_WUXING[gan] == day_wx:
                    score += 8
                    details.append(f"得地：{zhi}藏干含同五行{gan}，+8")

        # 3. 得势（天干比劫）
        for gz in [self.data["year"], self.data["month"], self.data["hour"]]:
            if gz[0] == self.day_gan:
                score += 10
                details.append(f"得势：天干{gz[0]}即日主，+10")
            elif TIANGAN_WUXING[gz[0]] == day_wx:
                score += 5
                details.append(f"得势：天干{gz[0]}同五行，+5")

        if score >= 50:
            result = "身强"
        elif score >= 35:
            result = "中和偏强"
        elif score >= 25:
            result = "中和偏弱"
        else:
            result = "身弱"

        return {"score": score, "result": result, "details": details}

    # --- 喜用神 ---
    def determine_xiyong(self, wangshuai):
        """
        根据旺衰确定喜用神

        Args:
            wangshuai: analyze_wangshuai() 的返回值

        Returns:
            dict: {xishen: [...], jishen: [...], strategy: str}
        """
        day_wx = TIANGAN_WUXING[self.day_gan]

        if "身强" in wangshuai["result"]:
            xishen = [WO_KE[day_wx], WO_SHENG[day_wx], KE_WO[day_wx]]
            jishen = [SHENG_WO[day_wx], day_wx]
            strategy = "宜克泄耗，忌生扶"
        else:
            xishen = [SHENG_WO[day_wx], day_wx]
            jishen = [WO_KE[day_wx], WO_SHENG[day_wx], KE_WO[day_wx]]
            strategy = "宜生扶，忌克泄耗"

        return {"xishen": xishen, "jishen": jishen, "strategy": strategy}

    # --- 格局分析 ---
    def analyze_geju(self):
        """
        格局判断（月令透干 + 特殊组合检测）

        Returns:
            list[str]: 格局描述列表
        """
        geju = []
        yuejian = self.data["yuejian"]
        ss_dist = self.get_shishen_distribution()

        # 月令本气透干
        benqi = DIZHI_CANGGAN[yuejian][0]
        for gz in [self.data["year"], self.data["month"], self.data["day"], self.data["hour"]]:
            if gz[0] == benqi:
                ss = get_shishen(self.day_gan, gz[0])
                geju.append(f"月令{yuejian}本气{benqi}透出，可成{ss}格")

        # 特殊组合
        if ss_dist.get("伤官", 0) > 0 and ss_dist.get("正官", 0) > 0:
            geju.append("伤官见官组合，事业易有波折")
        if ss_dist.get("七杀", 0) > 0 and ss_dist.get("正印", 0) > 0:
            geju.append("杀印相生组合，有贵气")
        if ss_dist.get("正财", 0) > 0 and ss_dist.get("正官", 0) > 0:
            geju.append("财官相生组合，利于仕途")

        return geju or ["格局普通，以常规分析为主"]

    # --- 从格判定 ---
    def analyze_congge(self):
        """
        从格判定（v1.3.1）

        从格：命局五行高度集中于某一方，日主弃命从势、顺其旺势而行的特殊格局。
        与身强身弱的扶抑取用不同，从格成格后喜用神不再「平衡」，而是「顺从」。

        判定依据《子平真诠》从化章、《滴天髓》从象，按五行分布（8 个位置：
        四柱天干 + 四柱地支本气）划分生扶（比劫+印）与克泄耗（食伤+财+官杀）：

        - 五专旺格（润下/炎上/曲直/从革/稼穑）：日主一行专旺，
          比劫 >= 4、生扶 >= 7、官杀(克我) == 0
        - 从旺格：比劫成势，生扶 >= 6、官杀 == 0、比劫 >= 印
        - 从强格：印比两旺，生扶 >= 6、官杀 == 0、印 > 比劫
        - 从势格：日主无根，克泄耗 >= 6、生扶 <= 2，克泄耗混杂无单一主导
        - 从杀格：从势中官杀独旺；从儿格：食伤独旺；从财格：财星独旺

        Returns:
            dict: {
                "是否从格": bool,
                "从格类型": str,   # 五专旺格/从旺格/从强格/从势格/从杀格/从儿格/从财格/非从格
                "格局": str,       # 具体格局名（如「润下格」）
                "描述": str,
                "依据": list[str],
                "喜用神": list[str],  # 五行元素名
                "忌神": list[str],
            }
        """
        day_wx = TIANGAN_WUXING[self.day_gan]
        dist = self.get_wuxing_distribution()  # 8 位置五行分布

        sheng_wo = SHENG_WO[day_wx]   # 印（生我）
        wo_sheng = WO_SHENG[day_wx]   # 食伤（我生）
        wo_ke = WO_KE[day_wx]         # 财（我克）
        ke_wo = KE_WO[day_wx]         # 官杀（克我）

        bijie = dist.get(day_wx, 0)       # 比劫
        yin = dist.get(sheng_wo, 0)       # 印
        shishang = dist.get(wo_sheng, 0)  # 食伤
        cai = dist.get(wo_ke, 0)          # 财
        guansha = dist.get(ke_wo, 0)      # 官杀

        shengfu = bijie + yin                # 生扶
        ke_xie_hao = shishang + cai + guansha  # 克泄耗

        _ZHUANWANG = {"木": "曲直格", "火": "炎上格", "土": "稼穑格",
                      "金": "从革格", "水": "润下格"}

        # 1. 五专旺格：日主一行专旺（比劫成势 + 几乎无克泄耗 + 无官杀）
        if bijie >= 4 and shengfu >= 7 and guansha == 0:
            name = _ZHUANWANG.get(day_wx, "专旺格")
            return {
                "是否从格": True,
                "从格类型": "五专旺格",
                "格局": name,
                "描述": f"{name}：日主{self.day_gan}({day_wx})一行专旺，顺{day_wx}之势",
                "依据": [f"{day_wx}(比劫):{bijie}，{sheng_wo}(印):{yin}，生扶{shengfu}/8，官杀{ke_wo}:0"],
                "喜用神": [day_wx, sheng_wo],
                "忌神": [wo_sheng, wo_ke, ke_wo],
            }

        # 2. 从旺/从强格：生扶占绝对优势、无官杀
        if shengfu >= 6 and guansha == 0:
            if bijie >= yin:
                return {
                    "是否从格": True,
                    "从格类型": "从旺格",
                    "格局": "从旺格",
                    "描述": f"日主{self.day_gan}({day_wx})比劫成势，全局生扶无官杀，从旺而行",
                    "依据": [f"比劫{day_wx}:{bijie}，印{sheng_wo}:{yin}，生扶{shengfu}/8，官杀{ke_wo}:0"],
                    "喜用神": [day_wx, sheng_wo],
                    "忌神": [wo_sheng, wo_ke, ke_wo],
                }
            else:
                return {
                    "是否从格": True,
                    "从格类型": "从强格",
                    "格局": "从强格",
                    "描述": f"日主{self.day_gan}({day_wx})印比两旺，全局生扶无官杀，从强而行",
                    "依据": [f"印{sheng_wo}:{yin}，比劫{day_wx}:{bijie}，生扶{shengfu}/8，官杀{ke_wo}:0"],
                    "喜用神": [day_wx, sheng_wo],
                    "忌神": [wo_sheng, wo_ke, ke_wo],
                }

        # 3. 从势/从杀/从儿/从财格：克泄耗占绝对优势、日主无根
        if ke_xie_hao >= 6 and shengfu <= 2:
            groups = [
                (guansha, ke_wo, "从杀格", f"官杀{ke_wo}独旺"),
                (shishang, wo_sheng, "从儿格", f"食伤{wo_sheng}独旺"),
                (cai, wo_ke, "从财格", f"财星{wo_ke}独旺"),
            ]
            groups.sort(key=lambda x: x[0], reverse=True)
            top = groups[0]
            if top[0] >= 3 and top[0] > groups[1][0]:
                cong_type, cong_name = top[2], top[2]
                xishen = [wo_ke, ke_wo] if cong_type == "从杀格" else \
                         ([wo_sheng, wo_ke] if cong_type in ("从儿格", "从财格") else [])
                return {
                    "是否从格": True,
                    "从格类型": cong_type,
                    "格局": cong_name,
                    "描述": f"日主{self.day_gan}({day_wx})弱极无根，{top[3]}，{cong_name}成立",
                    "依据": [
                        f"生扶{day_wx}+{sheng_wo}:{shengfu}/8，克泄耗:{ke_xie_hao}/8",
                        f"官杀{ke_wo}:{guansha}，食伤{wo_sheng}:{shishang}，财{wo_ke}:{cai}",
                    ],
                    "喜用神": xishen,
                    "忌神": [day_wx, sheng_wo],
                }
            # 克泄耗混杂无单一主导 → 从势格
            return {
                "是否从格": True,
                "从格类型": "从势格",
                "格局": "从势格",
                "描述": f"日主{self.day_gan}({day_wx})弱极无根，财官食伤成势，从势而行",
                "依据": [
                    f"生扶{day_wx}+{sheng_wo}:{shengfu}/8，克泄耗:{ke_xie_hao}/8",
                    f"官杀{ke_wo}:{guansha}，食伤{wo_sheng}:{shishang}，财{wo_ke}:{cai}",
                ],
                "喜用神": [wo_sheng, wo_ke, ke_wo],
                "忌神": [day_wx, sheng_wo],
            }

        # 4. 非从格
        return {
            "是否从格": False,
            "从格类型": "非从格",
            "格局": "非从格",
            "描述": "日主有根有生扶，或生扶与克泄耗力量均衡，按扶抑取用",
            "依据": [
                f"生扶{day_wx}+{sheng_wo}:{shengfu}/8，克泄耗:{ke_xie_hao}/8",
                f"官杀{ke_wo}:{guansha}，食伤{wo_sheng}:{shishang}，财{wo_ke}:{cai}",
            ],
            "喜用神": [],
            "忌神": [],
        }

    # --- 性格分析 ---
    def analyze_xingge(self, wangshuai, xiyong):
        """
        核心性格断语（日主五行 + 身强身弱）

        Returns:
            dict: {base: {优点, 缺点}, tendency: str}
        """
        day_wx = TIANGAN_WUXING[self.day_gan]
        _XINGGE = {
            "木": {"优点": "仁慈正直，有进取心", "缺点": "固执己见，不善变通"},
            "火": {"优点": "热情开朗，富有感染力", "缺点": "急躁冲动，缺乏耐心"},
            "土": {"优点": "诚实守信，稳重踏实", "缺点": "保守固执，反应较慢"},
            "金": {"优点": "果断刚毅，讲义气", "缺点": "过于严苛，不善妥协"},
            "水": {"优点": "聪明灵活，善于应变", "缺点": "多变不定，缺乏定力"},
        }
        base = _XINGGE.get(day_wx, {"优点": "性格平和", "缺点": "无明显特征"})
        tendency = ("自我意识强，独立性强，但易刚愎自用"
                    if "身强" in wangshuai["result"]
                    else "性格随和，善于配合，但易优柔寡断")
        return {"base": base, "tendency": tendency}

    # --- 大运分析 ---
    def analyze_dayun(self, current_age=30):
        """
        大运走势分析

        Args:
            current_age: 当前年龄

        Returns:
            list[dict]: 每步大运的详情
        """
        result = []
        for dy in self.data.get("dayun", []):
            if dy["start_age"] <= current_age <= dy["end_age"]:
                status = "当前大运"
            elif dy["start_age"] > current_age:
                status = "未来大运"
            else:
                status = "已过大运"

            gan_wx = TIANGAN_WUXING[dy["ganzhi"][0]]
            zhi_wx = DIZHI_WUXING[dy["ganzhi"][1]]

            result.append({
                "ganzhi": dy["ganzhi"],
                "age_range": f"{dy['start_age']}-{dy['end_age']}岁",
                "status": status,
                "wuxing": f"{gan_wx}+{zhi_wx}",
            })
        return result

    # --- 流年概览 ---
    def analyze_liunian(self, year):
        """
        流年概览（单一年份）

        依据：流年天干以日干论十神，流年地支以日支论冲合。
        此为概览层：给出天干作用、地支作用、与命局四柱的冲合关系，
        深度分析（天干地支分别作用、岁运并临、天克地冲）将在 v1.3.2 实现。

        Args:
            year: 目标流年（公历年份，如 2026）

        Returns:
            dict: 流年概览
        """
        year_gz = BaziCalculator().get_year_ganzhi(year)
        gan, zhi = year_gz[0], year_gz[1]
        gan_wx = TIANGAN_WUXING.get(gan, "?")
        zhi_wx = DIZHI_WUXING.get(zhi, "?")

        # 天干作用：以日干论十神
        shishen = get_shishen(self.day_gan, gan) if self.day_gan else "—"

        # 地支作用：与日支的冲合
        day_zhi = self.day_zhi
        guanxi = []
        if day_zhi and zhi:
            pair = (day_zhi, zhi) if day_zhi <= zhi else (zhi, day_zhi)
            if pair in LIUHE:
                guanxi.append("日支六合")
            if (day_zhi, zhi) in LIUCHONG or (zhi, day_zhi) in LIUCHONG:
                guanxi.append("日支相冲")

        # 与命局四柱地支的冲合（简列命局中被冲/合的柱位）
        hits = []
        pillar_map = [
            ("年支", self.data.get("year", "")[1] if self.data.get("year") else ""),
            ("月支", self.data.get("month", "")[1] if self.data.get("month") else ""),
            ("日支", day_zhi),
            ("时支", self.data.get("hour", "")[1] if self.data.get("hour") else ""),
        ]
        for label, pz in pillar_map:
            if not pz:
                continue
            pair = (pz, zhi) if pz <= zhi else (zhi, pz)
            rel = []
            if pair in LIUHE:
                rel.append("合")
            if (pz, zhi) in LIUCHONG or (zhi, pz) in LIUCHONG:
                rel.append("冲")
            if rel:
                hits.append(f"{label}{pz}{'、'.join(rel)}")

        return {
            "年份": year,
            "干支": year_gz,
            "天干五行": gan_wx,
            "地支五行": zhi_wx,
            "十神": shishen,
            "日支关系": "、".join(guanxi) if guanxi else "无冲合",
            "命局冲合": "、".join(hits) if hits else "无",
        }

    def get_liunian_overview(self, start_year=None, count=5):
        """
        流年概览列表（供 Excel 报告 / JSON 输出使用）

        默认从当前公历年起，给出连续 count 年的概览；
        若排盘数据携带出生年份，则同时给出虚岁。

        Args:
            start_year: 起始年份（默认当前年）
            count: 年份数量（默认5）

        Returns:
            list[dict]: 各年流年概览
        """
        if start_year is None:
            start_year = datetime.now().year
        birth_year = self.data.get("birth_year")
        rows = []
        for offset in range(count):
            y = start_year + offset
            item = self.analyze_liunian(y)
            if birth_year:
                item["虚岁"] = y - birth_year + 1
            else:
                item["虚岁"] = "—"
            rows.append(item)
        return rows

    # --- 命局层次断语 ---
    def get_summary_verdict(self, wangshuai):
        """生成命局层次一句话断语"""
        ss = self.get_shishen_distribution()
        duanyu_parts = []

        if "身强" in wangshuai["result"]:
            if ss.get("正财", 0) + ss.get("偏财", 0) <= 1:
                duanyu_parts.append("身强财弱，劳碌求财之命")
            elif ss.get("七杀", 0) > 0 and ss.get("正印", 0) > 0:
                duanyu_parts.append("杀印相生，中上格局")
            else:
                duanyu_parts.append("身强有力，宜担当重任")
        else:
            if ss.get("正印", 0) + ss.get("偏印", 0) >= 2:
                duanyu_parts.append("身弱印旺，需贵人扶持")
            else:
                duanyu_parts.append("身弱需扶，宜借力发展")

        if ss.get("伤官", 0) > 0 and ss.get("正官", 0) > 0:
            duanyu_parts.append("伤官见官，事业多波折")

        return "；".join(duanyu_parts)

    # --- 建议类 ---
    def get_career_advice(self, xiyong):
        """基于喜用神的行业建议"""
        _HANGYE = {
            "木": "教育、文化、出版、林业、服装、纺织",
            "火": "能源、电力、餐饮、娱乐、传媒、互联网",
            "土": "房地产、建筑、农业、矿产、仓储、管理",
            "金": "金融、银行、机械、五金、汽车、法律",
            "水": "物流、贸易、旅游、水利、饮料、咨询",
        }
        return "、".join(_HANGYE.get(wx, "") for wx in xiyong["xishen"])

    def get_fangwei_advice(self, xiyong):
        """基于喜用神的方位建议"""
        _FANGWEI = {
            "木": "东方", "火": "南方", "土": "中央/本地",
            "金": "西方", "水": "北方",
        }
        return "、".join(_FANGWEI.get(wx, "") for wx in xiyong["xishen"])


# ============================================================
# 神煞计算器
# ============================================================

class ShenshaCalculator:
    """
    神煞计算器，负责查算八字常用吉神

    依据：《渊海子平》《三命通会》神煞章节
    """

    # 天乙贵人表：日干/年干 → 贵人地支对
    # 口诀：甲戊庚牛羊，乙己鼠猴乡，丙丁猪鸡位，
    #       壬癸兔蛇藏，六辛逢虎马，此是贵人方
    _TIANYI = {
        "甲": ["丑", "未"], "乙": ["子", "申"],
        "丙": ["亥", "酉"], "丁": ["亥", "酉"],
        "戊": ["丑", "未"], "己": ["子", "申"],
        "庚": ["丑", "未"], "辛": ["寅", "午"],
        "壬": ["卯", "巳"], "癸": ["卯", "巳"],
    }

    # 文昌贵人表：日干 → 文昌所在地支
    # 口诀：甲乙巳午报君知，丙戊申宫丁己鸡，
    #       庚猪辛鼠壬逢虎，癸人见卯入云梯
    _WENCHANG = {
        "甲": "巳", "乙": "午", "丙": "申", "丁": "酉",
        "戊": "申", "己": "酉", "庚": "亥", "辛": "子",
        "壬": "寅", "癸": "卯",
    }

    # 太极贵人表：日干/年干 → 太极所在地支
    # 口诀：甲乙子午，丙丁卯酉，戊己四季辰戌丑未，
    #       庚辛寅亥，壬癸巳申
    _TAIJI = {
        "甲": ["子", "午"], "乙": ["子", "午"],
        "丙": ["卯", "酉"], "丁": ["卯", "酉"],
        "戊": ["辰", "戌", "丑", "未"], "己": ["辰", "戌", "丑", "未"],
        "庚": ["寅", "亥"], "辛": ["寅", "亥"],
        "壬": ["巳", "申"], "癸": ["巳", "申"],
    }

    # 学堂表：日干 → 长生位地支
    # 甲亥、乙午、丙寅、丁酉、戊寅、己酉、庚巳、辛子、壬申、癸卯
    _XUETANG = {
        "甲": "亥", "乙": "午", "丙": "寅", "丁": "酉",
        "戊": "寅", "己": "酉", "庚": "巳", "辛": "子",
        "壬": "申", "癸": "卯",
    }

    # 词馆表：日干 → 临官位地支
    # 甲寅、乙卯、丙巳、丁午、戊巳、己午、庚申、辛酉、壬亥、癸子
    _CIGUAN = {
        "甲": "寅", "乙": "卯", "丙": "巳", "丁": "午",
        "戊": "巳", "己": "午", "庚": "申", "辛": "酉",
        "壬": "亥", "癸": "子",
    }

    def __init__(self, sizhu_data):
        """
        Args:
            sizhu_data: BaziCalculator.calculate_sizhu() 返回值，
                        需包含 year/month/day/hour 四柱干支
        """
        self.data = sizhu_data
        self.year_gan = sizhu_data["year"][0]
        self.year_zhi = sizhu_data["year"][1]
        self.month_zhi = sizhu_data["month"][1]
        self.day_gan = sizhu_data["day"][0]
        self.day_zhi = sizhu_data["day"][1]
        self.hour_zhi = sizhu_data["hour"][1]

        # 四柱所有地支
        self.all_zhi = [
            self.year_zhi, self.month_zhi,
            self.day_zhi, self.hour_zhi,
        ]

    def tianyi_guiren(self, day_gan=None, year_gan=None):
        """
        天乙贵人 — 日干/年干双查

        天乙贵人为命中最吉之神，主遇难呈祥、贵人扶助。
        以日干为主，年干为辅，查四柱地支是否出现贵人。

        Args:
            day_gan: 日干（默认使用实例 day_gan）
            year_gan: 年干（默认使用实例 year_gan）

        Returns:
            dict: {
                "日干查": [贵人所在的四柱位置列表],
                "年干查": [贵人所在的四柱位置列表],
                "贵人地支": list[str],
                "所在柱位": list[str],
            }
        """
        day_gan = day_gan or self.day_gan
        year_gan = year_gan or self.year_gan

        result = {"日干查": [], "年干查": [], "贵人地支": set(), "所在柱位": []}

        # 日干查
        guiren_zhi = self._TIANYI.get(day_gan, [])
        for gz in guiren_zhi:
            result["贵人地支"].add(gz)
        
        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi in guiren_zhi:
                result["日干查"].append(f"{label}支/{zhi}")
                result["所在柱位"].append(label)

        # 年干查
        guiren_zhi_yr = self._TIANYI.get(year_gan, [])
        for gz in guiren_zhi_yr:
            result["贵人地支"].add(gz)

        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi in guiren_zhi_yr and f"{label}支/{zhi}" not in result["日干查"]:
                result["年干查"].append(f"{label}支/{zhi}")
                if label not in result["所在柱位"]:
                    result["所在柱位"].append(label)

        result["贵人地支"] = sorted(result["贵人地支"])
        return result

    def wenchang_xueren(self, day_gan=None):
        """
        文昌贵人 — 日干查地支

        文昌贵人主聪明好学、文采出众、考试运佳。
        以日干查四柱地支是否出现文昌。

        Args:
            day_gan: 日干（默认使用实例 day_gan）

        Returns:
            dict: {
                "文昌地支": str,
                "所在柱位": list[str] | None,
                "有文昌": bool,
            }
        """
        day_gan = day_gan or self.day_gan
        wenchang_zhi = self._WENCHANG.get(day_gan, "")

        positions = []
        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == wenchang_zhi:
                positions.append(label)

        return {
            "文昌地支": wenchang_zhi,
            "所在柱位": positions or None,
            "有文昌": len(positions) > 0,
        }

    def taiji_guiren(self, day_gan=None, year_gan=None):
        """
        太极贵人 — 日干/年干双查

        太极贵人主聪明好学、喜神秘文化、有特殊才能。
        以日干为主，年干为辅，查四柱地支是否出现。

        Args:
            day_gan: 日干（默认使用实例 day_gan）
            year_gan: 年干（默认使用实例 year_gan）

        Returns:
            dict: 与 tianyi_guiren 结构相同
        """
        day_gan = day_gan or self.day_gan
        year_gan = year_gan or self.year_gan

        result = {"日干查": [], "年干查": [], "贵人地支": set(), "所在柱位": []}

        taiji_zhi = self._TAIJI.get(day_gan, [])
        for gz in taiji_zhi:
            result["贵人地支"].add(gz)

        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi in taiji_zhi:
                result["日干查"].append(f"{label}支/{zhi}")
                result["所在柱位"].append(label)

        taiji_zhi_yr = self._TAIJI.get(year_gan, [])
        for gz in taiji_zhi_yr:
            result["贵人地支"].add(gz)

        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi in taiji_zhi_yr and f"{label}支/{zhi}" not in result["日干查"]:
                result["年干查"].append(f"{label}支/{zhi}")
                if label not in result["所在柱位"]:
                    result["所在柱位"].append(label)

        result["贵人地支"] = sorted(result["贵人地支"])
        return result

    def xuetang_ciguan(self, day_gan=None):
        """
        学堂词馆 — 日干查地支

        学堂词馆主学业有成、科甲功名、聪明俊秀。
        学堂在长生位，词馆在临官位。

        Args:
            day_gan: 日干（默认使用实例 day_gan）

        Returns:
            dict: {
                "学堂": {"所在地支": str, "所在柱位": list | None, "有学堂": bool},
                "词馆": {"所在地支": str, "所在柱位": list | None, "有词馆": bool},
            }
        """
        day_gan = day_gan or self.day_gan

        xuetang_zhi = self._XUETANG.get(day_gan, "")
        ciguan_zhi = self._CIGUAN.get(day_gan, "")

        xt_positions = []
        cg_positions = []

        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == xuetang_zhi:
                xt_positions.append(label)
            if zhi == ciguan_zhi:
                cg_positions.append(label)

        return {
            "学堂": {
                "所在地支": xuetang_zhi,
                "所在柱位": xt_positions or None,
                "有学堂": len(xt_positions) > 0,
            },
            "词馆": {
                "所在地支": ciguan_zhi,
                "所在柱位": cg_positions or None,
                "有词馆": len(cg_positions) > 0,
            },
        }

    # --- 三合局辅助 ---
    @staticmethod
    def _get_sanhe_ju(zhi):
        """
        根据地支返回所在三合局

        申子辰(水)、寅午戌(火)、亥卯未(木)、巳酉丑(金)
        返回 (局名, 局中地支列表)
        """
        for ju_name, ju_zhi in [("申子辰水局", ["申", "子", "辰"]),
                                ("寅午戌火局", ["寅", "午", "戌"]),
                                ("亥卯未木局", ["亥", "卯", "未"]),
                                ("巳酉丑金局", ["巳", "酉", "丑"])]:
            if zhi in ju_zhi:
                return ju_name, ju_zhi
        return None, []

    @staticmethod
    def _get_sanhui_ju(zhi):
        """
        根据地支返回所在三会局（季节局）

        寅卯辰(春木)、巳午未(夏火)、申酉戌(秋金)、亥子丑(冬水)
        返回 (局名, 局中地支列表)
        """
        for ju_name, ju_zhi in [("寅卯辰木局", ["寅", "卯", "辰"]),
                                ("巳午未火局", ["巳", "午", "未"]),
                                ("申酉戌金局", ["申", "酉", "戌"]),
                                ("亥子丑水局", ["亥", "子", "丑"])]:
            if zhi in ju_zhi:
                return ju_name, ju_zhi
        return None, []

    # --- 桃花/咸池 ---
    # 口诀：申子辰在酉，寅午戌在卯，亥卯未在子，巳酉丑在午
    _TAOHUA = {
        "申": "酉", "子": "酉", "辰": "酉",
        "寅": "卯", "午": "卯", "戌": "卯",
        "亥": "子", "卯": "子", "未": "子",
        "巳": "午", "酉": "午", "丑": "午",
    }

    def taohua(self, day_zhi=None, year_zhi=None):
        """
        桃花/咸池 — 日支+年支双查

        桃花主异性缘、人缘、艺术天赋，亦含情欲纠纷。
        在时柱为墙外桃花，主晚年异性缘重。

        Args:
            day_zhi: 日支（默认使用实例 day_zhi）
            year_zhi: 年支（默认使用实例 year_zhi）

        Returns:
            dict: {
                "日支查": list[str],
                "年支查": list[str],
                "桃花地支": str,
                "所在柱位": list[str],  # 日/时支为"墙内桃花"，年/月支为"墙外桃花"
                "桃花类型": str,  # "墙内桃花"或"墙外桃花"或"无"
            }
        """
        day_zhi = day_zhi or self.day_zhi
        year_zhi = year_zhi or self.year_zhi

        result = {"日支查": [], "年支查": [], "桃花地支": None, "所在柱位": [], "桃花类型": "无"}

        # 日支查桃花位
        taohua_zhi = self._TAOHUA.get(day_zhi)
        if taohua_zhi:
            result["桃花地支"] = taohua_zhi
            for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                               ("日", self.day_zhi), ("时", self.hour_zhi)]:
                if zhi == taohua_zhi:
                    result["日支查"].append(f"{label}支/{zhi}")
                    result["所在柱位"].append(label)

        # 年支查（若与日支桃花不同位，也标记）
        taohua_zhi_yr = self._TAOHUA.get(year_zhi)
        if taohua_zhi_yr and taohua_zhi_yr != taohua_zhi:
            for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                               ("日", self.day_zhi), ("时", self.hour_zhi)]:
                if zhi == taohua_zhi_yr:
                    result["年支查"].append(f"{label}支/{zhi}")
                    if label not in result["所在柱位"]:
                        result["所在柱位"].append(label)

        # 判断桃花类型
        if result["所在柱位"]:
            if "日" in result["所在柱位"] or "时" in result["所在柱位"]:
                result["桃花类型"] = "墙内桃花"
            else:
                result["桃花类型"] = "墙外桃花"

        return result

    # --- 羊刃 ---
    # 阳干帝旺位为羊刃，阴干以墓库位论
    # 口诀：甲刃在卯，丙戊刃在午，庚刃在酉，壬刃在子
    # 阴干：乙刃在辰，丁己刃在未，辛刃在戌，癸刃在丑
    _YANGREN = {
        "甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子",
        "乙": "辰", "丁": "未", "己": "未", "辛": "戌", "癸": "丑",
    }

    def yangren(self, day_gan=None):
        """
        羊刃 — 日干查地支

        羊刃为旺极之刃，阳干帝旺位、阴干墓库位。
        羊刃主性格刚强、果断，但易冲动、克父克妻。
        有制化者可掌兵权、为将星。

        Args:
            day_gan: 日干（默认使用实例 day_gan）

        Returns:
            dict: {
                "羊刃地支": str,
                "天干阴阳": str,
                "所在柱位": list[str] | None,
                "有羊刃": bool,
            }
        """
        day_gan = day_gan or self.day_gan
        yangren_zhi = self._YANGREN.get(day_gan, "")

        positions = []
        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == yangren_zhi:
                positions.append(label)

        gan_yy = TIANGAN_YINYANG.get(day_gan, "?")

        return {
            "羊刃地支": yangren_zhi,
            "天干阴阳": gan_yy,
            "所在柱位": positions or None,
            "有羊刃": len(positions) > 0,
            "备注": f"{day_gan}为{gan_yy}干，羊刃在{yangren_zhi}" + (
                "（帝旺位）" if gan_yy == "阳" else "（墓库位）"
            ),
        }

    # --- 驿马 ---
    # 口诀：申子辰在寅，寅午戌在申，亥卯未在巳，巳酉丑在亥
    _YIMA = {
        "申": "寅", "子": "寅", "辰": "寅",
        "寅": "申", "午": "申", "戌": "申",
        "亥": "巳", "卯": "巳", "未": "巳",
        "巳": "亥", "酉": "亥", "丑": "亥",
    }

    def yima(self, day_zhi=None, year_zhi=None):
        """
        驿马 — 日支+年支双查

        驿马主动、奔波、迁移、出国。
        命带驿马者一生多动，适合外出发展。
        驿马逢冲则动得更急，逢合则动而有所牵制。

        Args:
            day_zhi: 日支（默认使用实例 day_zhi）
            year_zhi: 年支（默认使用实例 year_zhi）

        Returns:
            dict: {
                "日支查": list[str],
                "年支查": list[str],
                "驿马地支": str,
                "所在柱位": list[str],
            }
        """
        day_zhi = day_zhi or self.day_zhi
        year_zhi = year_zhi or self.year_zhi

        result = {"日支查": [], "年支查": [], "驿马地支": None, "所在柱位": []}

        yima_zhi = self._YIMA.get(day_zhi)
        if yima_zhi:
            result["驿马地支"] = yima_zhi
            for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                               ("日", self.day_zhi), ("时", self.hour_zhi)]:
                if zhi == yima_zhi:
                    result["日支查"].append(f"{label}支/{zhi}")
                    result["所在柱位"].append(label)

        yima_zhi_yr = self._YIMA.get(year_zhi)
        if yima_zhi_yr and yima_zhi_yr != yima_zhi:
            for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                               ("日", self.day_zhi), ("时", self.hour_zhi)]:
                if zhi == yima_zhi_yr:
                    result["年支查"].append(f"{label}支/{zhi}")
                    if label not in result["所在柱位"]:
                        result["所在柱位"].append(label)

        return result

    # --- 华盖 ---
    # 口诀：申子辰见辰，寅午戌见戌，亥卯未见未，巳酉丑见丑
    _HUAGAI = {
        "申": "辰", "子": "辰", "辰": "辰",
        "寅": "戌", "午": "戌", "戌": "戌",
        "亥": "未", "卯": "未", "未": "未",
        "巳": "丑", "酉": "丑", "丑": "丑",
    }

    def huagai(self, day_zhi=None):
        """
        华盖 — 日支查地支

        华盖主孤独、清高、聪明、喜神秘文化。
        命带华盖者对哲学、宗教、命理、艺术有天赋。
        华盖过多则孤芳自赏，不利婚姻。

        Args:
            day_zhi: 日支（默认使用实例 day_zhi）

        Returns:
            dict: {
                "华盖地支": str,
                "所在柱位": list[str] | None,
                "有华盖": bool,
            }
        """
        day_zhi = day_zhi or self.day_zhi
        huagai_zhi = self._HUAGAI.get(day_zhi, "")

        positions = []
        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == huagai_zhi:
                positions.append(label)

        return {
            "华盖地支": huagai_zhi,
            "所在柱位": positions or None,
            "有华盖": len(positions) > 0,
        }

    # --- 将星 ---
    # 口诀：申子辰见子，寅午戌见午，亥卯未见卯，巳酉丑见酉
    _JIANGXING = {
        "申": "子", "子": "子", "辰": "子",
        "寅": "午", "午": "午", "戌": "午",
        "亥": "卯", "卯": "卯", "未": "卯",
        "巳": "酉", "酉": "酉", "丑": "酉",
    }

    def jiangxing(self, day_zhi=None):
        """
        将星 — 日支查地支

        将星主领导力、决断力、统御才能。
        命带将星者适合管理岗位、军警、体育竞技。
        将星配合吉神则权重威显，配合凶煞则暴戾。

        Args:
            day_zhi: 日支（默认使用实例 day_zhi）

        Returns:
            dict: {
                "将星地支": str,
                "所在柱位": list[str] | None,
                "有将星": bool,
            }
        """
        day_zhi = day_zhi or self.day_zhi
        jiangxing_zhi = self._JIANGXING.get(day_zhi, "")

        positions = []
        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == jiangxing_zhi:
                positions.append(label)

        return {
            "将星地支": jiangxing_zhi,
            "所在柱位": positions or None,
            "有将星": len(positions) > 0,
        }

    # --- 孤辰寡宿 ---
    # 孤辰：亥子丑见寅，寅卯辰见巳，巳午未见申，申酉戌见亥
    # 寡宿：亥子丑见戌，寅卯辰见丑，巳午未见辰，申酉戌见未
    _GUCHEN = {
        "亥": "寅", "子": "寅", "丑": "寅",
        "寅": "巳", "卯": "巳", "辰": "巳",
        "巳": "申", "午": "申", "未": "申",
        "申": "亥", "酉": "亥", "戌": "亥",
    }
    _GUASU = {
        "亥": "戌", "子": "戌", "丑": "戌",
        "寅": "丑", "卯": "丑", "辰": "丑",
        "巳": "辰", "午": "辰", "未": "辰",
        "申": "未", "酉": "未", "戌": "未",
    }

    def guchen_guasu(self, day_zhi=None):
        """
        孤辰寡宿 — 日支查地支

        孤辰主孤僻、寡合、与六亲缘浅。
        寡宿主孤独、配偶缘薄。
        男怕孤辰，女怕寡宿，但配合华盖则利于修行学术。

        Args:
            day_zhi: 日支（默认使用实例 day_zhi）

        Returns:
            dict: {
                "孤辰": {"地支": str, "所在柱位": list | None, "有孤辰": bool},
                "寡宿": {"地支": str, "所在柱位": list | None, "有寡宿": bool},
            }
        """
        day_zhi = day_zhi or self.day_zhi

        guchen_zhi = self._GUCHEN.get(day_zhi, "")
        guasu_zhi = self._GUASU.get(day_zhi, "")

        gc_positions = []
        gs_positions = []

        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == guchen_zhi:
                gc_positions.append(label)
            if zhi == guasu_zhi:
                gs_positions.append(label)

        return {
            "孤辰": {
                "地支": guchen_zhi,
                "所在柱位": gc_positions or None,
                "有孤辰": len(gc_positions) > 0,
            },
            "寡宿": {
                "地支": guasu_zhi,
                "所在柱位": gs_positions or None,
                "有寡宿": len(gs_positions) > 0,
            },
        }

    # --- 红鸾天喜 ---
    # 红鸾：卯起子逆数
    # 子→卯,丑→寅,寅→丑,卯→子,辰→亥,巳→戌,午→酉,未→申,
    # 申→未,酉→午,戌→巳,亥→辰
    _HONGLUAN = {
        "子": "卯", "丑": "寅", "寅": "丑", "卯": "子",
        "辰": "亥", "巳": "戌", "午": "酉", "未": "申",
        "申": "未", "酉": "午", "戌": "巳", "亥": "辰",
    }

    def hongluan_tianxi(self, day_zhi=None):
        """
        红鸾天喜 — 日支查地支

        红鸾主婚恋喜事、桃花正缘、喜庆之事。
        天喜主添丁、升迁、吉庆。
        红鸾天喜同现则婚期将近或家有喜事。

        Args:
            day_zhi: 日支（默认使用实例 day_zhi）

        Returns:
            dict: {
                "红鸾": {"地支": str, "所在柱位": list | None, "有红鸾": bool},
                "天喜": {"地支": str, "所在柱位": list | None, "有天喜": bool},
            }
        """
        day_zhi = day_zhi or self.day_zhi

        hongluan_zhi = self._HONGLUAN.get(day_zhi, "")
        # 天喜 = 红鸾的对冲位（地支+6）
        tianxi_zhi = ""
        if hongluan_zhi:
            hl_idx = DIZHI.index(hongluan_zhi)
            tianxi_zhi = DIZHI[(hl_idx + 6) % 12]

        hl_positions = []
        tx_positions = []

        for label, zhi in [("年", self.year_zhi), ("月", self.month_zhi),
                           ("日", self.day_zhi), ("时", self.hour_zhi)]:
            if zhi == hongluan_zhi:
                hl_positions.append(label)
            if tianxi_zhi and zhi == tianxi_zhi:
                tx_positions.append(label)

        return {
            "红鸾": {
                "地支": hongluan_zhi,
                "所在柱位": hl_positions or None,
                "有红鸾": len(hl_positions) > 0,
            },
            "天喜": {
                "地支": tianxi_zhi,
                "所在柱位": tx_positions or None,
                "有天喜": len(tx_positions) > 0,
            },
        }


# ============================================================
# 纳音五行（六十甲子纳音表）
# ============================================================

# 六十甲子纳音五行对照表（以干支对为 key）
NAYIN = {
    "甲子": "海中金", "乙丑": "海中金", "丙寅": "炉中火", "丁卯": "炉中火",
    "戊辰": "大林木", "己巳": "大林木", "庚午": "路旁土", "辛未": "路旁土",
    "壬申": "剑锋金", "癸酉": "剑锋金", "甲戌": "山头火", "乙亥": "山头火",
    "丙子": "涧下水", "丁丑": "涧下水", "戊寅": "城头土", "己卯": "城头土",
    "庚辰": "白蜡金", "辛巳": "白蜡金", "壬午": "杨柳木", "癸未": "杨柳木",
    "甲申": "泉中水", "乙酉": "泉中水", "丙戌": "屋上土", "丁亥": "屋上土",
    "戊子": "霹雳火", "己丑": "霹雳火", "庚寅": "松柏木", "辛卯": "松柏木",
    "壬辰": "长流水", "癸巳": "长流水", "甲午": "沙中金", "乙未": "沙中金",
    "丙申": "山下火", "丁酉": "山下火", "戊戌": "平地木", "己亥": "平地木",
    "庚子": "壁上土", "辛丑": "壁上土", "壬寅": "金箔金", "癸卯": "金箔金",
    "甲辰": "覆灯火", "乙巳": "覆灯火", "丙午": "天河水", "丁未": "天河水",
    "戊申": "大驿土", "己酉": "大驿土", "庚戌": "钗钏金", "辛亥": "钗钏金",
    "壬子": "桑柘木", "癸丑": "桑柘木", "甲寅": "大溪水", "乙卯": "大溪水",
    "丙辰": "沙中土", "丁巳": "沙中土", "戊午": "天上火", "己未": "天上火",
    "庚申": "石榴木", "辛酉": "石榴木", "壬戌": "大海水", "癸亥": "大海水",
}

# 纳音五行反查表（纳音名 → 五行）
NAYIN_WUXING = {
    "海中金": "金", "炉中火": "火", "大林木": "木", "路旁土": "土",
    "剑锋金": "金", "山头火": "火", "涧下水": "水", "城头土": "土",
    "白蜡金": "金", "杨柳木": "木", "泉中水": "水", "屋上土": "土",
    "霹雳火": "火", "松柏木": "木", "长流水": "水", "沙中金": "金",
    "山下火": "火", "平地木": "木", "壁上土": "土", "金箔金": "金",
    "覆灯火": "火", "天河水": "水", "大驿土": "土", "钗钏金": "金",
    "桑柘木": "木", "大溪水": "水", "沙中土": "土", "天上火": "火",
    "石榴木": "木", "大海水": "水",
}


# ============================================================
# 旬空（空亡）
# ============================================================

# 旬空表：六甲旬 → 空亡地支对
# 甲子旬（甲子→癸酉）戌亥空
# 甲戌旬（甲戌→癸未）申酉空
# 甲申旬（甲申→癸巳）午未空
# 甲午旬（甲午→癸卯）辰巳空
# 甲辰旬（甲辰→癸丑）寅卯空
# 甲寅旬（甲寅→癸亥）子丑空
XUNKONG = {
    "甲子": ("戌", "亥"), "乙丑": ("戌", "亥"), "丙寅": ("戌", "亥"), "丁卯": ("戌", "亥"),
    "戊辰": ("戌", "亥"), "己巳": ("戌", "亥"), "庚午": ("戌", "亥"), "辛未": ("戌", "亥"),
    "壬申": ("戌", "亥"), "癸酉": ("戌", "亥"),
    "甲戌": ("申", "酉"), "乙亥": ("申", "酉"), "丙子": ("申", "酉"), "丁丑": ("申", "酉"),
    "戊寅": ("申", "酉"), "己卯": ("申", "酉"), "庚辰": ("申", "酉"), "辛巳": ("申", "酉"),
    "壬午": ("申", "酉"), "癸未": ("申", "酉"),
    "甲申": ("午", "未"), "乙酉": ("午", "未"), "丙戌": ("午", "未"), "丁亥": ("午", "未"),
    "戊子": ("午", "未"), "己丑": ("午", "未"), "庚寅": ("午", "未"), "辛卯": ("午", "未"),
    "壬辰": ("午", "未"), "癸巳": ("午", "未"),
    "甲午": ("辰", "巳"), "乙未": ("辰", "巳"), "丙申": ("辰", "巳"), "丁酉": ("辰", "巳"),
    "戊戌": ("辰", "巳"), "己亥": ("辰", "巳"), "庚子": ("辰", "巳"), "辛丑": ("辰", "巳"),
    "壬寅": ("辰", "巳"), "癸卯": ("辰", "巳"),
    "甲辰": ("寅", "卯"), "乙巳": ("寅", "卯"), "丙午": ("寅", "卯"), "丁未": ("寅", "卯"),
    "戊申": ("寅", "卯"), "己酉": ("寅", "卯"), "庚戌": ("寅", "卯"), "辛亥": ("寅", "卯"),
    "壬子": ("寅", "卯"), "癸丑": ("寅", "卯"),
    "甲寅": ("子", "丑"), "乙卯": ("子", "丑"), "丙辰": ("子", "丑"), "丁巳": ("子", "丑"),
    "戊午": ("子", "丑"), "己未": ("子", "丑"), "庚申": ("子", "丑"), "辛酉": ("子", "丑"),
    "壬戌": ("子", "丑"), "癸亥": ("子", "丑"),
}


# ============================================================
# BaziCalculator 扩展方法
# ============================================================

# 以下方法通过 monkey-patch 添加到 BaziCalculator 类
# 或直接修改类的定义

import json as _json


def _get_nayin(self, ganzhi):
    """
    根据干支查询纳音五行

    依据：《渊海子平》六十甲子纳音歌诀

    Args:
        ganzhi: 干支组合（如 '甲子'、'丙寅'），2字符

    Returns:
        dict: {"ganzhi": "甲子", "nayin": "海中金", "wuxing": "金"}
    """
    nayin_name = NAYIN.get(ganzhi, "未知")
    return {
        "ganzhi": ganzhi,
        "nayin": nayin_name,
        "wuxing": NAYIN_WUXING.get(nayin_name, "未知"),
    }


def _get_xunkong(self, day_ganzhi):
    """
    根据日柱干支计算空亡地支（旬空）

    依据：《渊海子平》六甲旬空法
    甲子旬戌亥空……以此类推，以日柱所在旬为准

    Args:
        day_ganzhi: 日柱干支（如 '甲子'）

    Returns:
        list[str]: 空亡地支列表（2个）
    """
    return list(XUNKONG.get(day_ganzhi, ("未知", "未知")))


def _calculate_sizhu_extended(self, year, month, day, hour, gender):
    """
    扩展版排盘：在原有基础上增加纳音和空亡

    Returns:
        dict: 包含完整命盘数据，比基类多了每个柱的纳音和空亡信息
    """
    result = self._calculate_sizhu_original(year, month, day, hour, gender)

    # 保留出生信息（供流年概览计算虚岁等）
    result["birth_year"] = year
    result["birth_month"] = month
    result["birth_day"] = day
    result["birth_hour"] = hour
    result["gender"] = gender

    # 为每个柱添加纳音
    for key in ["year", "month", "day", "hour"]:
        result[f"{key}_nayin"] = _get_nayin(self, result[key])

    # 空亡：以日柱为基准
    result["xunkong"] = _get_xunkong(self, result["day"])

    # 胎元：月干顺推一位 + 月支顺推三位
    taiyuan_gz = self.get_taiyuan(result["month"])
    result["taiyuan"] = taiyuan_gz
    result["taiyuan_nayin"] = _get_nayin(self, taiyuan_gz)

    # 命宫：月支起子时逆数至生时，天干用五虎遁（年上起月）
    minggong_zhi = self.get_minggong(result["month"], result["hour"])
    minggong_gz = self.get_month_ganzhi(result["year"][0], minggong_zhi)
    result["minggong"] = minggong_gz
    result["minggong_nayin"] = _get_nayin(self, minggong_gz)

    # 身宫：月支起子时顺数至生时，天干用五虎遁（年上起月）
    shengong_zhi = self.get_shengong(result["month"], result["hour"])
    shengong_gz = self.get_month_ganzhi(result["year"][0], shengong_zhi)
    result["shengong"] = shengong_gz
    result["shengong_nayin"] = _get_nayin(self, shengong_gz)

    return result


# ============================================================
# BaziAnalyzer 扩展方法
# ============================================================

def _build_fu_zhu(self, ganzhi, nayin_key):
    """
    构建胎元/命宫等辅助柱的结构化字典

    Args:
        ganzhi: 干支字符串（如 '乙卯'），可为空字符串
        nayin_key: 纳音字段名（如 'taiyuan_nayin'）

    Returns:
        dict: {干支, 天干, 地支, 五行, 阴阳, 藏干, 纳音, 十神}
    """
    gan = ganzhi[0] if ganzhi else ""
    zhi = ganzhi[1] if ganzhi else ""
    return {
        "干支": ganzhi,
        "天干": gan,
        "地支": zhi,
        "五行": TIANGAN_WUXING.get(gan, "?") if gan else "?",
        "阴阳": TIANGAN_YINYANG.get(gan, "?") if gan else "?",
        "藏干": DIZHI_CANGGAN.get(zhi, []) if zhi else [],
        "纳音": self.data.get(nayin_key, {}),
        "十神": get_shishen(self.day_gan, gan) if gan else "",
    }


def _to_dict(self):
    """
    将完整命盘分析数据转为结构化字典

    为 AI 代理（如 OpenClaw）和外部程序提供标准化的数据接口。
    所有命理数据均以字典形式组织，可直接用于 JSON 序列化。

    Returns:
        dict: 包含命盘总览、十神、五行、旺衰、格局、大运等完整数据结构
    """
    wangshuai = self.analyze_wangshuai()
    xiyong = self.determine_xiyong(wangshuai)

    result = {
        "命盘总览": {
            "年柱": {
                "干支": self.data.get("year", ""),
                "天干": self.data["year"][0] if self.data.get("year") else "",
                "地支": self.data["year"][1] if self.data.get("year") else "",
                "五行": TIANGAN_WUXING.get(self.data["year"][0], "?") if self.data.get("year") else "?",
                "阴阳": TIANGAN_YINYANG.get(self.data["year"][0], "?") if self.data.get("year") else "?",
                "藏干": DIZHI_CANGGAN.get(self.data["year"][1], []) if self.data.get("year") else [],
                "纳音": self.data.get("year_nayin", {}),
            },
            "月柱": {
                "干支": self.data.get("month", ""),
                "天干": self.data["month"][0] if self.data.get("month") else "",
                "地支": self.data["month"][1] if self.data.get("month") else "",
                "五行": TIANGAN_WUXING.get(self.data["month"][0], "?") if self.data.get("month") else "?",
                "阴阳": TIANGAN_YINYANG.get(self.data["month"][0], "?") if self.data.get("month") else "?",
                "藏干": DIZHI_CANGGAN.get(self.data["month"][1], []) if self.data.get("month") else [],
                "纳音": self.data.get("month_nayin", {}),
            },
            "日柱": {
                "干支": self.data.get("day", ""),
                "天干": self.data["day"][0] if self.data.get("day") else "",
                "地支": self.data["day"][1] if self.data.get("day") else "",
                "五行": TIANGAN_WUXING.get(self.data["day"][0], "?") if self.data.get("day") else "?",
                "阴阳": TIANGAN_YINYANG.get(self.data["day"][0], "?") if self.data.get("day") else "?",
                "藏干": DIZHI_CANGGAN.get(self.data["day"][1], []) if self.data.get("day") else [],
                "纳音": self.data.get("day_nayin", {}),
                "日主": True,
            },
            "时柱": {
                "干支": self.data.get("hour", ""),
                "天干": self.data["hour"][0] if self.data.get("hour") else "",
                "地支": self.data["hour"][1] if self.data.get("hour") else "",
                "五行": TIANGAN_WUXING.get(self.data["hour"][0], "?") if self.data.get("hour") else "?",
                "阴阳": TIANGAN_YINYANG.get(self.data["hour"][0], "?") if self.data.get("hour") else "?",
                "藏干": DIZHI_CANGGAN.get(self.data["hour"][1], []) if self.data.get("hour") else [],
                "纳音": self.data.get("hour_nayin", {}),
            },
            "月令": self.data.get("yuejian", ""),
            "空亡": self.data.get("xunkong", []),
            "胎元": _build_fu_zhu(self, self.data.get("taiyuan", ""), "taiyuan_nayin"),
            "命宫": _build_fu_zhu(self, self.data.get("minggong", ""), "minggong_nayin"),
            "身宫": _build_fu_zhu(self, self.data.get("shengong", ""), "shengong_nayin"),
        },
        "十神分析": {
            "天干十神": {},
            "地支藏干十神": {},
            "十神统计": self.get_shishen_distribution(),
        },
        "五行力量": {
            "天干": {},
            "地支": {},
            "分布统计": self.get_wuxing_distribution(),
            "加权得分": self.get_wuxing_score(),
        },
        "旺衰分析": {
            "日主": f"{self.day_gan}({TIANGAN_WUXING.get(self.day_gan, '?')})",
            "评分": wangshuai["score"],
            "结果": wangshuai["result"],
            "详细": wangshuai["details"],
        },
        "格局分析": {
            "格局": self.analyze_geju(),
            "从格判定": self.analyze_congge(),
            "喜用神": xiyong["xishen"],
            "忌神": xiyong["jishen"],
            "策略": xiyong["strategy"],
            "调候用神": self.get_tiaohou_yongsh(),
            "综合用神": self.get_comprehensive_yongsh(),
        },
        "神煞": self.get_shensha(),
        "大运": self.data.get("dayun", []),
        "大运方向": self.data.get("dayun_direction", "未知"),
        "起运": self.data.get("qiyun", {}),
        "流年概览": self.get_liunian_overview(),
        "流年深度分析": self.analyze_liunian_deep(datetime.now().year),
    }

    # 填充天干十神
    for label, key in [("年干", "year"), ("月干", "month"), ("日干", "day"), ("时干", "hour")]:
        if self.data.get(key):
            gan = self.data[key][0]
            if key == "day":
                result["十神分析"]["天干十神"][label] = "日主"
            else:
                result["十神分析"]["天干十神"][label] = get_shishen(self.day_gan, gan)

    # 胎元/命宫/身宫 天干十神
    for label, key in [("胎元干", "taiyuan"), ("命宫干", "minggong"), ("身宫干", "shengong")]:
        if self.data.get(key):
            gan = self.data[key][0]
            result["十神分析"]["天干十神"][label] = get_shishen(self.day_gan, gan)

    # 填充地支藏干十神
    for label, key in [("年支", "year"), ("月支", "month"), ("日支", "day"), ("时支", "hour")]:
        if self.data.get(key):
            zhi = self.data[key][1]
            canggan_list = []
            for cg in DIZHI_CANGGAN.get(zhi, []):
                ss = get_shishen(self.day_gan, cg)
                canggan_list.append(f"{cg}({ss})")
            result["十神分析"]["地支藏干十神"][label] = canggan_list

    # 胎元/命宫/身宫 地支藏干十神
    for label, key in [("胎元支", "taiyuan"), ("命宫支", "minggong"), ("身宫支", "shengong")]:
        if self.data.get(key):
            zhi = self.data[key][1]
            canggan_list = []
            for cg in DIZHI_CANGGAN.get(zhi, []):
                ss = get_shishen(self.day_gan, cg)
                canggan_list.append(f"{cg}({ss})")
            result["十神分析"]["地支藏干十神"][label] = canggan_list

    # 填充天干/地支五行
    for label, key in [("年柱", "year"), ("月柱", "month"), ("日柱", "day"), ("时柱", "hour")]:
        if self.data.get(key):
            g, z = self.data[key][0], self.data[key][1]
            result["五行力量"]["天干"][label] = f"{g}({TIANGAN_WUXING.get(g, '?')})"
            result["五行力量"]["地支"][label] = f"{z}({DIZHI_WUXING.get(z, '?')})"

    return result


def _to_json(self, indent=2, ensure_ascii=False):
    """
    将命盘分析数据转为 JSON 字符串

    Args:
        indent: JSON 缩进空格数（默认2）
        ensure_ascii: 是否转义非 ASCII 字符（默认 False，保留中文）

    Returns:
        str: JSON 字符串
    """
    return _json.dumps(_to_dict(self), indent=indent, ensure_ascii=ensure_ascii)


def _get_wuxing_score(self):
    """
    五行力量加权量化评分

    依据：子平命理"得令最重、得地次之、得势再次"的旺衰法则，
    对天干、地支藏干、月令分别赋予权重，量化五行力量对比。

    权重规则：
        - 天干 ×1.0（四柱各天干各计1）
        - 地支本气 ×1.0（每支第一藏干）
        - 地支中气 ×0.6（每支第二藏干）
        - 地支余气 ×0.3（每支第三藏干）
        - 月令 ×1.5（月支本气五行额外加成，得令最重）

    Returns:
        dict: {
            "得分": {"金": x, "木": x, "水": x, "火": x, "土": x},
            "占比": {"金": p, ...},   # 百分比(0-100，保留1位小数)
            "最强五行": "土",
            "最弱五行": "木",
            "明细": [...],             # 加权明细列表
        }
    """
    weights = {"金": 0.0, "木": 0.0, "水": 0.0, "火": 0.0, "土": 0.0}
    details = []

    # 藏干权重：本气/中气/余气
    canggan_weight = [1.0, 0.6, 0.3]

    # 1. 天干 ×1.0
    for label, key in [("年干", "year"), ("月干", "month"),
                       ("日干", "day"), ("时干", "hour")]:
        if self.data.get(key):
            gan = self.data[key][0]
            wx = TIANGAN_WUXING.get(gan)
            if wx:
                weights[wx] += 1.0
                details.append(f"天干{label}{gan}({wx}) +1.0")

    # 2. 地支藏干（本气1.0、中气0.6、余气0.3）
    for label, key in [("年支", "year"), ("月支", "month"),
                       ("日支", "day"), ("时支", "hour")]:
        if self.data.get(key):
            zhi = self.data[key][1]
            for i, cg in enumerate(DIZHI_CANGGAN.get(zhi, [])):
                w = canggan_weight[i] if i < len(canggan_weight) else 0.3
                wx = TIANGAN_WUXING.get(cg)
                if wx:
                    weights[wx] += w
                    details.append(f"地支{label}{zhi}藏干{cg}({wx}) +{w}")

    # 3. 月令 ×1.5（月支本气五行额外加成）
    yuejian = self.data.get("yuejian", "")
    if yuejian and DIZHI_CANGGAN.get(yuejian):
        benqi = DIZHI_CANGGAN[yuejian][0]
        wx = TIANGAN_WUXING.get(benqi)
        if wx:
            weights[wx] += 1.5
            details.append(f"月令{yuejian}本气{benqi}({wx}) +1.5")

    # 汇总：得分（保留1位）、占比、最强/最弱
    total = sum(weights.values())
    score = {wx: round(v, 1) for wx, v in weights.items()}
    ratio = {wx: round(v / total * 100, 1) if total > 0 else 0.0
             for wx, v in weights.items()}

    if total > 0:
        sorted_wx = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)
        strongest = sorted_wx[0][0]
        weakest = sorted_wx[-1][0]
    else:
        strongest = "无"
        weakest = "无"

    return {
        "得分": score,
        "占比": ratio,
        "最强五行": strongest,
        "最弱五行": weakest,
        "明细": details,
    }


# ============================================================
# 将扩展方法注入到类中
# ============================================================

def _shensha_present(name, d):
    """
    判断某类神煞是否命中命局

    依据各类神煞的具体返回结构精确判断，避免将「查询用参考地支」
    （如天乙/太极贵人的 `贵人地支` 列表）误判为命中证据。

    Args:
        name: 神煞名称
        d: 该神煞的 data 查询结果字典

    Returns:
        bool: 是否命中
    """
    if not isinstance(d, dict):
        return False

    if name in ("天乙贵人", "太极贵人"):
        return bool(d.get("所在柱位"))
    if name == "文昌贵人":
        return bool(d.get("有文昌"))
    if name == "学堂词馆":
        return bool((d.get("学堂") or {}).get("有学堂")
                    or (d.get("词馆") or {}).get("有词馆"))
    if name == "华盖":
        return bool(d.get("有华盖"))
    if name == "将星":
        return bool(d.get("有将星"))
    if name == "红鸾天喜":
        return bool((d.get("红鸾") or {}).get("有红鸾")
                    or (d.get("天喜") or {}).get("有天喜"))
    if name == "桃花":
        return d.get("桃花类型", "无") != "无"
    if name == "驿马":
        return bool(d.get("所在柱位"))
    if name == "羊刃":
        return bool(d.get("有羊刃"))
    if name == "孤辰寡宿":
        return bool((d.get("孤辰") or {}).get("有孤辰")
                    or (d.get("寡宿") or {}).get("有寡宿"))
    return False


def _get_shensha(self):
    """
    神煞查询入口 — 返回11类神煞在四柱中的分布

    吉神：天乙贵人、文昌贵人、太极贵人、学堂词馆、
          华盖、将星、红鸾天喜
    中性：驿马、桃花
    凶煞：羊刃、孤辰寡宿

    Returns:
        dict: 包含所有神煞的查询结果，每个神煞含所在柱位和吉凶标注
    """
    sc = ShenshaCalculator(self.data)

    # 收集所有神煞
    all_shensha = {
        # --- 吉神 ---
        "天乙贵人": {"data": sc.tianyi_guiren(), "吉凶": "吉", "含义": "遇难呈祥、贵人扶助"},
        "文昌贵人": {"data": sc.wenchang_xueren(), "吉凶": "吉", "含义": "聪明好学、文采出众"},
        "太极贵人": {"data": sc.taiji_guiren(), "吉凶": "吉", "含义": "聪明好学、有特殊才能"},
        "学堂词馆": {"data": sc.xuetang_ciguan(), "吉凶": "吉", "含义": "学业有成、科甲功名"},
        "华盖": {"data": sc.huagai(), "吉凶": "吉", "含义": "清高聪明、喜神秘文化"},
        "将星": {"data": sc.jiangxing(), "吉凶": "吉", "含义": "领导力、决断力、统御才能"},
        "红鸾天喜": {"data": sc.hongluan_tianxi(), "吉凶": "吉", "含义": "婚恋喜事、添丁升迁"},
        # --- 中性 ---
        "桃花": {"data": sc.taohua(), "吉凶": "中性", "含义": "异性缘、人缘、艺术天赋"},
        "驿马": {"data": sc.yima(), "吉凶": "中性", "含义": "奔波、迁移、宜外出发展"},
        # --- 凶煞 ---
        "羊刃": {"data": sc.yangren(), "吉凶": "凶", "含义": "刚强果断、易冲动克亲"},
        "孤辰寡宿": {"data": sc.guchen_guasu(), "吉凶": "凶", "含义": "孤僻寡合、六亲缘浅"},
    }

    # 汇总：统计哪些神煞确实出现在命局中
    吉神命中 = []
    中性命中 = []
    凶煞命中 = []

    for name, info in all_shensha.items():
        d = info["data"]
        present = _shensha_present(name, d)

        if present:
            if info["吉凶"] == "吉":
                吉神命中.append(name)
            elif info["吉凶"] == "凶":
                凶煞命中.append(name)
            else:
                中性命中.append(name)

    return {
        "详细": all_shensha,
        "汇总": {
            "吉神命中": 吉神命中,
            "中性命中": 中性命中,
            "凶煞命中": 凶煞命中,
            "总计": len(吉神命中) + len(中性命中) + len(凶煞命中),
        },
    }


# ============================================================
# v1.3.2 调候用神 + 流年深度分析 扩展
# ============================================================

# 天干五合（甲己合土、乙庚合金、丙辛合水、丁壬合木、戊癸合火）
TIANGAN_WUHE = {
    ("甲", "己"): "土", ("乙", "庚"): "金", ("丙", "辛"): "水",
    ("丁", "壬"): "木", ("戊", "癸"): "火",
}

# 地支相刑（寅巳申三刑、丑戌未三刑、子卯相刑）
DIZHI_XING = [
    ("寅", "巳"), ("巳", "申"), ("寅", "申"),
    ("丑", "戌"), ("戌", "未"), ("丑", "未"),
    ("子", "卯"),
]

# 地支相害（六害）
DIZHI_HAI = [
    ("子", "未"), ("丑", "午"), ("寅", "巳"),
    ("卯", "辰"), ("申", "亥"), ("酉", "戌"),
]

# 《穷通宝鉴》调候用神表：日干 × 月令 → 具体天干用神
# 依据：余春台《穷通宝鉴》/ 梁湘润《子平教材》整理之调候用神表，
# 以月令气候为纲（寒湿喜暖燥、热燥喜寒湿），各日干逐月取用。
_TIAOHOU = {
    # 甲木：春喜庚丁、夏喜癸丁庚、秋喜庚丁、冬喜丁丙庚
    "甲": {
        "寅": ["丙", "癸"], "卯": ["庚", "丁"], "辰": ["庚", "丁", "壬"],
        "巳": ["癸", "丁", "庚"], "午": ["癸", "丁", "庚"], "未": ["癸", "丁", "庚"],
        "申": ["庚", "丁", "壬"], "酉": ["庚", "丁", "丙"], "戌": ["庚", "甲", "丁"],
        "亥": ["庚", "丁"], "子": ["丁", "庚"], "丑": ["丁", "丙", "庚"],
    },
    # 乙木：春喜丙癸、夏喜癸丙、秋喜丙癸、冬喜丙戊
    "乙": {
        "寅": ["丙", "癸"], "卯": ["丙", "癸"], "辰": ["癸", "丙"],
        "巳": ["癸"], "午": ["癸", "丙"], "未": ["癸", "丙"],
        "申": ["丙", "癸"], "酉": ["癸", "丙"], "戌": ["癸", "辛"],
        "亥": ["丙", "戊"], "子": ["丙", "戊"], "丑": ["丙", "戊"],
    },
    # 丙火：春喜壬庚、夏喜壬庚、秋喜壬戊、冬喜甲戊庚
    "丙": {
        "寅": ["壬", "庚"], "卯": ["壬", "己"], "辰": ["壬", "甲"],
        "巳": ["壬", "庚"], "午": ["壬", "庚"], "未": ["壬", "庚"],
        "申": ["壬", "戊"], "酉": ["壬", "癸"], "戌": ["甲", "壬"],
        "亥": ["甲", "戊", "庚"], "子": ["壬", "戊"], "丑": ["壬", "甲"],
    },
    # 丁火：四季喜甲庚（甲木引丁、庚金劈甲）
    "丁": {
        "寅": ["甲", "庚"], "卯": ["甲", "庚"], "辰": ["甲", "庚"],
        "巳": ["甲", "庚"], "午": ["壬", "庚", "癸"], "未": ["甲", "壬", "庚"],
        "申": ["甲", "庚"], "酉": ["甲", "庚"], "戌": ["甲", "庚"],
        "亥": ["甲", "庚"], "子": ["甲", "庚"], "丑": ["甲", "庚"],
    },
    # 戊土：四季喜甲丙癸（甲木疏土、丙火暖土、癸水润土）
    "戊": {
        "寅": ["丙", "甲", "癸"], "卯": ["丙", "甲", "癸"], "辰": ["甲", "丙", "癸"],
        "巳": ["甲", "丙", "癸"], "午": ["壬", "甲", "丙"], "未": ["癸", "丙", "甲"],
        "申": ["丙", "癸", "甲"], "酉": ["丙", "癸"], "戌": ["甲", "丙", "癸"],
        "亥": ["甲", "丙"], "子": ["丙", "甲"], "丑": ["丙", "甲"],
    },
    # 己土：四季喜丙甲癸（冬喜丙火）
    "己": {
        "寅": ["丙", "甲"], "卯": ["甲", "癸"], "辰": ["丙", "癸"],
        "巳": ["癸", "丙"], "午": ["癸", "丙"], "未": ["癸", "丙"],
        "申": ["丙", "癸"], "酉": ["丙", "癸"], "戌": ["甲", "丙", "癸"],
        "亥": ["丙", "甲"], "子": ["丙", "甲"], "丑": ["丙", "甲"],
    },
    # 庚金：春喜丙丁、夏喜壬丙、秋喜丁甲丙、冬喜丁丙
    "庚": {
        "寅": ["丙", "丁", "甲"], "卯": ["丁", "甲"], "辰": ["甲", "丁", "壬"],
        "巳": ["壬", "丙"], "午": ["壬", "癸"], "未": ["丁", "甲"],
        "申": ["丁", "甲"], "酉": ["丁", "甲", "丙"], "戌": ["甲", "壬"],
        "亥": ["丁", "丙"], "子": ["丁", "甲"], "丑": ["丙", "丁", "甲"],
    },
    # 辛金：春喜己壬、夏喜壬甲癸、秋喜壬甲、冬喜丙壬
    "辛": {
        "寅": ["己", "壬"], "卯": ["壬", "甲"], "辰": ["壬", "甲"],
        "巳": ["壬", "甲", "癸"], "午": ["壬", "己", "癸"], "未": ["壬", "庚"],
        "申": ["壬", "甲"], "酉": ["壬", "甲"], "戌": ["壬", "甲"],
        "亥": ["壬", "丙"], "子": ["丙", "壬"], "丑": ["丙", "壬"],
    },
    # 壬水：春喜庚丙、夏喜辛庚、秋喜戊丁、冬喜戊丙
    "壬": {
        "寅": ["庚", "丙"], "卯": ["戊", "辛"], "辰": ["甲", "庚"],
        "巳": ["辛", "庚"], "午": ["癸", "庚"], "未": ["辛", "甲"],
        "申": ["戊", "丁"], "酉": ["甲", "庚"], "戌": ["甲", "丙"],
        "亥": ["戊", "丙"], "子": ["戊", "丙"], "丑": ["丙", "甲"],
    },
    # 癸水：春喜辛丙、夏喜辛庚、秋喜丁辛、冬喜丙辛
    "癸": {
        "寅": ["辛", "丙"], "卯": ["庚", "辛"], "辰": ["辛", "甲"],
        "巳": ["辛"], "午": ["庚", "壬"], "未": ["庚", "辛"],
        "申": ["丁"], "酉": ["辛", "丙"], "戌": ["辛", "甲"],
        "亥": ["庚", "辛"], "子": ["丙", "辛"], "丑": ["丙", "辛"],
    },
}

# 各月令调候气候说明（《穷通宝鉴》论四时气候）
_TIAOHOU_SEASON = {
    "寅": "春初余寒未尽，木方生，喜火暖、水润",
    "卯": "仲春木旺，喜金制木、火泄秀",
    "辰": "季春土旺，木渐衰，喜金制木、水润土",
    "巳": "孟夏火旺，喜水济火、金发水源",
    "午": "仲夏火极旺，喜水润泽、金发水源",
    "未": "季夏土旺火炎，喜水润土、金生水",
    "申": "孟秋金旺，喜火炼金",
    "酉": "仲秋金极旺，喜火炼金、水泄秀",
    "戌": "季秋土旺，喜火暖土、木疏土",
    "亥": "孟冬水旺寒，喜火暖局、土制水",
    "子": "仲冬水极旺寒，喜火暖局、土堤防",
    "丑": "季冬土旺寒湿，喜火暖土、木疏土",
}


def _wuhe_pair(a, b):
    """返回 a、b 两天干的五合化气五行，无合返回 None"""
    for (x, y), wx in TIANGAN_WUHE.items():
        if (a == x and b == y) or (a == y and b == x):
            return wx
    return None


def _gan_ke_gan(a, b):
    """天干 a 是否克天干 b（按五行相克）"""
    return WO_KE.get(TIANGAN_WUXING[a]) == TIANGAN_WUXING[b]


def _tian_gan_ke(a, b):
    """返回 a、b 两天干相克描述（如 '甲克戊'），无克返回 None"""
    if _gan_ke_gan(a, b):
        return f"{a}克{b}"
    if _gan_ke_gan(b, a):
        return f"{b}克{a}"
    return None


def _zhi_relation_list(z1, z2):
    """返回 z1、z2 两地支的关系列表（六合/六冲/相刑/相害/伏吟）"""
    rel = []
    if z1 == z2:
        rel.append("伏吟")
    pair = (z1, z2) if z1 <= z2 else (z2, z1)
    if pair in LIUHE:
        rel.append("六合")
    if (z1, z2) in LIUCHONG or (z2, z1) in LIUCHONG:
        rel.append("六冲")
    for (x, y) in DIZHI_XING:
        if (z1 == x and z2 == y) or (z1 == y and z2 == x):
            rel.append("相刑")
            break
    for (x, y) in DIZHI_HAI:
        if (z1 == x and z2 == y) or (z1 == y and z2 == x):
            rel.append("相害")
            break
    return rel


def _get_current_dayun(self, year):
    """根据目标流年返回当前所处大运（无出生信息时返回 None）"""
    dayun = self.data.get("dayun", [])
    birth_year = self.data.get("birth_year")
    if not dayun:
        return None
    if birth_year:
        virtual_age = year - birth_year + 1
        for dy in dayun:
            if dy["start_age"] <= virtual_age <= dy["end_age"]:
                return dy
    return None


def _liunian_deep_verdict(self, gan_wx, zhi_wx, shishen, sui_yun_binglin,
                          tian_ke_di_chong, dayun):
    """生成深度流年综合断语"""
    congge = self.analyze_congge()
    if congge["是否从格"]:
        xishen = congge["喜用神"]
        jishen = congge["忌神"]
    else:
        wangshuai = self.analyze_wangshuai()
        xiyong = self.determine_xiyong(wangshuai)
        xishen = xiyong["xishen"]
        jishen = xiyong["jishen"]

    parts = []
    if sui_yun_binglin:
        parts.append("岁运并临，该年变化剧烈，宜谨慎行事")
    if tian_ke_di_chong:
        parts.append(f"天克地冲{('、'.join(tian_ke_di_chong))}，防重大变动（尤以日柱为甚）")

    gan_xi = "喜用" if gan_wx in xishen else ("忌神" if gan_wx in jishen else "平")
    zhi_xi = "喜用" if zhi_wx in xishen else ("忌神" if zhi_wx in jishen else "平")
    parts.append(f"流年天干{gan_wx}为{gan_xi}，地支{zhi_wx}为{zhi_xi}")

    if not (sui_yun_binglin or tian_ke_di_chong):
        if gan_xi == "喜用" and zhi_xi == "喜用":
            parts.append("岁运皆喜，流年顺遂，可积极进取")
        elif gan_xi == "忌神" or zhi_xi == "忌神":
            parts.append("岁运带忌，宜守不宜攻")
    return "；".join(parts)


def _get_tiaohou_yongsh(self):
    """
    《穷通宝鉴》调候用神查表（v1.3.2）

    调候用神：以月令气候为纲，寒湿喜暖燥、热燥喜寒湿，
    在扶抑用神之外，据「日干 × 月令」查表取具体天干用神。

    依据：《穷通宝鉴》（余春台本/梁湘润整理）调候用神表。

    Returns:
        dict: {日干, 月令, 调候用神, 调候五行, 说明}
    """
    day_gan = self.day_gan
    yuejian = self.data.get("yuejian", "")

    gan_list = _TIAOHOU.get(day_gan, {}).get(yuejian, [])

    wuxing_list = []
    for g in gan_list:
        wx = TIANGAN_WUXING.get(g)
        if wx and wx not in wuxing_list:
            wuxing_list.append(wx)

    season = _TIAOHOU_SEASON.get(yuejian, "月令气候不明")

    if gan_list:
        note = (f"{day_gan}日主生于{yuejian}月（{season}），"
                f"调候用神为{''.join(gan_list)}"
                f"（五行{'、'.join(wuxing_list)}）")
    else:
        note = f"{day_gan}日主生于{yuejian}月，无特定调候用神"

    return {
        "日干": day_gan,
        "月令": yuejian,
        "调候用神": gan_list,
        "调候五行": wuxing_list,
        "说明": note,
    }


def _analyze_liunian_deep(self, year):
    """
    深度流年分析（v1.3.2）

    在流年概览（analyze_liunian）基础上，增加：
    - 天干作用：流年天干对日主十神 + 与命局四干/大运天干的五合、相克
    - 地支作用：流年地支与命局四支/大运地支的冲、合、刑、害、伏吟
    - 岁运并临：流年干支与大运干支相同
    - 天克地冲：流年天干克某柱天干，且流年地支冲该柱地支

    依据：《三命通会》论岁运、《渊海子平》论太岁——岁运并临主重大变化，
    天克地冲主剧烈变动（尤以日柱为甚）。

    Args:
        year: 目标流年（公历年份，如 2026）

    Returns:
        dict: 深度流年分析
    """
    year_gz = BaziCalculator().get_year_ganzhi(year)
    gan, zhi = year_gz[0], year_gz[1]
    gan_wx = TIANGAN_WUXING.get(gan, "?")
    zhi_wx = DIZHI_WUXING.get(zhi, "?")

    shishen = get_shishen(self.day_gan, gan) if self.day_gan else "—"
    dayun = _get_current_dayun(self, year)
    birth_year = self.data.get("birth_year")
    virtual_age = (year - birth_year + 1) if birth_year else None

    # ---- 天干作用 ----
    tian_actions = [f"流年天干{gan}({gan_wx})为日主{self.day_gan}之{shishen}"]

    pillar_gans = [
        ("年干", self.data["year"][0] if self.data.get("year") else ""),
        ("月干", self.data["month"][0] if self.data.get("month") else ""),
        ("时干", self.data["hour"][0] if self.data.get("hour") else ""),
    ]
    for label, pg in pillar_gans:
        if not pg:
            continue
        he = _wuhe_pair(gan, pg)
        if he:
            tian_actions.append(f"流年天干{gan}与{label}{pg}五合化{he}")
        else:
            ke = _tian_gan_ke(gan, pg)
            if ke:
                tian_actions.append(f"流年天干{ke}（{label}{pg}）")

    if dayun and dayun.get("ganzhi"):
        dy_gan = dayun["ganzhi"][0]
        he = _wuhe_pair(gan, dy_gan)
        if he:
            tian_actions.append(f"流年天干{gan}与大运天干{dy_gan}五合化{he}")
        ke = _tian_gan_ke(gan, dy_gan)
        if ke:
            tian_actions.append(f"流年天干{ke}（大运天干{dy_gan}）")

    # ---- 地支作用 ----
    di_actions = []
    pillar_zhi = [
        ("年支", self.data["year"][1] if self.data.get("year") else ""),
        ("月支", self.data["month"][1] if self.data.get("month") else ""),
        ("日支", self.day_zhi),
        ("时支", self.data["hour"][1] if self.data.get("hour") else ""),
    ]
    for label, pz in pillar_zhi:
        if not pz:
            continue
        for r in _zhi_relation_list(zhi, pz):
            di_actions.append(f"流年地支{zhi}与{label}{pz}{r}")

    if dayun and dayun.get("ganzhi"):
        dy_zhi = dayun["ganzhi"][1]
        for r in _zhi_relation_list(zhi, dy_zhi):
            di_actions.append(f"流年地支{zhi}与大运地支{dy_zhi}{r}")

    # ---- 岁运并临 ----
    sui_yun_binglin = bool(dayun and dayun.get("ganzhi") == year_gz)

    # ---- 天克地冲 ----
    tian_ke_di_chong = []
    pillars = [
        ("年柱", self.data.get("year", "")),
        ("月柱", self.data.get("month", "")),
        ("日柱", self.data.get("day", "")),
        ("时柱", self.data.get("hour", "")),
    ]
    for label, gz in pillars:
        if not gz:
            continue
        pg, pz = gz[0], gz[1]
        tian_ke = _gan_ke_gan(gan, pg)
        di_chong = (zhi, pz) in LIUCHONG or (pz, zhi) in LIUCHONG
        if tian_ke and di_chong:
            tian_ke_di_chong.append(label)

    verdict = _liunian_deep_verdict(self, gan_wx, zhi_wx, shishen,
                                    sui_yun_binglin, tian_ke_di_chong, dayun)

    return {
        "年份": year,
        "干支": year_gz,
        "虚岁": virtual_age if virtual_age is not None else "—",
        "天干": {"五行": gan_wx, "十神": shishen, "作用": tian_actions},
        "地支": {"五行": zhi_wx, "作用": di_actions},
        "岁运并临": sui_yun_binglin,
        "天克地冲": tian_ke_di_chong,
        "综合断语": verdict,
    }


def _get_comprehensive_yongsh(self):
    """
    调候 + 扶抑 综合用神推荐（v1.3.2）

    扶抑用神依据日主旺衰（身强宜克泄耗、身弱宜生扶），
    调候用神依据《穷通宝鉴》月令气候（寒湿喜暖燥、热燥喜寒湿）。
    普通命局综合两者取用；从格命局以顺从旺势为第一要义，调候退居其次。

    Returns:
        dict: {扶抑用神, 调候用神, 综合用神, 综合忌神, 取用原则, 说明}
    """
    wangshuai = self.analyze_wangshuai()
    fuyi = self.determine_xiyong(wangshuai)
    tiaohou = self.get_tiaohou_yongsh()
    congge = self.analyze_congge()

    if congge["是否从格"]:
        xishen = list(congge["喜用神"])
        jishen = list(congge["忌神"])
        note = (f"从格（{congge['格局']}）：以顺从旺势为第一要义，"
                f"调候（{''.join(tiaohou['调候用神']) or '无'}）退居次要")
        principle = "从格顺势"
    else:
        xishen = []
        for wx in list(fuyi["xishen"]) + tiaohou["调候五行"]:
            if wx not in xishen:
                xishen.append(wx)
        jishen = list(fuyi["jishen"])
        note = f"扶抑（{fuyi['strategy']}）与调候（{tiaohou['说明']}）综合取用"
        principle = "扶抑+调候"

    return {
        "扶抑用神": fuyi,
        "调候用神": tiaohou,
        "综合用神": xishen,
        "综合忌神": jishen,
        "取用原则": principle,
        "说明": note,
    }


BaziCalculator.get_nayin = _get_nayin
BaziCalculator.get_xunkong = _get_xunkong
BaziCalculator._calculate_sizhu_original = BaziCalculator.calculate_sizhu
BaziCalculator.calculate_sizhu = _calculate_sizhu_extended
BaziAnalyzer.to_dict = _to_dict
BaziAnalyzer.to_json = _to_json
BaziAnalyzer.get_shensha = _get_shensha
BaziAnalyzer.get_wuxing_score = _get_wuxing_score
BaziAnalyzer.get_tiaohou_yongsh = _get_tiaohou_yongsh
BaziAnalyzer.analyze_liunian_deep = _analyze_liunian_deep
BaziAnalyzer.get_comprehensive_yongsh = _get_comprehensive_yongsh
