# OpsPilot Corp — IT Change Management Policy

## Purpose
All changes to production infrastructure, databases, security configurations, or cloud environments require a formal **Request for Change (RFC)** before execution.

## Change Types
- **Standard Change**: Pre-approved, low-risk, repeatable (e.g., standard software patch).
- **Normal Change**: Requires Risk & Compliance review, CMDB dependency check, testing plan, and **explicit Human Approval** (CAB) prior to execution.
- **Emergency Change**: Urgent fix for an active P1 incident; expedited approval with mandatory post-implementation review.

## Mandatory RFC Sections
Every Normal or Emergency RFC must include:
1. Change summary and business justification.
2. Affected Configuration Items (CMDB dependencies).
3. Risk & impact assessment (Low / Medium / High / Critical).
4. Step-by-step implementation and verification/testing plan.
5. **Rollback plan** with explicit trigger criteria and recovery time objective (RTO).
