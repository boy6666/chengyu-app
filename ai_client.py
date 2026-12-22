"""AI 大模型客户端模块

兼容所有 OpenAI 格式的接口（硅基流动 / 智谱GLM / DeepSeek / 通义 / Kimi 等）。
配置在 config.py 的 AI_* 项里，填好后 AI_ENABLED 改为 True 即生效。

路由层调用方式：
    from ai_client import chat, is_configured
    if is_configured():
        answer = chat("守株待兔是什么意思？")
"""
import requests

import config

SYSTEM_PROMPT = (
    "你是'成语探源'网站的成语文化助手，专注于成语、寓言典故、传统文化领域。"
    "回答要求：1.用简洁的中文，一般不超过150字；"
    "2.涉及成语时尽量给出释义、出处典故和常见误解；"
    "3.问题与成语文化无关时，礼貌引导用户回到成语话题。"
)

# 未配置 / 调用失败时的占位文案开头标记（路由层据此判断不进缓存）
PLACEHOLDER_PREFIX = "AI接口未就绪"


def is_configured() -> bool:
    """判断是否已填好 AI 配置"""
    return bool(
        config.Config.AI_ENABLED
        and config.Config.AI_API_KEY
        and config.Config.AI_BASE_URL
        and config.Config.AI_MODEL
    )


def chat(question: str) -> str:
    """调用大模型，返回文本回答。失败时抛出 RuntimeError，由调用方决定降级文案。"""
    if not is_configured():
        raise RuntimeError("AI 配置未填写完整")

    url = config.Config.AI_BASE_URL.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.Config.AI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.Config.AI_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "temperature": 0.7,
        "max_tokens": 300,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        answer = data["choices"][0]["message"]["content"].strip()
        if not answer:
            raise RuntimeError("模型返回了空内容")
        return answer
    except requests.exceptions.Timeout:
        raise RuntimeError("AI 接口请求超时（15秒）")
    except requests.exceptions.HTTPError as e:
        # 常见：401 是 Key 错误，429 是额度不足
        status = e.response.status_code if e.response is not None else "?"
        raise RuntimeError(f"AI 接口返回 HTTP {status}，请检查 API Key 和额度")
    except (KeyError, IndexError, ValueError):
        raise RuntimeError("AI 接口返回格式异常")
