#!/usr/bin/env python3
"""
Alauda GitLab MCP Server - Model Context Protocol server for GitLab integration.

This MCP server provides tools to interact with GitLab:
- Project management
- Merge Request operations
- Issue tracking
- Code search and file operations
- Pipeline management
- Branch operations
"""

import os
import sys
import json
from typing import Any, Optional
from urllib.parse import quote

# Clear proxy settings at startup to avoid connection issues
for key in list(os.environ.keys()):
    if 'proxy' in key.lower():
        del os.environ[key]

from fastmcp import FastMCP
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

__version__ = "0.1.0"

# GitLab configuration from environment
GITLAB_URL = os.environ.get("GITLAB_URL", "")
GITLAB_TOKEN = os.environ.get("GITLAB_TOKEN", "")

# Create MCP server
mcp = FastMCP("alauda-gitlab-mcp")


def get_session() -> requests.Session:
    """Create a requests session with proxy disabled."""
    session = requests.Session()
    session.trust_env = False  # Don't read environment proxy settings
    session.proxies = {}  # Clear any proxies
    session.headers.update({
        "Private-Token": GITLAB_TOKEN,
        "Content-Type": "application/json",
    })

    # Configure retry strategy
    retry = Retry(total=3, backoff_factor=0.5)
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    return session


def format_project(project: dict) -> dict:
    """Format a GitLab project for display."""
    return {
        "id": project.get("id", ""),
        "name": project.get("name", ""),
        "path": project.get("path", ""),
        "path_with_namespace": project.get("path_with_namespace", ""),
        "description": project.get("description", ""),
        "web_url": project.get("web_url", ""),
        "ssh_url_to_repo": project.get("ssh_url_to_repo", ""),
        "http_url_to_repo": project.get("http_url_to_repo", ""),
        "default_branch": project.get("default_branch", ""),
        "visibility": project.get("visibility", ""),
    }


def format_mr(mr: dict) -> dict:
    """Format a GitLab merge request for display."""
    return {
        "id": mr.get("id", ""),
        "iid": mr.get("iid", ""),
        "title": mr.get("title", ""),
        "description": mr.get("description", ""),
        "state": mr.get("state", ""),
        "source_branch": mr.get("source_branch", ""),
        "target_branch": mr.get("target_branch", ""),
        "author": mr.get("author", {}).get("username", ""),
        "web_url": mr.get("web_url", ""),
        "merge_status": mr.get("merge_status", ""),
        "draft": mr.get("draft", False),
    }


def format_issue(issue: dict) -> dict:
    """Format a GitLab issue for display."""
    return {
        "id": issue.get("id", ""),
        "iid": issue.get("iid", ""),
        "title": issue.get("title", ""),
        "description": issue.get("description", ""),
        "state": issue.get("state", ""),
        "author": issue.get("author", {}).get("username", ""),
        "assignees": [a.get("username", "") for a in issue.get("assignees", [])],
        "web_url": issue.get("web_url", ""),
        "labels": issue.get("labels", []),
    }


def format_pipeline(pipeline: dict) -> dict:
    """Format a GitLab pipeline for display."""
    return {
        "id": pipeline.get("id", ""),
        "iid": pipeline.get("iid", ""),
        "status": pipeline.get("status", ""),
        "ref": pipeline.get("ref", ""),
        "sha": pipeline.get("sha", "")[:8] if pipeline.get("sha") else "",
        "source": pipeline.get("source", ""),
        "web_url": pipeline.get("web_url", ""),
        "created_at": pipeline.get("created_at", ""),
    }


# ==================== Project Tools ====================

