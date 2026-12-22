"""AI 助手：本地知识库优先 -> AI 兜底 -> 结果写缓存

AI 服务商配置在 config.py 的 AI_* 项，填好后 AI_ENABLED = True 即生效。
调试信息（来源/提示词/耗时/时间）全部输出到服务端控制台日志，前端保持干净。
"""
import logging
import time
from datetime import datetime
from functools import wraps

from flask import Blueprint, jsonify, render_template, request, session

import config
from ai_client import PLACEHOLDER_PREFIX, SYSTEM_PROMPT, chat, is_configured
from exts import db
from models import AiLog, Idiom

ai_bp = Blueprint("ai", __name__)

TIME_FMT = "%Y-%m-%d %H:%M:%S"

# 调试日志：输出到运行 app.py 的那个控制台
logger = logging.getLogger("ai.assistant")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def log(*parts):
    logger.info("[AI] " + " | ".join(str(p) for p in parts))


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"answer": "请先登录后再使用AI助手"})
        return view(*args, **kwargs)

    return wrapper


def search_local_knowledge(keyword: str):
    """本地知识库检索：先查成语表，命中就不再调AI"""
    return (
        Idiom.query.filter(
            Idiom.name.contains(keyword) | Idiom.meaning.contains(keyword)
        )
        .limit(3)
        .all()
    )


def is_placeholder(answer: str) -> bool:
    """判断答案是否是占位/失败文案（这类内容不进缓存）"""
    return answer.startswith(PLACEHOLDER_PREFIX)


def is_valid_answer(answer: str) -> bool:
    """判断一条历史答案是否可复用为缓存。

    有两类内容不能进缓存：
      1. 占位/失败文案（AI 没配置或调用失败时的提示）
      2. 异常短的答案——历史上 AI 返回曾被截断成一个“，这种残句一旦
         被缓存，之后相同问题会一直命中它，页面就显示一个孤零零的引号。
    正常答案（本地库命中或 AI 生成）都远超 10 个字，这里用 10 作为下限。
    """
    if not answer or is_placeholder(answer):
        return False
    return len(answer.strip()) >= 10


@ai_bp.route("/ai")
def ai_chat():
    """AI助手页面"""
    history = []
    if session.get("user_id"):
        history = (
            AiLog.query.filter_by(user_id=session["user_id"])
            .order_by(AiLog.id.desc())
            .limit(20)
            .all()
        )
    return render_template("ai_chat.html", history=history, ai_ready=is_configured())


@ai_bp.route("/ai/ask", methods=["POST"])
@login_required
def ask():
    """问答入口：缓存 -> 本地知识库 -> AI兜底"""
    question = request.form.get("question", "").strip()
    if not question:
        return jsonify({"answer": "请输入问题"})

    user_id = session["user_id"]
    ask_time = datetime.now().strftime(TIME_FMT)
    log(f"提问开始 {ask_time} | 用户ID: {user_id} | 问题: {question}")

    # 1. 缓存：问过一模一样的问题，直接取历史答案
    cached = AiLog.query.filter_by(question=question).order_by(AiLog.id.desc()).first()
    if cached and is_valid_answer(cached.answer):
        db.session.add(
            AiLog(user_id=user_id, question=question, answer=cached.answer, cache_hit=True)
        )
        db.session.commit()
        log(f"来源: 缓存命中 | 原答案记录于 {cached.created_at.strftime(TIME_FMT)} | 本次未调AI")
        return jsonify({"answer": cached.answer, "cache_hit": True, "time": ask_time})

    # 2. 本地知识库检索（成语表）
    keyword = question.replace("是什么意思", "").replace("什么意思", "").replace("是什么", "").strip()
    hits = search_local_knowledge(keyword)
    if hits:
        answer = "在本地成语库中找到：\n" + "\n".join(
            f"{h.name}（{h.pinyin or '拼音未录'}）：{h.meaning or '释义未录'}" for h in hits
        )
        log(f"来源: 本地知识库 | 命中 {len(hits)} 条 | 搜索词: {keyword} | 本次未调AI")
    else:
        # 3. AI 兜底（未配置时返回占位文案）
        if not config.Config.AI_ENABLED:
            answer = (
                f"{PLACEHOLDER_PREFIX}：请在 config.py 中填好 AI_BASE_URL / AI_API_KEY / AI_MODEL "
                "并把 AI_ENABLED 改为 True。"
            )
            log("来源: 未调用 | AI_ENABLED=False，返回占位文案")
        else:
            # 拼凑的提示词输出到控制台
            log("--- 本次拼凑的提示词 ---")
            log("System:", SYSTEM_PROMPT)
            log("User:", question)
            log(f"POST {config.Config.AI_BASE_URL}/chat/completions | 模型: {config.Config.AI_MODEL}")
            start = time.perf_counter()
            try:
                answer = chat(question)
                elapsed = int((time.perf_counter() - start) * 1000)
                log(f"来源: AI生成 | 耗时 {elapsed} ms | 调用成功")
            except RuntimeError as e:
                elapsed = int((time.perf_counter() - start) * 1000)
                answer = f"{PLACEHOLDER_PREFIX}：{e}"
                log(f"来源: 调用失败 | 耗时 {elapsed} ms | {e}")

    db.session.add(AiLog(user_id=user_id, question=question, answer=answer, cache_hit=False))
    db.session.commit()
    return jsonify({"answer": answer, "cache_hit": False, "time": ask_time})
