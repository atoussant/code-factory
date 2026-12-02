"""Issue claiming logic for the Code Factory."""

from __future__ import annotations

from dataclasses import dataclass

from factory.github.client import GitHubClient
from factory.github.models import GitHubIssue
from factory.run_id import generate_run_id


@dataclass
class ClaimResult:
    """Result of claiming an issue."""

    issue: GitHubIssue
    run_id: str
    success: bool
    error: str | None = None


def claim_issue(
    client: GitHubClient,
    repo: str,
    issue: GitHubIssue,
    labels_config: dict[str, str],
) -> ClaimResult:
    """
    Claim an issue by moving it to in-progress state.

    Args:
        client: GitHub API client
        repo: Repository name
        issue: Issue to claim
        labels_config: Label configuration mapping

    Returns:
        ClaimResult indicating success or failure
    """
    # Check if issue is already claimed
    if issue.has_label(labels_config["in_progress"]):
        return ClaimResult(
            issue=issue,
            run_id="",
            success=False,
            error="Issue is already claimed (in-progress)",
        )

    # Generate run ID
    run_id = generate_run_id()

    # Remove queued label and add in-progress label
    labels_to_remove = [labels_config["queued"]]
    labels_to_add = [labels_config["in_progress"]]

    try:
        # Update labels
        client.remove_labels(repo, issue.number, labels_to_remove)
        client.add_labels(repo, issue.number, labels_to_add)

        # Comment with run ID
        comment_body = (
            f"This issue has been claimed by the Code Factory.\n\n"
            f"**Run ID:** {run_id}\n\n"
            f"**Next steps:**\n"
            f"- Worker will implement the issue\n"
            f"- Gate will verify the changes\n"
            f"- Fixer will repair any failures\n"
        )
        client.create_comment(repo, issue.number, comment_body)

        return ClaimResult(
            issue=issue,
            run_id=run_id,
            success=True,
        )

    except Exception as e:
        return ClaimResult(
            issue=issue,
            run_id="",
            success=False,
            error=str(e),
        )


def get_queued_issues(
    client: GitHubClient,
    repo: str,
    labels_config: dict[str, str],
) -> list[GitHubIssue]:
    """Get all queued issues that are ready to be claimed."""
    # Get issues with agent:ready label
    queued_issues = client.list_issues(repo, labels=[labels_config["queued"]])

    # Filter out already claimed issues
    in_progress_label = labels_config["in_progress"]
    ready_issues = [
        issue for issue in queued_issues
        if not issue.has_label(in_progress_label)
    ]

    return ready_issues
