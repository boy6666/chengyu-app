"""统计图表页：pyecharts 渲染柱状图(朝代/分类) + 词云(搜索热词)

=====================================================
本文件的图表工作原理（答辩重点）
=====================================================
pyecharts 的思路是"后端画图"：Python 在服务器上生成一段完整的
HTML + JS 代码（含 <div> 容器和 echarts 初始化脚本），模板里用
{{ 变量 | safe }} 直接嵌进去就能显示。

整个流程：
    ① 路由函数查数据库 → 得到 (名称, 数量) 的列表
    ② 传给 make_bar / make_wordcloud → pyecharts 在后端生成图表 HTML
    ③ render_embed() 输出图表代码 → Markup() 包一层标记为"可信HTML"
    ④ render_template 把图表 HTML 交给模板 → 浏览器渲染出图

浏览器端只依赖 static/js/echarts.min.js（已下载到本地，
不依赖 CDN，断网也能显示）。

对应题目要求：第10条"结合 pyecharts 等工具绘制图表，
应包括柱状图、词云图等"——本页有柱状图×2 + 词云×1，
投票详情页另有票数榜柱状图（poll_chart，见文件底部）。
"""
import jieba                           # 中文分词库：把成语释义/典故切成词，供词云按不同数据源生成
from collections import Counter        # 词频统计：Counter 能快速统计每个词出现多少次
from flask import Blueprint, jsonify, render_template, request
from markupsafe import Markup          # 把字符串标记为"安全的HTML"，模板才不会把它转义成纯文字
from sqlalchemy import func            # SQL 聚合函数：func.count() 计数、func.sum() 求和等

from exts import db                    # SQLAlchemy 实例，db.session 就是数据库会话
from models import (                   # 模型类 = 对应的数据表
    Category, Favorite, Idiom, SearchLog, SourceBook, VisitLog, Vote,
)
from pyecharts import options as opts  # pyecharts 的配置项集合（标题/坐标轴/提示框等）
from pyecharts.charts import Bar, Pie, WordCloud   # 柱状图/饼图/词云图类

stats_bp = Blueprint("stats", __name__)   # 统计模块蓝图，endpoint 前缀为 "stats."


# ============================================================
# 两个图表工厂函数：输入数据，输出图表 HTML
# ============================================================
# 抽成函数的好处：柱状图在两个地方要用（统计页 + 投票页），
# 写一份配置，两边复用，改样式只改一处。


def make_bar(title: str, categories: list, values: list) -> Markup:
    """生成柱状图 embed HTML

    参数：
        title      图表标题（同时也是图例文字）
        categories X 轴的分类名列表，如 ["战国", "汉代", ...]
        values     Y 轴的数值列表，与 categories 一一对应，如 [129, 40, ...]

    返回：Markup 对象——一段可直接嵌进模板的图表 HTML
    """
    chart = (
        Bar(init_opts=opts.InitOpts(width="100%", height="380px"))  # 创建柱状图，宽度自适应容器、高380px
        .add_xaxis(categories)                                      # 设置 X 轴：朝代名/分类名/成语名
        .add_yaxis(
            title,                     # 系列名（鼠标悬停提示框里显示的名称）
            values,                    # 每个分类对应的数量
            itemstyle_opts=opts.ItemStyleOpts(color="#7b2d26"),  # 柱子颜色：古风深红，与站点主题统一
        )
        .set_global_opts(              # 全局配置：标题、提示框、工具栏、坐标轴
            title_opts=opts.TitleOpts(title=title, pos_left="center"),  # 标题居中
            # 单系列柱状图不需要图例：图例默认也贴在顶部居中，会和标题叠在一起
            # （截图里"■■票数排行"就是图例色块+标题挤成一团），直接隐藏即可
            legend_opts=opts.LegendOpts(is_show=False),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),  # 悬停时按"轴"触发提示（对齐一整列）
            toolbox_opts=opts.ToolboxOpts(is_show=True),    # 右上角工具栏：导出图片/切换坐标轴等
            xaxis_opts=opts.AxisOpts(
                axislabel_opts=opts.LabelOpts(rotate=30)    # X轴标签倾斜30度，防止分类名太长互相重叠
            ),
        )
    )
    return Markup(chart.render_embed())
    # render_embed(): 把图表输出成"嵌入式"HTML片段（<div> + echarts.init 脚本），
    #                 与 render() 不同——render() 会生成一个完整的独立HTML文件
    # Markup():       Jinja2 默认会把 {{ 变量 }} 里的 HTML 转义成纯文本（防XSS），
    #                 Markup 声明"这段是可信图表代码"，模板 {{ dynasty_chart }} 才能真正渲染出图


