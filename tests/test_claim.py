"""Tests for the claim functionality."""

import pytest
from unittest.mock import Mock, patch
from factory.github.claim import claim_issue, ClaimResult, get_queued_issues
from factory.github.models import GitHubIssue, GitHubLabel
from factory.github.client import GitHubClient


@pytest.fixture
def sample_issue() -> GitHubIssue:
    """Sample GitHub issue."""
    return GitHubIssue(
        id=1,
        node_id="issue_1",
        url="https://api.github.com/repos/test/test/issues/1",
        repository_url="https://api.github.com/repos/test/test",
        labels_url="https://api.github.com/repos/test/test/issues/1/labels",
        comments_url="https://api.github.com/repos/test/test/issues/1/comments",
        events_url="https://api.github.com/repos/test/test/issues/1/events",
        html_url="https://github.com/test/test/issues/1",
        number=1,
        title="Test issue",
        user={"login": "testuser"},
        state="open",
        locked=False,
        assignee=None,
        assignees=[],
        milestone=None,
        comments=0,
        created_at="2024-01-01T00:00:00Z",
        updated_at="2024-01-01T00:00:00Z",
        closed_at=None,
        author_association="CONTRIBUTOR",
        active_lock_reason=None,
        body="Test body",
        labels=[
            GitHubLabel(
                id=1,
                node_id="label_1",
                url="https://api.github.com/repos/test/test/labels/ready",
                name="agent:ready",
                color="000000",
                default=False,
                description=None,
            )
        ],
    )


@pytest.fixture
def mock_client() -> GitHubClient:
    """Mock GitHub client."""
    client = Mock(spec=GitHubClient)
    return client


@pytest.fixture
def labels_config() -> dict:
    """Label configuration."""
    return {
        "queued": "agent:ready",
        "in_progress": "agent:in-progress",
    }


def test_claim_issue_success(
    mock_client: GitHubClient,
    sample_issue: GitHubIssue,
    labels_config: dict,
) -> None:
    """Test successful issue claiming."""
    mock_client.remove_labels.return_value = None
    mock_client.add_labels.return_value = None
    mock_client.create_comment.return_value = None

    result = claim_issue(mock_client, "test/test", sample_issue, labels_config)

    assert result.success is True
    assert result.run_id is not None
    assert len(result.run_id) > 0
    assert result.issue.number == 1
    assert mock_client.remove_labels.called
    assert mock_client.add_labels.called
    assert mock_client.create_comment.called


def test_claim_issue_already_claimed(
    mock_client: GitHubClient,
    sample_issue: GitHubIssue,
    labels_config: dict,
) -> None:
    """Test claiming an already claimed issue."""
    # Add in-progress label
    sample_issue.labels.append(
        GitHubLabel(
            id=1,
            node_id="label_1",
            url="https://api.github.com/repos/test/test/labels/in-progress",
            name="agent:in-progress",
            color="000000",
            default=False,
            description=None,
        )
    )

    result = claim_issue(mock_client, "test/test", sample_issue, labels_config)

    assert result.success is False
    assert result.error is not None
    assert "already claimed" in result.error.lower()
    assert mock_client.remove_labels.call_count == 0


def test_claim_issue_remove_queued_label(
    mock_client: GitHubClient,
    sample_issue: GitHubIssue,
    labels_config: dict,
) -> None:
    """Test that queued label is removed."""
    mock_client.remove_labels.return_value = None
    mock_client.add_labels.return_value = None
    mock_client.create_comment.return_value = None

    result = claim_issue(mock_client, "test/test", sample_issue, labels_config)

    remove_call = mock_client.remove_labels.call_args
    assert remove_call[0][0] == "test/test"
    # Check that issue_number (int) was passed
    assert isinstance(remove_call[0][1], int)


def test_claim_issue_add_in_progress_label(
    mock_client: GitHubClient,
    sample_issue: GitHubIssue,
    labels_config: dict,
) -> None:
    """Test that in-progress label is added."""
    mock_client.remove_labels.return_value = None
    mock_client.add_labels.return_value = None
    mock_client.create_comment.return_value = None

    result = claim_issue(mock_client, "test/test", sample_issue, labels_config)

    add_call = mock_client.add_labels.call_args
    assert add_call[0][0] == "test/test"
    # Check that issue_number (int) was passed
    assert isinstance(add_call[0][1], int)


def test_claim_issue_comment_body(
    mock_client: GitHubClient,
    sample_issue: GitHubIssue,
    labels_config: dict,
) -> None:
    """Test that comment body contains run ID."""
    mock_client.remove_labels.return_value = None
    mock_client.add_labels.return_value = None
    mock_client.create_comment.return_value = None

    result = claim_issue(mock_client, "test/test", sample_issue, labels_config)

    comment_call = mock_client.create_comment.call_args
    comment_body = comment_call[0][2]
    assert "Run ID:" in comment_body
    assert result.run_id in comment_body


