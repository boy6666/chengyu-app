"""生成报告用的图1系统结构图、图2系统用例图。

输出目录：chengyu_app/report_figures/
两张图统一古风配色（深红 #7b2d26 / 米色底），与网站风格一致。
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_figures")
os.makedirs(OUT, exist_ok=True)

DEEP = "#7b2d26"     # 深红：主色
MID = "#b5654a"      # 中红：次级
LIGHT = "#f5ede1"    # 米色：填充
INK = "#3a2b26"      # 深褐：文字
GOLD = "#c99a3b"     # 金：强调


def box(ax, x, y, w, h, text, fc=LIGHT, ec=DEEP, fs=10, lw=1.5, rounded=True):
    """画一个带文字的方框"""
    if rounded:
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                               linewidth=lw, edgecolor=ec, facecolor=fc, zorder=2)
    else:
        patch = Rectangle((x, y), w, h, linewidth=lw, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=INK, zorder=3, linespacing=1.4)
    return patch


def fig1_architecture():
    """图1 系统结构图：四层架构"""
    fig, ax = plt.subplots(figsize=(10, 7.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 9)
    ax.axis("off")

    ax.text(5, 8.65, "图1  成语探源系统结构图", ha="center", va="center",
            fontsize=15, color=DEEP, fontweight="bold")

    layers = [
        (7.35, 0.95, "用户层", "普通用户 / 游客", LIGHT, DEEP),
        (6.05, 1.15, "表现层（10个页面）",
         "首页  注册  登录  成语列表  成语详情\n搜索结果  投票中心  统计图表  个人中心  AI助手",
         "#fbf6ee", MID),
        (4.35, 1.15, "业务逻辑层（5个蓝图）",
         "auth 认证  |  main 内容  |  interact 交互\nstats 统计  |  ai 智能问答",
         LIGHT, DEEP),
        (2.55, 1.15, "数据层（MySQL · 9张表）",
         "users  idioms  polls  votes  favorites\ncomments  ai_logs  search_logs  dynasty_stats",
         "#fbf6ee", MID),
        (0.9, 0.95, "基础设施", "Flask 3 + SQLAlchemy + PyMySQL · pyecharts/Jieba · ECharts 本地化",
         LIGHT, DEEP),
    ]

    for y, h, title, body, fc, ec in layers:
        box(ax, 0.6, y, 8.8, h, "", fc=fc, ec=ec, rounded=True)
        ax.plot([0.6, 9.4], [y + h - 0.38, y + h - 0.38], color=ec, lw=0.8, alpha=0.5)
        ax.text(0.85, y + h - 0.2, title, fontsize=11, color=ec, fontweight="bold", va="center")
        ax.text(5.0, y + h / 2 - 0.1, body, ha="center", va="center", fontsize=9.5,
                color=INK, linespacing=1.5)

    # 层间箭头
    for y in (8.28, 7.18, 5.48, 3.68, 1.83):
        ax.annotate("", xy=(5, y - 0.06), xytext=(5, y + 0.06),
                    arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=1.4))

    ax.text(5, 0.28, "技术主线：Flask 路由 → 蓝图业务处理 → SQLAlchemy 操作 MySQL → 模板渲染 / JSON 接口",
            ha="center", fontsize=8.5, color="#8a7768")

    path = os.path.join(OUT, "图1_系统结构图.png")
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("生成:", path)


def fig2_usecase():
    """图2 系统用例图：三个参与者 + 系统边界 + 用例"""
    fig, ax = plt.subplots(figsize=(11, 7.4))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 9)
    ax.axis("off")

    ax.text(5.5, 8.65, "图2  成语探源系统用例图", ha="center", va="center",
            fontsize=15, color=DEEP, fontweight="bold")

    # 系统边界
    boundary = FancyBboxPatch((2.0, 0.7), 7.0, 7.2,
                              boxstyle="round,pad=0.05,rounding_size=0.12",
                              linewidth=1.8, edgecolor=MID, facecolor="#fdfaf5", zorder=1)
    ax.add_patch(boundary)
    ax.text(5.5, 7.55, "成语探源系统", ha="center", fontsize=12,
            color=DEEP, fontweight="bold")

    def actor(x, y, label):
        # 火柴人
        ax.add_patch(plt.Circle((x, y + 0.42), 0.13, fill=False, ec=INK, lw=1.4, zorder=3))
        ax.plot([x, x], [y + 0.29, y - 0.05], color=INK, lw=1.4, zorder=3)
        ax.plot([x - 0.22, x + 0.22], [y + 0.16, y + 0.16], color=INK, lw=1.4, zorder=3)
        ax.plot([x, x - 0.18], [y - 0.05, y - 0.3], color=INK, lw=1.4, zorder=3)
        ax.plot([x, x + 0.18], [y - 0.05, y - 0.3], color=INK, lw=1.4, zorder=3)
        ax.text(x, y - 0.52, label, ha="center", fontsize=10.5, color=INK, fontweight="bold")

    def usecase(x, y, w, label):
        ax.add_patch(Ellipse((x, y), w, 0.62, facecolor=LIGHT, edgecolor=DEEP, lw=1.3, zorder=3))
        ax.text(x, y, label, ha="center", va="center", fontsize=9, color=INK, zorder=4)

    def link(ax1, ay1, ax2, ay2):
        ax.plot([ax1, ax2], [ay1, ay2], color=GOLD, lw=1.0, zorder=1)

    actor(0.75, 5.2, "游客")
    actor(10.25, 5.2, "注册用户")

    uc = [
        (4.2, 6.65, 2.1, "浏览成语列表/详情"),
        (7.0, 6.65, 1.9, "搜索成语"),
        (3.1, 5.45, 1.7, "注册 / 登录"),
        (7.4, 5.45, 1.7, "查看统计图表"),
        (4.3, 3.95, 1.9, "收藏 / 写笔记"),
        (7.0, 3.95, 1.7, "参与投票"),
        (5.5, 2.55, 2.0, "AI 智能问答"),
    ]
    for x, y, w, label in uc:
        usecase(x, y, w, label)

    # 游客 → 浏览、搜索、注册登录、图表
    for x, y in [(4.2, 6.65), (7.0, 6.65), (3.1, 5.45), (7.4, 5.45)]:
        link(1.05, 5.2, x - 0.7, y)
    # 注册用户 → 收藏、投票、AI、浏览、搜索
    for x, y in [(4.3, 3.95), (7.0, 3.95), (5.5, 2.55), (7.0, 6.65), (4.2, 6.65)]:
        link(9.95, 5.2, x + 0.7, y)

    ax.text(5.5, 1.45, "游客可执行只读操作；注册用户可使用收藏、笔记、投票、AI 等交互功能",
            ha="center", fontsize=8.5, color="#8a7768")

    path = os.path.join(OUT, "图2_系统用例图.png")
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("生成:", path)


if __name__ == "__main__":
    fig1_architecture()
    fig2_usecase()