@mcp.tool()
def list_projects(search: str = None, owned: bool = False, limit: int = 20) -> str:
    """List GitLab projects.

    Args:
        search: Search query to filter projects
        owned: Only return projects owned by current user
        limit: Maximum number of projects to return (default: 20)

    Returns:
        JSON string containing list of projects
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    url = f"{GITLAB_URL}/api/v4/projects"

    params = {"per_page": limit, "order_by": "last_activity_at"}
    if search:
        params["search"] = search
    if owned:
        params["owned"] = "true"

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = [format_project(p) for p in data]
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to list projects: {str(e)}"})


@mcp.tool()
def get_project(project_id: str) -> str:
    """Get detailed information about a specific project.

    Args:
        project_id: Project ID or path (e.g., '123' or 'group/project')

    Returns:
        JSON string containing project details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    # URL encode the project path
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps(format_project(data), ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get project: {str(e)}"})


# ==================== Merge Request Tools ====================

@mcp.tool()
def list_mrs(project_id: str, state: str = "opened", limit: int = 20) -> str:
    """List merge requests for a project.

    Args:
        project_id: Project ID or path
        state: MR state filter (opened, closed, merged, all)
        limit: Maximum number of MRs to return

    Returns:
        JSON string containing list of merge requests
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/merge_requests"

    params = {"state": state, "per_page": limit, "order_by": "updated_at"}

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = [format_mr(mr) for mr in data]
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to list merge requests: {str(e)}"})


@mcp.tool()
def get_mr(project_id: str, mr_iid: int) -> str:
    """Get detailed information about a specific merge request.

    Args:
        project_id: Project ID or path
        mr_iid: Merge request IID (internal ID)

    Returns:
        JSON string containing MR details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/merge_requests/{mr_iid}"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps(format_mr(data), ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get merge request: {str(e)}"})


@mcp.tool()
def create_mr(
    project_id: str,
    source_branch: str,
    target_branch: str,
    title: str,
    description: str = "",
    draft: bool = False,
    assignee_ids: list = None
) -> str:
    """Create a new merge request.

    Args:
        project_id: Project ID or path
        source_branch: Source branch name
        target_branch: Target branch name
        title: MR title
        description: MR description (optional)
        draft: Create as draft MR (optional)
        assignee_ids: List of user IDs to assign (optional)

    Returns:
        JSON string containing created MR details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/merge_requests"

    payload = {
        "source_branch": source_branch,
        "target_branch": target_branch,
        "title": title,
        "description": description,
        "draft": draft,
    }
    if assignee_ids:
        payload["assignee_ids"] = assignee_ids

    try:
        response = session.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps(format_mr(data), ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to create merge request: {str(e)}"})


@mcp.tool()
def merge_mr(project_id: str, mr_iid: int, squash: bool = False) -> str:
    """Merge a merge request.

    Args:
        project_id: Project ID or path
        mr_iid: Merge request IID
        squash: Squash commits when merging

    Returns:
        JSON string containing merge result
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/merge_requests/{mr_iid}/merge"

    payload = {"squash": squash}

    try:
        response = session.put(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps({
            "success": True,
            "message": f"MR !{mr_iid} merged successfully",
            "mr": format_mr(data)
        }, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to merge: {str(e)}"})


# ==================== Issue Tools ====================

@mcp.tool()
def list_issues(project_id: str = None, state: str = "opened", limit: int = 20) -> str:
    """List issues (project-specific or global).

    Args:
        project_id: Project ID or path (optional, lists all if not provided)
        state: Issue state filter (opened, closed, all)
        limit: Maximum number of issues to return

    Returns:
        JSON string containing list of issues
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()

    if project_id:
        encoded_id = quote(project_id, safe='')
        url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/issues"
    else:
        url = f"{GITLAB_URL}/api/v4/issues"

    params = {"state": state, "per_page": limit, "order_by": "updated_at"}

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = [format_issue(issue) for issue in data]
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to list issues: {str(e)}"})


@mcp.tool()
def get_issue(project_id: str, issue_iid: int) -> str:
    """Get detailed information about a specific issue.

    Args:
        project_id: Project ID or path
        issue_iid: Issue IID (internal ID)

    Returns:
        JSON string containing issue details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/issues/{issue_iid}"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps(format_issue(data), ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get issue: {str(e)}"})


