"""
End-to-end pipeline test — Week 1 + Week 2 + Documents validation.

Week 1:   MOM upload → clean transcript → PRD extraction → Gate 1 approval.
Week 2:   Architecture generation → Gate 2 approval → Deployment decision.
Documents: SOW generation + approval → HLR generation + approval.

Usage:
  pip install httpx
  python test_e2e.py                          # full pipeline (all weeks + documents)
  python test_e2e.py --week1-only             # stop after Gate 1
  python test_e2e.py --skip-documents         # skip SOW/HLR generation
  python test_e2e.py --project-id <id>        # skip Week 1; run Week 2 on existing project
  python test_e2e.py --project-id <id> --documents-only  # run documents only

Requirements:
  meeting-processor    running on port 8001
  requirements-agent   running on port 8002
  architecture-agent   running on port 8003
  devops-brain         running on port 8004
  documents-agent      running on port 8005
  All sharing LOCAL_STORAGE_PATH=/tmp/ade-data
  Start with: docker compose -f docker-compose.dev.yml up -d  (from repo root)
"""

import argparse
import httpx
import json
import os
import sys
import time

MEETING_PROCESSOR_URL = "http://localhost:8001"
REQUIREMENTS_AGENT_URL = "http://localhost:8002"
ARCHITECTURE_AGENT_URL = "http://localhost:8003"
DEVOPS_BRAIN_URL = "http://localhost:8004"
DOCUMENTS_AGENT_URL = "http://localhost:8005"

# Your personal ADE token (its hash is in ADE_API_TOKENS); approvals are recorded in your name.
ADE_API_TOKEN = os.environ.get("ADE_API_TOKEN", "")
AUTH = {"Authorization": f"Bearer {ADE_API_TOKEN}"}


def approve_current(client: httpx.Client, get_url: str, approve_url: str, notes: str) -> httpx.Response:
    """Approve exactly the version just fetched (the services refuse any other)."""
    current = client.get(get_url)
    current.raise_for_status()
    return client.post(approve_url, json={"content_sha256": current.json()["content_sha256"], "notes": notes})

# Sample MOM text — represents a real discovery call
SAMPLE_MOM = """
MINUTES OF MEETING
Date: March 1, 2026
Project: Client Portal for Acme Logistics
Attendees: Rohitash Sharma (Exotica, CTO), Sarah Chen (Acme, Operations Manager), Jake Mills (Acme, IT Lead)

DISCUSSION:

Sarah: We currently manage all our delivery orders through a shared spreadsheet. It's becoming unmanageable with 50+ drivers. We need a system where drivers can see their assigned orders and update delivery status from their phones.

Jake: We also need an admin panel where our ops team can assign orders to drivers, see real-time status, and pull reports at end of day.

Rohit: What integrations do you have today? Any existing systems we need to connect to?

Sarah: We use QuickBooks for invoicing. When an order is marked "delivered" we'd want that to auto-create an invoice in QuickBooks.

Jake: We also have a GPS tracking system from Verizon. Not sure if we can get data out of it, but would be nice to show driver location on a map.

Rohit: Let's scope the MVP tightly. For the first version: driver mobile app (or just responsive web), order assignment, status updates, and admin dashboard. The QuickBooks integration is important but let's put it in Phase 2. GPS tracking is nice to have but complex -- Phase 2 as well.

Sarah: That works. We have about 50 drivers and 5 admin staff. We do around 200-300 deliveries per day.

Jake: We're on AWS already, so that's good. We'd want everything in ca-central-1 since our data needs to stay in Canada.

DECISIONS MADE:
1. MVP scope: driver web app (mobile-responsive) + admin dashboard + REST API backend
2. QuickBooks integration: Phase 2
3. GPS/Verizon tracking: Phase 2
4. AWS ca-central-1 (Canadian data residency requirement)
5. Authentication: JWT tokens for driver login, separate admin roles

ACTION ITEMS:
- Sarah to provide sample order data (CSV) by March 5
- Jake to share AWS account ID and set up ExoticaDeployRole by March 4
- Rohit to provide first prototype by March 14

REQUIREMENTS IDENTIFIED:
- REST API (FastAPI) for order management
- Driver authentication (JWT)
- Admin authentication (separate role/permissions)
- Order assignment endpoint (admin assigns driver to order)
- Order status update endpoint (driver updates: picked_up, delivered, failed)
- Admin dashboard: view all orders, filter by driver/date/status
- Driver dashboard: see assigned orders for today
- PostgreSQL database for orders, drivers, status history
- Mobile-responsive frontend (Next.js)
- 200-300 orders/day volume
- Data must stay in Canada (ca-central-1)

OPEN QUESTIONS:
- Should failed deliveries require a reason/photo? (ask Sarah)
- Do we need push notifications for drivers when new order assigned? (nice to have?)
- What counts as "delivered" -- GPS confirmation or manual driver tap?
"""


