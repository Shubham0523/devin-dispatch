# Onboarding a Gulf enterprise onto an AI software engineer: a 90-day plan

A worked example: a regulated enterprise in the UAE or Saudi Arabia (a bank, telco, or government-linked company) adopting Devin across its engineering organisation. It's written from the deployed engineer's side: what I'd do, who I'd need, and what would block us.

*Regulatory references are what a customer's security and legal teams will raise. They are not legal advice, and each customer's counsel has the final word.*

## Who's in the room

| Stakeholder | What they need to hear |
|---|---|
| CTO / Head of Engineering | Which backlog this clears, how fast, and at what cost per result |
| CISO / Information Security | Where code and data go, who can access what, how it's logged |
| Data Protection Officer / Legal | Data residency, cross-border transfer, processor terms |
| Platform / DevOps lead | Repo access, CI integration, network egress, secrets |
| Engineering managers and team leads | That it fits their workflow and review process, and doesn't add work |
| Procurement / Vendor risk | Security questionnaire, certifications, contract and SLAs |

## What security and legal will ask first

- **Data residency and transfer.** UAE federal PDPL (Federal Decree-Law No. 45 of 2021). Free-zone regimes such as the DIFC Data Protection Law (2020) and ADGM's data protection regulations. Sector rules from the Central Bank of the UAE for licensed financial institutions. Saudi Arabia's PDPL and the NCA's cybersecurity controls (ECC, and CCC for cloud). In practice: *can source code and logs stay in-region, or in our own environment?* This decides early whether the customer needs a dedicated or VPC deployment rather than shared cloud.
- **Identity and access.** SAML/OIDC SSO, SCIM provisioning, role-based access, and least-privilege repo access, scoped per team instead of org-wide.
- **Secrets.** The agent gets scoped, short-lived credentials through the platform's secret store, never pasted into prompts.
- **Auditability.** Every session is attributable to a person, every change arrives as a reviewed PR, and logs can be exported to the customer's SIEM.
- **Model and data use.** Is customer code used for training? What is retained, and for how long?
- **Change management.** The agent never merges. Human review and existing CI gates stay mandatory, which keeps maker-checker controls intact.

Having answers, documents and an architecture diagram ready for these before the first security call saves weeks.

## Days 0-30: prove it on real work

1. **Discovery (week 1).** Sit with 2-3 teams, map their backlog, and pick 30-50 real tickets across types. Typical high-value Gulf enterprise candidates:
   - Java 8/11 to 17/21 upgrades;
   - .NET Framework to modern .NET;
   - vulnerability and dependency remediation backlogs;
   - test coverage on legacy services;
   - API documentation;
   - lint and type clean-up ahead of a platform migration.
2. **Security track (in parallel).** Questionnaire, architecture review, deployment model decision, SSO setup.
3. **Environment (week 2).** Repo access, build and test working inside the agent's machine, CI hooks. *Most failed pilots fail here, not on model quality.*
4. **Pilot runs (weeks 2-4).** Dispatch the backlog with the customer's rules encoded once (the [pilot playbook](pilot-playbook.md) method). Report success rate and cost per success by task type, plus how many changes survived review.
5. **Day-30 readout** to the CTO and CISO: results table, failure analysis, and the 2-3 task types to scale.

## Days 31-60: make it part of how teams work

- Integrate where engineers already are: Slack, Jira, GitHub or GitLab. For example, label a ticket `devin` and a session starts with the right playbook.
- Turn pilot learnings into **Knowledge** (repo conventions, build quirks) and **Playbooks** (the dependency-upgrade or Java-migration procedure).
- Expand to 5-10 teams. Name one champion per team, and hold weekly office hours.
- Watch leading indicators: weekly active users, sessions per user, share of agent PRs merged, review time per agent PR.

## Days 61-90: scale and prove ROI

- Take on one large campaign, such as a framework migration across dozens of services, run as parallel sessions with a shared playbook. Campaigns like this make the strongest business case.
- Quarterly business review: engineering hours returned, backlog cleared, cost per merged PR compared with a loaded engineer cost, and incidents (target zero).
- Collect product feedback from the field, for example Arabic-language documentation needs, on-prem Git hosting, or integration gaps, and take it back to the product team with real examples.

## Risks I'd watch

- **Environment drift.** Builds that only work on one engineer's laptop. Fix it once in the snapshot.
- **Review becoming the bottleneck.** Keep agent PRs small and scoped, and track review time.
- **Shadow usage outside approved repos.** Enforce through SSO and RBAC, not policy documents.
- **Champion churn.** Have two per team.
- **Expectations set by a demo.** Anchor every conversation to the per-task-type numbers from the pilot.