@mcp.tool()
def create_issue(
    project_id: str,
    title: str,
    description: str = "",
    labels: list = None,
    assignee_ids: list = None
) -> str:
    """Create a new issue.

    Args:
        project_id: Project ID or path
        title: Issue title
        description: Issue description (optional)
        labels: List of label names (optional)
        assignee_ids: List of user IDs to assign (optional)

    Returns:
        JSON string containing created issue details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/issues"

    payload = {
        "title": title,
        "description": description,
    }
    if labels:
        payload["labels"] = ",".join(labels)
    if assignee_ids:
        payload["assignee_ids"] = assignee_ids

    try:
        response = session.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps(format_issue(data), ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to create issue: {str(e)}"})


# ==================== Code & File Tools ====================

@mcp.tool()
def search_code(project_id: str, query: str, ref: str = None) -> str:
    """Search code in a project.

    Args:
        project_id: Project ID or path
        query: Search query string
        ref: Branch or commit to search in (optional)

    Returns:
        JSON string containing search results
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/search"

    params = {"scope": "blobs", "search": query}
    if ref:
        params["ref"] = ref

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = []
        for item in data[:20]:  # Limit results
            results.append({
                "path": item.get("path", ""),
                "filename": item.get("filename", ""),
                "data": item.get("data", "")[:500] if item.get("data") else "",
                "ref": item.get("ref", ""),
                "startline": item.get("startline", 0),
            })
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to search code: {str(e)}"})


@mcp.tool()
def get_file(project_id: str, file_path: str, ref: str = "main") -> str:
    """Get file content from a project.

    Args:
        project_id: Project ID or path
        file_path: Path to the file
        ref: Branch, tag, or commit (default: main)

    Returns:
        JSON string containing file content
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    encoded_path = quote(file_path, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/repository/files/{encoded_path}"

    params = {"ref": ref}

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        import base64
        content = ""
        if data.get("content") and data.get("encoding") == "base64":
            try:
                content = base64.b64decode(data["content"]).decode("utf-8")
            except:
                content = "[Binary or non-UTF-8 file]"

        return json.dumps({
            "file_path": data.get("file_path", ""),
            "file_name": data.get("file_name", ""),
            "size": data.get("size", 0),
            "content": content[:10000],  # Limit content size
            "ref": ref,
        }, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get file: {str(e)}"})


# ==================== Pipeline Tools ====================

@mcp.tool()
def list_pipelines(project_id: str, ref: str = None, status: str = None, limit: int = 20) -> str:
    """List pipelines for a project.

    Args:
        project_id: Project ID or path
        ref: Filter by branch or tag
        status: Filter by status (running, success, failed, etc.)
        limit: Maximum number of pipelines to return

    Returns:
        JSON string containing list of pipelines
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/pipelines"

    params = {"per_page": limit, "order_by": "updated_at"}
    if ref:
        params["ref"] = ref
    if status:
        params["status"] = status

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = [format_pipeline(p) for p in data]
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to list pipelines: {str(e)}"})


