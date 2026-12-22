"""收藏 / 评论笔记 / 投票（增删改查落点）"""
from functools import wraps

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func

from exts import db
from models import Comment, Favorite, Idiom, Poll, Vote
from routes.stats import poll_chart

interact_bp = Blueprint("interact", __name__)


def login_required(view):
    """登录校验装饰器"""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("请先登录")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapper


@interact_bp.route("/favorite/<int:idiom_id>", methods=["POST"])
@login_required
def toggle_favorite(idiom_id):
    """收藏/取消收藏（增 + 删）"""
    user_id = session["user_id"]
    fav = Favorite.query.filter_by(user_id=user_id, idiom_id=idiom_id).first()
    if fav:
        db.session.delete(fav)
        flash("已取消收藏")
    else:
        db.session.add(Favorite(user_id=user_id, idiom_id=idiom_id))
        flash("收藏成功")
    db.session.commit()
    return redirect(url_for("main.idiom_detail", idiom_id=idiom_id))


@interact_bp.route("/comment/add/<int:idiom_id>", methods=["POST"])
@login_required
def add_comment(idiom_id):
    """新增评论/学习笔记（增）"""
    content = request.form.get("content", "").strip()
    if content:
        db.session.add(Comment(user_id=session["user_id"], idiom_id=idiom_id, content=content))
        db.session.commit()
        flash("笔记已保存")
    return redirect(url_for("main.idiom_detail", idiom_id=idiom_id))


@interact_bp.route("/comment/delete/<int:comment_id>", methods=["POST"])
@login_required
def delete_comment(comment_id):
    """删除自己的评论（删）"""
    comment = Comment.query.get_or_404(comment_id)
    if comment.user_id != session["user_id"]:
        flash("只能删除自己的笔记")
        return redirect(url_for("main.idiom_detail", idiom_id=comment.idiom_id))
    db.session.delete(comment)
    db.session.commit()
    flash("笔记已删除")
    return redirect(url_for("main.idiom_detail", idiom_id=comment.idiom_id))


@interact_bp.route("/comment/edit/<int:comment_id>", methods=["POST"])
@login_required
def edit_comment(comment_id):
    """修改自己的评论（改）"""
    comment = Comment.query.get_or_404(comment_id)
    if comment.user_id != session["user_id"]:
        flash("只能修改自己的笔记")
    else:
        content = request.form.get("content", "").strip()
        if content:
            comment.content = content
            db.session.commit()
            flash("笔记已更新")
    return redirect(url_for("main.idiom_detail", idiom_id=comment.idiom_id))


@interact_bp.route("/vote/<int:poll_id>", methods=["POST"])
@login_required
def vote(poll_id):
    """投票（增）：同一主题下每个用户对每个成语限投一票"""
    idiom_id = request.form.get("idiom_id", type=int)
    if not idiom_id:
        flash("投票无效")
        return redirect(url_for("interact.poll_detail", poll_id=poll_id))
    exists = Vote.query.filter_by(
        poll_id=poll_id, user_id=session["user_id"], idiom_id=idiom_id
    ).first()
    if exists:
        flash("你已经投过这一票了")
    else:
        db.session.add(Vote(poll_id=poll_id, idiom_id=idiom_id, user_id=session["user_id"]))
        db.session.commit()
        flash("投票成功")
    return redirect(url_for("interact.poll_detail", poll_id=poll_id))


@interact_bp.route("/polls")
def poll_center():
    """投票中心：所有投票主题统一管理"""
    polls = Poll.query.order_by(Poll.id).all()
    # 每个主题的当前票数和票王
    summary = []
    for poll in polls:
        rows = (
            db.session.query(Idiom.name, func.count(Vote.id).label("ticket"))
            .join(Vote, Vote.idiom_id == Idiom.id)
            .filter(Vote.poll_id == poll.id)
            .group_by(Idiom.id)
            .order_by(func.count(Vote.id).desc())
            .limit(1)
            .all()
        )
        total = (
            db.session.query(func.count(Vote.id))
            .filter(Vote.poll_id == poll.id)
            .scalar()
        ) or 0
        leader = rows[0][0] if rows else "虚位以待"
        summary.append({"poll": poll, "total": total, "leader": leader})
    return render_template("poll_center.html", summary=summary)


@interact_bp.route("/poll/<int:poll_id>")
def poll_detail(poll_id):
    """投票主题详情页：成语候选区 + 当前票数排行"""
    poll = Poll.query.get_or_404(poll_id)
    rows = (
        db.session.query(Idiom, func.count(Vote.id).label("ticket"))
        .join(Vote, Vote.idiom_id == Idiom.id)
        .filter(Vote.poll_id == poll_id)
        .group_by(Idiom.id)
        .order_by(func.count(Vote.id).desc())
        .all()
    )
    # 候选成语：取12条寓言类成语作为快捷选项，其余全部成语在下拉框里
    candidates = (
        Idiom.query.filter_by(category="寓言")
        .order_by(Idiom.search_count.desc(), Idiom.id)
        .limit(12)
        .all()
    )
    all_idioms = Idiom.query.order_by(Idiom.category, Idiom.name).all()
    return render_template(
        "vote.html", poll=poll, rows=rows, candidates=candidates,
        all_idioms=all_idioms, votes_chart=poll_chart(poll_id),
    )