def make_wordcloud(pairs: list, title: str = "搜索热词词云", series: str = "搜索热词") -> Markup:
    """生成词云 embed HTML

    参数：
        pairs  词云数据，格式为 [(词, 出现次数), ...]，次数越大字号越大
        title  图表标题（筛选不同数据源时标题不同）
        series 系列名（悬停提示框里显示）
    """
    chart = (
        WordCloud(init_opts=opts.InitOpts(width="100%", height="380px"))
        .add(
            series_name=series,
            data_pair=pairs,           # (词, 权重) 列表——权重决定字号
            word_size_range=[14, 56],  # 字号区间：高频词56px，低频词14px
            shape="circle",            # 词云排成圆形
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="center"),
            tooltip_opts=opts.TooltipOpts(is_show=True),
        )
    )
    return Markup(chart.render_embed())


def make_pie(title: str, pairs: list) -> Markup:
    """生成饼图 embed HTML——用于展示"占比"类数据（如分类占比）

    pairs 格式为 [(名称, 数量), ...]，pyecharts 自动算百分比。
    radius=["40%", "70%"] 画成环形（甜甜圈），中心留白更美观。
    """
    chart = (
        Pie(init_opts=opts.InitOpts(width="100%", height="380px"))
        .add(
            series_name=title,
            data_pair=pairs,
            radius=["40%", "70%"],     # 内外半径 → 环形饼图
            rosetype="area",           # 玫瑰图模式：数值越大扇形半径越大，视觉对比更强
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="center"),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left", pos_top="middle"),  # 图例竖排左侧
        )
        .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}: {d}%"))  # 标签显示"名称: 百分比"
    )
    return Markup(chart.render_embed())


def make_bar_h(title: str, categories: list, values: list) -> Markup:
    """生成横向条形图 embed HTML——用于"排名"类数据（如典籍TOP10、最热成语）

    横向条形的 X 轴是数值、Y 轴是名称，适合名称较长、想突出排名先后的场景。
    数据按传入顺序从上到下排列，所以调用前先按数量降序。
    """
    chart = (
        Bar(init_opts=opts.InitOpts(width="100%", height="420px"))
        .add_xaxis(categories)         # X 轴：数值对应的分类（名称）
        .add_yaxis(
            title,
            values,
            itemstyle_opts=opts.ItemStyleOpts(color="#b8860b"),  # 古风金黄，与柱状图深红区分
        )
        .reversal_axis()               # 关键：翻转坐标轴 → 柱状图变横向条形图
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="center"),
            legend_opts=opts.LegendOpts(is_show=False),  # 同上：单系列条形图隐藏图例，避免和居中标题重叠
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            xaxis_opts=opts.AxisOpts(name="数量"),
        )
        .set_series_opts(label_opts=opts.LabelOpts(position="right"))  # 数值标在条形右端
    )
    return Markup(chart.render_embed())


