class Config:
    # 会话密钥，用于加密 session，换成自己的随机字符串
    SECRET_KEY = "chengyu-final-project-secret"

    # TODO: 把 root 后面改成你自己的 MySQL 密码
    SQLALCHEMY_DATABASE_URI = (
        "mysql+pymysql://root:1234@localhost:3306/chengyu_db?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ============ AI 大模型配置（填好这三项，再把 AI_ENABLED 改成 True 即可） ============
    # 兼容所有 OpenAI 格式接口（模型名以各服务商官方文档为准）：
    #   DeepSeek:  https://api.deepseek.com           模型: deepseek-flash / deepseek-v4-pro
    #   硅基流动:  https://api.siliconflow.cn/v1      模型示例: Qwen/Qwen2.5-7B-Instruct
    #   智谱GLM:   https://open.bigmodel.cn/api/paas/v4   模型示例: glm-4-flash
    #   通义千问:  https://dashscope.aliyuncs.com/compatible-mode/v1  模型示例: qwen-turbo
    AI_ENABLED = True
    AI_BASE_URL = "https://api.deepseek.com"  # 官方文档：OpenAI格式 base_url 不带 /v1
    AI_API_KEY = "sk-****************"  # 在这里填你的 API Key（注意：等号右边必须是两个引号，不能空着）
    AI_MODEL = "deepseek-flash"  # 2026年官方模型：deepseek-flash / deepseek-v4-pro
