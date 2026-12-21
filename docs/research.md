# DPDP database scanning | Product and compliance review

**Review date** 21 December 2026 · **Jurisdiction** India · **Audience** Privacy, Legal, Data Engineering and Product

## Decision for the compliance head

Use Scope to find discrepancies between observed data, the processing register and consent evidence. An authorised reviewer decides whether the processing is lawful. The safest pilot is a read-only, consistent replica of one business service with understood tenant boundaries, a versioned approval register and testable consent events. Use the disclosure and retention rules approved for that service.

A merchant can legitimately process a delivery address for an approved purpose and still hold an unapproved marketing copy. The same individual, field and format can have different outcomes. Counting columns with PII or joining every row to a single consent flag would lose this distinction.

## How the legal sources affect design

The [DPDP Act, 2023](https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf), [final DPDP Rules, 2025](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf), [commencement notification G.S.R. 843(E)](https://egazette.gov.in/WriteReadData/2025/267647.pdf) and [MeitY publication index including the December 2025 corrigendum](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?pageTitle=Digit) are the primary starting points. The rules notification is G.S.R. 846(E). Review the current consolidated text before release.

Commencement is phased. The one-year tranche covers the Consent Manager provision in section 6(9), the associated Board provision and Rule 4. The core processing provisions evaluated here and Rules 3 and 5–16 are in the eighteen-month tranche, scheduled for May 2027. Treat the present technical review as readiness work and enforce current company obligations independently. Check for later notifications and applicable sectoral duties. The product does not determine the effective law for a historical row.

| Decision | Legal reference | What the scanner establishes | What the reviewer must establish |
| --- | --- | --- | --- |
| Does this activity fall within scope? | §§2, 3, 17 | Candidate data in a visible field. Storage itself can be processing. | Identifiability in context, relevant actors, territorial nexus, exclusions and exemptions. |
| Is this field allowed here? | §§4–5 and Rule 3 | Compare registered source, field, purpose, approval, notice reference and approved storage form. | Read the notice and terms, confirm necessity, language, disclosures, actual application use and valid signature. Approval IDs are internal controls. |
| Can this use rely on consent? | §6(1), (4)–(6), (10) | Match subject, purpose and category to the latest effective event, grant proof reference, notice, collection and expiry. | Verify informed voluntary affirmative choice, historical authority and withdrawal experience. A retained row alone does not prove continued outreach after withdrawal. |
| Is another ground documented? | §7(a)–(i) | Require the specific clause plus an authority reference. | Confirm the facts meet the clause. Section 7(i) may be relevant to payroll. It does not authorise every use of employee data. No general legitimate-interest shortcut is implemented. |
| Is protection adequate? | §8(4)–(5) and Rule 6 | Report what the scanner role sees and flag a readable value when the register requires masking. | Verify encryption, dynamic masking, privileged access, tokens, logs, backups, processor contracts and test evidence. A readable query can come from encrypted storage. |
| Does this record still belong here? | §8(7)–(8), §12, Rules 6, 8, Third and Seventh Schedules | Compare mapped trigger and policy days. A claimed hold routes to review. | Resolve purpose completion, withdrawal, erasure requests, other laws, notifications, processor copies and required preservation before deletion. |
| Does a child or guardian need special review? | §9 and Rules 10–12 | Flag a mapped birth date indicating age under 18 at the mapped event, or uncertain age evidence. | Confirm age, parental or guardian evidence, exemptions, tracking and advertising restrictions. Disability or guardianship is never inferred from health data. |

**Retention requires special care.** The Rule 8(1) inactivity schedule is specific to listed classes and purposes. It is not a universal three-year policy. Rule 8(2) includes a pre-erasure notification requirement for that route. Rule 8(3) addresses a one-year minimum for specified processing records and Seventh Schedule purposes. Rule 6(1)(e) also addresses one-year security-related retention. Analyse purpose, commencement, exceptions and other law before deciding whether to retain, restrict, archive or erase. Scope uses the organisation’s supplied window as an operational flag. It never issues a deletion instruction to the database.

**Outside this scan.** App behaviour, processor propagation, notices as actually displayed, consent authenticity, incident response, breach reporting, rights workflows, cross-border processing, Significant Data Fiduciary duties, sector restrictions and safeguards outside the query result need separate evidence. A full scan describes the visible data it examined. It cannot certify a company.

## Product research

These are documented design precedents, not hands-on comparative accuracy tests. Product pages describe vendor capabilities. They do not establish comparative superiority.

| Product and primary source | Useful precedent | Scope decision |
| --- | --- | --- |
| [Microsoft Purview Data Map](https://learn.microsoft.com/en-us/purview/data-map-data-sources) and [scan setup](https://learn.microsoft.com/en-us/azure/purview/scan-data-sources) | Separate connection, scope and classification. The documented SQL sampling approach can miss rare values. | Test connection, show the catalog and offer Quick alongside a streaming Full pass. Withhold passes when sampling. |
| [Google Cloud Sensitive Data Protection](https://docs.cloud.google.com/sensitive-data-protection/docs/infotypes-reference) and [data profiles](https://docs.cloud.google.com/sensitive-data-protection/docs/data-profiles) | Country-specific detectors, including Indian identifiers, and aggregated profiles. | Show independent category counts, checksums, field hints and representation. Keep scanned values out of the report. |
| [BigID consent governance](https://bigid.com/blog/consent-governance-moving-toward-a-data-centric-solution/) | Connect evidence about consent to purposes and actual inventory. | Match the exact ledger scope and account for latest withdrawal, refusal, expiry, conflicting timestamps and missing proof. |
| [Privy by IDfy](https://www.privybyidfy.com/products/data-discovery-classification) | Context, ownership and business purpose matter alongside a pattern match. | Let analysts reconcile discoveries to registered fields and assign review without rewriting scan evidence. |
| [Amazon Macie identifiers](https://docs.aws.amazon.com/macie/latest/user/managed-data-identifiers.html) | Identifier-specific criteria and context reduce weak detections. Macie is an S3 reference here. | Keep contextual evidence separate from checksum evidence. Test near misses and overlapping types. |

Two important implementation references are [Microsoft’s dynamic data masking guidance](https://learn.microsoft.com/en-us/sql/relational-databases/security/dynamic-data-masking?view=sql-server-ver16) and [Google’s pseudonymisation documentation](https://docs.cloud.google.com/sensitive-data-protection/docs/pseudonymization). Different readers can see different values and some transformations are reversible. A mask matching the approved pattern only satisfies that representation check.

## Reviewer journey and acceptance

1. A data owner defines one source and tenant scope, issues a read-only account and documents permission. The reviewer loads an approved, versioned register or starts in discovery mode.
2. Review coverage first. Inspect unreadable tables, skipped cells, missing registered fields and ledger health. A missing register leaves candidates open for review.
3. Inspect the highest-priority fields. In the sample, 42 of 720 marketing email rows match a withdrawal. The other 678 do not cancel that result. A field contains multiple rows and a person can appear in several findings.
4. Assign the issue to an owner. Verify the evidence upstream without transferring personal values into a ticket. Document an independent decision in the official governance system.
5. Retest after remediation using the same reader, source, policy and mode. Check coverage again. A disappeared issue might reflect changed access or a renamed field. A rescan alone does not prove downstream erasure.

## Release gates proposed for a business pilot

- **Detection quality.** Privacy and QA should label a held-out corpus per type, language and schema, including mixed masks, local digits, shared contacts, synthetic lookalikes and nested records. Measure per-type precision and recall, including intervals and false negatives. Do not infer these metrics from functional tests.
- **Evidence integrity.** Require zero false passes on negative-consent, unapproved-purpose, missing-evidence and interrupted-scan fixtures. Test ledger completeness, key uniqueness across tenants, policy replacement and timestamp boundaries. The local policy file is operator-supplied, not independently signed.
- **Source protection.** Validate with real read-only roles, TLS, least privilege, query budgets, cancellation, metadata permissions, replica load, restore points and independently witnessed no-write checks on every target version.
- **Confidentiality.** Seed canary identifiers. Inspect exported bytes, temporary files, runtime telemetry, exceptions, database logs and backups. Require zero canary values outside the authorised source and processing boundary.
- **Governance.** Add SSO, separation between policy author and approver, immutable approval references, signed evidence retention, audit logging, access revocation and tenant isolation before any shared deployment.
- **Scale.** Measure p50 and p95 runtime, peak memory, database load and interruption recovery on production-sized synthetic data. Use partitioned ledger joins and consistent snapshots for large sources. Certify each connector separately.

### Delivery estimate

A small team with two engineers, shared QA and access to a privacy reviewer could target a 4–6 week controlled pilot on two or three agreed engines. A 3–5 month production programme would include access controls, independent legal sign-off, operational monitoring, adversarial quality testing, scale and connector hardening. These are planning assumptions. Timing depends on access, database versions, tenant isolation and data volumes. A market-leading rating needs a reproducible benchmark and an independent review.

