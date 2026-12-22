-- 成语探源：建库参考脚本（在 Navicat 中执行，或留给报告 3.2 节截图说明用）
-- 表结构由 SQLAlchemy 的 db.create_all() 自动生成，本脚本与实际建表结果一致

CREATE DATABASE IF NOT EXISTS chengyu_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE chengyu_db;

-- 1. 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    password_hash VARCHAR(200) NOT NULL COMMENT '密码(哈希)',
    email VARCHAR(100) NOT NULL COMMENT '邮箱',
    nickname VARCHAR(50) NOT NULL COMMENT '昵称',
    created_at DATETIME COMMENT '注册时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. 成语主数据表
CREATE TABLE IF NOT EXISTS idioms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE COMMENT '成语',
    pinyin VARCHAR(100) COMMENT '拼音',
    meaning TEXT COMMENT '释义',
    story TEXT COMMENT '典故/出处故事',
    dynasty VARCHAR(30) COMMENT '朝代',
    source_book VARCHAR(100) COMMENT '典籍',
    category VARCHAR(30) COMMENT '分类',
    misconception TEXT COMMENT '常见误解',
    search_count INT DEFAULT 0 COMMENT '搜索次数'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 收藏表
CREATE TABLE IF NOT EXISTS favorites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    idiom_id INT NOT NULL,
    created_at DATETIME,
    UNIQUE KEY uq_user_idiom (user_id, idiom_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (idiom_id) REFERENCES idioms(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. 评论/学习笔记表
CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    idiom_id INT NOT NULL,
    content TEXT NOT NULL COMMENT '笔记内容',
    created_at DATETIME,
    updated_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (idiom_id) REFERENCES idioms(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. 投票主题表
CREATE TABLE IF NOT EXISTS polls (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL COMMENT '投票主题',
    description VARCHAR(200) COMMENT '主题说明',
    created_at DATETIME
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. 投票记录表
CREATE TABLE IF NOT EXISTS votes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    poll_id INT NOT NULL,
    idiom_id INT NOT NULL,
    user_id INT NOT NULL,
    created_at DATETIME,
    UNIQUE KEY uq_vote_once (poll_id, user_id, idiom_id),
    FOREIGN KEY (poll_id) REFERENCES polls(id),
    FOREIGN KEY (idiom_id) REFERENCES idioms(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 7. AI问答历史/缓存表
CREATE TABLE IF NOT EXISTS ai_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    question VARCHAR(200) NOT NULL COMMENT '用户提问',
    answer TEXT COMMENT 'AI回答',
    cache_hit TINYINT(1) DEFAULT 0 COMMENT '是否命中缓存',
    created_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 8. 搜索日志表
CREATE TABLE IF NOT EXISTS search_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    keyword VARCHAR(100) NOT NULL COMMENT '搜索关键词',
    created_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 9. 朝代-典籍分布统计表（CSV数据分析结果）
CREATE TABLE IF NOT EXISTS dynasty_stats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dynasty VARCHAR(30) NOT NULL COMMENT '朝代',
    source_book VARCHAR(100) NOT NULL COMMENT '典籍',
    idiom_count INT DEFAULT 0 COMMENT '成语数量'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
