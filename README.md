# 命匣 · 八字排盘

> 一匣藏八字，方寸见乾坤。

**[下载单文件 ziping.html](https://github.com/MickChu/mingxia/raw/refs/heads/main/web/dist/ziping.html)** · [使用说明与历法口径](web/README.md)

下载并保存 `ziping.html` 后，用现代浏览器打开即可。排盘在本机运行，无需联网、安装 Python 或启动服务器。手机和电脑使用同一份文件。

## 排盘与隐私

- 支持公历、农历及闰月，按北京时间（UTC+8）计算，立春换年、十二节换月、零点换日，不做真太阳时修正。
- 可查看四柱、十神、藏干、纳音、旬空和交运日期。时辰不详时不补时柱、不计算精确起运；交节日列出相邻可能。
- 首页不列历史命例。个人命例库以口令加密文件保存，不上传。请保留最新文件和口令；口令无法找回。部分手机选择文件时可能因切到后台自动锁定而取消导入。

## 开发与验证

`main` 维护离线 HTML、JavaScript 引擎和共用该引擎的 CLI。使用 Node.js 24 或更新版本，在仓库根目录执行：

```sh
npm --prefix web test
npm --prefix web run build
```

输出文件：`web/dist/ziping.html`。使用成品不需要 Node.js。

## 历史版本

原 Python 版（含 Excel 报告、测试与旧版文档）保留在 [python 分支](https://github.com/MickChu/mingxia/tree/python)。旧版日柱基准有已知偏差，建议使用本页离线版。

## License

MIT
