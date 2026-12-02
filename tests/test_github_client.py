"""Tests for the GitHub client."""

from unittest.mock import Mock, patch

import pytest

from factory.github.client import GitHubClient


def test_list_issues() -> None:
    """Test listing issues."""
    with patch.dict("os.environ", {"GITHUB_TOKEN": "test_token"}):
        with patch("requests.request") as mock_request:
            mock_response = Mock()
            mock_response.json.return_value = []
            mock_response.raise_for_status.return_value = None
            mock_request.return_value = mock_response

            client = GitHubClient()
            issues = client.list_issues("test/test")

            # Check that _request was called
            assert mock_request.called


def test_get_issue() -> None:
    """Test getting a single issue."""
    with patch.dict("os.environ", {"GITHUB_TOKEN": "test_token"}):
        with patch("requests.request") as mock_request:
            mock_response = Mock()
            mock_response.json.return_value = {
                "number": 1,
                "title": "Test issue",
                "body": "Test body",
                "labels": [],
                "id": 123,
                "node_id": "issue_123",
                "url": "https://api.github.com/repos/test/test/issues/1",
                "repository_url": "https://api.github.com/repos/test/test",
                "labels_url": "https://api.github.com/repos/test/test/issues/1/labels",
                "comments_url": "https://api.github.com/repos/test/test/issues/1/comments",
                "events_url": "https://api.github.com/repos/test/test/issues/1/events",
                "html_url": "https://github.com/test/test/issues/1",
                "user": {"login": "testuser"},
                "state": "open",
                "locked": False,
            }
            mock_response.raise_for_status.return_value = None
            mock_request.return_value = mock_response

            client = GitHubClient()
            issue = client.get_issue("test/test", 1)

            # Check that _request was called
            assert mock_request.called


def test_list_labels() -> None:
    """Test listing labels."""
    with patch.dict("os.environ", {"GITHUB_TOKEN": "test_token"}):
        with patch("requests.request") as mock_request:
            mock_response = Mock()
            mock_response.json.return_value = [
                {
                    "id": 1,
                    "node_id": "label_1",
                    "url": "https://api.github.com/repos/test/test/labels/1",
                    "name": "bug",
                    "color": "d93f0b",
                    "default": True,
                    "description": "Something isn't working",
                }
            ]
            mock_response.raise_for_status.return_value = None
            mock_request.return_value = mock_response

            client = GitHubClient()
            labels = client.list_labels("test/test")

            # Check that _request was called
            assert mock_request.called


def test_error_on_missing_token() -> None:
    """Test that missing token raises error."""
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(RuntimeError, match="GitHub token not found"):
            GitHubClient()


def test_error_on_request_failure() -> None:
    """Test that request errors are raised."""
    with patch.dict("os.environ", {"GITHUB_TOKEN": "test_token"}):
        with patch("requests.request") as mock_request:
            mock_response = Mock()
            mock_response.raise_for_status.side_effect = Exception("404 Not Found")
            mock_request.return_value = mock_response

            client = GitHubClient()

            with pytest.raises(Exception, match="404 Not Found"):
                client.list_issues("test/test")
