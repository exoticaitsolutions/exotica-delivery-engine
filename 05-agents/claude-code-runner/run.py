"""
claude-code-runner/run.py
Python wrapper for run.sh. Reads infra-spec.json to get project metadata,
then invokes run.sh with the correct arguments.

Usage:
    python run.py <project_id> [<github_repo_url>]

If github_repo_url is not provided, the script will prompt for it.
The URL can also be stored in {LOCAL_STORAGE_PATH}/{project_id}/github-repo-url.txt
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("Usage: python run.py <project_id> [<github_repo_url>]")
        sys.exit(1)

    project_id = sys.argv[1]
    storage_path = os.environ.get("LOCAL_STORAGE_PATH", "/tmp/ade-data")
    project_dir = Path(storage_path) / project_id

    if not project_dir.exists():
        print(f"Error: project directory not found: {project_dir}")
        print("Ensure the project has been processed by meeting-processor and requirements-agent.")
        sys.exit(1)

    # Get github_repo_url: CLI arg > saved file > prompt
    github_repo_url = None

    if len(sys.argv) >= 3:
        github_repo_url = sys.argv[2]
    else:
        url_file = project_dir / "github-repo-url.txt"
        if url_file.exists():
            github_repo_url = url_file.read_text().strip()
            print(f"Using saved repo URL: {github_repo_url}")
        else:
            github_repo_url = input("GitHub repo URL (e.g. https://github.com/org/repo): ").strip()
            if not github_repo_url:
                print("Error: GitHub repo URL is required.")
                sys.exit(1)

    # Read infra-spec for context (optional — run.sh handles missing case)
    infra_spec_path = project_dir / "architecture" / "infra-spec.json"
    if infra_spec_path.exists():
        with open(infra_spec_path) as f:
            infra_spec = json.load(f)
        print(f"Project: {infra_spec.get('project_name', 'unknown')}")
        print(f"Compute: {infra_spec.get('compute', {}).get('model', 'unknown')}")
        print(f"Workflow: {infra_spec.get('github_workflow', 'unknown')}")
    else:
        print(f"Warning: infra-spec.json not found — architecture agent may not have run yet")

    # Invoke run.sh
    script_dir = Path(__file__).parent
    run_sh = script_dir / "run.sh"

    if not run_sh.exists():
        print(f"Error: run.sh not found at {run_sh}")
        sys.exit(1)

    env = {**os.environ, "LOCAL_STORAGE_PATH": storage_path}

    result = subprocess.run(
        ["bash", str(run_sh), project_id, github_repo_url],
        env=env,
    )

    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
