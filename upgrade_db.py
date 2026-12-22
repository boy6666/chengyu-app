"""数据库升级脚本：新增3张表 + idioms 外键列 + 回填数据

背景：项目先建好了 idioms 等9张表并导入了612条成语，此时再给 idioms
增加外键列，SQLAlchemy 的 create_all() 只建不存在的表、不会 ALTER 已有表，
所以要手动 ALTER TABLE 加列，再把原来写死的 source_book/category 字符串
规范化成 source_books / categories 两张表的记录并回填 ID。

本脚本可重复执行（幂等）：列已存在则跳过 ALTER；数据按名称去重。

用法：./venv/Scripts/python.exe upgrade_db.py
"""
from sqlalchemy import text

from app import create_app
from exts import db
from models import Category, Idiom, SourceBook


def column_exists(table: str, column: str) -> bool:
    """检查 MySQL 表里某列是否已存在，避免重复 ALTER 报错"""
    rows = db.session.execute(
        text("SHOW COLUMNS FROM `:table` LIKE :col").bindparams(
            table=table, col=column
        )
    ).fetchall()
    # 上面用绑定参数放表名在部分 MySQL 版本不生效，退回可读性差但可靠的写法
    return len(rows) > 0


def exec_sql(sql: str):
    db.session.execute(text(sql))


def main():
    app = create_app()
    with app.app_context():
        print("== 开始数据库升级 ==")

        # 1) 建3张新表（create_all 只补建缺失的表，不动已有表）
        db.create_all()
        print("1. 新表已建：source_books / categories / visit_logs")

        # 2) 给 idioms 加两个外键列（SHOW COLUMNS 用固定表名，避免绑定参数问题）
        for col, ddl in [
            ("source_book_id", "ALTER TABLE idioms ADD COLUMN source_book_id INT NULL COMMENT '关联典籍表'"),
            ("category_id", "ALTER TABLE idioms ADD COLUMN category_id INT NULL COMMENT '关联分类表'"),
        ]:
            exists = db.session.execute(
                text(f"SHOW COLUMNS FROM idioms LIKE '{col}'")
            ).fetchall()
            if exists:
                print(f"2. idioms.{col} 已存在，跳过")
            else:
                exec_sql(ddl)
                print(f"2. idioms.{col} 添加完成")
        db.session.commit()

        # 3) 从 idioms 现有字符串抽取典籍/分类，建规范化记录
        book_rows = db.session.execute(
            text("SELECT DISTINCT source_book FROM idioms WHERE source_book IS NOT NULL AND source_book <> ''")
        ).fetchall()
        books = {}
        for (name,) in book_rows:
            book = SourceBook.query.filter_by(name=name).first()
            if not book:
                book = SourceBook(name=name)
                db.session.add(book)
                db.session.flush()  # 立即拿到自增 id
            books[name] = book.id
        print(f"3. 典籍表：{len(books)} 条")

        cat_rows = db.session.execute(
            text("SELECT DISTINCT category FROM idioms WHERE category IS NOT NULL AND category <> ''")
        ).fetchall()
        cats = {}
        desc_map = {
            "寓言": "借虚构故事寄寓道理的成语",
            "历史": "源自真实历史事件的成语",
            "神话": "源自神话传说的成语",
            "经典": "出自儒家经典典籍的成语",
            "文学": "源自文学作品、诗文的成语",
            "民间": "源自民间口语、俗语的成语",
        }
        for (name,) in cat_rows:
            cat = Category.query.filter_by(name=name).first()
            if not cat:
                cat = Category(name=name, description=desc_map.get(name, ""))
                db.session.add(cat)
                db.session.flush()
            cats[name] = cat.id
        print(f"3. 分类表：{len(cats)} 条")
        db.session.commit()

        # 4) 回填 idioms 的外键 ID（按字符串精确匹配）
        idioms = Idiom.query.all()
        n = 0
        for it in idioms:
            changed = False
            if it.source_book and it.source_book in books:
                it.source_book_id = books[it.source_book]
                changed = True
            if it.category and it.category in cats:
                it.category_id = cats[it.category]
                changed = True
            if changed:
                n += 1
        db.session.commit()
        print(f"4. 已回填 {n}/{len(idioms)} 条成语的外键")

        # 5) 统计每本典籍收录数，写回 source_books.idiom_count
        for name, bid in books.items():
            cnt = Idiom.query.filter_by(source_book_id=bid).count()
            b = db.session.get(SourceBook, bid)
            b.idiom_count = cnt
        db.session.commit()
        print("5. 典籍收录数统计完成")

        # 6) 校验
        total = Idiom.query.count()
        linked = Idiom.query.filter(Idiom.source_book_id.isnot(None), Idiom.category_id.isnot(None)).count()
        print(f"\n== 升级完成：12张表；成语 {total} 条，外键完整 {linked} 条 ==")


if __name__ == "__main__":
    main()
