#!/usr/bin/env bash
# claude-code-runner/run.sh
# Clones a GitHub repo, runs Claude Code to scaffold it, opens a draft PR.
#
# Usage:
#   ./run.sh <project_id> <github_repo_url>
#
# Prerequisites:
#   - gh CLI authenticated (gh auth login)
#   - claude CLI installed and authenticated
#   - python3 on PATH (used for JSON parsing and by the Claude Code guard hook)
#   - Gate 2 approved: {storage}/{project_id}/architecture/architecture-approved.json
#
# Optional environment:
#   LOCAL_STORAGE_PATH   ADE storage root (default /tmp/ade-data)
#   ADE_STACK            stack kit under 03-claude-md/project-kit/stacks (default python-fastapi)
#   ADE_MAX_BUDGET_USD   spend cap for the Claude Code session (default 20)
#   ADE_TIMEOUT_SECONDS  wall-clock limit for the session (default 3600)
#
# Example:
#   ./run.sh 2026-03-03-abc123 https://github.com/<your-org>/acme-driver-portal
#
# Safety model: Claude Code runs with --permission-mode dontAsk, so it may only
# use tools on the kit's allow-list; deny rules and the guard hook block .env
# files, cloud CLIs, pushes and network calls. It never gets
# --dangerously-skip-permissions. This script, not Claude, commits and pushes.

set -euo pipefail

PROJECT_ID="${1:?Usage: $0 <project_id> <github_repo_url>}"
GITHUB_REPO_URL="${2:?Usage: $0 <project_id> <github_repo_url>}"

if [[ ! "${PROJECT_ID}" =~ ^[A-Za-z0-9][A-Za-z0-9-]{0,63}$ ]]; then
    echo "Error: project_id must be letters, digits and hyphens only: ${PROJECT_ID}" >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KIT_DIR="$(cd "${SCRIPT_DIR}/../../03-claude-md/project-kit" && pwd)"
STACK="${ADE_STACK:-python-fastapi}"
STACK_DIR="${KIT_DIR}/stacks/${STACK}"
MAX_BUDGET_USD="${ADE_MAX_BUDGET_USD:-20}"
TIMEOUT_SECONDS="${ADE_TIMEOUT_SECONDS:-3600}"

STORAGE_PATH="${LOCAL_STORAGE_PATH:-/tmp/ade-data}"
PROJECT_DIR="${STORAGE_PATH}/${PROJECT_ID}"
# ade/* marks generated branches; the project CI refuses protected-path changes on them.
BRANCH="ade/initial-scaffold"
WORK_DIR="/tmp/ade-scaffold-${PROJECT_ID}"
RUN_LOG="${PROJECT_DIR}/claude-code-run.json"

echo "============================================================"
echo "Exotica ADE — Claude Code Runner"
echo "project_id: ${PROJECT_ID}"
echo "repo:       ${GITHUB_REPO_URL}"
echo "stack:      ${STACK}  (budget \$${MAX_BUDGET_USD}, timeout ${TIMEOUT_SECONDS}s)"
echo "============================================================"

# Step 1: Preconditions — Gate 2 approved, kit present
APPROVAL_FILE="${PROJECT_DIR}/architecture/architecture-approved.json"
if [[ ! -f "${APPROVAL_FILE}" ]]; then
    echo "Error: architecture is not approved (missing ${APPROVAL_FILE})." >&2
    echo "Approve Gate 2 before running the scaffold." >&2
    exit 1
fi
# The brief must be byte-for-byte what was approved at Gate 2 (see
# architecture-agent: artifact_sha256 in the approval record).
APPROVED_BRIEF="${PROJECT_DIR}/architecture/CLAUDE.md"
if ! python3 - "${APPROVAL_FILE}" "${APPROVED_BRIEF}" <<'PY'
import hashlib, json, sys
record = json.load(open(sys.argv[1], encoding="utf-8"))
expected = (record.get("artifact_sha256") or {}).get("CLAUDE.md")
if not expected:
    sys.exit("Gate 2 approval has no CLAUDE.md hash (approved before hash binding). Approve again.")
actual = hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest()
if actual != expected:
    sys.exit("CLAUDE.md changed after Gate 2 approval. Review and approve the current version.")
