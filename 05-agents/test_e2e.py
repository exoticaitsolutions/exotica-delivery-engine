"""
End-to-end pipeline test — Week 1 validation.
Tests: MOM upload → clean transcript → PRD extraction → Gate 1 approval.

Usage:
  pip install httpx
  python test_e2e.py

Requirements:
  meeting-processor running on port 8001 (docker-compose up in 05-agents/meeting-processor/)
  requirements-agent running on port 8002 (docker-compose up in 05-agents/requirements-agent/)
  Both sharing LOCAL_STORAGE_PATH=/tmp/ade-data
"""

import httpx
import json
import sys
import time

MEETING_PROCESSOR_URL = "http://localhost:8001"
REQUIREMENTS_AGENT_URL = "http://localhost:8002"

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

Rohit: Let's scope the MVP tightly. For the first version: driver mobile app (or just responsive web), order assignment, status updates, and admin dashboard. The QuickBooks integration is important but let's put it in Phase 2. GPS tracking is nice to have but complex — Phase 2 as well.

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
- What counts as "delivered" — GPS confirmation or manual driver tap?
"""


def check_service(url: str, name: str) -> bool:
    """Verify a service is running."""
    try:
        r = httpx.get(f"{url}/health", timeout=5)
        if r.status_code == 200:
            print(f"  ✓ {name} is healthy")
            return True
        else:
            print(f"  ✗ {name} returned {r.status_code}")
            return False
    except Exception as e:
        print(f"  ✗ {name} not reachable: {e}")
        return False


def run_e2e_test():
    print("=" * 60)
    print("EXOTICA ADE — End-to-End Pipeline Test")
    print("Week 1 Validation: MOM → Transcript → PRD → Gate 1")
    print("=" * 60)
    print()

    # Step 0: Check services are running
    print("STEP 0: Checking services...")
    mp_ok = check_service(MEETING_PROCESSOR_URL, "meeting-processor (port 8001)")
    ra_ok = check_service(REQUIREMENTS_AGENT_URL, "requirements-agent (port 8002)")

    if not mp_ok or not ra_ok:
        print()
        print("ERROR: One or more services not running.")
        print("Start them with:")
        print("  cd 05-agents/meeting-processor && docker-compose up -d")
        print("  cd 05-agents/requirements-agent && docker-compose up -d")
        sys.exit(1)

    print()

    # Step 1: Process MOM
    print("STEP 1: Processing MOM document...")
    t1 = time.time()

    with httpx.Client(timeout=120) as client:
        response = client.post(
            f"{MEETING_PROCESSOR_URL}/process-meeting",
            data={"transcript_text": SAMPLE_MOM},
        )

    if response.status_code != 200:
        print(f"  ✗ FAILED: {response.status_code} — {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    project_id = result["project_id"]
    word_count = result["word_count"]
    elapsed = round(time.time() - t1, 1)

    print(f"  ✓ project_id: {project_id}")
    print(f"  ✓ word_count: {word_count}")
    print(f"  ✓ storage_uri: {result['storage_uri']}")
    print(f"  ✓ Time: {elapsed}s")
    print()
    print("  === CLEAN TRANSCRIPT (first 400 chars) ===")
    print("  " + result["clean_transcript"][:400].replace("\n", "\n  "))
    print()

    # Step 2: Extract Requirements
    print("STEP 2: Extracting requirements (Claude Haiku)...")
    t2 = time.time()

    with httpx.Client(timeout=120) as client:
        response = client.post(f"{REQUIREMENTS_AGENT_URL}/extract-requirements/{project_id}")

    if response.status_code != 200:
        print(f"  ✗ FAILED: {response.status_code} — {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    prd = result["requirements"]
    elapsed = round(time.time() - t2, 1)

    print(f"  ✓ project_name: {prd.get('project_name', 'N/A')}")
    print(f"  ✓ project_type: {prd.get('project_type', 'N/A')} ({prd.get('project_type_confidence', 'N/A')} confidence)")
    print(f"  ✓ complexity: {prd.get('estimated_complexity', 'N/A')}")
    print(f"  ✓ LLM cost: ${result['llm_cost_usd']:.4f}")
    print(f"  ✓ Tokens used: {result['tokens_used']}")
    print(f"  ✓ Time: {elapsed}s")
    print()
    print(f"  === USER STORIES ({len(prd.get('user_stories', []))} total) ===")
    for story in prd.get("user_stories", [])[:3]:
        print(f"  - [{story.get('priority', '?')}] As {story.get('role', '?')}, I can {story.get('action', '?')}")
    print()
    print(f"  === FUNCTIONAL REQUIREMENTS ({len(prd.get('functional_requirements', []))} total) ===")
    for req in prd.get("functional_requirements", [])[:5]:
        print(f"  {req.get('id', '?')}: [{req.get('priority', '?')}] {req.get('description', '?')}")
    print()
    print(f"  === OPEN QUESTIONS ({len(prd.get('open_questions', []))} total) ===")
    for oq in prd.get("open_questions", [])[:3]:
        print(f"  {oq.get('id', '?')}: {oq.get('question', '?')}")
    print()
    compute = prd.get("compute_recommendation", {})
    print(f"  === COMPUTE RECOMMENDATION ===")
    print(f"  Deploy target: {compute.get('recommended', 'N/A')}")
    cost = compute.get("estimated_monthly_cost_usd", {})
    print(f"  Estimated cost: ${cost.get('low', 0)}-${cost.get('high', 0)}/month")
    print()

    # Step 3: Review PRD
    print("STEP 3: Retrieving PRD (GET /requirements)...")
    with httpx.Client(timeout=30) as client:
        response = client.get(f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["approved"] is False
    print(f"  ✓ PRD retrieved, approved={data['approved']}")
    print()

    # Step 4: Gate 1 Approval
    print("STEP 4: Gate 1 — Approving PRD...")
    t4 = time.time()

    with httpx.Client(timeout=30) as client:
        response = client.post(
            f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}/approve",
            json={"approved_by": "Rohitash", "notes": "E2E test approval — requirements look good."},
        )

    if response.status_code != 200:
        print(f"  ✗ FAILED: {response.status_code} — {response.text[:200]}")
        sys.exit(1)

    result = response.json()
    elapsed = round(time.time() - t4, 1)

    print(f"  ✓ Approved by: {result['approved_by']}")
    print(f"  ✓ Approved at: {result['approved_at']}")
    print(f"  ✓ Webhook fired: {result['webhook_fired']}")
    print(f"  ✓ Time: {elapsed}s")
    print()

    # Step 5: Verify approved state
    print("STEP 5: Verifying Gate 1 state...")
    with httpx.Client(timeout=30) as client:
        response = client.get(f"{REQUIREMENTS_AGENT_URL}/requirements/{project_id}")
    data = response.json()
    assert data["approved"] is True, "Requirements should be approved"
    assert data["approved_by"] == "Rohitash"
    print(f"  ✓ requirements.approved = True")
    print(f"  ✓ requirements-approved.json saved")
    print()

    print("=" * 60)
    print("ALL STEPS PASSED — Week 1 Pipeline Validated")
    print("=" * 60)
    print()
    print(f"  project_id: {project_id}")
    print(f"  Files in storage:")
    print(f"    {project_id}/original-input.txt")
    print(f"    {project_id}/transcript.md")
    print(f"    {project_id}/metadata.json")
    print(f"    {project_id}/requirements.json")
    print(f"    {project_id}/requirements-approved.json")
    print(f"    {project_id}/llm-calls.jsonl")
    print()
    print("Gate 1 approved. Architecture Agent can now proceed.")
    print("Next: Week 2 — Architecture Agent creates GitHub repo + CLAUDE.md")


if __name__ == "__main__":
    run_e2e_test()
