from flask import Flask, g, request

import config
from exts import db
from models import VisitLog
from routes.ai import ai_bp
from routes.auth import auth_bp
from routes.interact import interact_bp
from routes.main import main_bp
from routes.stats import stats_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(config.Config)

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(interact_bp)
    app.register_blueprint(stats_bp)
    app.register_blueprint(ai_bp)

    @app.before_request
    def load_user_id():
        """把当前登录用户ID挂到 g 上，供访问日志使用（游客为 None）"""
        from flask import session
        g.current_user_id = session.get("user_id")

    @app.after_request
    def log_visit(response):
        """记录页面访问到 visit_logs 表，支撑访问统计与数据分析。

        只记录正常页面 GET 请求，跳过静态资源/图表JSON接口/AI接口，
        避免噪音数据。用 try/except 包住——日志写入失败绝不能影响正常响应。
        """
        if (
            request.method == "GET"
            and response.status_code == 200
            and not request.path.startswith("/static/")
            and not request.path.startswith("/charts/")
            and request.path != "/favicon.ico"
        ):
            try:
                db.session.add(VisitLog(
                    user_id=getattr(g, "current_user_id", None),
                    path=request.path,
                    endpoint=request.endpoint or "",
                ))
                db.session.commit()
            except Exception:
                db.session.rollback()  # 日志失败不影响页面
        return response

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
