#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.resolve(__dirname, "..");
const read = rel => fs.readFileSync(path.join(root, rel), "utf8");
let html = read("ui/template.html");
const styles = read("ui/styles.css");
const scripts = [
  read("engine.cjs"),
  read("vault.cjs"),
  read("ui/app.js")
].join("\n");
if (!html.includes("/*__STYLES__*/") || !html.includes("/*__SCRIPTS__*/")) throw new Error("模板占位符缺失");
if (/<\/script/i.test(scripts) || /<\/style/i.test(styles)) throw new Error("内联资源包含会破坏单文件边界的结束标签");
if (!styles.includes("[hidden]{display:none!important}")) throw new Error("样式缺少可覆盖组件 display 的 [hidden] 规则");
html = html.replace("/*__STYLES__*/", () => styles).replace("/*__SCRIPTS__*/", () => scripts);
const inlineScripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
if (inlineScripts.length !== 1) throw new Error("构建产物必须恰好包含一个内联脚本块");
new vm.Script(inlineScripts[0][1], { filename: "ziping-inline.js" });
const outputDir = path.join(root, "dist");
fs.mkdirSync(outputDir, { recursive: true });
const output = path.join(outputDir, "ziping.html");
fs.writeFileSync(output, html, "utf8");
console.log(`已生成 ${output}`);
console.log(`单文件大小 ${Buffer.byteLength(html)} 字节；无外链、无用户资料、无网络请求。`);
