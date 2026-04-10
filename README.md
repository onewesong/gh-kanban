# GitHub Kanban

一个用 Streamlit 编写的 GitHub 多仓库只读看板。应用会从 GitHub REST API 拉取多个仓库的 issues，按 labels 和状态映射到看板列中，支持筛选、详情查看和 5 分钟缓存。

## 功能

- 多仓库聚合展示
- 只读 issue 看板，不修改 GitHub 数据
- 支持仓库、标签、负责人、closed 状态筛选
- 支持单仓库失败时保留其他仓库结果
- 支持 `GITHUB_TOKEN` 和 `GITHUB_REPOS` 环境变量
- 当未配置 `GITHUB_TOKEN` 时，自动回退到 `gh auth token`

## 运行

```bash
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

应用启动时会自动读取项目根目录的 `.env`。当前版本不会在前端显示或接收 GitHub Token，会优先使用 `.env` / 系统环境变量中的 `GITHUB_TOKEN`，缺失时自动尝试 `gh auth token`。