print(f"CLAUDE.md matches the Gate 2 approval by {record.get('approved_by')} ({expected[:12]}...)")
PY
then
    echo "Error: refusing to build from an unapproved brief." >&2
    exit 1
fi
if [[ ! -f "${STACK_DIR}/settings.json" ]]; then
    echo "Error: no Claude Code kit for stack '${STACK}' at ${STACK_DIR}" >&2
    exit 1
fi

INFRA_SPEC="${PROJECT_DIR}/architecture/infra-spec.json"
PROJECT_NAME="unknown"
if [[ -f "${INFRA_SPEC}" ]]; then
    PROJECT_NAME=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("project_name","unknown"))' "${INFRA_SPEC}" 2>/dev/null || echo "unknown")
fi
echo "Project name: ${PROJECT_NAME}"

# Step 2: Clean up any previous work dir
rm -rf "${WORK_DIR}"

# Step 3: Clone repo and create the scaffold branch
echo ""
echo "Cloning ${GITHUB_REPO_URL}..."
git clone "${GITHUB_REPO_URL}" "${WORK_DIR}"
cd "${WORK_DIR}"
git checkout -b "${BRANCH}"

# Step 4: Install the brief and the Claude Code kit
# Always the approved brief, even if the repo already has a CLAUDE.md (a
# changed brief then shows in the PR diff, which CODEOWNERS covers).
cp "${APPROVED_BRIEF}" CLAUDE.md
mkdir -p .claude
cp -R "${KIT_DIR}/base/.claude/." .claude/
if [[ -d "${STACK_DIR}/.claude" ]]; then
    cp -R "${STACK_DIR}/.claude/." .claude/
fi

# Snapshot what Claude must not change, to compare after the run
BASELINE_DIR="${WORK_DIR}.baseline"
rm -rf "${BASELINE_DIR}"
mkdir -p "${BASELINE_DIR}"
cp -R .claude "${BASELINE_DIR}/.claude"
cp CLAUDE.md "${BASELINE_DIR}/CLAUDE.md"

# Step 5: Run Claude Code (non-interactive, allow-listed tools only)
TIMEOUT_CMD=()
if command -v timeout >/dev/null 2>&1; then
    TIMEOUT_CMD=(timeout "${TIMEOUT_SECONDS}")
fi

read -r -d '' SCAFFOLD_PROMPT <<EOF || true
You are building a production system, not a prototype.

Read CLAUDE.md in this repository and implement the project as specified:
- every file in the FOLDER STRUCTURE section
- every endpoint in the API CONTRACT section, and no others
- every model, with an Alembic migration, from the DATABASE SCHEMA section
- every rule in the BUSINESS LOGIC RULES section
- pytest tests for every endpoint and model method; run pytest before finishing
- docker-compose.yml, .env.example (names only, no values) and README.md

Nobody can answer questions during this run. Use the open-questions skill:
technical choices go in DECISIONS.md; business, data, security or money rules
that the spec leaves open go in OPEN_QUESTIONS.md, with the most restrictive
safe behaviour built meanwhile. Don't invent business rules.

Don't create or read .env files, change .github/workflows or .claude, push,
or call cloud or network tools. Those are blocked; the runner handles git.

ADE project_id: ${PROJECT_ID}
EOF

echo ""
echo "Running Claude Code..."
mkdir -p "${PROJECT_DIR}"
CLAUDE_EXIT=0
${TIMEOUT_CMD[@]+"${TIMEOUT_CMD[@]}"} claude -p "${SCAFFOLD_PROMPT}" \
    --permission-mode dontAsk \
    --settings "${STACK_DIR}/settings.json" \
    --max-budget-usd "${MAX_BUDGET_USD}" \
    --output-format json > "${RUN_LOG}" || CLAUDE_EXIT=$?

RUN_SUMMARY=$(python3 - "${RUN_LOG}" <<'PY' || echo "run log unreadable"
import json, sys
try:
    run = json.load(open(sys.argv[1]))
except (OSError, json.JSONDecodeError):
    print("run log unreadable")
    sys.exit(0)
cost = run.get("total_cost_usd")
cost_text = f"${cost:.2f}" if isinstance(cost, (int, float)) else "unknown"
print(f"result={run.get('subtype', 'unknown')} error={run.get('is_error')} turns={run.get('num_turns')} cost={cost_text}")
PY
)
echo "Claude Code: exit=${CLAUDE_EXIT} ${RUN_SUMMARY}"
echo "Run log: ${RUN_LOG}"

