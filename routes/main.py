"""首页 / 成语列表 / 成语详情 / 搜索 / 个人中心"""
from flask import Blueprint, render_template, request, session
from sqlalchemy import func, or_

from exts import db
from models import Comment, Favorite, Idiom, SearchLog

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """首页：最新收录的成语 + 热门成语"""
    latest = Idiom.query.order_by(Idiom.id.desc()).limit(8).all()
    hot = Idiom.query.order_by(Idiom.search_count.desc()).limit(8).all()
    return render_template("index.html", latest=latest, hot=hot)


@main_bp.route("/idiom/list")
def idiom_list():
    """成语列表页：按朝代/分类筛选 + 分页

    筛选参数通过 URL 查询串传递，如 /idiom/list?dynasty=战国&category=寓言&page=2
      - dynasty / category：从下拉框提交，为空表示"全部"
      - page：当前页码，翻页时由模板把筛选参数一起带上，避免翻页丢失条件
    """
    page = request.args.get("page", 1, type=int)
    dynasty = request.args.get("dynasty", "").strip()
    category = request.args.get("category", "").strip()

    # 用 Query 对象逐层叠加过滤条件：query 本身不查库，直到 paginate() 才执行 SQL
    query = Idiom.query
    if dynasty:                                   # 选了朝代才加 WHERE dynasty = ?
        query = query.filter(Idiom.dynasty == dynasty)
    if category:                                  # 选了分类才加 WHERE category = ?
        query = query.filter(Idiom.category == category)
    pagination = query.order_by(Idiom.id).paginate(page=page, per_page=10, error_out=False)

    # 下拉框选项：从数据库 DISTINCT 取值，保证选项和实际数据一致
    dynasties = [r[0] for r in db.session.query(Idiom.dynasty).distinct().order_by(Idiom.dynasty).all() if r[0]]
    categories = [r[0] for r in db.session.query(Idiom.category).distinct().order_by(Idiom.category).all() if r[0]]

    return render_template(
        "idiom_list.html",
        pagination=pagination,
        dynasties=dynasties, categories=categories,   # 下拉框的全部选项
        dynasty=dynasty, category=category,           # 当前选中的值（用于回显）
    )


@main_bp.route("/idiom/<int:idiom_id>")
def idiom_detail(idiom_id):
    """成语详情页"""
    idiom = Idiom.query.get_or_404(idiom_id)
    return render_template("idiom_detail.html", idiom=idiom)


@main_bp.route("/search")
def search():
    """搜索结果页：记录搜索日志，供词云和趋势分析使用"""
    keyword = request.args.get("q", "").strip()
    results = []
    if keyword:
        # 登录用户才记日志（演示前可先注册登录）
        if session.get("user_id"):
            db.session.add(SearchLog(user_id=session["user_id"], keyword=keyword))
        # 模糊搜索只匹配「成语名」和「成语释义」，不搜典故等长文本
        results = (
            Idiom.query.filter(
                or_(
                    Idiom.name.contains(keyword),
                    Idiom.meaning.contains(keyword),
                )
            )
            .order_by(Idiom.search_count.desc())
            .all()
        )
        # 搜索计数 +1（精确命中成语名时）
        exact = Idiom.query.filter(Idiom.name.contains(keyword)).all()
        for item in exact:
            item.search_count = (item.search_count or 0) + 1
        db.session.commit()
    return render_template("search.html", keyword=keyword, results=results)


@main_bp.route("/profile")
def profile():
    """个人中心：我的收藏 + 我的笔记"""
    if not session.get("user_id"):
        return render_template("profile.html", favorites=[], comments=[], need_login=True)
    user_id = session["user_id"]
    favorites = (
        db.session.query(Favorite, Idiom)
        .join(Idiom, Favorite.idiom_id == Idiom.id)
        .filter(Favorite.user_id == user_id)
        .all()
    )
    comments = (
        db.session.query(Comment, Idiom)
        .join(Idiom, Comment.idiom_id == Idiom.id)
        .filter(Comment.user_id == user_id)
        .order_by(Comment.id.desc())
        .all()
    )
    return render_template("profile.html", favorites=favorites, comments=comments, need_login=False)
