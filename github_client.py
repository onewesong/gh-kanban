from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

import requests


API_BASE_URL = "https://api.github.com"
PER_PAGE = 100
REQUEST_TIMEOUT = 20


@dataclass(frozen=True)
class GitHubIssue:
    repo: str
    number: int
    title: str
    state: str
    labels: List[str]
    assignees: List[str]
    html_url: str
    updated_at: str
    created_at: str
    body: str

    @property
    def identity(self) -> str:
        return f"{self.repo}#{self.number}"


@dataclass(frozen=True)
class RepoError:
    repo: str
    message: str
    status_code: Optional[int] = None


class GitHubClientError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _build_headers(token: str) -> Dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _format_rate_limit_reset(response: requests.Response) -> str:
    reset_value = response.headers.get("X-RateLimit-Reset")
    if not reset_value:
        return "GitHub API 速率限制已触发，请稍后重试。"

    try:
        reset_at = datetime.fromtimestamp(int(reset_value))
    except (TypeError, ValueError, OSError):
        return "GitHub API 速率限制已触发，请稍后重试。"

    return f"GitHub API 速率限制已触发，请在 {reset_at.strftime('%Y-%m-%d %H:%M:%S')} 后重试。"


def _parse_error_message(response: requests.Response) -> str:
    status_code = response.status_code

    if status_code == 401:
        return "GitHub token 无效、已过期，或缺少必要权限。"
    if status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
        return _format_rate_limit_reset(response)
    if status_code == 403:
        return "访问被 GitHub 拒绝，请确认 token 权限和仓库访问范围。"
    if status_code == 404:
        return "仓库不存在，或当前 token 无权访问该仓库。"

    try:
        payload = response.json()
    except ValueError:
        payload = {}

    api_message = payload.get("message")
    if api_message:
        return f"GitHub API 返回错误: {api_message}"
    return f"GitHub API 返回错误，状态码 {status_code}。"


def _normalize_issue(repo: str, payload: Dict[str, Any]) -> GitHubIssue:
    labels = [
        str(label.get("name", "")).strip()
        for label in payload.get("labels", [])
        if str(label.get("name", "")).strip()
    ]
    assignees = [
        str(assignee.get("login", "")).strip()
        for assignee in payload.get("assignees", [])
        if str(assignee.get("login", "")).strip()
    ]

    return GitHubIssue(
        repo=repo,
        number=int(payload.get("number", 0)),
        title=str(payload.get("title", "")).strip() or "(untitled issue)",
        state=str(payload.get("state", "open")).strip() or "open",
        labels=labels,
        assignees=assignees,
        html_url=str(payload.get("html_url", "")).strip(),
        updated_at=str(payload.get("updated_at", "")).strip(),
        created_at=str(payload.get("created_at", "")).strip(),
        body=str(payload.get("body") or "").strip(),
    )


def _validate_repo(repo: str) -> str:
    normalized = repo.strip()
    parts = [part for part in normalized.split("/") if part]
    if len(parts) != 2:
        raise GitHubClientError("仓库格式无效，请使用 owner/repo。")
    return f"{parts[0]}/{parts[1]}"


def fetch_repo_issues(repo: str, token: str) -> List[GitHubIssue]:
    if not token.strip():
        raise GitHubClientError("请提供 GitHub token。")

    normalized_repo = _validate_repo(repo)
    headers = _build_headers(token.strip())
    issues: List[GitHubIssue] = []
    page = 1

    while True:
        response = requests.get(
            f"{API_BASE_URL}/repos/{normalized_repo}/issues",
            headers=headers,
            params={"state": "all", "per_page": PER_PAGE, "page": page},
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code >= 400:
            raise GitHubClientError(
                _parse_error_message(response),
                status_code=response.status_code,
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise GitHubClientError("GitHub API 返回了无法解析的数据。") from exc

        if not isinstance(payload, list):
            raise GitHubClientError("GitHub API 返回了非预期的数据结构。")

        page_issues = [
            _normalize_issue(normalized_repo, item)
            for item in payload
            if isinstance(item, dict) and "pull_request" not in item
        ]
        issues.extend(page_issues)

        if len(payload) < PER_PAGE:
            break
        page += 1

    return issues


def fetch_many_repos(repos: Sequence[str], token: str) -> Tuple[List[GitHubIssue], List[RepoError]]:
    all_issues: List[GitHubIssue] = []
    errors: List[RepoError] = []
    seen = set()

    for repo in repos:
        if repo in seen:
            continue
        seen.add(repo)

        try:
            all_issues.extend(fetch_repo_issues(repo, token))
        except GitHubClientError as exc:
            errors.append(
                RepoError(
                    repo=repo.strip() or repo,
                    message=str(exc),
                    status_code=exc.status_code,
                )
            )
        except requests.RequestException as exc:
            errors.append(
                RepoError(
                    repo=repo.strip() or repo,
                    message=f"网络请求失败: {exc}",
                )
            )

    return all_issues, errors
