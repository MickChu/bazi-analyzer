#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const Engine = require("./engine.cjs");
const { VaultSession, VaultError } = require("./vault.cjs");

const HELP = `子平离线工具（Node 24）

排盘：
  node cli.cjs chart --date YYYY-MM-DD --time HH:mm --gender 男|女 [--name 化名] [--json]
  node cli.cjs chart --lunar --date YYYY-MM-DD --time HH:mm --gender 男|女 [--leap] [--json]
  node cli.cjs chart --date YYYY-MM-DD --gender 男|女 --unknown-time [--json]
  农历模式下 --date 表示农历年月日；--leap 表示闰月。

命例库（口令只在隐藏提示中输入，不接收命令行参数，不写入日志）：
  node cli.cjs vault create --file 命例库.ziping.json
  node cli.cjs vault list   --file 命例库.ziping.json [--json]
  node cli.cjs vault add    --file 命例库.ziping.json --date YYYY-MM-DD --time HH:mm --gender 男|女 [--name 化名]
  node cli.cjs vault show   --file 命例库.ziping.json --id 编号 [--json]
  node cli.cjs vault remove --file 命例库.ziping.json --id 编号
  node cli.cjs vault export --file 命例库.ziping.json --output 新文件.ziping.json
  add/remove 会原子更新所指定的密文文件；export 另存一份重新随机加密的副本。

自检：
  node cli.cjs --selftest

口径：北京时间 UTC+8；立春换年、十二节换月；不做真太阳时；输入年份 1900—2100。
农历表覆盖公历 1900-01-31 至 2101-01-28；公历 1900-01-01 至 01-30 的农历标为“未覆盖”。`;

function parse(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (!token.startsWith("--")) { out._.push(token); continue; }
    const key = token.slice(2);
    if (key === "password" || key === "passphrase") throw new Error("拒绝通过命令行参数传入口令");
    if (["json", "lunar", "leap", "unknown-time", "selftest", "help"].includes(key)) out[key] = true;
    else {
      if (i + 1 >= argv.length || argv[i + 1].startsWith("--")) throw new Error(`参数 --${key} 缺少值`);
      out[key] = argv[++i];
    }
  }
  return out;
}
function required(args, key) {
  if (!args[key]) throw new Error(`缺少参数 --${key}`);
  return args[key];
}
function dateParts(text) {
  const match = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(text || "");
  if (!match) throw new Error("日期格式须为 YYYY-MM-DD");
  return { year: Number(match[1]), month: Number(match[2]), day: Number(match[3]) };
}
function timeParts(text) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(text || "");
  if (!match) throw new Error("时间格式须为 HH:mm（24 小时制）");
  return { hour: Number(match[1]), minute: Number(match[2]) };
}
function chartInputFromArgs(args) {
  const date = dateParts(required(args, "date"));
  const unknownTime = Boolean(args["unknown-time"]);
  const time = unknownTime ? { hour: null, minute: null } : timeParts(required(args, "time"));
  return {
    calendar: args.lunar ? "lunar" : "solar", ...date, ...time,
    gender: required(args, "gender"), name: args.name || "", leap: Boolean(args.leap), unknownTime
  };
}
function pillarText(v) { return v.unknown ? "未详" : `${v.pillar}（${v.tenGod}）`; }
function printChart(chart) {
  const p = chart.pillars;
  console.log(`${chart.input.name ? `${chart.input.name} · ` : ""}${chart.solar.text} · ${chart.input.gender}`);
  console.log(`公历：${chart.solar.text}　农历：${chart.lunar?.text || "未覆盖"}`);
  console.log(`四柱：${pillarText(p.year)}　${pillarText(p.month)}　${pillarText(p.day)}　${pillarText(p.hour)}`);
  for (const key of ["year", "month", "day", "hour"]) {
    const v = p[key];
    if (v.unknown) { console.log(`${v.title}：时辰不详，留空`); continue; }
    console.log(`${v.title}：${v.pillar}；天干${v.stem}${v.tenGod}；藏干 ${v.hidden.map(h => `${h.gan}${h.role}·${h.tenGod}`).join("、")}；纳音 ${v.nayin}；旬空 ${v.xunkong}`);
  }
  console.log(`节令：上一节 ${chart.terms.previousJie.name} ${chart.terms.previousJie.at}；下一节 ${chart.terms.nextJie.name} ${chart.terms.nextJie.at}`);
  if (chart.uncertainty) console.log(`时辰不详提示：${chart.uncertainty.summary} 年柱 ${chart.uncertainty.year.join(" / ")}，月柱 ${chart.uncertainty.month.join(" / ")}`);
  if (!chart.luck) console.log("起运：时辰不详，停止精确起运与大运计算。");
  else {
    console.log(`起运：${chart.luck.direction}，距${chart.luck.targetJie} ${chart.luck.distanceDays.toFixed(4)} 日；折 ${chart.luck.duration.years}年${chart.luck.duration.months}月${chart.luck.duration.days}日；交运 ${chart.luck.start}`);
    console.log("大运：" + chart.luck.dayun.map(v => `${v.pillar}(${v.start.slice(0, 10)}起)`).join("　"));
  }
}
function jsonInput(item) { return item.input; }
function usageError(message) {
  console.error(`错误：${message}\n运行 node cli.cjs --help 查看用法。`);
  process.exitCode = 2;
}
function friendlyError(error) {
  if (error instanceof Engine.BaziError || error instanceof VaultError) console.error(`错误：${error.message}`);
  else console.error(`错误：${error.message || "未知错误"}`);
  process.exitCode = 1;
}

