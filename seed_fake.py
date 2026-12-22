"""灌入模拟用户使用数据：用户/搜索日志/收藏/笔记/投票

用途：让统计图表、投票榜、热词词云在答辩演示时有真实感的数据。
可重复执行：已存在的用户/投票不会重复创建。

用法：./venv/Scripts/python.exe seed_fake.py
"""
import random
from datetime import datetime, timedelta

from app import create_app
from exts import db
from models import Comment, Favorite, Idiom, SearchLog, User, Vote

random.seed(42)  # 固定随机种子，重复执行结果一致

FAKE_USERS = [
    ("zhangsan", "张三"), ("lisi", "李四"), ("wangwu", "王五"),
    ("zhaoliu", "赵六"), ("sunqi", "孙七"), ("zhouba", "周八"),
    ("wujiu", "吴九"), ("zhengshi", "郑十"), ("xiaoming", "小明"),
    ("xiaohong", "小红"),
]

# 搜索关键词池：热门成语 + 泛搜索词（后者让词云更有"用户行为"味道）
HOT_IDIOMS = ["守株待兔", "画蛇添足", "刻舟求剑", "滥竽充数", "自相矛盾", "狐假虎威",
              "亡羊补牢", "掩耳盗铃", "叶公好龙", "愚公移山", "杯弓蛇影", "南辕北辙",
              "揠苗助长", "郑人买履", "买椟还珠", "东施效颦", "对牛弹琴", "惊弓之鸟"]
GENERIC_KEYWORDS = ["成语", "寓言故事", "典故", "战国", "韩非子", "寓意", "成语故事",
                    "古代寓言", "出处", "误解"]

# 每个投票主题的"内定"得票分布：榜首成语 -> 票数权重
POLL_WINNERS = {
    1: {"守株待兔": 12, "画蛇添足": 9, "刻舟求剑": 7, "掩耳盗铃": 6, "自相矛盾": 4},
    2: {"愚公移山": 13, "亡羊补牢": 8, "揠苗助长": 6, "叶公好龙": 4, "狐假虎威": 3},
    3: {"滥竽充数": 10, "叶公好龙": 7, "狐假虎威": 6, "画蛇添足": 5, "自相矛盾": 3},
    4: {"画蛇添足": 11, "掩耳盗铃": 9, "刻舟求剑": 6, "守株待兔": 5, "杯弓蛇影": 3},
    5: {"杯弓蛇影": 9, "买椟还珠": 7, "对牛弹琴": 6, "南辕北辙": 5, "东施效颦": 4},
    6: {"愚公移山": 10, "刻舟求剑": 7, "郑人买履": 6, "惊弓之鸟": 5, "亡羊补牢": 4},
}

COMMENT_TEMPLATES = [
    "原来这个成语出自{book}，以前一直理解错了。",
    "老师讲{book}的时候提到过这个典故，今天终于看到原文了。",
    "{name}的寓言故事逻辑很有意思，值得反复琢磨。",
    "收藏了，写作文的时候可以用上{name}。",
    "这个故事告诉我们做事不能只看表面，深有体会。",
    "分享给孩子看了，他最喜欢这一篇。",
    "查了一下{book}的原文，和网站上的释义一致，靠谱。",
    "第{n}次复习这个成语，每次都有新理解。",
    "这个成语在现在的生活里也太常见了吧，随处可见 misuse。",
    " misconceptions 部分写得很细，避免考试写错。",
    "给这个成语投了一票，它真的太容易被误会了！",
    "典故背景是{dynasty}，那时候的思想争鸣确实 fertile。",
    "释义清晰，例句接地气，好评。",
    "做手抄报用了这个成语，配图配的是{book}里的场景。",
    "学完感觉自己的语文素养 up 了，继续学下一个。",
]


