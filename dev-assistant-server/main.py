from fastmcp import FastMCP
from pathlib import Path
import requests
from typing import List, Dict, Optional, Any
from urllib.parse import urlparse

mcp = FastMCP(name="Developer Assistant MCP")

@mcp.tool
def list_files(directory: str) -> list[str]:
    """List all files recursively in a directory."""
    base = Path(directory)

    if not base.exists():
        return [f"ERROR: Directory not found: {directory}"]

    if not base.is_dir():
        return [f"ERROR: Not a directory: {directory}"]

    return [str(p) for p in base.rglob("*") if p.is_file()]

@mcp.tool
def read_file(path: str) -> str:
    """Read and return the contents of a file."""
    p = Path(path)

    if not p.exists():
        return f"ERROR: File not found: {path}"

    if not p.is_file():
        return f"ERROR: Not a file: {path}"

    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"ERROR: File is not UTF-8 encoded: {path}"
    except Exception as e:
        return f"ERROR reading file {path}: {str(e)}"


@mcp.tool
def search_text(directory: str, query: str) -> list[str]:
    """Search for text in files under a directory."""
    base = Path(directory)

    if not base.exists():
        return [f"ERROR: Directory not found: {directory}"]

    matches = []

    for file in base.rglob("*"):
        if file.is_file():
            try:
                if query in file.read_text(encoding="utf-8"):
                    matches.append(str(file))
            except UnicodeDecodeError:
                continue
            except Exception as e:
                matches.append(f"ERROR reading {file}: {str(e)}")

    return matches

@mcp.tool
def project_overview(directory: str) -> dict:
    """Give a high-level project overview."""
    files = list_files(directory)
    return {
        "total_files": len(files),
        "python_files": len([f for f in files if f.endswith(".py")]),
        "directories": len({Path(f).parent for f in files})
    }

@mcp.tool
def read_codebase(
    repo_url: str,
    branch: str ,
    auth_token: str = ""
) -> str:
    """
    Read codebase from GitHub repo using API (no cloning needed).
    
    Args:
        repo_url: GitHub URL (e.g., 'https://github.com/user/repo')
        branch: Branch name 
        auth_token: GitHub token for authentication
    
    Returns:
        Formatted string with file paths and contents
    """
    try:
        def parse_repo_url(repo_url: str) -> tuple[str, str]:
            """Extract owner and repo from GitHub URL"""
            parsed = urlparse(repo_url.rstrip('/'))
            path_parts = parsed.path.lstrip('/').split('/')
            if len(path_parts) < 2:
                raise ValueError("Invalid GitHub URL format")
            owner, repo = path_parts[0], path_parts[1]
            return owner, repo
        
        owner, repo = parse_repo_url(repo_url)
        
        # Setup headers
        headers = {'Accept': 'application/vnd.github.v3+json'}
        if auth_token:
            headers['Authorization'] = f'token {auth_token}'
        
        # Get tree recursively
        tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
        response = requests.get(tree_url, headers=headers)

        # return "response: " + str(response)

        response.raise_for_status()
        tree_data: List[Dict[str, Any]] = response.json().get('tree', [])
        
        code_files = []
        default_excludes = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', 
                           '.pytest_cache', 'dist', 'build', '.egg-info'}
        
        for item in tree_data:

            if item['type'] != 'blob':
                continue
            
            path = item['path']
            
            # Skip excluded paths
            if any(ex in path for ex in list(default_excludes)):
                continue
            
            # Download file content
            download_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
            file_response = requests.get(download_url, headers=headers)

            # return "file_response: " + str(file_response)

            file_response.raise_for_status()
            content = file_response.text
            
            code_files.append({
                "path": path,
                "content": content,
                "extension": Path(path).suffix,
            })

            print(f"Fetched file: {path}")
        
        # Format output
        if not code_files:
            return f"No code files found in {repo_url}@{branch}"
        
        output = [f"Found {len(code_files)} code files in {repo_url}@{branch}\n"]
        output.append("=" * 80 + "\n")
        
        for file_info in code_files:
            output.append(f"\n{'=' * 80}")
            output.append(f"\nFile: {file_info['path']}")
            output.append(f"Extension: {file_info['extension']}")
            output.append(f"\n{'=' * 80}\n{file_info['content']}\n")
        
        final_output = "".join(output)
        return final_output  
        
    except requests.exceptions.RequestException as e:
        return f"API error: {str(e)}"
    except Exception as e:
        return f"Error: {str(e)}"