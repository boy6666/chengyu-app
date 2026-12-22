# 单独放 db 实例，避免 models 和 routes 循环导入
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
