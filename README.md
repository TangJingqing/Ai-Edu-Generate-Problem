# AI-EDU 习题生成系统 (LangGraph)

这是一个基于 LangGraph 和大模型的智能习题生成系统，专为大学生教育场景设计。它能够根据指定的主题、难度和题型，自动生成高质量的练习题。

## 核心功能

*   **多题型支持**：支持生成单选题、判断题和填空题。
*   **智能工作流**：利用 LangGraph 编排生成、校验和优化的工作流，确保题目质量。
*   **RAG 增强**：集成了 RAG (Retrieval-Augmented Generation) 能力，基于知识库生成准确的题目（相关代码在 `src/agent/rag_tool.py`）。
*   **持久化存储**：生成的习题记录会自动保存到 MySQL 数据库中，支持历史查询。
*   **RESTful API**：提供标准的 HTTP 接口，便于前端集成。

## 技术栈

*   **编程语言**: Python 3.10+
*   **框架**: FastAPI, LangGraph, LangChain
*   **数据库**: MySQL (SQLAlchemy ORM)
*   **大模型**: 支持 OpenAI 兼容接口 (如 DeepSeek)

## 目录结构

```text
ai-edu-langgraph/
├── src/
│   ├── agent/          # 核心 Agent 逻辑与 RAG 工具
│   ├── exercises/      # 习题生成工作流 (LangGraph)
│   ├── controllers/    # API 控制器
│   ├── services/       # 业务逻辑服务
│   ├── server.py       # FastAPI 入口文件
│   └── ...
├── scripts/            # 启动和测试脚本
├── tests/              # 测试用例
├── .env.example        # 环境变量示例
└── README.md           # 项目说明
```

## 快速开始

### 1. 环境准备

确保已安装 Python 3.10+ 和 MySQL 数据库。

### 2. 安装依赖

```bash
pip install -e .
```

### 3. 配置环境变量

复制 `.env.example` 并重命名为 `.env`，填入你的 API 密钥和数据库配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```ini
DEEPSEEK_API_KEY=your_api_key_here
DATABASE_URL=mysql+pymysql://root:password@localhost/ai_edu
```

### 4. 初始化数据库

确保 MySQL 服务已启动，并创建数据库：

```sql
CREATE DATABASE ai_edu;
```

### 5. 启动服务

使用提供的脚本启动服务：

```bash
bash scripts/start.sh
```

或者直接运行 Python 命令：

```bash
python src/server.py
```

## API 文档

服务启动后，访问 `http://localhost:8000/docs` 查看完整的 Swagger API 文档。

主要接口：
*   `POST /api/exercises/generate`: 生成习题
*   `GET /api/history`: 获取生成历史

## 开发与测试

运行数据库连接检查：
```bash
python scripts/check_db.py
```

运行习题生成测试：
```bash
python scripts/test_exercises.py
```
