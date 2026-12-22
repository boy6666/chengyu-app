from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from exts import db


class User(db.Model):
    """用户表"""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, comment="用户名")
    password_hash = db.Column(db.String(200), nullable=False, comment="密码(哈希)")
    email = db.Column(db.String(100), nullable=False, comment="邮箱")
    nickname = db.Column(db.String(50), nullable=False, comment="昵称")
    created_at = db.Column(db.DateTime, default=datetime.now, comment="注册时间")

    favorites = db.relationship("Favorite", backref="user", lazy=True)
    comments = db.relationship("Comment", backref="user", lazy=True)
    votes = db.relationship("Vote", backref="user", lazy=True)
    ai_logs = db.relationship("AiLog", backref="user", lazy=True)
    search_logs = db.relationship("SearchLog", backref="user", lazy=True)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)


class Idiom(db.Model):
    """成语主数据表"""
    __tablename__ = "idioms"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False, comment="成语")
    pinyin = db.Column(db.String(100), comment="拼音")
    meaning = db.Column(db.Text, comment="释义")
    story = db.Column(db.Text, comment="典故/出处故事")
    dynasty = db.Column(db.String(30), comment="朝代")
    source_book = db.Column(db.String(100), comment="典籍")
    category = db.Column(db.String(30), comment="分类:寓言/历史/神话/民间的等")
    misconception = db.Column(db.Text, comment="常见误解")
    search_count = db.Column(db.Integer, default=0, comment="搜索次数")
    # 新增外键：把原来写死的典籍/分类字符串规范化成关联表（原字符串字段保留，向后兼容）
    source_book_id = db.Column(db.Integer, db.ForeignKey("source_books.id"), comment="关联典籍表")
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), comment="关联分类表")

    favorites = db.relationship("Favorite", backref="idiom", lazy=True)
    comments = db.relationship("Comment", backref="idiom", lazy=True)
    votes = db.relationship("Vote", backref="idiom", lazy=True)
    source_book_rel = db.relationship("SourceBook", backref="idioms", lazy=True)
    category_rel = db.relationship("Category", backref="idioms", lazy=True)


class Favorite(db.Model):
    """收藏表：增(收藏)/删(取消收藏)"""
    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    idiom_id = db.Column(db.Integer, db.ForeignKey("idioms.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (db.UniqueConstraint("user_id", "idiom_id", name="uq_user_idiom"),)


class Comment(db.Model):
    """评论/学习笔记表：增/删/改"""
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    idiom_id = db.Column(db.Integer, db.ForeignKey("idioms.id"), nullable=False)
    content = db.Column(db.Text, nullable=False, comment="笔记内容")
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class Poll(db.Model):
    """投票主题表：一个主题一个榜单，误会投票只是其中之一"""
    __tablename__ = "polls"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(100), nullable=False, comment="投票主题，如'最容易被误会的成语'")
    description = db.Column(db.String(200), comment="主题说明")
    created_at = db.Column(db.DateTime, default=datetime.now)


class Vote(db.Model):
    """投票记录表：增"""
    __tablename__ = "votes"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id"), nullable=False)
    idiom_id = db.Column(db.Integer, db.ForeignKey("idioms.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    poll = db.relationship("Poll", backref="votes")

    __table_args__ = (db.UniqueConstraint("poll_id", "user_id", "idiom_id", name="uq_vote_once"),)


class AiLog(db.Model):
    """AI问答历史 + 缓存表：问过的相同问题直接取缓存答案"""
    __tablename__ = "ai_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    question = db.Column(db.String(200), nullable=False, comment="用户提问")
    answer = db.Column(db.Text, comment="AI回答")
    cache_hit = db.Column(db.Boolean, default=False, comment="是否命中缓存")
    created_at = db.Column(db.DateTime, default=datetime.now)


class SearchLog(db.Model):
    """搜索日志表：词云和趋势数据来源"""
    __tablename__ = "search_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    keyword = db.Column(db.String(100), nullable=False, comment="搜索关键词")
    created_at = db.Column(db.DateTime, default=datetime.now)


class DynastyStat(db.Model):
    """朝代-典籍分布统计表：CSV数据分析结果入库"""
    __tablename__ = "dynasty_stats"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dynasty = db.Column(db.String(30), nullable=False, comment="朝代")
    source_book = db.Column(db.String(100), nullable=False, comment="典籍")
    idiom_count = db.Column(db.Integer, default=0, comment="成语数量")


class SourceBook(db.Model):
    """典籍表（新增）：把成语出处规范化成独立实体，支撑按典籍筛选与分析"""
    __tablename__ = "source_books"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), unique=True, nullable=False, comment="典籍名称")
    dynasty = db.Column(db.String(30), comment="主要朝代")
    idiom_count = db.Column(db.Integer, default=0, comment="收录成语数（回填统计）")
    created_at = db.Column(db.DateTime, default=datetime.now)


class Category(db.Model):
    """成语分类表（新增）：把 category 字符串规范化成独立实体"""
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(30), unique=True, nullable=False, comment="分类名")
    description = db.Column(db.String(200), comment="分类说明")
    created_at = db.Column(db.DateTime, default=datetime.now)


class VisitLog(db.Model):
    """访问日志表（新增）：记录页面浏览，支撑访问统计与数据分析"""
    __tablename__ = "visit_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), comment="访问用户（游客为空）")
    path = db.Column(db.String(200), nullable=False, comment="访问路径")
    endpoint = db.Column(db.String(100), comment="视图端点")
    created_at = db.Column(db.DateTime, default=datetime.now, comment="访问时间")
