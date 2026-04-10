import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import streamlit as st
from dotenv import load_dotenv

from github_client import GitHubIssue, RepoError, fetch_many_repos
from kanban import COLUMN_ORDER, filter_issues, group_issues_by_column


load_dotenv(dotenv_path=Path(__file__).with_name(".env"))


st.set_page_config(
    page_title="GitHub Kanban",
    page_icon=":material/view_kanban:",
    layout="wide",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Noto+Sans+SC:wght@400;500;700&display=swap');

        :root {
          --bg: #f3efe6;
          --surface: rgba(255, 252, 245, 0.88);
          --surface-strong: #fffdfa;
          --surface-soft: #efe4d3;
          --border: rgba(77, 56, 33, 0.14);
          --accent: #bb4d00;
          --accent-soft: #ffd9c2;
          --text: #1d2733;
          --muted: #667085;
          --navy: #102033;
          --navy-soft: #18314a;
          --tag-bg: #f6ead5;
          --success: #245b49;
          --warning: #8a5a00;
          --danger: #8f2d20;
        }
        .stApp {
          background:
            radial-gradient(circle at top left, rgba(255, 184, 126, 0.28), transparent 22%),
            radial-gradient(circle at top right, rgba(33, 86, 142, 0.12), transparent 28%),
            linear-gradient(180deg, #f8f3ea 0%, #efe7da 100%);
          color: var(--text);
          font-family: "Noto Sans SC", "PingFang SC", sans-serif;
        }
        .block-container {
          padding-top: 2rem;
          padding-bottom: 2rem;
          max-width: 100%;
        }
        [data-testid="stSidebar"] {
          background:
            linear-gradient(180deg, #121826 0%, #1b2334 100%);
          border-right: 1px solid rgba(255, 255, 255, 0.08);
        }
        [data-testid="stSidebar"] * {
          color: #f5f7fb;
        }
        [data-testid="stSidebar"] textarea,
        [data-testid="stSidebar"] input {
          background: rgba(255, 255, 255, 0.06) !important;
          color: #f5f7fb !important;
          border: 1px solid rgba(255, 255, 255, 0.12) !important;
          border-radius: 14px !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] > div {
          background: rgba(255, 255, 255, 0.06) !important;
          border: 1px solid rgba(255, 255, 255, 0.12) !important;
          border-radius: 14px !important;
        }
        [data-testid="stSidebar"] .stCheckbox label {
          color: #f5f7fb !important;
        }
        .app-hero {
          padding: 1.75rem 1.8rem;
          margin-bottom: 1.15rem;
          border: 1px solid rgba(255, 255, 255, 0.18);
          border-radius: 28px;
          background:
            radial-gradient(circle at top right, rgba(255, 179, 128, 0.20), transparent 28%),
            linear-gradient(135deg, #102033 0%, #18314a 58%, #214766 100%);
          box-shadow: 0 18px 48px rgba(16, 32, 51, 0.18);
          color: #f8fbff;
        }
        .hero-kicker {
          display: inline-flex;
          align-items: center;
          gap: 0.45rem;
          margin-bottom: 0.9rem;
          padding: 0.3rem 0.72rem;
          border-radius: 999px;
          background: rgba(255, 255, 255, 0.12);
          color: #ffd8b7;
          font-size: 0.8rem;
          letter-spacing: 0.03em;
        }
        .hero-title {
          margin: 0;
          font-size: 3rem;
          line-height: 1.02;
          font-family: "Space Grotesk", "Noto Sans SC", sans-serif;
          font-weight: 700;
        }
        .hero-subtitle {
          max-width: 920px;
          margin: 0.9rem 0 1.15rem;
          color: rgba(244, 248, 255, 0.78);
          font-size: 1rem;
        }
        .hero-footer {
          display: flex;
          flex-wrap: wrap;
          gap: 0.65rem;
        }
        .hero-pill {
          padding: 0.42rem 0.82rem;
          border-radius: 999px;
          background: rgba(255, 255, 255, 0.08);
          border: 1px solid rgba(255, 255, 255, 0.08);
          color: #f8fbff;
          font-size: 0.84rem;
        }
        .hero-pill strong {
          color: #ffd4a9;
        }
        .metric-card {
          padding: 1rem 1rem 0.95rem;
          border-radius: 22px;
          background: linear-gradient(180deg, rgba(255,255,255,0.92), rgba(255,248,239,0.82));
          border: 1px solid var(--border);
          box-shadow: 0 12px 28px rgba(74, 54, 31, 0.08);
          min-height: 122px;
        }
        .metric-title {
          color: var(--muted);
          font-size: 0.82rem;
          text-transform: uppercase;
          letter-spacing: 0.08em;
        }
        .metric-value {
          margin-top: 0.3rem;
          font-size: 2rem;
          line-height: 1;
          font-family: "Space Grotesk", "Noto Sans SC", sans-serif;
          font-weight: 700;
          color: var(--navy);
        }
        .metric-note {
          margin-top: 0.55rem;
          color: var(--muted);
          font-size: 0.86rem;
        }
        .section-label {
          margin: 1.4rem 0 0.8rem;
          font-size: 0.82rem;
          font-weight: 700;
          letter-spacing: 0.08em;
          color: var(--muted);
          text-transform: uppercase;
        }
        .column-title {
          margin: 0;
          color: var(--navy);
          font-size: 1.1rem;
          font-weight: 700;
          font-family: "Space Grotesk", "Noto Sans SC", sans-serif;
        }
        .column-count {
          color: var(--muted);
          font-size: 0.85rem;
        }
        .column-shell {
          min-height: 100%;
          padding: 0.95rem 0.9rem 1rem;
          border-radius: 24px;
          border: 1px solid var(--border);
          background:
            linear-gradient(180deg, rgba(255,255,255,0.74), rgba(246,239,227,0.68));
          box-shadow: inset 0 1px 0 rgba(255,255,255,0.5);
        }
        .column-head {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 0.9rem;
        }
        .column-badge {
          min-width: 2rem;
          padding: 0.28rem 0.6rem;
          border-radius: 999px;
          text-align: center;
          background: var(--accent-soft);
          color: var(--accent);
          font-size: 0.82rem;
          font-weight: 700;
        }
        .column-hint {
          margin-top: 0.18rem;
          color: var(--muted);
          font-size: 0.82rem;
        }
        .issue-card-meta {
          color: var(--muted);
          font-size: 0.82rem;
          margin-bottom: 0.55rem;
        }
        .issue-card-title {
          margin: 0 0 0.55rem;
          color: var(--navy);
          font-size: 1rem;
          line-height: 1.35;
          font-weight: 700;
        }
        .issue-card-body {
          color: var(--muted);
          font-size: 0.88rem;
          line-height: 1.5;
          margin-bottom: 0.8rem;
        }
        .issue-assignee {
          color: var(--muted);
          font-size: 0.82rem;
          margin-top: 0.2rem;
        }
        .issue-tag {
          display: inline-block;
          margin: 0 0.35rem 0.35rem 0;
          padding: 0.2rem 0.56rem;
          border-radius: 999px;
          background: var(--tag-bg);
          border: 1px solid rgba(187, 77, 0, 0.12);
          font-size: 0.75rem;
          color: #7a4c12;
        }
        .empty-column {
          padding: 1rem;
          border: 1px dashed rgba(77, 56, 33, 0.18);
          border-radius: 16px;
          color: var(--muted);
          background: rgba(255,255,255,0.55);
          font-size: 0.88rem;
        }
        .detail-shell {
          padding: 1.2rem 1.2rem 0.6rem;
          border-radius: 28px;
          background:
            linear-gradient(180deg, rgba(255,255,255,0.95), rgba(252,247,240,0.86));
          border: 1px solid var(--border);
          box-shadow: 0 18px 40px rgba(74, 54, 31, 0.08);
        }
        .detail-title {
          margin: 0;
          color: var(--navy);
          font-size: 1.7rem;
          line-height: 1.2;
          font-family: "Space Grotesk", "Noto Sans SC", sans-serif;
        }
        .detail-meta {
          color: var(--muted);
          margin-top: 0.35rem;
          margin-bottom: 1rem;
        }
        .detail-body {
          color: var(--text);
          line-height: 1.7;
        }
        div.stButton > button {
          width: 100%;
          border-radius: 14px;
          border: 1px solid rgba(16, 32, 51, 0.08);
          background: linear-gradient(180deg, #fffdfa 0%, #f4eadc 100%);
          color: var(--navy);
          font-weight: 700;
          box-shadow: 0 10px 20px rgba(16, 32, 51, 0.06);
        }
        div.stButton > button:hover {
          border-color: rgba(187, 77, 0, 0.25);
          color: var(--accent);
          transform: translateY(-1px);
        }
        [data-testid="stSidebar"] div.stButton > button {
          background: linear-gradient(180deg, #ffefe4 0%, #ffd7be 100%);
          color: #47230b;
          border: none;
        }
        [data-testid="stMetric"] {
          display: none;
        }
        @media (max-width: 1200px) {
          .hero-title {
            font-size: 2.4rem;
          }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=300, show_spinner=False)
def load_issues_cached(repos: Tuple[str, ...], token: str) -> Tuple[List[GitHubIssue], List[RepoError]]:
    return fetch_many_repos(repos, token)


def parse_repo_input(raw_value: str) -> List[str]:
    repos: List[str] = []
    seen = set()
    for line in raw_value.splitlines():
        repo = line.strip()
        if not repo or repo in seen:
            continue
        repos.append(repo)
        seen.add(repo)
    return repos


def format_datetime(value: str) -> str:
    if not value:
        return "-"

    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return value

    return parsed.strftime("%Y-%m-%d %H:%M")


def resolve_github_token() -> Tuple[str, str, Optional[str]]:
    env_token = os.getenv("GITHUB_TOKEN", "").strip()
    if env_token:
        return env_token, "environment", None

    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except FileNotFoundError:
        return "", "", "未找到 `gh` 命令，请在 `.env` 或系统环境变量中设置 `GITHUB_TOKEN`。"
    except subprocess.TimeoutExpired:
        return "", "", "`gh auth token` 执行超时，请检查 GitHub CLI 状态，或直接设置 `GITHUB_TOKEN`。"
    except subprocess.CalledProcessError:
        return "", "", "未能从 GitHub CLI 读取 token，请先执行 `gh auth login`，或在 `.env` 中设置 `GITHUB_TOKEN`。"

    gh_token = result.stdout.strip()
    if not gh_token:
        return "", "", "GitHub CLI 已执行，但没有返回可用 token，请检查 `gh auth status`。"

    return gh_token, "gh", None


def build_filter_options(issues: Sequence[GitHubIssue], requested_repos: Sequence[str]) -> Dict[str, List[str]]:
    repo_options = list(dict.fromkeys([repo for repo in requested_repos if repo]))
    repo_set = set(repo_options)

    label_options = set()
    assignee_options = set()

    for issue in issues:
        if issue.repo not in repo_set:
            repo_options.append(issue.repo)
            repo_set.add(issue.repo)
        label_options.update(issue.labels)
        assignee_options.update(issue.assignees)

    return {
        "repos": repo_options,
        "labels": sorted(label_options, key=str.lower),
        "assignees": sorted(assignee_options, key=str.lower),
    }


def build_issue_preview(body: str, limit: int = 96) -> str:
    compact = " ".join(body.split())
    if not compact:
        return "暂无描述，点击查看详情获取完整上下文。"
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1] + "…"


def render_metric_card(title: str, value: str, note: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="metric-title">{title}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_issue_card(issue: GitHubIssue) -> None:
    with st.container(border=True):
        st.markdown(
            f"<div class='issue-card-title'>{issue.title}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="issue-card-meta">{issue.repo} #{issue.number} · {issue.state.upper()} · 更新于 {format_datetime(issue.updated_at)}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='issue-card-body'>{build_issue_preview(issue.body)}</div>",
            unsafe_allow_html=True,
        )

        if issue.labels:
            tags = "".join(
                f'<span class="issue-tag">{label}</span>' for label in issue.labels[:4]
            )
            st.markdown(tags, unsafe_allow_html=True)

        if issue.assignees:
            st.markdown(
                f"<div class='issue-assignee'>负责人: {', '.join(issue.assignees)}</div>",
                unsafe_allow_html=True,
            )

        clicked = st.button(
            "查看详情",
            key=f"issue-{issue.identity}",
            use_container_width=True,
        )
        if clicked:
            st.session_state["selected_issue_id"] = issue.identity


def render_issue_detail(issue: Optional[GitHubIssue]) -> None:
    st.markdown('<div class="section-label">Issue Detail</div>', unsafe_allow_html=True)

    if issue is None:
        st.info("点击任意卡片后，这里会显示 issue 的完整信息。")
        return

    with st.container(border=True):
        st.markdown(f"<h3 class='detail-title'>{issue.title}</h3>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='detail-meta'>{issue.repo} #{issue.number} · {issue.state.upper()}</div>",
            unsafe_allow_html=True,
        )

        detail_col1, detail_col2, detail_col3 = st.columns(3)
        with detail_col1:
            render_metric_card("创建时间", format_datetime(issue.created_at), "首次进入队列")
        with detail_col2:
            render_metric_card("最近更新", format_datetime(issue.updated_at), "同步自 GitHub")
        with detail_col3:
            render_metric_card("标签数量", str(len(issue.labels)), "用于列映射与筛选")

        st.markdown("<div class='section-label'>Meta</div>", unsafe_allow_html=True)
        st.write(f"标签: {', '.join(issue.labels) if issue.labels else '无'}")
        st.write(f"负责人: {', '.join(issue.assignees) if issue.assignees else '未分配'}")

        st.markdown("<div class='section-label'>Description</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='detail-body'>{issue.body or '暂无描述。'}</div>", unsafe_allow_html=True)

        if issue.html_url:
            st.link_button("在 GitHub 中打开", issue.html_url, use_container_width=False)


def main() -> None:
    inject_styles()

    default_repos = os.getenv("GITHUB_REPOS", "").replace(",", "\n")
    effective_token, token_source, token_error = resolve_github_token()

    st.markdown(
        """
        <div class="app-hero">
          <div class="hero-kicker">TEAM OPS VIEW</div>
          <h1 class="hero-title">GitHub 多仓库看板</h1>
          <p class="hero-subtitle">
            按 Labels 和 Issue 状态自动生成只读看板，支持多仓库聚合、筛选、缓存和详情查看。
          </p>
          <div class="hero-footer">
            <span class="hero-pill"><strong>Mode</strong> 只读 Issue Board</span>
            <span class="hero-pill"><strong>Source</strong> GitHub REST API</span>
            <span class="hero-pill"><strong>Auth</strong> 环境变量 / GitHub CLI</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "repos_input" not in st.session_state:
        st.session_state["repos_input"] = default_repos
    if "selected_issue_id" not in st.session_state:
        st.session_state["selected_issue_id"] = None

    with st.sidebar:
        st.header("连接设置")
        st.text_area(
            "仓库列表",
            key="repos_input",
            height=180,
            placeholder="owner/repo\nowner2/repo2",
            help="每行一个 owner/repo；若设置了 GITHUB_REPOS，会作为默认值填入。",
        )

        refresh_clicked = st.button("手动刷新", use_container_width=True)

    requested_repos = parse_repo_input(st.session_state["repos_input"])

    if refresh_clicked:
        load_issues_cached.clear()

    if not effective_token:
        st.info(token_error or "请在项目根目录的 `.env` 文件、系统环境变量中设置 `GITHUB_TOKEN`，或先完成 `gh auth login`。")
        st.stop()

    if token_source == "gh":
        st.info("当前使用 GitHub CLI 登录态作为认证来源。")

    if not requested_repos:
        st.info("请在侧边栏输入至少一个仓库，格式为 `owner/repo`。")
        st.stop()

    with st.spinner("正在加载 GitHub issues..."):
        issues, errors = load_issues_cached(tuple(requested_repos), effective_token)

    filter_options = build_filter_options(issues, requested_repos)

    with st.sidebar:
        st.header("筛选")
        selected_repos = st.multiselect(
            "仓库",
            options=filter_options["repos"],
            default=filter_options["repos"],
        )
        selected_labels = st.multiselect(
            "标签",
            options=filter_options["labels"],
            default=[],
        )
        selected_assignees = st.multiselect(
            "负责人",
            options=filter_options["assignees"],
            default=[],
        )
        hide_closed = st.checkbox("隐藏 closed issues", value=False)

    if not selected_repos:
        filtered = []
    else:
        filtered = filter_issues(
            issues,
            repos=selected_repos,
            labels=selected_labels,
            assignees=selected_assignees,
            hide_closed=hide_closed,
        )
    grouped = group_issues_by_column(filtered)

    total_count = len(filtered)
    open_count = sum(1 for issue in filtered if issue.state.lower() == "open")
    closed_count = sum(1 for issue in filtered if issue.state.lower() == "closed")
    repo_count = len({issue.repo for issue in filtered}) or len(selected_repos)

    st.markdown('<div class="section-label">Overview</div>', unsafe_allow_html=True)
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    with metric_col1:
        render_metric_card("Issue 总数", str(total_count), "当前筛选后的卡片规模")
    with metric_col2:
        render_metric_card("Open", str(open_count), "正在流转中的事项")
    with metric_col3:
        render_metric_card("Closed", str(closed_count), "已完成或已关闭")
    with metric_col4:
        render_metric_card("仓库数", str(repo_count), "当前看板覆盖范围")

    if errors:
        for error in errors:
            st.warning(f"{error.repo}: {error.message}")

    if not filtered:
        st.info("当前筛选条件下没有可展示的 issue。")

    st.markdown('<div class="section-label">Board</div>', unsafe_allow_html=True)
    board_columns = st.columns(len(COLUMN_ORDER))
    for column, issues_in_column in zip(board_columns, COLUMN_ORDER):
        with column:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="column-head">
                      <div>
                        <p class="column-title">{issues_in_column}</p>
                        <div class="column-hint">按标签与状态自动归类</div>
                      </div>
                      <div class="column-badge">{len(grouped[issues_in_column])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if not grouped[issues_in_column]:
                    st.markdown(
                        '<div class="empty-column">暂无 issue</div>',
                        unsafe_allow_html=True,
                    )
                    continue

                for issue in grouped[issues_in_column]:
                    render_issue_card(issue)

    selected_issue = None
    selected_issue_id = st.session_state.get("selected_issue_id")
    if selected_issue_id:
        selected_issue = next(
            (issue for issue in issues if issue.identity == selected_issue_id),
            None,
        )

    render_issue_detail(selected_issue)


if __name__ == "__main__":
    main()
