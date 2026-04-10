from typing import Dict, Iterable, List, Optional, Sequence, Set

from github_client import GitHubIssue


COLUMN_ORDER = ["Backlog", "In Progress", "Review", "Done", "Uncategorized"]
DONE_LABELS = {"done", "completed"}
REVIEW_LABELS = {"review", "qa"}
IN_PROGRESS_LABELS = {"in-progress", "doing", "wip"}
BACKLOG_LABELS = {"backlog", "todo", "triage"}


def _lowered(values: Iterable[str]) -> Set[str]:
    return {value.strip().lower() for value in values if value and value.strip()}


def classify_issue(issue: GitHubIssue) -> str:
    label_names = _lowered(issue.labels)

    if issue.state.lower() == "closed" or label_names & DONE_LABELS:
        return "Done"
    if label_names & REVIEW_LABELS:
        return "Review"
    if label_names & IN_PROGRESS_LABELS:
        return "In Progress"
    if label_names & BACKLOG_LABELS:
        return "Backlog"
    return "Uncategorized"


def filter_issues(
    issues: Sequence[GitHubIssue],
    repos: Optional[Sequence[str]] = None,
    labels: Optional[Sequence[str]] = None,
    assignees: Optional[Sequence[str]] = None,
    hide_closed: bool = False,
) -> List[GitHubIssue]:
    selected_repos = {repo.strip() for repo in (repos or []) if repo.strip()}
    selected_labels = _lowered(labels or [])
    selected_assignees = _lowered(assignees or [])
    filtered: List[GitHubIssue] = []

    for issue in issues:
        if selected_repos and issue.repo not in selected_repos:
            continue

        if hide_closed and issue.state.lower() == "closed":
            continue

        issue_labels = _lowered(issue.labels)
        if selected_labels and not (issue_labels & selected_labels):
            continue

        issue_assignees = _lowered(issue.assignees)
        if selected_assignees and not (issue_assignees & selected_assignees):
            continue

        filtered.append(issue)

    return filtered


def group_issues_by_column(issues: Sequence[GitHubIssue]) -> Dict[str, List[GitHubIssue]]:
    grouped = {column: [] for column in COLUMN_ORDER}

    for issue in issues:
        grouped[classify_issue(issue)].append(issue)

    for column in COLUMN_ORDER:
        grouped[column].sort(key=lambda issue: issue.updated_at, reverse=True)

    return grouped
