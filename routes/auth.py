"""注册 / 登录 / 登出"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from exts import db
from models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password2 = request.form.get("password2", "")
        email = request.form.get("email", "").strip()
        nickname = request.form.get("nickname", "").strip()

        # 注册表单共5项：用户名/密码/确认密码/邮箱/昵称
        if not all([username, password, password2, email, nickname]):
            flash("请填写全部字段")
        elif password != password2:
            flash("两次输入的密码不一致")
        elif User.query.filter_by(username=username).first():
            flash("用户名已存在")
        else:
            user = User(username=username, email=email, nickname=nickname)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("注册成功，请登录")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            session["nickname"] = user.nickname
            flash("登录成功")
            return redirect(url_for("main.index"))
        flash("用户名或密码错误")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("已退出登录")
    return redirect(url_for("main.index"))
