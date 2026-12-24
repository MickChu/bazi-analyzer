# 子平命理实战派宗师

## 浏览器离线版 · 子平

**[下载 ziping.html](https://github.com/MickChu/bazi-analyzer/raw/refs/heads/main/web/dist/ziping.html)** · [使用说明、CLI 与测试](web/README.md)

保存 HTML 后用现代浏览器打开，无需安装 Python 或 Node.js。原生 JavaScript 在本机计算，支持公历、农历闰月、四柱及大运流年。按北京时间（UTC+8）、零点换日，不做真太阳时修正；时辰不详时留空时柱。

首页不列历史命例。个人命例仅在主动保存时导出为口令加密文件。请保留最新文件并妥善保存口令，无法找回。部分手机在选择文件时可能因页面切到后台而自动锁定，取消本次导入。

以下为原 Python 版本说明。两个版本使用不同的计算引擎；旧版的日柱基准存在已知偏差，排盘请优先使用上方浏览器版。

## Python 版

八字命理分析系统，基于《滴天髓》《渊海子平》《三命通会》《穷通宝鉴》四大经典，纯离线运行，无需任何外部 API。

## 项目结构

`
bazi_analyzer_offline.py  # CLI 交互界面（直接运行）
bazi_engine.py            # 核心规则引擎（可被其他程序 import）
excel_report.py           # Excel 报告生成器（独立运行，依赖 openpyxl）
`

## 安装依赖

项目核心引擎无外部依赖，纯 Python 3 标准库实现。Excel 报告功能需额外安装 openpyxl：

`ash
# 任意 Python 3 环境即可运行
python bazi_analyzer_offline.py
`

## 功能特性

- **八字排盘**：输入出生时间，自动排出年柱、月柱、日柱、时柱
- **十神系统**：自动推算各柱十神（比肩、劫财、食神、伤官、正财、偏财、正官、七杀、正印、偏印）
- **五行分析**：天干地支五行属性、地支藏干、月令深浅
- **格局判定**：普通命局、从旺命局、从势命局等
- **大运推演**：十年一步大运，自动排布
- **流年分析**：逐年纪柱、五行、冲合会刑穿
- **用神选取**：结合《穷通宝鉴》调候用神与扶抑用神

## 使用方法

`ash
python bazi_analyzer_offline.py
`

按提示输入性别、出生日期（公历/农历）、出生时间，即可获得完整命局分析报告。

生成 Excel 命盘报告（7 个 Sheet：命盘总览 / 十神分析 / 五行力量 / 格局分析 / 神煞系统 / 胎元命宫身宫 / 大运流年，含图表）：

`bash
python excel_report.py --year 1990 --month 6 --day 15 --hour 12 --gender 男 --output report.xlsx
`

## 设计理念

- **直断为本**：重结构、重五行流通，轻神煞
- **完全离线**：零依赖、零网络请求
- **经典为据**：所有规则来源于子平古籍经典

## License

MIT