def check_service(url: str, name: str) -> bool:
    """Verify a service is running."""
    try:
        r = httpx.get(f"{url}/health", timeout=5)
        if r.status_code == 200:
            print(f"  OK {name} is healthy")
            return True
        else:
            print(f"  FAIL {name} returned {r.status_code}")
            return False
    except Exception as e:
        print(f"  FAIL {name} not reachable: {e}")
        return False


def run_week1(client_timeout: int = 120) -> str:
    """Run Steps 0–4 (Week 1). Returns project_id."""
    print("=" * 60)
    print("WEEK 1: MOM -> Transcript -> PRD -> Gate 1")
    print("=" * 60)
    print()

    # Step 0: Check services
    print("STEP 0: Checking Week 1 services...")
    mp_ok = check_service(MEETING_PROCESSOR_URL, "meeting-processor (port 8001)")
    ra_ok = check_service(REQUIREMENTS_AGENT_URL, "requirements-agent (port 8002)")

    if not mp_ok or not ra_ok:
        print()
        print("ERROR: One or more services not running.")
        print("Start them with:")
        print("  docker compose -f docker-compose.dev.yml up -d")
        sys.exit(1)
    print()

    # Step 1: Process MOM
    print("STEP 1: Processing MOM document...")
    t1 = time.time()

    with httpx.Client(timeout=client_timeout, headers=AUTH) as client:
        response = client.post(
            f"{MEETING_PROCESSOR_URL}/process-meeting",
            data={"transcript_text": SAMPLE_MOM},
        )

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    project_id = result["project_id"]
    elapsed = round(time.time() - t1, 1)

    print(f"  OK project_id: {project_id}")
    print(f"  OK word_count: {result['word_count']}")
    print(f"  OK storage_uri: {result['storage_uri']}")
    print(f"  OK Time: {elapsed}s")
    print()
    print("  === CLEAN TRANSCRIPT (first 400 chars) ===")
    print("  " + result["clean_transcript"][:400].replace("\n", "\n  "))
    print()

    # Step 2: Extract Requirements
    print("STEP 2: Extracting requirements (Claude Haiku)...")
    t2 = time.time()

    with httpx.Client(timeout=client_timeout, headers=AUTH) as client:
        response = client.post(f"{REQUIREMENTS_AGENT_URL}/extract-requirements/{project_id}")

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    prd = result["requirements"]
    elapsed = round(time.time() - t2, 1)

    print(f"  OK project_name: {prd.get('project_name', 'N/A')}")
    print(f"  OK project_type: {prd.get('project_type', 'N/A')} ({prd.get('project_type_confidence', 'N/A')} confidence)")
    print(f"  OK complexity: {prd.get('estimated_complexity', 'N/A')}")
    print(f"  OK LLM cost: ${result['llm_cost_usd']:.4f}")
    print(f"  OK Tokens used: {result['tokens_used']}")
    print(f"  OK Time: {elapsed}s")
    print()
    print(f"  === USER STORIES ({len(prd.get('user_stories', []))} total) ===")
    for story in prd.get("user_stories", [])[:3]:
        print(f"  - [{story.get('priority', '?')}] As {story.get('role', '?')}, I can {story.get('action', '?')}")
    print()
    print(f"  === FUNCTIONAL REQUIREMENTS ({len(prd.get('functional_requirements', []))} total) ===")
    for req in prd.get("functional_requirements", [])[:5]:
        print(f"  {req.get('id', '?')}: [{req.get('priority', '?')}] {req.get('description', '?')}")
    print()
    compute = prd.get("compute_recommendation", {})
    print(f"  === COMPUTE RECOMMENDATION ===")
    print(f"  Deploy target: {compute.get('recommended', 'N/A')}")
    cost = compute.get("estimated_monthly_cost_usd", {})
    print(f"  Estimated cost: ${cost.get('low', 0)}-${cost.get('high', 0)}/month")
    print()

    # Step 3: Retrieve PRD
    print("STEP 3: Retrieving PRD (GET /requirements)...")
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["approved"] is False
    print(f"  OK PRD retrieved, approved={data['approved']}")
    print()

    # Step 4: Gate 1 Approval
    print("STEP 4: Gate 1 -- Approving PRD...")
    t4 = time.time()

    with httpx.Client(timeout=30, headers=AUTH) as client:
        # Gate 1 refuses unresolved open questions. This test accepts each stated
        # assumption; a real reviewer answers them or accepts them one by one.
        prd = client.get(f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}").json()
        for question_id in prd["unresolved_open_questions"]:
            client.post(
                f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}/open-questions/{question_id}",
                json={"accept_assumption": True},
            ).raise_for_status()
            print(f"  .. accepted assumption for {question_id} (E2E only)")
        response = approve_current(
            client,
            f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}",
            f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}/approve",
            "E2E test approval -- requirements look good.",
        )

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    elapsed = round(time.time() - t4, 1)

    print(f"  OK Approved by: {result['approved_by']}")
    print(f"  OK Approved at: {result['approved_at']}")
    print(f"  OK Webhook fired: {result['webhook_fired']}")
    print(f"  OK Time: {elapsed}s")
    print()

    # Verify Gate 1 state
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}")
    data = response.json()
    assert data["approved"] is True, "Requirements should be approved"
    assert data["approved_by"], "approver should be the token owner"
    print(f"  OK requirements.approved = True")
    print(f"  OK requirements-approved.json confirmed in storage")
    print()

    print("WEEK 1 COMPLETE")
    print(f"  project_id: {project_id}")
    print(f"  Gate 1 approved. Architecture Agent can proceed.")
    print()

    return project_id