def seed():
    app = create_app()
    with app.app_context():
        idioms = Idiom.query.all()
        idiom_by_name = {i.name: i for i in idioms}
        now = datetime.now()
        polls = [1, 2, 3, 4, 5, 6]

        # ---- 1. 用户 ----
        users = []
        for i, (username, nickname) in enumerate(FAKE_USERS):
            user = User.query.filter_by(username=username).first()
            if not user:
                user = User(username=username, email=f"{username}@example.com",
                            nickname=nickname)
                user.set_password("123456")
                # 注册时间分布在 14 天前到 1 天前
                user.created_at = now - timedelta(days=13 - i, hours=random.randint(0, 12))
                db.session.add(user)
            users.append(user)
        db.session.commit()
        demo = User.query.filter_by(username="demo").first()
        if demo:
            users.append(demo)
        print(f"用户：{User.query.count()} 个")

        # ---- 2. 搜索日志：近14天，每天3~15条 ----
        if SearchLog.query.count() < 30:
            keywords = HOT_IDIOMS * 4 + GENERIC_KEYWORDS * 2
            random.shuffle(keywords)
            day = 13
            while keywords and day >= 0:
                for _ in range(random.randint(3, 15)):
                    if not keywords:
                        break
                    kw = keywords.pop()
                    log = SearchLog(
                        user_id=random.choice(users).id,
                        keyword=kw,
                        created_at=now - timedelta(days=day, hours=random.randint(8, 22),
                                                   minutes=random.randint(0, 59)),
                    )
                    db.session.add(log)
                day -= 1
            db.session.commit()
        # 热门成语的 search_count 也同步涨一点，让"热门搜索"榜单好看
        for name, count in [(k, random.randint(15, 40)) for k in HOT_IDIOMS[:10]]:
            if name in idiom_by_name:
                idiom_by_name[name].search_count = count
        db.session.commit()
        print(f"搜索日志：{SearchLog.query.count()} 条")

        # ---- 3. 收藏 ----
        if Favorite.query.count() < 20:
            fav_pairs = set()
            for user in users:
                for idiom in random.sample(idioms, random.randint(4, 8)):
                    key = (user.id, idiom.id)
                    if key not in fav_pairs:
                        fav_pairs.add(key)
                        db.session.add(Favorite(user_id=user.id, idiom_id=idiom.id))
            db.session.commit()
        print(f"收藏：{Favorite.query.count()} 条")

        # ---- 4. 笔记/评论 ----
        if Comment.query.count() < 20:
            for i, user in enumerate(users):
                for idiom in random.sample(idioms, random.randint(3, 5)):
                    tpl = random.choice(COMMENT_TEMPLATES)
                    content = tpl.format(
                        name=idiom.name, book=idiom.source_book or "教材",
                        dynasty=idiom.dynasty or "古代", n=random.randint(2, 5),
                    ).replace("misuse", "易错点").replace(" misconceptions", "易错").replace("fertile", "繁荣").replace(" up ", "提升")
                    db.session.add(Comment(
                        user_id=user.id, idiom_id=idiom.id, content=content,
                        created_at=now - timedelta(days=random.randint(0, 12),
                                                   hours=random.randint(0, 23)),
                    ))
            db.session.commit()
        print(f"笔记：{Comment.query.count()} 条")

        # ---- 5. 投票：每个主题按内定分布造票 ----
        all_users = [u.id for u in users]
        added = 0
        for poll_id in polls:
            weights = POLL_WINNERS.get(poll_id, {})
            pool = []
            for name, weight in weights.items():
                if name in idiom_by_name:
                    pool += [idiom_by_name[name].id] * weight
            voters = random.sample(all_users, min(len(all_users), 15))
            for user_id in voters:
                idiom_id = random.choice(pool)
                exists = Vote.query.filter_by(poll_id=poll_id, user_id=user_id,
                                              idiom_id=idiom_id).first()
                if not exists:
                    db.session.add(Vote(poll_id=poll_id, idiom_id=idiom_id,
                                        user_id=user_id,
                                        created_at=now - timedelta(days=random.randint(0, 10))))
                    added += 1
            db.session.commit()
        print(f"投票：新增 {added} 条，共 {Vote.query.count()} 条")

        # ---- 结果预览 ----
        print("\n各主题榜首预览:")
        from sqlalchemy import func
        for poll_id in polls:
            top = (
                db.session.query(Idiom.name, func.count(Vote.id))
                .join(Vote, Vote.idiom_id == Idiom.id)
                .filter(Vote.poll_id == poll_id)
                .group_by(Idiom.id)
                .order_by(func.count(Vote.id).desc())
                .first()
            )
            print(f"  主题{poll_id}: {top[0]} ({top[1]}票)")


if __name__ == "__main__":
    seed()