@mcp.tool()
def get_pipeline(project_id: str, pipeline_id: int) -> str:
    """Get detailed information about a specific pipeline.

    Args:
        project_id: Project ID or path
        pipeline_id: Pipeline ID

    Returns:
        JSON string containing pipeline details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/pipelines/{pipeline_id}"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps(format_pipeline(data), ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get pipeline: {str(e)}"})


@mcp.tool()
def trigger_pipeline(project_id: str, ref: str, variables: dict = None) -> str:
    """Trigger a new pipeline.

    Args:
        project_id: Project ID or path
        ref: Branch or tag to run pipeline on
        variables: Optional variables to pass to pipeline

    Returns:
        JSON string containing created pipeline details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/pipeline"

    payload = {"ref": ref}
    if variables:
        payload["variables"] = [{"key": k, "value": v} for k, v in variables.items()]

    try:
        response = session.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return json.dumps({
            "success": True,
            "message": f"Pipeline triggered on {ref}",
            "pipeline": format_pipeline(data)
        }, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to trigger pipeline: {str(e)}"})


# ==================== Branch Tools ====================

@mcp.tool()
def list_branches(project_id: str, search: str = None, limit: int = 50) -> str:
    """List repository branches.

    Args:
        project_id: Project ID or path
        search: Search query to filter branches
        limit: Maximum number of branches to return

    Returns:
        JSON string containing list of branches
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/repository/branches"

    params = {"per_page": limit}
    if search:
        params["search"] = search

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = []
        for branch in data:
            results.append({
                "name": branch.get("name", ""),
                "merged": branch.get("merged", False),
                "protected": branch.get("protected", False),
                "default": branch.get("default", False),
                "commit": {
                    "id": branch.get("commit", {}).get("id", "")[:8],
                    "message": branch.get("commit", {}).get("message", "")[:100],
                    "author": branch.get("commit", {}).get("author_name", ""),
                } if branch.get("commit") else None,
            })
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to list branches: {str(e)}"})


@mcp.tool()
def get_branch(project_id: str, branch: str) -> str:
    """Get detailed information about a specific branch.

    Args:
        project_id: Project ID or path
        branch: Branch name

    Returns:
        JSON string containing branch details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    encoded_branch = quote(branch, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/repository/branches/{encoded_branch}"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()

        result = {
            "name": data.get("name", ""),
            "merged": data.get("merged", False),
            "protected": data.get("protected", False),
            "default": data.get("default", False),
            "commit": {
                "id": data.get("commit", {}).get("id", ""),
                "message": data.get("commit", {}).get("message", ""),
                "author": data.get("commit", {}).get("author_name", ""),
                "authored_date": data.get("commit", {}).get("authored_date", ""),
            } if data.get("commit") else None,
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get branch: {str(e)}"})


# ==================== Commit Tools ====================

@mcp.tool()
def list_commits(project_id: str, ref: str = None, limit: int = 20) -> str:
    """List repository commits.

    Args:
        project_id: Project ID or path
        ref: Branch or commit to start from
        limit: Maximum number of commits to return

    Returns:
        JSON string containing list of commits
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/repository/commits"

    params = {"per_page": limit}
    if ref:
        params["ref_name"] = ref

    try:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = []
        for commit in data:
            results.append({
                "id": commit.get("id", "")[:8],
                "short_id": commit.get("short_id", ""),
                "title": commit.get("title", ""),
                "message": commit.get("message", "")[:200],
                "author_name": commit.get("author_name", ""),
                "authored_date": commit.get("authored_date", ""),
                "web_url": commit.get("web_url", ""),
            })
        return json.dumps(results, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to list commits: {str(e)}"})


@mcp.tool()
def get_commit(project_id: str, sha: str) -> str:
    """Get detailed information about a specific commit.

    Args:
        project_id: Project ID or path
        sha: Commit SHA

    Returns:
        JSON string containing commit details
    """
    if not GITLAB_URL:
        return json.dumps({"error": "GITLAB_URL environment variable is not set"})

    session = get_session()
    encoded_id = quote(project_id, safe='')
    url = f"{GITLAB_URL}/api/v4/projects/{encoded_id}/repository/commits/{sha}"

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()

        result = {
            "id": data.get("id", ""),
            "short_id": data.get("short_id", ""),
            "title": data.get("title", ""),
            "message": data.get("message", ""),
            "author_name": data.get("author_name", ""),
            "author_email": data.get("author_email", ""),
            "authored_date": data.get("authored_date", ""),
            "committer_name": data.get("committer_name", ""),
            "committed_date": data.get("committed_date", ""),
            "web_url": data.get("web_url", ""),
            "stats": data.get("stats", {}),
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Failed to get commit: {str(e)}"})


def main():
    """Entry point for the MCP server."""
    # Validate configuration
    if not all([GITLAB_URL, GITLAB_TOKEN]):
        print(
            "Warning: GITLAB_URL and GITLAB_TOKEN should be set",
            file=sys.stderr,
        )

    # Test connection
    try:
        session = get_session()
        response = session.get(f"{GITLAB_URL}/api/v4/user", timeout=10)
        response.raise_for_status()
        user = response.json()
        print(
            f"Connected to GitLab as: {user.get('username', 'Unknown')}",
            file=sys.stderr,
        )
    except Exception as e:
        print(f"Warning: Could not verify GitLab connection: {e}", file=sys.stderr)

    mcp.run()


if __name__ == "__main__":
    main()
