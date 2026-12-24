(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ZipingEngine = factory();
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const STEMS = [..."甲乙丙丁戊己庚辛壬癸"];
  const BRANCHES = [..."子丑寅卯辰巳午未申酉戌亥"];
  const ELEMENTS = ["木", "火", "土", "金", "水"];
  const STEM_ELEMENT = { 甲: "木", 乙: "木", 丙: "火", 丁: "火", 戊: "土", 己: "土", 庚: "金", 辛: "金", 壬: "水", 癸: "水" };
  const BRANCH_ELEMENT = { 子: "水", 丑: "土", 寅: "木", 卯: "木", 辰: "土", 巳: "火", 午: "火", 未: "土", 申: "金", 酉: "金", 戌: "土", 亥: "水" };
  const STEM_YINYANG = Object.fromEntries(STEMS.map((v, i) => [v, i % 2 ? "阴" : "阳"]));
  const HIDDEN = {
    子: [["癸", "本气"]],
    丑: [["己", "本气"], ["癸", "中气"], ["辛", "余气"]],
    寅: [["甲", "本气"], ["丙", "中气"], ["戊", "余气"]],
    卯: [["乙", "本气"]],
    辰: [["戊", "本气"], ["乙", "中气"], ["癸", "余气"]],
    巳: [["丙", "本气"], ["庚", "中气"], ["戊", "余气"]],
    午: [["丁", "本气"], ["己", "中气"]],
    未: [["己", "本气"], ["丁", "中气"], ["乙", "余气"]],
    申: [["庚", "本气"], ["壬", "中气"], ["戊", "余气"]],
    酉: [["辛", "本气"]],
    戌: [["戊", "本气"], ["辛", "中气"], ["丁", "余气"]],
    亥: [["壬", "本气"], ["甲", "中气"]]
  };
  const NAYIN = [
    "海中金", "炉中火", "大林木", "路旁土", "剑锋金", "山头火",
    "涧下水", "城头土", "白蜡金", "杨柳木", "泉中水", "屋上土",
    "霹雳火", "松柏木", "长流水", "沙中金", "山下火", "平地木",
    "壁上土", "金箔金", "覆灯火", "天河水", "大驿土", "钗钏金",
    "桑柘木", "大溪水", "沙中土", "天上火", "石榴木", "大海水"
  ];
  const XUNKONG = ["戌亥", "申酉", "午未", "辰巳", "寅卯", "子丑"];
  const TERM_INFO = [
    ["小寒", 285, 1, 6], ["大寒", 300, 1, 20], ["立春", 315, 2, 4],
    ["雨水", 330, 2, 19], ["惊蛰", 345, 3, 6], ["春分", 0, 3, 20],
    ["清明", 15, 4, 5], ["谷雨", 30, 4, 20], ["立夏", 45, 5, 6],
    ["小满", 60, 5, 21], ["芒种", 75, 6, 6], ["夏至", 90, 6, 21],
    ["小暑", 105, 7, 7], ["大暑", 120, 7, 23], ["立秋", 135, 8, 8],
    ["处暑", 150, 8, 23], ["白露", 165, 9, 8], ["秋分", 180, 9, 23],
    ["寒露", 195, 10, 8], ["霜降", 210, 10, 23], ["立冬", 225, 11, 7],
    ["小雪", 240, 11, 22], ["大雪", 255, 12, 7], ["冬至", 270, 12, 22]
  ];
  const JIE = [
    ["立春", 315, "寅"], ["惊蛰", 345, "卯"], ["清明", 15, "辰"],
    ["立夏", 45, "巳"], ["芒种", 75, "午"], ["小暑", 105, "未"],
    ["立秋", 135, "申"], ["白露", 165, "酉"], ["寒露", 195, "戌"],
    ["立冬", 225, "亥"], ["大雪", 255, "子"], ["小寒", 285, "丑"]
  ];
  const WUHU = { 甲: "丙", 己: "丙", 乙: "戊", 庚: "戊", 丙: "庚", 辛: "庚", 丁: "壬", 壬: "壬", 戊: "甲", 癸: "甲" };
  const WUSHU = { 甲: "甲", 己: "甲", 乙: "丙", 庚: "丙", 丙: "戊", 辛: "戊", 丁: "庚", 壬: "庚", 戊: "壬", 癸: "壬" };
  const LUNAR_INFO = [
    0x04bd8, 0x04ae0, 0x0a570, 0x054d5, 0x0d260, 0x0d950, 0x16554, 0x056a0, 0x09ad0, 0x055d2,
    0x04ae0, 0x0a5b6, 0x0a4d0, 0x0d250, 0x1d255, 0x0b540, 0x0d6a0, 0x0ada2, 0x095b0, 0x14977,
    0x04970, 0x0a4b0, 0x0b4b5, 0x06a50, 0x06d40, 0x1ab54, 0x02b60, 0x09570, 0x052f2, 0x04970,
    0x06566, 0x0d4a0, 0x0ea50, 0x06e95, 0x05ad0, 0x02b60, 0x186e3, 0x092e0, 0x1c8d7, 0x0c950,
    0x0d4a0, 0x1d8a6, 0x0b550, 0x056a0, 0x1a5b4, 0x025d0, 0x092d0, 0x0d2b2, 0x0a950, 0x0b557,
    0x06ca0, 0x0b550, 0x15355, 0x04da0, 0x0a5d0, 0x14573, 0x052d0, 0x0a9a8, 0x0e950, 0x06aa0,
    0x0aea6, 0x0ab50, 0x04b60, 0x0aae4, 0x0a570, 0x05260, 0x0f263, 0x0d950, 0x05b57, 0x056a0,
    0x096d0, 0x04dd5, 0x04ad0, 0x0a4d0, 0x0d4d4, 0x0d250, 0x0d558, 0x0b540, 0x0b5a0, 0x195a6,
    0x095b0, 0x049b0, 0x0a974, 0x0a4b0, 0x0b27a, 0x06a50, 0x06d40, 0x0af46, 0x0ab60, 0x09570,
    0x04af5, 0x04970, 0x064b0, 0x074a3, 0x0ea50, 0x06b58, 0x055c0, 0x0ab60, 0x096d5, 0x092e0,
    0x0c960, 0x0d954, 0x0d4a0, 0x0da50, 0x07552, 0x056a0, 0x0abb7, 0x025d0, 0x092d0, 0x0cab5,
    0x0a950, 0x0b4a0, 0x0baa4, 0x0ad50, 0x055d9, 0x04ba0, 0x0a5b0, 0x15176, 0x052b0, 0x0a930,
    0x07954, 0x06aa0, 0x0ad50, 0x05b52, 0x04b60, 0x0a6e6, 0x0a4e0, 0x0d260, 0x0ea65, 0x0d530,
    0x05aa0, 0x076a3, 0x096d0, 0x04afb, 0x04ad0, 0x0a4d0, 0x1d0b6, 0x0d250, 0x0d520, 0x0dd45,
    0x0b5a0, 0x056d0, 0x055b2, 0x049b0, 0x0a577, 0x0a4b0, 0x0aa50, 0x1b255, 0x06d20, 0x0ada0,
    0x14b63, 0x09370, 0x049f8, 0x04970, 0x064b0, 0x168a6, 0x0ea50, 0x06b20, 0x1a6c4, 0x0aae0,
    0x0a2e0, 0x0d2e3, 0x0c960, 0x0d557, 0x0d4a0, 0x0da50, 0x05d55, 0x056a0, 0x0a6d0, 0x055d4,
    0x052d0, 0x0a9b8, 0x0a950, 0x0b4a0, 0x0b6a6, 0x0ad50, 0x055a0, 0x0aba4, 0x0a5b0, 0x052b0,
    0x0b273, 0x06930, 0x07337, 0x06aa0, 0x0ad50, 0x14b55, 0x04b60, 0x0a570, 0x054e4, 0x0d160,
    0x0e968, 0x0d520, 0x0daa0, 0x16aa6, 0x056d0, 0x04ae0, 0x0a9d4, 0x0a2d0, 0x0d150, 0x0f252,
    0x0d520
  ];
  const DAY_MS = 86400000;
  const termCache = new Map();

  class BaziError extends Error {
    constructor(code, message) {
      super(message);
      this.name = "BaziError";
      this.code = code;
    }
  }

  function mod(n, m) { return ((n % m) + m) % m; }
  function pad(n) { return String(n).padStart(2, "0"); }
  function ganzhi(index) { const i = mod(index, 60); return STEMS[i % 10] + BRANCHES[i % 12]; }
  function gzIndex(pillar) {
    const s = STEMS.indexOf(pillar[0]), b = BRANCHES.indexOf(pillar[1]);
    for (let i = 0; i < 60; i++) if (i % 10 === s && i % 12 === b) return i;
    return -1;
  }
  function safeInt(value, min, max, label) {
    const n = Number(value);
    if (!Number.isInteger(n) || n < min || n > max) throw new BaziError("INVALID_INPUT", `${label}无效`);
    return n;
  }
  function validateSolarParts(parts) {
    const y = safeInt(parts.year, 1900, 2100, "年份");
    const m = safeInt(parts.month, 1, 12, "月份");
    const d = safeInt(parts.day, 1, 31, "日期");
    const dt = new Date(Date.UTC(y, m - 1, d));
    if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) {
      throw new BaziError("INVALID_DATE", "公历日期不存在");
    }
    const known = !parts.unknownTime;
    const h = known ? safeInt(parts.hour, 0, 23, "小时") : 0;
    const min = known ? safeInt(parts.minute, 0, 59, "分钟") : 0;
    return { year: y, month: m, day: d, hour: h, minute: min, unknownTime: !known };
  }
  function beijingMs(p) {
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - 8 * 3600000;
  }
  function fromInstant(ms) {
    const d = new Date(ms + 8 * 3600000);
    return {
      year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate(),
      hour: d.getUTCHours(), minute: d.getUTCMinutes(), second: d.getUTCSeconds()
    };
  }
  function formatBeijing(ms, seconds = false) {
    const p = fromInstant(ms);
    return `${p.year}-${pad(p.month)}-${pad(p.day)} ${pad(p.hour)}:${pad(p.minute)}${seconds ? ":" + pad(p.second) : ""}`;
  }
  function formatDateParts(p) { return `${p.year}-${pad(p.month)}-${pad(p.day)}`; }

  function julianDayFromMs(ms) { return ms / DAY_MS + 2440587.5; }
  function msFromJulianDay(jd) { return (jd - 2440587.5) * DAY_MS; }
  function deltaTSeconds(year) {
    let t;
    if (year >= 2005 && year <= 2050) {
      t = year - 2000;
      return 62.92 + 0.32217 * t + 0.005589 * t * t;
    }
    if (year >= 1986 && year < 2005) {
      t = year - 2000;
      return 63.86 + 0.3345 * t - 0.060374 * t * t + 0.0017275 * t ** 3 + 0.000651814 * t ** 4 + 0.00002373599 * t ** 5;
    }
    if (year > 2050) return 93 + 0.0035 * (year - 2050) ** 2;
    if (year >= 1961 && year < 1986) {
      t = year - 1975;
      return 45.45 + 1.067 * t - t * t / 260 - t ** 3 / 718;
    }
    if (year >= 1941 && year < 1961) {
      t = year - 1950;
      return 29.07 + 0.407 * t - t * t / 233 + t ** 3 / 2547;
    }
    if (year >= 1920 && year < 1941) {
      t = year - 1920;
      return 21.20 + 0.84493 * t - 0.0761 * t * t + 0.0020936 * t ** 3;
    }
    t = year - 1900;
    return -2.79 + 1.494119 * t - 0.0598939 * t * t + 0.0061966 * t ** 3 - 0.000197 * t ** 4;
  }
  function apparentSunLongitude(jdUt) {
    // Meeus / VSOP87D 地球日心黄经截断式。保留主要周期项，配合 ΔT、光行差与章动，
    // 足以在 1900—2100 的交节分钟边界上稳定判定。角度单位为弧度。
    const year = 2000 + (jdUt - 2451545) / 365.2425;
    const jde = jdUt + deltaTSeconds(year) / 86400;
    const tCentury = (jde - 2451545.0) / 36525;
    const t = (jde - 2451545.0) / 365250;
    const dot = series => series.reduce((sum, row) => sum + (row.length === 1 ? row[0] : row[0] * Math.cos(row[1] + row[2] * t)), 0);
    const l0 = dot([
      [175347046], [3341656, 4.6692568, 6283.07585], [34894, 4.6261, 12566.1517],
      [3497, 2.7441, 5753.3849], [3418, 2.8289, 3.5231], [3136, 3.6277, 77713.7715],
      [2676, 4.4181, 7860.4194], [2343, 6.1352, 3930.2097], [1324, 0.7425, 11506.7698],
      [1273, 2.0371, 529.691], [1199, 1.1096, 1577.3435], [990, 5.233, 5884.927],
      [902, 2.045, 26.298], [857, 3.508, 398.149], [780, 1.179, 5223.694],
      [753, 2.533, 5507.553], [505, 4.583, 18849.228], [492, 4.205, 775.523],
      [357, 2.920, 0.067], [317, 5.849, 11790.629], [284, 1.899, 796.298],
      [271, 0.315, 10977.079], [243, 0.345, 5486.778], [206, 4.806, 2544.314],
      [205, 1.869, 5573.143], [202, 2.458, 6069.777], [156, 0.833, 213.299],
      [132, 3.411, 2942.463], [126, 1.083, 20.775], [115, 0.645, 0.98],
      [103, 0.636, 4694.003], [102, 0.976, 15720.839], [102, 4.267, 7.114],
      [99, 6.21, 2146.17], [98, 0.68, 155.42], [86, 5.98, 161000.69]
    ]);
    const l1 = dot([
      [628331966747], [206059, 2.678235, 6283.07585], [4303, 2.6351, 12566.1517],
      [425, 1.59, 3.523], [119, 5.796, 26.298], [109, 2.966, 1577.344],
      [93, 2.59, 18849.23], [72, 1.14, 529.69], [68, 1.87, 398.15],
      [67, 4.41, 5507.55], [59, 2.89, 5223.69], [56, 2.17, 155.42],
      [45, 0.40, 796.3], [36, 0.47, 775.52], [29, 2.65, 7.11],
      [21, 5.34, 0.98], [19, 1.85, 5486.78], [19, 4.97, 213.3],
      [17, 2.99, 6275.96], [16, 0.03, 2544.31], [16, 1.43, 2146.17]
    ]);
    const l2 = dot([
      [52919], [8720, 1.0721, 6283.0758], [309, 0.867, 12566.152],
      [27, 0.05, 3.52], [16, 5.19, 26.30], [16, 3.68, 155.42],
      [10, 0.83, 18849.23], [9, 2.06, 77713.77], [7, 0.83, 775.52],
      [5, 4.66, 1577.34], [4, 1.03, 7.11], [4, 3.44, 5573.14]
    ]);
    const l3 = dot([[289, 5.844, 6283.076], [35], [17, 5.49, 12566.15], [3, 5.20, 155.42], [1, 4.72, 3.52]]);
    const l4 = dot([[114, 3.142, 0], [8, 4.13, 6283.08], [1, 3.84, 12566.15]]);
    const l5 = 1 * Math.cos(3.14);
    const earthLongitude = (l0 + l1 * t + l2 * t * t + l3 * t ** 3 + l4 * t ** 4 + l5 * t ** 5) / 100000000;
    const omega = (125.04 - 1934.136 * tCentury) * Math.PI / 180;
    const apparent = (earthLongitude * 180 / Math.PI + 180 - 0.09033 / 3600 - 0.00569 - 0.00478 * Math.sin(omega));
    return mod(apparent, 360);
  }
  function angleDelta(value, target) { return mod(value - target + 180, 360) - 180; }
  function solarTermInstant(year, name) {
    const info = TERM_INFO.find(v => v[0] === name);
    if (!info) throw new BaziError("INTERNAL", "未知节气");
    const key = `${year}:${name}`;
    if (termCache.has(key)) return termCache.get(key);
    let lo = Date.UTC(year, info[2] - 1, info[3], 12) - 4 * DAY_MS;
    let hi = lo + 4 * DAY_MS;
    let jlo = julianDayFromMs(lo), jhi = julianDayFromMs(hi);
    let dlo = angleDelta(apparentSunLongitude(jlo), info[1]);
    let dhi = angleDelta(apparentSunLongitude(jhi), info[1]);
    if (!(dlo < 0 && dhi >= 0)) {
      // The four-day bracket is deliberately generous; this only protects near-year wrap.
      lo = Date.UTC(year, info[2] - 1, info[3], 12) - 7 * DAY_MS;
      hi = lo + 10 * DAY_MS;
      jlo = julianDayFromMs(lo); jhi = julianDayFromMs(hi);
      dlo = angleDelta(apparentSunLongitude(jlo), info[1]);
      dhi = angleDelta(apparentSunLongitude(jhi), info[1]);
    }
    if (!(dlo < 0 && dhi >= 0)) throw new BaziError("CALCULATION", `节气求解失败（${year}${name}：${dlo.toFixed(2)}→${dhi.toFixed(2)}）`);
    for (let i = 0; i < 42; i++) {
      const mid = (jlo + jhi) / 2;
      if (angleDelta(apparentSunLongitude(mid), info[1]) < 0) jlo = mid; else jhi = mid;
    }
    const ms = Math.round(msFromJulianDay((jlo + jhi) / 2) / 1000) * 1000;
    const result = { name, ms, text: formatBeijing(ms, true) };
    termCache.set(key, result);
    return result;
  }

  function lunarLeapMonth(y) { checkLunarYear(y); return LUNAR_INFO[y - 1900] & 0xf; }
  function lunarLeapDays(y) { return lunarLeapMonth(y) ? ((LUNAR_INFO[y - 1900] & 0x10000) ? 30 : 29) : 0; }
  function lunarMonthDays(y, m) { return (LUNAR_INFO[y - 1900] & (0x10000 >> m)) ? 30 : 29; }
  function lunarYearDays(y) {
    let sum = 348;
    for (let bit = 0x8000; bit > 0x8; bit >>= 1) if (LUNAR_INFO[y - 1900] & bit) sum++;
    return sum + lunarLeapDays(y);
  }
  function lunarTableInfo() {
    let days = 0;
    for (let y = 1900; y <= 2100; y++) days += lunarYearDays(y);
    const end = new Date(Date.UTC(1900, 0, 31) + (days - 1) * DAY_MS);
    return {
      startYear: 1900, endYear: 2100, yearCount: LUNAR_INFO.length,
      startSolar: "1900-01-31", endSolar: `${end.getUTCFullYear()}-${pad(end.getUTCMonth() + 1)}-${pad(end.getUTCDate())}`,
      leapMonth2033: lunarLeapMonth(2033), leapDays2033: lunarLeapDays(2033)
    };
  }
  function checkLunarYear(y) {
    if (!Number.isInteger(y) || y < 1900 || y > 2100) throw new BaziError("INVALID_INPUT", "农历年份须在 1900—2100 之间");
  }
  function lunarToSolarParts(parts) {
    const y = safeInt(parts.year, 1900, 2100, "农历年份");
    const m = safeInt(parts.month, 1, 12, "农历月份");
    const d = safeInt(parts.day, 1, 30, "农历日期");
    const leap = Boolean(parts.leap);
    const leapMonth = lunarLeapMonth(y);
    if (leap && leapMonth !== m) throw new BaziError("INVALID_DATE", `${y} 年${leapMonth ? `闰${leapMonth}月` : "无闰月"}，所选闰月不存在`);
    const maxDay = leap ? lunarLeapDays(y) : lunarMonthDays(y, m);
    if (d > maxDay) throw new BaziError("INVALID_DATE", `该农历月只有 ${maxDay} 天`);
    let offset = 0;
    for (let i = 1900; i < y; i++) offset += lunarYearDays(i);
    for (let i = 1; i < m; i++) {
      offset += lunarMonthDays(y, i);
      if (leapMonth === i) offset += lunarLeapDays(y);
    }
    if (leap) offset += lunarMonthDays(y, m);
    offset += d - 1;
    const date = new Date(Date.UTC(1900, 0, 31) + offset * DAY_MS);
    return {
      year: date.getUTCFullYear(), month: date.getUTCMonth() + 1, day: date.getUTCDate(),
      hour: parts.hour, minute: parts.minute, unknownTime: Boolean(parts.unknownTime), lunarYear: y, lunarMonth: m,
      lunarDay: d, lunarLeap: leap
    };
  }
  function solarToLunarParts(parts) {
    let offset = Math.floor((Date.UTC(parts.year, parts.month - 1, parts.day) - Date.UTC(1900, 0, 31)) / DAY_MS);
    // 本表以公历 1900-01-31（农历 1900 年正月初一）为起点。
    // 此前的公历日期不属于历表覆盖范围，不能以负偏移推算第 0 日或负数日。
    if (offset < 0) return null;
    let y = 1900, days;
    while (y <= 2100) {
      days = lunarYearDays(y);
      if (offset < days) break;
      offset -= days;
      y++;
    }
    if (y > 2100) return null;
    const leap = lunarLeapMonth(y);
    let m = 1, isLeap = false;
    while (m <= 12) {
      let md = lunarMonthDays(y, m);
      if (offset < md) break;
      offset -= md;
      if (leap === m) {
        md = lunarLeapDays(y);
        if (offset < md) { isLeap = true; break; }
        offset -= md;
      }
      m++;
    }
    if (m > 12) return null;
    return { year: y, month: m, day: offset + 1, leap: isLeap };
  }

  function dayGanzhiIndex(y, m, d) {
    const diff = Math.floor((Date.UTC(y, m - 1, d) - Date.UTC(1900, 0, 31)) / DAY_MS);
    // 历元锚点经已知日柱交叉校验：1900-01-31 对应六十甲子序号 40（甲辰）。
    return mod(diff + 40, 60);
  }
  function yearGanzhiIndex(effectiveYear) { return mod(effectiveYear - 1984, 60); }
  function monthGanzhi(effectiveYear, branch) {
    const yearGan = STEMS[mod(effectiveYear - 1984, 10)];
    const offset = mod(BRANCHES.indexOf(branch) - 2, 12);
    return WUHU[yearGan] && (STEMS.indexOf(WUHU[yearGan]) + offset) % 10 >= 0
      ? STEMS[(STEMS.indexOf(WUHU[yearGan]) + offset) % 10] + branch : "";
  }
  function getShishen(dayGan, targetGan) {
    const generate = { 木: "火", 火: "土", 土: "金", 金: "水", 水: "木" };
    const control = { 木: "土", 土: "水", 水: "火", 火: "金", 金: "木" };
    const dw = STEM_ELEMENT[dayGan], tw = STEM_ELEMENT[targetGan];
    const same = STEM_YINYANG[dayGan] === STEM_YINYANG[targetGan];
    if (dw === tw) return same ? "比肩" : "劫财";
    if (generate[dw] === tw) return same ? "食神" : "伤官";
    if (control[dw] === tw) return same ? "偏财" : "正财";
    if (control[tw] === dw) return same ? "七杀" : "正官";
    return same ? "偏印" : "正印";
  }
  function pillarDetails(pillar, dayGan, title) {
    if (!pillar) return { title, unknown: true, pillar: null };
    const index = gzIndex(pillar);
    const [stem, branch] = [...pillar];
    return {
      title, pillar, stem, branch, stemElement: STEM_ELEMENT[stem], branchElement: BRANCH_ELEMENT[branch],
      stemYinYang: STEM_YINYANG[stem],
      // 日柱天干是命主自身，不以“比肩”重复计入十神主星。
      tenGod: title === "日柱" ? "日主" : getShishen(dayGan, stem),
      hidden: HIDDEN[branch].map(([gan, role]) => ({
        gan, role, element: STEM_ELEMENT[gan], tenGod: getShishen(dayGan, gan)
      })),
      nayin: NAYIN[Math.floor(index / 2)], xunkong: XUNKONG[Math.floor(index / 10)]
    };
  }
  function allJieAround(year) {
    const out = [];
    for (let y = year - 1; y <= year + 1; y++) {
      for (const [name, degree, branch] of JIE) out.push({ ...solarTermInstant(y, name), degree, branch, year: y });
    }
    return out.sort((a, b) => a.ms - b.ms);
  }
  function periodPillars(ms) {
    const yearAt = fromInstant(ms).year;
    const events = allJieAround(yearAt);
    const lichun = solarTermInstant(yearAt, "立春");
    const effectiveYear = ms >= lichun.ms ? yearAt : yearAt - 1;
    const prev = [...events].reverse().find(v => v.ms <= ms);
    const next = events.find(v => v.ms > ms);
    return {
      effectiveYear, yearPillar: ganzhi(yearGanzhiIndex(effectiveYear)),
      monthPillar: monthGanzhi(effectiveYear, prev.branch), prevJie: prev, nextJie: next
    };
  }
  function shiftCalendar(ms, { years = 0, months = 0, days = 0 }) {
    const local = new Date(ms + 8 * 3600000);
    let y = local.getUTCFullYear() + years;
    let m = local.getUTCMonth() + months;
    y += Math.floor(m / 12);
    m = mod(m, 12);
    const max = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
    const d = Math.min(local.getUTCDate(), max);
    const base = Date.UTC(y, m, d, local.getUTCHours(), local.getUTCMinutes(), local.getUTCSeconds()) - 8 * 3600000;
    return base + days * DAY_MS;
  }
  function calculateLuck(p, birthMs, yearPillar, monthPillar, gender) {
    if (p.unknownTime) return null;
    const yang = STEM_YINYANG[yearPillar[0]] === "阳";
    const male = gender === "男";
    const forward = (yang && male) || (!yang && !male);
    const events = allJieAround(p.year);
    const target = forward
      ? events.find(v => v.ms > birthMs)
      : [...events].reverse().find(v => v.ms <= birthMs);
    if (!target) return null;
    const distanceDays = Math.abs(target.ms - birthMs) / DAY_MS;
    const virtualMonthsExact = distanceDays * 4;
    const years = Math.floor(virtualMonthsExact / 12);
    const remMonths = virtualMonthsExact - years * 12;
    let months = Math.floor(remMonths);
    let days = Math.round((remMonths - months) * 30);
    if (days >= 30) { days = 0; months++; }
    if (months >= 12) { years++; months -= 12; }
    const startMs = shiftCalendar(birthMs, { years, months, days });
    const monthIdx = gzIndex(monthPillar);
    const dayun = [];
    for (let i = 0; i < 9; i++) {
      const step = i + 1;
      const pillar = ganzhi(monthIdx + (forward ? step : -step));
      const start = shiftCalendar(startMs, { years: i * 10 });
      const end = shiftCalendar(startMs, { years: (i + 1) * 10 });
      const firstYear = fromInstant(start).year;
      const annuals = [];
      for (let j = 0; j < 10; j++) {
        const y = firstYear + j;
        const lichun = solarTermInstant(y, "立春");
        annuals.push({ year: y, pillar: ganzhi(yearGanzhiIndex(y)), liChunMs: lichun.ms, liChun: lichun.text.slice(0, 16) });
      }
      dayun.push({ index: i, pillar, startMs: start, endMs: end, start: formatBeijing(start), end: formatBeijing(end), annuals });
    }
    return {
      direction: forward ? "顺排" : "逆排", forward,
      rule: "阳年男、阴年女顺排；阴年男、阳年女逆排；三日折一年",
      targetJie: target.name, targetAt: target.text, distanceDays,
      duration: { years, months, days }, startMs, start: formatBeijing(startMs), dayun
    };
  }
  function liuMonths(year) {
    const effectiveYear = year;
    const out = [];
    for (let i = 0; i < 12; i++) {
      const event = solarTermInstant(year, JIE[i][0]);
      const nextYear = i === 11 ? year + 1 : year;
      const nextIndex = i === 11 ? 0 : i + 1;
      const next = solarTermInstant(nextYear, JIE[nextIndex][0]);
      out.push({
        name: JIE[i][0], pillar: monthGanzhi(effectiveYear, JIE[i][2]),
        startMs: event.ms, endMs: next.ms, start: event.text.slice(0, 16), end: next.text.slice(0, 16)
      });
    }
    return out;
  }

  function normalizeInput(input) {
    if (!input || !["男", "女"].includes(input.gender)) throw new BaziError("INVALID_INPUT", "请选择性别");
    const common = { ...input, unknownTime: Boolean(input.unknownTime) };
    let solar;
    if (input.calendar === "lunar") solar = lunarToSolarParts(common);
    else solar = validateSolarParts(common);
    const clean = {
      calendar: input.calendar === "lunar" ? "lunar" : "solar",
      year: safeInt(input.year, input.calendar === "lunar" ? 1900 : 1900, 2100, input.calendar === "lunar" ? "农历年份" : "年份"),
      month: safeInt(input.month, 1, 12, input.calendar === "lunar" ? "农历月份" : "月份"),
      day: safeInt(input.day, 1, input.calendar === "lunar" ? 30 : 31, input.calendar === "lunar" ? "农历日期" : "日期"),
      hour: common.unknownTime ? null : safeInt(input.hour, 0, 23, "小时"),
      minute: common.unknownTime ? null : safeInt(input.minute, 0, 59, "分钟"),
      unknownTime: common.unknownTime, gender: input.gender, leap: Boolean(input.leap), name: ""
    };
    if (input.name != null) clean.name = String(input.name).trim().slice(0, 40);
    return { input: clean, solar };
  }
  function buildAt(solar, yearOverride, monthOverride) {
    const moment = beijingMs(solar);
    const period = periodPillars(moment);
    const yearPillar = yearOverride || period.yearPillar;
    const monthPillar = monthOverride || period.monthPillar;
    const dayPillar = ganzhi(dayGanzhiIndex(solar.year, solar.month, solar.day)); // 民用日 00:00 换日
    let hourPillar = null;
    if (!solar.unknownTime) {
      const hourBranch = BRANCHES[Math.floor((solar.hour + 1) / 2) % 12];
      const start = STEMS.indexOf(WUSHU[dayPillar[0]]);
      hourPillar = STEMS[(start + BRANCHES.indexOf(hourBranch)) % 10] + hourBranch;
    }
    return { moment, period, yearPillar, monthPillar, dayPillar, hourPillar };
  }
  function calculate(input) {
    const normalized = normalizeInput(input);
    const { solar } = normalized;
    const base = buildAt(solar);
    const dayGan = base.dayPillar[0];
    const pillars = {
      year: pillarDetails(base.yearPillar, dayGan, "年柱"), month: pillarDetails(base.monthPillar, dayGan, "月柱"),
      day: pillarDetails(base.dayPillar, dayGan, "日柱"),
      hour: solar.unknownTime ? pillarDetails(null, dayGan, "时柱") : pillarDetails(base.hourPillar, dayGan, "时柱")
    };
    let uncertainty = null;
    if (solar.unknownTime) {
      const startMs = beijingMs({ ...solar, hour: 0, minute: 0 });
      const endMs = beijingMs({ ...solar, hour: 23, minute: 59 });
      const start = periodPillars(startMs), end = periodPillars(endMs);
      if (start.yearPillar !== end.yearPillar || start.monthPillar !== end.monthPillar) {
        uncertainty = {
          year: [...new Set([start.yearPillar, end.yearPillar])],
          month: [...new Set([start.monthPillar, end.monthPillar])],
          summary: "当日跨越立春或节令，年/月柱存在相邻两种可能；须以准确出生时刻复核。"
        };
      }
    }
    const lunar = normalized.input.calendar === "lunar"
      ? { year: solar.lunarYear, month: solar.lunarMonth, day: solar.lunarDay, leap: solar.lunarLeap, text: `${solar.lunarYear}年${solar.lunarLeap ? "闰" : ""}${solar.lunarMonth}月${solar.lunarDay}日` }
      : (() => { const v = solarToLunarParts(solar); return v ? { ...v, text: `${v.year}年${v.leap ? "闰" : ""}${v.month}月${v.day}日` } : null; })();
    const luck = calculateLuck(solar, base.moment, base.yearPillar, base.monthPillar, normalized.input.gender);
    return {
      schema: 1, input: normalized.input,
      solar: { ...solar, text: `${formatDateParts(solar)} ${solar.unknownTime ? "时辰不详" : `${pad(solar.hour)}:${pad(solar.minute)}`}` },
      lunar, pillars, dayMaster: { gan: dayGan, element: STEM_ELEMENT[dayGan], yinYang: STEM_YINYANG[dayGan] },
      terms: {
        previousJie: { name: base.period.prevJie.name, at: base.period.prevJie.text, branch: base.period.prevJie.branch },
        nextJie: { name: base.period.nextJie.name, at: base.period.nextJie.text, branch: base.period.nextJie.branch }
      },
      uncertainty,
      convention: {
        timezone: "北京时间 UTC+8", yearBoundary: "立春换年", monthBoundary: "十二节换月",
        dayBoundary: "公历日 00:00 换日；23:00—23:59 作当日子时，不采用晚子时提前换日",
        trueSolarTime: "不做真太阳时修正", span: "公历、农历输入年份 1900—2100",
        lunarTable: "对应公历 1900-01-31 至 2101-01-28"
      },
      luck
    };
  }

  return {
    BaziError, calculate, lunarToSolarParts, solarToLunarParts, solarTermInstant, getShishen, liuMonths, lunarTableInfo,
    formatBeijing, _apparentSunLongitude: apparentSunLongitude,
    constants: { STEMS, BRANCHES, ELEMENTS, STEM_ELEMENT, BRANCH_ELEMENT, HIDDEN, NAYIN, XUNKONG, JIE }
  };
});
