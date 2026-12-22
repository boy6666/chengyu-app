"""第二步：把 data/ 下三份 CSV 读入数据库

    idioms_master.csv       -> idioms 表（批量新增，与现有数据按名称去重）
    idioms_misuse.csv       -> 更新 idioms.misconception 字段
    dynasty_book_stats.csv  -> dynasty_stats 表（清空后全量导入）

用法：./venv/Scripts/python.exe import_data.py
"""
import pandas as pd

from app import create_app
from exts import db
from models import DynastyStat, Idiom


def import_master(path: str) -> int:
    df = pd.read_csv(path).fillna("")
    existing = {name for (name,) in db.session.query(Idiom.name).all()} #Python 规定：单元素元组必须在元素后加逗号，否则解释器不认它是元组。所以 (name,) 里的逗号不是装饰，是语法必需。少了它，for name in ...（括号被忽略）就拿不到解包效果。
    added = 0
    for _, row in df.iterrows():
        if row["name"] in existing:
            continue
        db.session.add(
            Idiom(
                name=row["name"],
                pinyin=row["pinyin"],
                meaning=row["meaning"],
                story=row["story"],
                dynasty=row["dynasty"],
                source_book=row["source_book"],
                category=row["category"],
                search_count=0,
            )
        )
        added += 1
    db.session.commit()
    return added


def import_misuse(path: str) -> int:
    df = pd.read_csv(path).fillna("")
    names = {row["name"]: row["misuse_note"] for _, row in df.iterrows()}
    updated = 0
    for idiom in Idiom.query.filter(Idiom.name.in_(names.keys())).all():
        if not idiom.misconception:
            idiom.misconception = names[idiom.name]
            updated += 1
    db.session.commit()
    return updated


def import_stats(path: str) -> int:
    df = pd.read_csv(path).fillna("")
    DynastyStat.query.delete()
    for _, row in df.iterrows():
        db.session.add(
            DynastyStat(dynasty=row["dynasty"], source_book=row["source_book"],
                        idiom_count=int(row["idiom_count"]))
        )
    db.session.commit()
    return len(df)


def main():
    app = create_app()
    with app.app_context():
        db.create_all()  # 补建 dynasty_stats 新表
        print("== 开始导入 CSV 数据 ==")

        n1 = import_master("data/idioms_master.csv")
        print(f"1. idioms_master.csv  -> idioms 表：新增 {n1} 条")

        n2 = import_misuse("data/idioms_misuse.csv")
        print(f"2. idioms_misuse.csv  -> misconception 字段：更新 {n2} 条")

        n3 = import_stats("data/dynasty_book_stats.csv")
        print(f"3. dynasty_book_stats.csv -> dynasty_stats 表：导入 {n3} 行")

        total = Idiom.query.count()
        print(f"\n成语总数：{total} 条；统计表：{DynastyStat.query.count()} 行")


if __name__ == "__main__":
    main()