let pipedLines;
async function pipedLine() {
  if (!pipedLines) {
    pipedLines = await new Promise((resolve, reject) => {
      let data = "";
      process.stdin.setEncoding("utf8");
      process.stdin.on("data", chunk => data += chunk);
      process.stdin.on("end", () => resolve(data.split(/\r?\n/)));
      process.stdin.on("error", reject);
    });
  }
  if (!pipedLines.length) throw new Error("等待口令输入，但标准输入已结束");
  return pipedLines.shift();
}
async function hiddenLine(label) {
  if (!process.stdin.isTTY) return pipedLine();
  return new Promise((resolve, reject) => {
    let value = "";
    process.stderr.write(label);
    process.stdin.setRawMode(true);
    process.stdin.resume();
    process.stdin.setEncoding("utf8");
    const finish = (error) => {
      process.stdin.removeListener("data", onData);
      process.stdin.setRawMode(false);
      process.stdin.pause();
      process.stderr.write("\n");
      if (error) reject(error); else resolve(value);
    };
    const onData = buf => {
      for (const ch of buf) {
        if (ch === "\u0003") { finish(new Error("已取消")); return; }
        if (ch === "\r" || ch === "\n") { finish(); return; }
        if (ch === "\u007f" || ch === "\b") value = [...value].slice(0, -1).join("");
        else value += ch;
      }
    };
    process.stdin.on("data", onData);
  });
}
async function askPass(confirm = false) {
  const first = await hiddenLine("个人口令（至少 12 位，不回显）：");
  if (confirm) {
    const second = await hiddenLine("再次输入口令确认：");
    if (first !== second) throw new VaultError("PASSWORD_MISMATCH", "两次口令不一致");
  }
  return first;
}
async function importVault(file) {
  if (!fs.existsSync(file)) throw new VaultError("NOT_FOUND", "命例库文件不存在");
  const text = fs.readFileSync(file, "utf8");
  return VaultSession.import(text, await askPass(false));
}
function atomicWrite(file, text) {
  const target = path.resolve(file);
  const temp = `${target}.tmp-${process.pid}`;
  fs.writeFileSync(temp, text, { encoding: "utf8", mode: 0o600 });
  fs.renameSync(temp, target);
}
async function runVault(args) {
  const action = args._[1];
  const file = required(args, "file");
  if (action === "create") {
    if (fs.existsSync(file)) throw new VaultError("EXISTS", "目标文件已存在；请换一个文件名，避免覆盖已有命例库");
    const session = await VaultSession.create(await askPass(true));
    atomicWrite(file, await session.encrypt());
    session.lock();
    console.log(`已创建空命例库：${path.resolve(file)}`);
    return;
  }
  const session = await importVault(file);
  try {
    if (action === "list") {
      const items = session.list();
      if (args.json) console.log(JSON.stringify(items, null, 2));
      else if (!items.length) console.log("命例库为空。");
      else items.forEach((v, i) => console.log(`${i + 1}. ${v.input.name || "未命名"} · ${v.input.year}-${String(v.input.month).padStart(2, "0")}-${String(v.input.day).padStart(2, "0")} · ${v.input.unknownTime ? "时辰不详" : `${String(v.input.hour).padStart(2, "0")}:${String(v.input.minute).padStart(2, "0")}`} · ${v.input.gender} · ${v.id}`));
    } else if (action === "add") {
      const item = session.add(chartInputFromArgs(args));
      atomicWrite(file, await session.encrypt());
      console.log(`已保存命例 ${item.id}；更新后的密文已写入 ${path.resolve(file)}。请保留这一最新版文件。`);
    } else if (action === "show") {
      const id = required(args, "id");
      const item = session.get(id);
      if (!item) throw new VaultError("NOT_FOUND", "未找到该命例");
      const chart = Engine.calculate(jsonInput(item));
      console.log(args.json ? JSON.stringify(chart, null, 2) : "");
      if (!args.json) printChart(chart);
    } else if (action === "remove") {
      const id = required(args, "id");
      session.remove(id);
      atomicWrite(file, await session.encrypt());
      console.log(`已删除命例 ${id}；更新后的密文已写入 ${path.resolve(file)}。`);
    } else if (action === "export") {
      const output = path.resolve(required(args, "output"));
      if (output === path.resolve(file)) throw new Error("export 的 --output 不能与源文件相同；源文件不会改写");
      atomicWrite(output, await session.encrypt());
      console.log(`已导出重新随机加密的命例库：${output}。请保留这一最新版文件。`);
    } else throw new Error("未知 vault 操作");
  } finally {
    session.lock();
  }
}