def test_get_queued_issues(mock_client: GitHubClient, labels_config: dict) -> None:
    """Test getting queued issues."""
    # Mock list_issues response
    mock_response = [
        GitHubIssue(
            id=1,
            node_id="issue_1",
            url="https://api.github.com/repos/test/test/issues/1",
            repository_url="https://api.github.com/repos/test/test",
            labels_url="https://api.github.com/repos/test/test/issues/1/labels",
            comments_url="https://api.github.com/repos/test/test/issues/1/comments",
            events_url="https://api.github.com/repos/test/test/issues/1/events",
            html_url="https://github.com/test/test/issues/1",
            number=1,
            title="Ready issue 1",
            user={"login": "testuser"},
            state="open",
            locked=False,
            assignee=None,
            assignees=[],
            milestone=None,
            comments=0,
            created_at="2024-01-01T00:00:00Z",
            updated_at="2024-01-01T00:00:00Z",
            closed_at=None,
            author_association="CONTRIBUTOR",
            active_lock_reason=None,
            body="Ready body",
            labels=[
                GitHubLabel(
                    id=1,
                    node_id="label_1",
                    url="https://api.github.com/repos/test/test/labels/ready",
                    name="agent:ready",
                    color="000000",
                    default=False,
                    description=None,
                )
            ],
        )
    ]

    mock_client.list_issues.return_value = mock_response

    issues = get_queued_issues(mock_client, "test/test", labels_config)

    assert len(issues) == 1
    assert issues[0].has_label("agent:ready")


def test_get_queued_issues_none(mock_client: GitHubClient, labels_config: dict) -> None:
    """Test getting no queued issues."""
    mock_client.list_issues.return_value = []

    issues = get_queued_issues(mock_client, "test/test", labels_config)

    assert len(issues) == 0


def test_get_queued_issues_excludes_claimed(
    mock_client: GitHubClient,
    labels_config: dict,
) -> None:
    """Test that claimed issues are excluded."""
    ready_issue = GitHubIssue(
        id=1,
        node_id="issue_1",
        url="https://api.github.com/repos/test/test/issues/1",
        repository_url="https://api.github.com/repos/test/test",
        labels_url="https://api.github.com/repos/test/test/issues/1/labels",
        comments_url="https://api.github.com/repos/test/test/issues/1/comments",
        events_url="https://api.github.com/repos/test/test/issues/1/events",
        html_url="https://github.com/test/test/issues/1",
        number=1,
        title="Ready issue",
        user={"login": "testuser"},
        state="open",
        locked=False,
        assignee=None,
        assignees=[],
        milestone=None,
        comments=0,
        created_at="2024-01-01T00:00:00Z",
        updated_at="2024-01-01T00:00:00Z",
        closed_at=None,
        author_association="CONTRIBUTOR",
        active_lock_reason=None,
        body="Ready body",
        labels=[
            GitHubLabel(
                id=1,
                node_id="label_1",
                url="https://api.github.com/repos/test/test/labels/ready",
                name="agent:ready",
                color="000000",
                default=False,
                description=None,
            )
        ],
    )

    in_progress_issue = GitHubIssue(
        id=2,
        node_id="issue_2",
        url="https://api.github.com/repos/test/test/issues/2",
        repository_url="https://api.github.com/repos/test/test",
        labels_url="https://api.github.com/repos/test/test/issues/2/labels",
        comments_url="https://api.github.com/repos/test/test/issues/2/comments",
        events_url="https://api.github.com/repos/test/test/issues/2/events",
        html_url="https://github.com/test/test/issues/2",
        number=2,
        title="In progress issue",
        user={"login": "testuser"},
        state="open",
        locked=False,
        assignee=None,
        assignees=[],
        milestone=None,
        comments=0,
        created_at="2024-01-01T00:00:00Z",
        updated_at="2024-01-01T00:00:00Z",
        closed_at=None,
        author_association="CONTRIBUTOR",
        active_lock_reason=None,
        body="In progress body",
        labels=[
            GitHubLabel(
                id=1,
                node_id="label_1",
                url="https://api.github.com/repos/test/test/labels/in-progress",
                name="agent:in-progress",
                color="000000",
                default=False,
                description=None,
            )
        ],
    )

    mock_client.list_issues.return_value = [ready_issue, in_progress_issue]

    issues = get_queued_issues(mock_client, "test/test", labels_config)

    assert len(issues) == 1
    assert issues[0].number == 1


def test_claim_issue_error(mock_client: GitHubClient, sample_issue: GitHubIssue, labels_config: dict) -> None:
    """Test that errors are caught and reported."""
    mock_client.remove_labels.side_effect = Exception("API error")

    result = claim_issue(mock_client, "test/test", sample_issue, labels_config)

    assert result.success is False
    assert result.error is not None