def run_week2(project_id: str, client_timeout: int = 180) -> None:
    """Run Steps 5–8 (Week 2). Requires Gate 1 already approved."""
    print("=" * 60)
    print("WEEK 2: Architecture Generation -> Gate 2 -> Deployment Decision")
    print("=" * 60)
    print()

    # Check Week 2 services
    print("STEP 5 (pre): Checking Week 2 services...")
    aa_ok = check_service(ARCHITECTURE_AGENT_URL, "architecture-agent (port 8003)")
    db_ok = check_service(DEVOPS_BRAIN_URL, "devops-brain (port 8004)")

    if not aa_ok or not db_ok:
        print()
        print("ERROR: One or more Week 2 services not running.")
        print("Start them with:")
        print("  docker compose -f docker-compose.dev.yml up -d")
        sys.exit(1)
    print()

    # Step 5: Generate Architecture
    print("STEP 5: Generating architecture (Claude Sonnet)...")
    print(f"  Note: This calls Claude Sonnet and may take 30-90s...")
    t5 = time.time()

    with httpx.Client(timeout=client_timeout, headers=AUTH) as client:
        response = client.post(f"{ARCHITECTURE_AGENT_URL}/generate-architecture/{project_id}")

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:500]}")
        sys.exit(1)

    result = response.json()
    elapsed = round(time.time() - t5, 1)

    infra_spec = result.get("infra_spec", {})
    print(f"  OK project_id: {result['project_id']}")
    print(f"  OK claude_md_path: {result['claude_md_path']}")
    print(f"  OK storage_uri: {result.get('storage_uri', 'N/A')}")
    print(f"  OK LLM cost: ${result['llm_cost_usd']:.4f}")
    print(f"  OK Tokens used: {result['tokens_used']}")
    print(f"  OK Time: {elapsed}s")
    print()

    if infra_spec:
        print(f"  === INFRA SPEC ===")
        print(f"  project_name: {infra_spec.get('project_name', 'N/A')}")
        print(f"  compute_type: {infra_spec.get('compute_type', 'N/A')}")
        print(f"  aws_region:   {infra_spec.get('aws_region', 'N/A')}")
        requires_db = infra_spec.get('requires_db', False)
        print(f"  requires_db:  {requires_db}")
        if infra_spec.get('terraform_modules'):
            print(f"  terraform_modules: {infra_spec['terraform_modules']}")
        cost = infra_spec.get('estimated_monthly_cost_usd', {})
        print(f"  estimated cost: ${cost.get('low', 0)}-${cost.get('high', 0)}/month")
        print()

    assert result["project_id"] == project_id
    assert result["claude_md_path"], "claude_md_path should not be empty"
    assert infra_spec, "infra_spec should not be empty"

    # Step 6: Retrieve Architecture
    print("STEP 6: Retrieving architecture (GET /architecture)...")
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{ARCHITECTURE_AGENT_URL}/architecture/{project_id}")

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    data = response.json()
    assert data["project_id"] == project_id
    assert data["approved"] is False
    assert data["infra_spec"], "infra_spec should be present in GET response"
    print(f"  OK architecture retrieved, approved={data['approved']}")
    print(f"  OK compute_type: {data['infra_spec'].get('compute_type', 'N/A')}")
    print()

    # Step 7: Gate 2 Approval
    print("STEP 7: Gate 2 -- Approving architecture...")
    t7 = time.time()

    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = approve_current(
            client,
            f"{ARCHITECTURE_AGENT_URL}/architecture/{project_id}",
            f"{ARCHITECTURE_AGENT_URL}/architecture/{project_id}/approve",
            "E2E test approval -- architecture looks solid.",
        )

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    elapsed = round(time.time() - t7, 1)

    print(f"  OK Approved by: {result['approved_by']}")
    print(f"  OK Approved at: {result['approved_at']}")
    print(f"  OK Webhook fired: {result['webhook_fired']}")
    print(f"  OK Time: {elapsed}s")
    print()

    # Verify Gate 2 state
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{ARCHITECTURE_AGENT_URL}/architecture/{project_id}")
    data = response.json()
    assert data["approved"] is True, "Architecture should be approved"
    assert data["approved_by"], "approver should be the token owner"
    print(f"  OK architecture.approved = True")
    print(f"  OK architecture-approved.json confirmed in storage")
    print()

    # Step 8: Deployment Decision
    print("STEP 8: Getting deployment decision (devops-brain)...")
    t8 = time.time()

    with httpx.Client(timeout=client_timeout, headers=AUTH) as client:
        response = client.post(f"{DEVOPS_BRAIN_URL}/deployment-decision/{project_id}")

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:500]}")
        sys.exit(1)

    decision = response.json()
    elapsed = round(time.time() - t8, 1)

    print(f"  OK project_id: {decision['project_id']}")
    print(f"  OK source: {decision.get('source', 'N/A')}")
    print(f"  OK compute_type: {decision['compute_type']}")
    print(f"  OK github_workflow: {decision['github_workflow']}")
    print(f"  OK terraform_modules: {decision.get('terraform_modules', [])}")
    print(f"  OK requires_db: {decision.get('requires_db', False)}")
    print(f"  OK aws_region: {decision.get('aws_region', 'N/A')}")
    cost = decision.get("cost_estimate", {})
    print(f"  OK cost_estimate: ${cost.get('low', 0)}-${cost.get('high', 0)}/month")
    print(f"  OK Time: {elapsed}s")
    print()

    assert decision["project_id"] == project_id
    assert decision["compute_type"], "compute_type must be set"
    assert decision["github_workflow"], "github_workflow must be set"

    # Verify GET also works
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{DEVOPS_BRAIN_URL}/deployment-decision/{project_id}")
    assert response.status_code == 200
    cached = response.json()
    assert cached["compute_type"] == decision["compute_type"]
    print(f"  OK GET /deployment-decision/{project_id} returns cached decision")
    print()

    print("WEEK 2 COMPLETE")
    print()