if [[ "${CLAUDE_EXIT}" -ne 0 ]] || [[ "${RUN_SUMMARY}" == *"error=True"* ]]; then
    echo "Error: Claude Code did not finish cleanly. Nothing committed; work dir kept at ${WORK_DIR}" >&2
    exit 1
fi

# Step 6: Refuse to commit real env files
LEAKED_ENV=$(git ls-files --others --modified --exclude-standard \
    | grep -E '(^|/)\.env($|\.)' | grep -v '\.example$' || true)
if [[ -n "${LEAKED_ENV}" ]]; then
    echo "Error: refusing to commit env files:" >&2
    echo "${LEAKED_ENV}" >&2
    echo "Work dir kept at ${WORK_DIR}" >&2
    exit 1
fi

# Step 6b: Refuse changes to protected paths. Claude's tools can't stop this
# check because it runs after Claude exits. Platform files come from ADE's
# generator, never from the agent.
PROTECTED_CHANGES=$(git status --porcelain --untracked-files=all \
    | sed -E 's/^.{3}//; s/.* -> //' \
    | grep -E '^(\.github/|infra/|deploy\.yaml$)' || true)
if ! diff -rq "${BASELINE_DIR}/.claude" .claude >/dev/null; then
    PROTECTED_CHANGES="${PROTECTED_CHANGES}"$'\n'".claude/ (differs from the kit)"
fi
if ! cmp -s "${BASELINE_DIR}/CLAUDE.md" CLAUDE.md; then
    PROTECTED_CHANGES="${PROTECTED_CHANGES}"$'\n'"CLAUDE.md (differs from the approved brief)"
fi
if [[ -n "${PROTECTED_CHANGES//[$'\n']/}" ]]; then
    echo "Error: Claude changed protected paths; nothing committed:" >&2
    echo "${PROTECTED_CHANGES}" >&2
    echo "Work dir kept at ${WORK_DIR}" >&2
    exit 1
fi

# Step 7: Commit and push (done by this script, never by Claude)
echo ""
echo "Committing scaffold..."
git add -A
git commit -m "feat: initial scaffold via Exotica ADE

ADE project_id: ${PROJECT_ID}
Generated by: claude-code-runner (${RUN_SUMMARY})
See DECISIONS.md and OPEN_QUESTIONS.md."

echo "Pushing branch..."
git push origin "${BRANCH}"

# Step 8: Open a draft PR (Gate 3)
OPEN_QUESTION_COUNT=0
if [[ -f OPEN_QUESTIONS.md ]]; then
    OPEN_QUESTION_COUNT=$(grep -c '^## Q-' OPEN_QUESTIONS.md || true)
fi

echo ""
echo "Opening draft PR..."
PR_URL=$(gh pr create \
    --draft \
    --title "feat: initial scaffold — ${PROJECT_NAME}" \
    --body "## ADE Auto-Scaffold

**project_id:** \`${PROJECT_ID}\`
**Claude Code run:** ${RUN_SUMMARY}
**Open questions:** ${OPEN_QUESTION_COUNT} (see OPEN_QUESTIONS.md)

### Gate 3 Review Checklist
- [ ] Every open question answered by the client or Exotica lead, and code updated
- [ ] API endpoints match the contract in CLAUDE.md
- [ ] Database schema and migrations are correct
- [ ] \`docker compose up\` starts locally
- [ ] \`pytest\` passes
- [ ] DECISIONS.md reviewed
- [ ] Mark ready for review, approve and merge

---
*Generated by the Exotica ADE Claude Code Runner*" \
    --base main \
    2>&1)

echo ""
echo "============================================================"
echo "Draft PR created: ${PR_URL}"
echo "Gate 3: resolve open questions, review, approve and merge"
echo "============================================================"

echo "${PR_URL}" > "${PROJECT_DIR}/pr-url.txt"
echo "PR URL saved to: ${PROJECT_DIR}/pr-url.txt"

# Clean up work dir
cd /
rm -rf "${WORK_DIR}"