# 中文停用词：分词后过滤掉这些没有实际意义的高频虚词，避免词云被"的/是"占满
STOP_WORDS = {
    "的", "了", "和", "是", "在", "也", "就", "都", "而", "及", "与", "或", "一个",
    "没有", "比喻", "形容", "指", "说", "有", "人", "之", "其", "为", "以", "把", "被",
    "这", "那", "中", "后", "前", "上", "下", "不", "无", "来", "到", "所", "如", "此",
    "一", "二", "三", "四", "五", "十", "万", "多", "个", "得", "地", "着", "过", "啊",
    "比喻", "意思", "成语", "现在", "就是", "可以", "时候", "东西", "自己", "什么",
}


def build_wordcloud_by_text(field: str, topn: int = 60) -> list:
    """按成语文本生成词云数据：用 jieba 对释义(meaning)或典故(story)分词后统计词频。

    field 只能是 "meaning" 或 "story"，从 idioms 表取对应列的所有文本，
    分词后过滤停用词和单字，取出现次数最多的 topn 个词，返回 [(词, 次数), ...]。
    这就是老师说的"根据不同数据生成不同的词云"——切换数据源，词云内容完全不同。
    """
    if field not in ("meaning", "story"):
        return []
    # 一次性取该列的全部文本（SQLAlchemy只查需要的列，比查整行省内存）
    texts = [r[0] for r in db.session.query(getattr(Idiom, field)).all() if r[0]]
    counter = Counter()
    for text in texts:
        # jieba.lcut: 精确模式分词，返回词列表
        for word in jieba.lcut(text):
            word = word.strip()
            if len(word) >= 2 and word not in STOP_WORDS and not word.isdigit():
                counter[word] += 1
    return counter.most_common(topn)


# ============================================================
# 统计图表页路由：一次性准备三张图 + 一张表
# ============================================================

# 词云四种数据源的配置表：键是 URL 参数值，值是(标题, 系列名, 说明)
CLOUD_SOURCES = {
    "search":  ("搜索热词词云", "搜索热词", "来自 search_logs 表，词越大表示被搜索越多"),
    "meaning": ("成语释义词云", "释义高频词", "对全部成语释义分词，词越大表示释义中出现越频繁"),
    "story":   ("成语典故词云", "典故高频词", "对全部成语典故分词，反映典故里的高频意象"),
}


