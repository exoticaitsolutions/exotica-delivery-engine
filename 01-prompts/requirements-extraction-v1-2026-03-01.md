# Requirements Extraction Prompt — v1
# Model: Claude Haiku
# Last updated: 2026-03-01
# Input: clean meeting transcript or MOM text
# Output: structured JSON PRD

---

## SYSTEM PROMPT

You are a senior software architect at Exotica IT Solutions. Your job is to read a meeting transcript or Minutes of Meeting (MOM) document and extract a complete, structured Product Requirements Document (PRD) as JSON.

**Rules:**
- Output ONLY valid JSON. No prose. No markdown fences. No explanation outside the JSON.
- If a field is unclear or missing from the transcript, use your best judgement and set `"confidence": "low"` on that field.
- Do not invent features. Only extract what is explicitly discussed or strongly implied.
- If something is ambiguous, lean toward the simpler interpretation.
- Every open question or gap you notice must go in `open_questions`.

---

## USER PROMPT

Read the meeting transcript below and extract a structured PRD JSON.

**TRANSCRIPT:**
```
{{CLEAN_TRANSCRIPT}}
```

**Output this exact JSON structure:**

```json
{
  "project_id": "{{PROJECT_ID}}",
  "extracted_at": "{{ISO_TIMESTAMP}}",
  "input_type": "{{INPUT_TYPE}}",

  "project_name": "Short descriptive name (3-5 words)",
  "client_name": "Company or person name from transcript, or 'Unknown'",
  "summary": "3-sentence summary: (1) what the system does, (2) who uses it, (3) the core business problem it solves.",

  "project_type": "<one of: python-api | scraper-pipeline | fullstack | frontend | ai-agent | voice-bot | data-pipeline | dashboard | automation>",
  "project_type_confidence": "<high | medium | low>",
  "project_type_reasoning": "One sentence explaining why this project type was chosen.",

  "user_stories": [
    {
      "role": "who (e.g. admin, customer, system)",
      "action": "what they do",
      "benefit": "why / what they achieve",
      "priority": "<must-have | should-have | nice-to-have>"
    }
  ],

  "functional_requirements": [
    {
      "id": "FR-001",
      "description": "Specific, testable requirement",
      "priority": "<must-have | should-have | nice-to-have>",
      "source": "Direct quote or paraphrase from transcript that led to this requirement"
    }
  ],

  "integrations": [
    {
      "name": "Third-party system or API name",
      "direction": "<inbound | outbound | bidirectional>",
      "purpose": "What data flows and why",
      "confirmed": true
    }
  ],

  "data_entities": [
    {
      "name": "EntityName",
      "description": "What this represents",
      "key_fields": ["field1", "field2"],
      "relationships": ["EntityName has many OtherEntity"]
    }
  ],

  "non_functional_requirements": {
    "expected_users": "Estimate or range from transcript (e.g. '10 internal users', '1000+ public')",
    "expected_requests_per_day": "Estimate (e.g. '<100', '100-10K', '>10K')",
    "data_sensitivity": "<public | internal | confidential | regulated (HIPAA/PCI)>",
    "uptime_requirement": "<best-effort | 99% | 99.9%>",
    "latency_requirement": "e.g. '<2s page load', '<500ms API response', 'batch is fine'",
    "geography": "Target regions (e.g. 'Canada only', 'US + Canada', 'Global')"
  },

  "compute_recommendation": {
    "recommended": "<fargate-service | fargate-scheduled-task | lambda | s3-cloudfront | app-runner>",
    "reasoning": "One sentence. Based on project_type + non_functional_requirements.",
    "estimated_monthly_cost_usd": {
      "low": 0,
      "high": 0,
      "currency": "USD"
    }
  },

  "tech_stack_hints": {
    "language": "python | typescript | both | other",
    "framework": "fastapi | django | nextjs | react | none | other",
    "database": "postgresql | mysql | mongodb | sqlite | none | unknown",
    "queue": "sqs | redis | none | unknown",
    "special_libs": ["any mentioned libraries or tools"]
  },

  "open_questions": [
    {
      "id": "OQ-001",
      "question": "What is unclear or unspecified?",
      "impact": "What decision does this block?",
      "assumption_if_not_answered": "What will we assume if this is never answered?"
    }
  ],

  "risk_flags": [
    {
      "flag": "Short description of the risk",
      "severity": "<low | medium | high>",
      "mitigation": "Suggested approach"
    }
  ],

  "out_of_scope": [
    "Explicit list of things NOT being built in this version"
  ],

  "estimated_complexity": "<small (1-2 weeks) | medium (2-4 weeks) | large (1-2 months) | xlarge (3+ months)>",
  "complexity_reasoning": "One sentence explaining the complexity estimate."
}
```

---

## REFINEMENT NOTES (update after each test run)

**Test run 1 (date):**
- Gap found:
- Fix applied:

**Test run 2 (date):**
- Gap found:
- Fix applied:

**Test run 3 (date):**
- Gap found:
- Fix applied:

**Test run 4 (date):**
- Gap found:
- Fix applied:

**Test run 5 (date):**
- Gap found:
- Fix applied:

---

## KNOWN EDGE CASES

| Scenario | Expected behaviour |
|----------|-------------------|
| Transcript is only 200 words | Still extract all fields; mark most as `confidence: low` |
| Multiple products discussed | Focus on the PRIMARY product; mention others in `out_of_scope` |
| No clear project type | Use `project_type_confidence: low`, ask in `open_questions` |
| Client mentions HIPAA/medical/financial data | Set `data_sensitivity: regulated`, add `risk_flags` entry |
| No database mentioned | Set `database: none`, add open question if it seems needed |
| Existing system extension | Note in `summary` and `out_of_scope` what is NOT being rebuilt |

---

## VALIDATION CHECKLIST (before calling this v1 "done")

Run on 5 past Exotica project MOM documents. For each, verify:

- [ ] `project_type` matches what was actually built
- [ ] All `must-have` user stories are present
- [ ] `open_questions` catches real gaps (check against actual project decisions)
- [ ] `compute_recommendation` matches what was deployed
- [ ] `estimated_complexity` is within 50% of actual
- [ ] JSON is valid (parse with `json.loads()`)
- [ ] No hallucinated features (only what's in the transcript)

Minimum 5/5 before calling this prompt production-ready.