def run_documents(project_id: str, client_timeout: int = 120) -> None:
    """Run Steps 9–12 (SOW + HLR generation and approval). Requires Gate 1 approved."""
    print("=" * 60)
    print("DOCUMENTS: SOW + HLR Generation -> Approval")
    print("=" * 60)
    print()

    print("STEP 9 (pre): Checking documents-agent service...")
    da_ok = check_service(DOCUMENTS_AGENT_URL, "documents-agent (port 8005)")
    if not da_ok:
        print()
        print("ERROR: documents-agent not running.")
        print("Start with: docker compose -f docker-compose.dev.yml up -d")
        sys.exit(1)
    print()

    # Step 9: Generate SOW
    print("STEP 9: Generating SOW (Claude Haiku)...")
    print(f"  Note: Calls Claude Haiku, may take 10-30s...")
    t9 = time.time()

    with httpx.Client(timeout=client_timeout, headers=AUTH) as client:
        response = client.post(f"{DOCUMENTS_AGENT_URL}/generate-sow/{project_id}")

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:500]}")
        sys.exit(1)

    result = response.json()
    elapsed = round(time.time() - t9, 1)

    print(f"  OK document_type: {result['document_type']}")
    print(f"  OK storage_uri: {result['storage_uri']}")
    print(f"  OK content_uri: {result['content_uri']}")
    print(f"  OK LLM cost: ${result['llm_cost_usd']:.4f}")
    print(f"  OK Tokens used: {result['tokens_used']}")
    print(f"  OK Time: {elapsed}s")
    print()

    assert result["project_id"] == project_id
    assert result["document_type"] == "sow"
    assert result["storage_uri"], "SOW storage_uri must not be empty"

    # Step 10: Approve SOW
    print("STEP 10: Approving SOW...")
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = approve_current(
            client,
            f"{DOCUMENTS_AGENT_URL}/sow/{project_id}",
            f"{DOCUMENTS_AGENT_URL}/sow/{project_id}/approve",
            "E2E test SOW approval.",
        )

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    print(f"  OK Approved by: {result['approved_by']}")
    print(f"  OK Approved at: {result['approved_at']}")
    print(f"  OK Webhook fired: {result['webhook_fired']}")
    print()

    # Verify SOW approval state
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{DOCUMENTS_AGENT_URL}/sow/{project_id}")
    data = response.json()
    assert data["approved"] is True, "SOW should be approved"
    print(f"  OK sow.approved = True confirmed")
    print()

    # Step 11: Generate HLR
    print("STEP 11: Generating HLR (Claude Haiku)...")
    t11 = time.time()

    with httpx.Client(timeout=client_timeout, headers=AUTH) as client:
        response = client.post(f"{DOCUMENTS_AGENT_URL}/generate-hlr/{project_id}")

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:500]}")
        sys.exit(1)

    result = response.json()
    elapsed = round(time.time() - t11, 1)

    print(f"  OK document_type: {result['document_type']}")
    print(f"  OK storage_uri: {result['storage_uri']}")
    print(f"  OK LLM cost: ${result['llm_cost_usd']:.4f}")
    print(f"  OK Tokens used: {result['tokens_used']}")
    print(f"  OK Time: {elapsed}s")
    print()

    assert result["document_type"] == "hlr"
    assert result["storage_uri"], "HLR storage_uri must not be empty"

    # Step 12: Approve HLR
    print("STEP 12: Approving HLR...")
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = approve_current(
            client,
            f"{DOCUMENTS_AGENT_URL}/hlr/{project_id}",
            f"{DOCUMENTS_AGENT_URL}/hlr/{project_id}/approve",
            "E2E test HLR approval.",
        )

    if response.status_code != 200:
        print(f"  FAIL: {response.status_code} -- {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    print(f"  OK Approved by: {result['approved_by']}")
    print(f"  OK Approved at: {result['approved_at']}")
    print()

    # Verify HLR approval state
    with httpx.Client(timeout=30, headers=AUTH) as client:
        response = client.get(f"{DOCUMENTS_AGENT_URL}/hlr/{project_id}")
    data = response.json()
    assert data["approved"] is True, "HLR should be approved"
    print(f"  OK hlr.approved = True confirmed")
    print()

    print("DOCUMENTS COMPLETE")
    print(f"  SOW and HLR generated and approved for project_id: {project_id}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="ADE end-to-end pipeline test")
    parser.add_argument("--week1-only", action="store_true", help="Stop after Gate 1 (skip Week 2 + documents)")
    parser.add_argument("--skip-documents", action="store_true", help="Skip SOW/HLR generation")
    parser.add_argument("--documents-only", action="store_true", help="Run only documents steps (requires --project-id)")
    parser.add_argument("--project-id", type=str, default=None, help="Skip Week 1; run Week 2 on existing project_id")
    args = parser.parse_args()

    if not ADE_API_TOKEN:
        print("Set ADE_API_TOKEN to your ADE token (its hash must be in ADE_API_TOKENS).")
        sys.exit(2)

    if args.project_id and args.documents_only:
        print(f"Running documents only for project_id: {args.project_id}")
        print()
        run_documents(args.project_id)
    elif args.project_id:
        print(f"Skipping Week 1. Using existing project_id: {args.project_id}")
        print()
        run_week2(args.project_id)
        if not args.skip_documents:
            run_documents(args.project_id)
    else:
        # Full pipeline
        project_id = run_week1()

        if args.week1_only:
            print("--week1-only flag set. Stopping after Gate 1.")
        else:
            run_week2(project_id)
            if not args.skip_documents:
                run_documents(project_id)

    print("=" * 60)
    print("ALL STEPS PASSED")
    print("=" * 60)
    print()
    print("Pipeline artifacts in storage (LOCAL_STORAGE_PATH/ade-data/{project_id}/):")
    print("  original-input.txt              <- raw MOM text")
    print("  transcript.md                   <- Claude-cleaned transcript")
    print("  metadata.json")
    print("  requirements.json               <- PRD (Claude Haiku)")
    print("  requirements-approved.json      <- Gate 1")
    print("  architecture/CLAUDE.md          <- Claude Code instruction file")
    print("  architecture/infra-spec.json    <- machine-readable infra spec")
    print("  architecture/blueprint.md       <- human-readable summary")
    print("  architecture/architecture-approved.json  <- Gate 2")
    print("  devops/deployment-decision.json <- DevOps Brain output")
    print("  documents/sow.docx              <- Statement of Work")
    print("  documents/sow-content.json      <- SOW structured content")
    print("  documents/sow-approved.json     <- SOW approval record")
    print("  documents/hlr.docx              <- High Level Response")
    print("  documents/hlr-content.json      <- HLR structured content")
    print("  documents/hlr-approved.json     <- HLR approval record")
    print("  llm-calls.jsonl                 <- all LLM call logs")
    print()
    print("Next step: claude-code-runner")
    print("  python 05-agents/claude-code-runner/run.py <project_id>")


if __name__ == "__main__":
    main()