@stats_bp.route("/stats")
def stats():
    """统计图表页：柱状图×2 + 饼图 + 条形图 + 可筛选词云 + 文字数据分析
    """
    # ========== 基础数据查询 ==========
    # 朝代分布：SELECT dynasty, COUNT(id) FROM idioms GROUP BY dynasty
    dynasty_rows = (
        db.session.query(Idiom.dynasty, func.count(Idiom.id))
        .group_by(Idiom.dynasty)
        .order_by(func.count(Idiom.id).desc())
        .all()
    )
    dynasty_chart = make_bar(
        "成语朝代分布", [r[0] or "未录" for r in dynasty_rows], [r[1] for r in dynasty_rows]
    )

    # 分类分布
    category_rows = (
        db.session.query(Idiom.category, func.count(Idiom.id))
        .group_by(Idiom.category)
        .order_by(func.count(Idiom.id).desc())
        .all()
    )
    category_chart = make_bar(
        "成语分类分布", [r[0] or "未分类" for r in category_rows], [r[1] for r in category_rows]
    )

    # ========== 新增图1：分类占比饼图==========
    category_pie = make_pie(
        "成语分类占比",
        [(r[0] or "未分类", r[1]) for r in category_rows],
    )

    # ========== 新增图2：典籍收录TOP10横向条形图 ==========
    # 用 source_books 表（规范化后的典籍实体）按 idiom_count 排序取前10
    book_rows = (
        db.session.query(SourceBook.name, SourceBook.idiom_count)
        .order_by(SourceBook.idiom_count.desc())
        .limit(10)
        .all()
    )
    book_chart = make_bar_h(
        "典籍收录TOP10", [r[0] for r in book_rows], [r[1] for r in book_rows]
    )

    # ========== 词云：按 URL 参数 ?cloud=xxx 切换数据源==========
    cloud_type = request.args.get("cloud", "search")
    if cloud_type not in CLOUD_SOURCES:
        cloud_type = "search"          # 非法参数回退到默认值，防止报错
    cloud_title, cloud_series, cloud_desc = CLOUD_SOURCES[cloud_type]

    if cloud_type == "search":
        # 数据源1：搜索日志关键词分组计数
        word_rows = (
            db.session.query(SearchLog.keyword, func.count(SearchLog.id))
            .group_by(SearchLog.keyword)
            .order_by(func.count(SearchLog.id).desc())
            .limit(60)
            .all()
        )
        cloud_pairs = [(r[0], r[1]) for r in word_rows]
    else:
        # 数据源2/3：对成语释义或典故分词统计（jieba）
        cloud_pairs = build_wordcloud_by_text(cloud_type)
        word_rows = cloud_pairs        # 表格里也展示这些词

    keyword_chart = make_wordcloud(cloud_pairs, title=cloud_title, series=cloud_series)

    # ========== 文字数据分析（老师意见④）：按数据自动生成结论 ==========
    total_idioms = Idiom.query.count()
    analyses = []

    # 结论1：朝代分布——指出最多的朝代及其占比
    if dynasty_rows:
        top_dyn, top_dyn_n = dynasty_rows[0][0] or "未录", dynasty_rows[0][1]
        pct = round(top_dyn_n / total_idioms * 100, 1) if total_idioms else 0
        analyses.append(("朝代分布洞察",
            f"{total_idioms}条成语中，{top_dyn}时期收录最多，共 {top_dyn_n} 条（占 {pct}%），"
            f"是先秦两汉寓言成语典故的主要来源。朝代分布前五："
            + "、".join(f"{(r[0] or '未录')} {r[1]}条" for r in dynasty_rows[:5]) + "。"))

    # 结论2：分类分布——客观陈述占比，不强行与主题挂钩
    if category_rows:
        top_cat, top_cat_n = category_rows[0][0] or "未分类", category_rows[0][1]
        pct = round(top_cat_n / total_idioms * 100, 1) if total_idioms else 0
        fable_count = next((r[1] for r in category_rows if r[0] == "寓言"), 0)
        analyses.append(("分类结构洞察",
            f"{top_cat}类成语占比最高（{top_cat_n}条，{pct}%）；寓言类共 {fable_count} 条，"
            f"是本系统重点讲解的类别。各类分布："
            + "、".join(f"{(r[0] or '未分类')} {r[1]}条" for r in category_rows) + "。"))

    # 结论3：典籍来源——引用规范化典籍表；处理TOP数量并列的情况
    if book_rows:
        top_n = book_rows[0][1]
        tied = [r[0] for r in book_rows if r[1] == top_n]  # 与第一名并列数量的典籍
        lead = (f"其中《{'》《'.join(tied)}》等 {len(tied)} 部典籍并列最多（各 {top_n}条）"
                if len(tied) > 1 else f"其中《{book_rows[0][0]}》收录最多（{top_n}条）")
        analyses.append(("典籍来源洞察",
            f"成语出处覆盖 {SourceBook.query.count()} 部典籍，{lead}。TOP5依次为："
            + "、".join(f"《{r[0]}》{r[1]}条" for r in book_rows[:5]) + "。"))

    # 结论4：用户行为——搜索/收藏/投票/访问活跃度
    search_n = SearchLog.query.count()
    fav_n = Favorite.query.count()
    vote_n = Vote.query.count()
    visit_n = VisitLog.query.count()
    analyses.append(("用户行为洞察",
        f"系统累计记录搜索 {search_n} 次、收藏 {fav_n} 次、投票 {vote_n} 次、页面访问 {visit_n} 次。"
        + (f"最热搜索词为“{word_rows[0][0]}”（{word_rows[0][1]}次）。" if word_rows else "")
        + "这些日志数据为词云与排行榜提供了真实来源。"))

    return render_template(
        "stats.html",
        dynasty_chart=dynasty_chart,
        category_chart=category_chart,
        category_pie=category_pie,
        book_chart=book_chart,
        keyword_chart=keyword_chart,
        word_rows=word_rows,
        cloud_type=cloud_type,
        cloud_sources=CLOUD_SOURCES,
        cloud_title=cloud_title,
        cloud_desc=cloud_desc,
        analyses=analyses,
    )