function assert(condition, message) {
  if (!condition) throw new Error(`自检失败：${message}`);
}
function checkBuiltArtifacts() {
  const file = path.join(__dirname, "dist", "ziping.html");
  assert(fs.existsSync(file), "缺少构建产物 dist/ziping.html（请先运行 npm run build 或 npm test）");
  const html = fs.readFileSync(file, "utf8");
  assert(!html.includes("/*__STYLES__*/") && !html.includes("/*__SCRIPTS__*/"), "构建产物仍有未替换占位符");
  assert(html.includes("connect-src 'none'"), "构建产物 CSP 必须禁止网络连接");
  assert(!/<(?:script|link|img|iframe)\b[^>]+(?:src|href)\s*=\s*["']https?:/i.test(html), "构建产物不得包含远程资源");
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert(scripts.length === 1, "构建产物必须只有一个内联脚本块");
  new vm.Script(scripts[0][1], { filename: "ziping-inline.js" });
  const styles = [...html.matchAll(/<style>([\s\S]*?)<\/style>/g)];
  assert(styles.length === 1 && styles[0][1].includes("[hidden]{display:none!important}"), "[hidden] 清理规则必须优先于界面样式");
  assert(!/\b(?:localStorage|sessionStorage|indexedDB)\b/.test(scripts[0][1]), "页面脚本不得使用浏览器持久化存储");
  assert(!/\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(/.test(scripts[0][1]), "页面脚本不得发起网络请求");
  const app = fs.readFileSync(path.join(__dirname, "ui", "app.js"), "utf8");
  assert(/querySelectorAll\("\[data-home\]"\)[\s\S]{0,220}lockAll\(/.test(app), "所有 data-home 返回按钮都必须调用 lockAll");
  assert(/addEventListener\("visibilitychange"[\s\S]{0,180}document\.hidden\)\s*lockAll\(/.test(app), "切到后台必须无条件锁库");
  assert(/addEventListener\("pagehide",\s*\(\)\s*=>\s*lockAll\(/.test(app), "pagehide 必须无条件锁库");
  assert(/addEventListener\("pageshow",[\s\S]{0,120}event\.persisted\)\s*lockAll\(/.test(app), "BFCache 页面恢复也必须再次锁库");
  assert(/function lockAll[\s\S]{0,180}securityEpoch\+\+/.test(app), "lockAll 必须先推进会话代次，淘汰晚到异步操作");
  assert(/await vault\.encrypt\(\)[\s\S]{0,260}isCurrentOperation/.test(app), "加密完成后必须重新验证会话代次");
  assert(/await file\.text\(\)[\s\S]{0,180}isCurrentOperation/.test(app), "文件读取完成后必须重新验证会话代次");
  assert(/await Vault\.VaultSession\.import[\s\S]{0,220}imported\.lock\(\)/.test(app), "锁定后才完成的解锁结果必须立即销毁新密钥");
  assert((app.match(/created\.lock\(\)/g) || []).length >= 2, "锁定后才完成的创建会话必须立即销毁新密钥");
}
function chartAt(date, time, gender = "男") {
  const [y, m, d] = date.split("-").map(Number);
  const [h, min] = time ? time.split(":").map(Number) : [null, null];
  return Engine.calculate({ calendar: "solar", year: y, month: m, day: d, hour: h, minute: min, gender, unknownTime: !time });
}
async function expectReject(promise, label) {
  let rejected = false;
  try { await (typeof promise === "function" ? promise() : promise); } catch { rejected = true; }
  assert(rejected, label);
}
async function selftest() {
  const checks = [];
  const sample = (date, time, expected, label) => {
    const c = chartAt(date, time);
    const got = c.pillars.year.pillar + c.pillars.month.pillar + c.pillars.day.pillar + (c.pillars.hour.unknown ? "" : c.pillars.hour.pillar);
    assert(got === expected, `${label} 期望 ${expected}，得到 ${got}`);
    checks.push(`${label} ${got}`);
  };
  sample("2005-12-23", "08:37", "乙酉戊子辛巳壬辰", "固定样例一");
  sample("2022-08-28", "01:50", "壬寅戊申癸丑癸丑", "固定样例二");
  sample("2024-02-29", "12:00", "甲辰丙寅癸亥戊午", "闰日");
  sample("2026-02-03", "12:00", "乙巳己丑戊申戊午", "立春前日柱");
  sample("2026-02-04", "12:00", "丙午庚寅己酉庚午", "立春日柱");
  sample("2026-02-05", "12:00", "丙午庚寅庚戌壬午", "立春后日柱");
  assert(chartAt("2026-02-03", "12:00").pillars.year.pillar === "乙巳", "2026-02-03 应按立春换年");
  assert(chartAt("2026-02-04", "12:00").pillars.year.pillar === "丙午", "2026-02-04 应按立春换年");
  assert(chartAt("2026-02-05", "12:00").pillars.year.pillar === "丙午", "2026-02-05 年柱");
  assert(chartAt("2026-12-13", "").pillars.day.pillar === "辛酉", "2026-12-13 日柱辛酉");
  checks.push("2026-12-13 日柱辛酉");
  const before = chartAt("2024-02-04", "16:20");
  const after = chartAt("2024-02-04", "16:40");
  assert(before.pillars.year.pillar + before.pillars.month.pillar === "癸卯乙丑", "2024 立春前应癸卯乙丑");
  assert(after.pillars.year.pillar + after.pillars.month.pillar === "甲辰丙寅", "2024 立春后应甲辰丙寅");
  checks.push(`立春交节 ${before.pillars.year.pillar}${before.pillars.month.pillar} → ${after.pillars.year.pillar}${after.pillars.month.pillar}（${Engine.solarTermInstant(2024, "立春").text}）`);
  const unknown = chartAt("2024-02-04", "");
  assert(unknown.pillars.hour.unknown && unknown.luck === null, "时辰不详须留空时柱并停止起运");
  assert(unknown.uncertainty?.year.length === 2, "交节日时辰不详须给出相邻年柱可能");
  checks.push("时辰不详与交节相邻可能");
  const dayMaster = chartAt("2005-12-23", "08:37").pillars.day;
  assert(dayMaster.tenGod === "日主" && dayMaster.tenGod !== "比肩", "日柱天干主星须显示日主，不重复计为比肩");
  checks.push("日柱天干主星显示日主");
  const beforeLunarEpoch = chartAt("1900-01-01", "12:00");
  const lastDayBeforeLunarEpoch = chartAt("1900-01-30", "12:00");
  assert(beforeLunarEpoch.lunar === null && lastDayBeforeLunarEpoch.lunar === null, "公历 1900-01-01 至 01-30 不在农历表内，必须标为未覆盖");
  assert(chartAt("1900-01-31", "12:00").lunar.text === "1900年1月1日", "公历 1900-01-31 应对应农历 1900 年正月初一");
  checks.push("农历历表起点前标为未覆盖");
  const table = Engine.lunarTableInfo();
  assert(table.yearCount === 201 && table.startYear === 1900 && table.endYear === 2100, "农历历表须完整覆盖 1900—2100 共 201 年");
  assert(table.startSolar === "1900-01-31" && table.endSolar === "2101-01-28", "农历历表公历覆盖边界须准确");
  assert(Engine.solarToLunarParts({ year: 2101, month: 1, day: 28 })?.month === 12, "历表末日应对应农历 2100 年十二月");
  assert(Engine.solarToLunarParts({ year: 2101, month: 1, day: 29 }) === null, "历表末日之后必须返回未覆盖");
  assert(table.leapMonth2033 === 11 && table.leapDays2033 === 29, "2033 年应识别为闰十一月，共 29 日");
  const leap2033Start = Engine.calculate({ calendar: "lunar", year: 2033, month: 11, day: 1, hour: 12, minute: 0, gender: "男", leap: true });
  assert(leap2033Start.solar.text === "2033-12-22 12:00", "2033 闰十一月初一应换算为公历 2033-12-22");
  await expectReject(async () => Engine.calculate({ calendar: "lunar", year: 2033, month: 11, day: 30, hour: 12, minute: 0, gender: "男", leap: true }), "2033 闰十一月第 30 日必须拒绝");
  checks.push("农历历表 201 年、准确边界与 2033 闰十一月");
  await expectReject(async () => Engine.calculate({ calendar: "solar", year: 2023, month: 2, day: 29, hour: 8, minute: 0, gender: "男" }), "无效公历日期必须拒绝");
  await expectReject(async () => Engine.calculate({ calendar: "lunar", year: 2024, month: 2, day: 31, hour: 8, minute: 0, gender: "男" }), "无效农历日期必须拒绝");
  const lunarNewYear = Engine.calculate({ calendar: "lunar", year: 2024, month: 1, day: 1, hour: 12, minute: 0, gender: "男" });
  assert(lunarNewYear.solar.text === "2024-02-10 12:00", "农历 2024 正月初一应换算为公历 2024-02-10");
  const lunarLeap = Engine.calculate({ calendar: "lunar", year: 2023, month: 2, day: 1, hour: 12, minute: 0, gender: "男", leap: true });
  assert(lunarLeap.solar.text === "2023-03-22 12:00", "农历 2023 闰二月初一应换算为公历 2023-03-22");
  checks.push("无效公历/农历日期拒绝");
  checks.push("农历新年与闰月换算");
  const luck = chartAt("2005-12-23", "08:37").luck;
  assert(luck && /^20\d\d-\d\d-\d\d \d\d:\d\d$/.test(luck.start) && luck.dayun.length === 9, "起运与公历交运日期");
  checks.push(`起运 ${luck.direction} ${luck.start}，${luck.dayun[0].pillar}起`);
  const passA = "青灯古卷-2026-Aa!", passB = "星河入海-2026-Bb!";
  const a = await VaultSession.create(passA);
  a.add({ calendar: "solar", year: 2005, month: 12, day: 23, hour: 8, minute: 37, unknownTime: false, gender: "男", leap: false, name: "甲库" });
  const aText = await a.encrypt();
  assert(!aText.includes("甲库") && !aText.includes("2005"), "密文不得泄露命例明文");
  const reopenedA = await VaultSession.import(aText, passA);
  assert(reopenedA.count() === 1 && reopenedA.list()[0].input.name === "甲库", "正确口令解锁");
  const existing = reopenedA.list()[0];
  reopenedA.replace(existing.id, { ...existing.input, hour: 9, name: "甲库更新" });
  const updatedText = await reopenedA.encrypt();
  assert(updatedText !== aText && !updatedText.includes("甲库更新"), "保存到已有库须原位更新并重新随机加密");
  const verifiedUpdate = await VaultSession.import(updatedText, passA);
  assert(verifiedUpdate.count() === 1 && verifiedUpdate.list()[0].id === existing.id && verifiedUpdate.list()[0].input.name === "甲库更新", "更新后的已有库应保持编号并可重新解锁");
  await expectReject(VaultSession.import(aText, "错误口令-Xxxx-2026!"), "错误口令必须拒绝");
  const b = await VaultSession.create(passB);
  b.add({ calendar: "solar", year: 2022, month: 8, day: 28, hour: 1, minute: 50, unknownTime: false, gender: "女", leap: false, name: "乙库" });
  const bText = await b.encrypt();
  const reopenedB = await VaultSession.import(bText, passB);
  assert(reopenedB.count() === 1 && reopenedB.list()[0].input.name === "乙库", "第二个个人库独立");
  await expectReject(VaultSession.import(aText, passB), "乙库口令不得读取甲库");
  const envelope = JSON.parse(aText);
  const bytes = Buffer.from(envelope.ciphertext, "base64");
  bytes[10] ^= 0xff;
  envelope.ciphertext = bytes.toString("base64");
  await expectReject(VaultSession.import(JSON.stringify(envelope), passA), "密文损坏必须拒绝");
  [a, reopenedA, verifiedUpdate, b, reopenedB].forEach(v => v.lock());
  checks.push("口令加密、已有库原位更新、重新随机导出、错误口令拒绝、双库隔离与密文损坏拒绝");
  checkBuiltArtifacts();
  checks.push("构建产物内联可解析、无网络/持久化存储、隐藏规则与首页锁库入口检查");
  console.log("CLI 自检通过：");
  checks.forEach(v => console.log(`  ✓ ${v}`));
}

async function main() {
  const args = parse(process.argv.slice(2));
  if (args.help || (!args._.length && !args.selftest)) { console.log(HELP); return; }
  if (args.selftest) return selftest();
  if (args._[0] === "chart") {
    const chart = Engine.calculate(chartInputFromArgs(args));
    if (args.json) console.log(JSON.stringify(chart, null, 2)); else printChart(chart);
    return;
  }
  if (args._[0] === "vault") return runVault(args);
  throw new Error(`未知命令：${args._[0]}`);
}
main().catch(friendlyError);
