# JPAIS Governance Workflows (Mermaid)

## 1. 14-Stage Financial Approval Workflow

```mermaid
flowchart TD
    S1["1. Programme/Activity Proposal (Requesting Div)"] --> S2["2. Budget Request Prep (Requestor + D03)"]
    S2 --> S3["3. Strategic Relevance (D01)"]
    S3 --> S4["4. Programme Justification (D02)"]
    S4 --> S5["5. Technical Feasibility (D05 + D06)"]
    S5 --> S6["6. Cost Verification (D03)"]
    S6 --> S7["7. Legal & Compliance Review (D04)"]
    S7 --> S8["8. Independent Risk Assessment (D10)"]
    S8 --> S9["9. Consolidated Recommendation (D03)"]
    S9 --> S10["10. Human Leadership Approval (Level 1)"]
    S10 -->|Approved| S11["11. Expenditure Authorisation (Level 1)"]
    S10 -->|Rejected/Revise| S2
    S11 --> S12["12. Implementation & Receipt (Exec + D08)"]
    S12 --> S13["13. Financial Monitoring (D03)"]
    S13 --> S14["14. Accountability Reporting & Audit (D03 + D10)"]
```

## 2. Interdepartmental Escalation Pathway

```mermaid
flowchart LR
    T["Trigger Detected"] --> C["Immediate Containment (Initial Div)"]
    C --> N["Notify D04 / D10 / Level 1"]
    N --> R["Reviewing Authority (D03/D04/D10)"]
    R --> D["Decision Authority (Level 1 Leadership)"]
    D --> A["Corrective Action & Closure"]
```