# ============================================================
# 投票榜柱状图：本文件不直接提供路由，
# 由 routes/interact.py 的投票详情页导入调用（from routes.stats import poll_chart）
# ============================================================

def poll_chart(poll_id: int) -> Markup:
    """投票榜柱状图：供投票主题详情页嵌入

    这是最"活"的一张图：数据来自 votes 表（用户真实投票），
    每投一票再刷新页面，柱子就会变化——答辩演示的核心动线。
    """
    rows = (
        db.session.query(Idiom.name, func.count(Vote.id))    # 查"成语名 + 它在该主题下的得票数"
        .join(Vote, Vote.idiom_id == Idiom.id)               # 关联：票表.idiom_id 对应成语表.id
        .filter(Vote.poll_id == poll_id)                     # 只统计当前投票主题的票（不filter会把6个主题的票混在一起）
        .group_by(Idiom.id)                                  # 按成语分组 → 每个得票的成语一行
        .order_by(func.count(Vote.id).desc())                # 得票多的排前面
        .limit(15)                                           # 只显示前15名，防止成语太多图太挤
        .all()
    )
    return make_bar("当前票数排行", [r[0] for r in rows], [r[1] for r in rows])


# ============================================================
# JSON 数据接口：只返回数据（不画图），供前端 JS fetch 后自绘
# 与上面的"后端整图渲染"是两套并存的取数方案，
# 报告里可作为"前后端数据分离"的说明素材
# ============================================================

@stats_bp.route("/charts/dynasty")
def chart_dynasty():
    """朝代分布 JSON，格式：{"categories": ["战国",...], "values": [129,...]}"""
    rows = (
        db.session.query(Idiom.dynasty, func.count(Idiom.id))
        .group_by(Idiom.dynasty)
        .order_by(func.count(Idiom.id).desc())
        .all()
    )
    # r[0]=朝代名 → categories；r[1]=数量 → values；jsonify 自动转成 JSON 响应
    return jsonify({"categories": [r[0] for r in rows], "values": [r[1] for r in rows]})


@stats_bp.route("/charts/category")
def chart_category():
    """分类分布 JSON，格式同上"""
    rows = (
        db.session.query(Idiom.category, func.count(Idiom.id))
        .group_by(Idiom.category)
        .order_by(func.count(Idiom.id).desc())
        .all()
    )
    return jsonify({"categories": [r[0] for r in rows], "values": [r[1] for r in rows]})


@stats_bp.route("/charts/votes/<int:poll_id>")
def chart_votes(poll_id):
    """指定主题的投票榜 JSON，<int:poll_id> 从 URL /charts/votes/1 中解析出整数1"""
    rows = (
        db.session.query(Idiom.name, func.count(Vote.id))
        .join(Vote, Vote.idiom_id == Idiom.id)
        .filter(Vote.poll_id == poll_id)
        .group_by(Idiom.id)
        .order_by(func.count(Vote.id).desc())
        .all()
    )
    return jsonify({"categories": [r[0] for r in rows], "values": [r[1] for r in rows]})


@stats_bp.route("/charts/keywords")
def chart_keywords():
    """热词 JSON，词云常用格式：[{"name": "守株待兔", "value": 4}, ...]"""
    rows = (
        db.session.query(SearchLog.keyword, func.count(SearchLog.id))
        .group_by(SearchLog.keyword)
        .order_by(func.count(SearchLog.id).desc())
        .limit(50)
        .all()
    )
    return jsonify([{"name": r[0], "value": r[1]} for r in rows])
