# 成语探源 —— 寓言成语溯源与智能问答系统

《Python应用程序设计(A)》期末作品。Flask + MySQL + pyecharts + DeepSeek 实现的寓言成语主题网站。

## 环境准备

1. 确认 MySQL 已启动（本机 3306 端口），root 密码 `1234`
2. 创建虚拟环境并安装依赖（已做过可跳过）：

```bash
python -m venv venv
./venv/Scripts/python.exe -m pip install -r requirements.txt
```

## 启动

```bash
# 首次部署：建库建表 + 种子数据（10条示例成语、2个投票主题、账号 demo/123456）
./venv/Scripts/python.exe init_db.py

# 如需完整数据与日志：依次执行数据管线（见下文），再灌模拟使用数据
./venv/Scripts/python.exe gen_csvs.py
./venv/Scripts/python.exe import_data.py
./venv/Scripts/python.exe upgrade_db.py
./venv/Scripts/python.exe seed_fake.py

# 启动网站
./venv/Scripts/python.exe app.py
# 浏览器打开 http://127.0.0.1:5000
```

## 演示账号

| 账号 | 密码 | 说明 |
|---|---|---|
| `zhangsan` | `123456` | 注册最早、历史数据最全，答辩推荐 |
| `demo` / `lisi` / `wangwu` 等 | `123456` | 其余模拟用户均为该密码 |
| `test` | `test` | 单独注入的测试账号 |

数据库账号：MySQL `root / 1234`，库名 `chengyu_db`，Navicat 连接参数见 `config.py` 的连接串。

## 项目结构

```
chengyu_app/
├── app.py                 # 应用入口，创建 Flask app、注册 5 个蓝图
├── config.py              # 配置（MySQL连接串、密钥、DeepSeek 参数）
├── exts.py                # db 实例（单独拆出避免循环导入）
├── models.py              # 12 张表的 ORM 模型定义
├── ai_client.py           # AI 大模型客户端（OpenAI 兼容格式）
├── init_db.py             # 初始化脚本（建表+种子数据）
├── upgrade_db.py          # 升级脚本（加外键列、规范化典籍/分类并回填）
├── create_db.sql          # 建库建表 SQL（Navicat 截图/报告用）
├── gen_csvs.py            # 数据清洗：原始 JSON -> 3 份 CSV
├── import_data.py         # 3 份 CSV -> 数据库
├── seed_fake.py           # 灌入模拟用户使用数据（搜索/收藏/笔记/投票）
├── make_report_figures.py # 生成报告用的系统结构图、用例图
├── requirements.txt       # 依赖清单
├── report_figures/        # 报告插图（图1结构图、图2用例图）
├── routes/                # 蓝图（按功能拆分路由）
│   ├── auth.py            # 注册/登录/登出
│   ├── main.py            # 首页/列表(含筛选)/详情/搜索/个人中心
│   ├── interact.py        # 收藏/评论笔记/投票
│   ├── stats.py           # 统计图表 + JSON 数据接口 + 投票榜图
│   └── ai.py              # AI 助手（缓存→本地库→AI兜底）
├── templates/             # 11 个页面模板（base.html 为母版）
├── static/                # CSS 样式 + 本地 ECharts JS
├── data/                  # 原始数据与清洗后的 3 份 CSV
│   ├── idiom_raw.json     # 开源成语库原始数据（30895 条）
│   ├── idioms_master.csv  # 成语主数据（600 条）
│   ├── idioms_misuse.csv  # 易误解成语（234 条）
│   ├── dynasty_book_stats.csv # 朝代×典籍统计（70 行）
│   └── 数据来源说明.md
└── db_backup/             # 数据库升级前备份
```

## 12 张数据表

| 表 | 说明 |
|---|---|
| `users` | 用户 |
| `idioms` | 成语主数据（含典籍/分类外键） |
| `favorites` | 收藏 |
| `comments` | 笔记/评论 |
| `polls` | 投票主题（6 个） |
| `votes` | 投票记录 |
| `ai_logs` | AI 问答历史 + 缓存 |
| `search_logs` | 搜索日志 |
| `dynasty_stats` | 朝代-典籍统计（CSV 入库） |
| `source_books` | 典籍表（规范化实体） |
| `categories` | 分类表（规范化实体） |
| `visit_logs` | 页面访问日志 |

## 增删改查落点

- 增：注册、收藏、评论、投票、搜索日志、AI 问答记录
- 删：取消收藏、删除笔记
- 改：修改笔记
- 查：成语列表/详情/搜索（按朝代与分类筛选）、个人中心、统计图表

## 数据管线（题目要求：多份 CSV/Excel 分析入库）

```bash
./venv/Scripts/python.exe gen_csvs.py      # pandas 清洗原始数据 -> 3 份 CSV
./venv/Scripts/python.exe import_data.py   # 3 份 CSV -> 数据库（612 条成语 + 70 行统计）
```

清洗流程：30895 条原始成语 → 正则提取《典籍》名 → 查映射表推断朝代/分类 → 字数与释义长度筛选、去重 → 按典籍分组均衡取样 600 条入库。三份 CSV 分别入 `idioms` 主表、更新 `misconception` 字段、入 `dynasty_stats` 统计表。原始数据 `data/idiom_raw.json`（开源《新华字典》成语库，30895 条），详见 `data/数据来源说明.md`。

## 统计图表

统计页共 5 张图 + 投票详情页 1 张，全部由 pyecharts 后端渲染、本地 ECharts JS 支持（断网可用）：

- 柱状图 ×3：朝代分布、分类分布、投票榜实时票数
- 环形饼图 ×1：分类占比
- 横向条形图 ×1：典籍收录 TOP10
- 词云图 ×1：可切换搜索热词 / 释义 / 典故三种数据源

## 接入 AI 大模型

配置在 `config.py`，当前已接入 DeepSeek（`deepseek-flash` 模型）：

```python
AI_ENABLED = True
AI_BASE_URL = "https://api.deepseek.com"   # OpenAI 格式，不带 /v1
AI_API_KEY = "sk-你的密钥"                  # 在 config.py 中填写
AI_MODEL = "deepseek-flash"
```

`ai_client.py` 兼容所有 OpenAI 格式接口（硅基流动/智谱/通义/Kimi 等均可换用）。问答三级流程：
**本地知识库命中 → AI 兜底 → 相同问题缓存命中（`ai_logs` 表）**；答案过短或失败文案不进缓存。调试信息（来源/提示词/耗时）输出到服务端控制台。
