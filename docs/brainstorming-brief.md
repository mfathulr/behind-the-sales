# Behind the Sales — Antigravity Brainstorming Brief

> **Purpose:** Use this document as the starting point for a structured planning and brainstorming session in Antigravity.  
> **Working mode:** Discuss, inspect, challenge assumptions, and propose a plan first. Do not implement until explicitly approved.

---

## 1. Project identity

| Item | Decision |
|---|---|
| Project name | **Behind the Sales** |
| Repository | `behind-the-sales` |
| Project positioning | Retail Performance & Customer Behavior Analytics |
| Portfolio level | Senior Data Analyst |
| Dataset | UCI Online Retail II |
| Database | DuckDB |
| BI / Dashboard | Tableau |
| Main languages | SQL and Python |
| Documentation | Markdown |
| Testing | pytest |
| Delivery style | Reproducible, auditable, business-oriented, documented |

### Project positioning

Behind the Sales is an end-to-end retail analytics project that transforms raw transactional data into reliable business insights, actionable commercial recommendations, and executive-ready reporting.

The project should demonstrate the capabilities expected of a Senior Data Analyst—not merely the ability to create charts or dashboards. It should show business understanding, analytical problem solving, SQL proficiency, data modeling, data quality management, metric governance, visualization, and communication.

Use a fictional retail business scenario. Do not present the analysis as confidential or actual internal information from a real company.

---

## 2. Current starting point

The owner has stated that:

- A GitHub repository named `behind-the-sales` has been created.
- The local repository is currently empty or close to empty.
- The UCI Online Retail II source dataset has already been downloaded locally.
- Antigravity will be used to build the project incrementally.
- Implementation should be guided by explicit tasks, tests, acceptance criteria, and review gates.

**Important:** These are user-provided starting assumptions. Verify the actual workspace and local environment before relying on them. Do not guess local paths or dataset filenames.

---

## 3. Core implementation principles

1. **Business-first:** Every analytical output must answer a defined business question.
2. **SQL as the primary transformation layer:** Business transformation logic should be visible, reviewable, and testable in SQL.
3. **Python for engineering support:** Use Python for ingestion, profiling, validation, automation, and lightweight orchestration.
4. **Immutable source data:** Never overwrite or silently modify original source files.
5. **Reproducibility:** A new user should be able to recreate the analytical environment by following repository instructions.
6. **Auditability:** Important decisions, assumptions, exclusions, and data quality issues must be documented.
7. **Metric consistency:** KPI definitions must be centrally documented and reconciled between SQL and Tableau.
8. **Test before progression:** A task is not complete merely because files or code were generated.
9. **Avoid overengineering:** Do not introduce infrastructure that is not justified by the project requirements.
10. **Approval-controlled changes:** Do not change agreed architecture, scope, or business definitions without explaining the reason and obtaining approval.

---

## 4. Technical decisions

The following decisions are the current baseline. Antigravity may identify risks or alternatives, but must not silently replace them.

| Area | Baseline decision | Notes |
|---|---|---|
| Database | DuckDB | Embedded analytical database |
| BI | Tableau | Desktop connectivity must be tested in the actual environment |
| Data processing | Python + SQL | SQL is the main transformation layer |
| Source format | Original UCI Excel files | Keep original files unchanged |
| Intermediate format | Parquet | Use for reproducible staging where appropriate |
| Testing | pytest | Unit, integration, and data-quality tests |
| Version control | Git + GitHub | No commit or push without explicit instruction |
| Orchestration | Python scripts / Makefile initially | No Airflow or workflow platform unless justified |
| Deployment | Out of initial scope | Reassess only if a concrete requirement emerges |

### Tableau–DuckDB integration

Do not assume direct connectivity works merely because documentation describes a connector. Verify the supported connector/driver, Tableau version, operating system, and local setup. Record the integration test and any limitations.

If direct connectivity is not practical, propose a documented fallback such as exporting analytical marts to a Tableau-compatible format. Do not change the database decision without approval.

---

## 5. Dataset context and analytical cautions

**Dataset:** UCI Online Retail II  
**Official source:** https://archive.ics.uci.edu/dataset/502/online+retail+ii  
**DOI:** `10.24432/C5CG6D`  
**License:** CC BY 4.0  
**Expected coverage:** 1 December 2009 to 9 December 2011  
**Expected scale:** approximately 1.07 million records  
**Expected source structure:** two periods, commonly distributed as Excel workbooks

Expected source fields:

| Field | Initial interpretation |
|---|---|
| `InvoiceNo` | Invoice / transaction identifier |
| `StockCode` | Product identifier |
| `Description` | Product description |
| `Quantity` | Quantity on an invoice line |
| `InvoiceDate` | Transaction date and time |
| `UnitPrice` | Unit price, GBP |
| `CustomerID` | Customer identifier; may be missing |
| `Country` | Customer / transaction country field |

The actual workbook names, sheet names, columns, row counts, and data types must be verified from the downloaded files. Do not treat expected values as validation evidence.

### Important analytical cautions

- The initial grain is a source invoice-line record, not a unique invoice.
- Invoice numbers beginning with `C` are commonly associated with cancellations; verify the actual data.
- Negative quantity must not automatically be classified as a return.
- Cancellation records must not automatically be paired with sales invoices without sufficient evidence.
- Missing `CustomerID` must remain visible in the overall transaction population. It may be excluded from customer-level calculations where identification is required.
- Duplicate-looking rows must be investigated before deduplication.
- Preserve identifiers as strings where numeric conversion could damage their representation.
- Do not claim profit, margin, CAC, ROAS, or inventory turnover: the dataset does not provide the necessary cost, marketing, or inventory information.

---

## 6. Business questions to investigate

Treat these as an initial hypothesis register. Review their feasibility against the actual source data before finalizing them.

| ID | Business question | Analytical direction |
|---|---|---|
| BR-001 | How does sales performance change over time? | Monthly trend, growth, order volume |
| BR-002 | Which products contribute most to sales? | Product contribution, ranking, Pareto |
| BR-003 | How concentrated is revenue among customers? | Customer ranking and concentration |
| BR-004 | What does repeat purchasing and retention look like? | Repeat purchase, cohort analysis |
| BR-005 | Which products are frequently purchased together? | Basket analysis and association |
| BR-006 | Which countries contribute most to sales? | Geographic performance |
| BR-007 | How do cancellation records affect reported sales? | Cancellation investigation and sales definitions |

For each business question, eventually document:
- Stakeholder / intended user
- Business importance
- Required data
- KPI(s)
- Analytical method
- Expected output
- Known limitations
- Priority
- Acceptance status

Do not add analysis merely to make the project look sophisticated. Every analysis should have a clear business purpose.

---

## 7. Initial KPI candidates

These are candidate definitions, not approved final formulas. Resolve their population, filters, grain, numerator, denominator, and exclusions before implementation.

| KPI | Initial concept | Key caution |
|---|---|---|
| Gross Sales | Value of eligible positive sales records | Define the eligible population |
| Cancellation Value | Value of identified cancellation records | Verify identification and sign convention |
| Net Sales Proxy | Gross Sales less identifiable cancellation value | Not accounting net revenue |
| Orders | Distinct valid invoices | Not source row count |
| Units Sold | Eligible positive quantity | Define treatment of cancellations and other records |
| AOV | Sales divided by eligible orders | Numerator and denominator must use the same population |
| ASP | Sales divided by units sold | Use a consistent sales basis |
| Active Customers | Distinct identified purchasing customers | Excludes unidentified customers by definition |
| Repeat Customer Rate | Eligible repeat customers divided by eligible customers | Define repeat and observation window |
| Product Contribution | Product sales divided by total sales | Consistent product and sales population |
| Retention Rate | Returning cohort customers divided by original cohort size | Account for right censoring |

Every production KPI definition should include:
- Business definition
- Technical definition and formula
- Numerator and denominator
- Grain
- Source table / fields
- Filters and exclusions
- SQL implementation reference
- Validation rule
- Known limitations

---

## 8. Proposed delivery roadmap

This is the proposed sequence. Antigravity should critique dependencies and suggest refinements, but must not start implementing the roadmap during brainstorming.

### Phase 00 — Project Foundation

| Task | Focus | Expected outputs |
|---|---|---|
| 00A | Repository and environment setup | Repository conventions, Python environment, dependencies, folder structure |
| 00B | Project charter | `docs/project-charter.md` |
| 00C | Business requirements | `docs/business-requirements.md` |
| 00D | Analytical scope | `docs/analytical-scope.md` |
| 00E | Dataset documentation | `docs/dataset-documentation.md`, initial data dictionary |
| 00F | KPI dictionary | `docs/metric-dictionary.md` |
| 00G | Architecture and ADRs | `docs/architecture.md`, decision records |
| 00H | Phase review | Consistency and completeness review |

### Phase 01 — Data Acquisition & Profiling

| Task | Focus | Expected outputs |
|---|---|---|
| 01A | Local source-file audit | Source inventory, workbook/sheet/schema verification |
| 01B | Metadata and hashing | Source metadata, SHA-256 checksums, manifest |
| 01C | Extraction | Reproducible Excel-to-Parquet extraction |
| 01D | DuckDB raw loading | Database initialization and raw table |
| 01E | Schema profiling | Types, nullability, distinct counts, ranges |
| 01F | Data quality profiling | Missing values, duplicates, anomalies, distributions |
| 01G | Initial EDA | Profiling notebook and visuals |
| 01H | Data quality assessment | Evidence-based data quality report |
| 01I | Reproducibility testing | Rerun, row reconciliation, pytest |
| 01J | Tableau integration test | Verified connection or documented fallback |
| 01K | Phase review | Phase report and evidence |

Because the source data has already been downloaded, begin by auditing the local files. Keep a reproducible download option for future users, but do not download duplicate copies unnecessarily.

### Phase 02 — Data Cleaning & SQL Modeling

Proposed work:
- Investigate transaction types and anomalies.
- Define explicit cleaning and classification rules.
- Build staging models.
- Design dimensions and fact tables.
- Document model grain and relationships.
- Test uniqueness, nullability, referential integrity, and reconciliation.

### Phase 03 — Analytical Data Marts & Metrics

Proposed work:
- Finalize metric specifications.
- Build sales, product, customer, retention, basket, and geographic marts as justified by the business questions.
- Implement metric logic in SQL.
- Reconcile mart outputs against lower-level data.
- Prepare a consistent Tableau-facing analytical layer.

### Phase 04 — Business Analysis

Proposed work:
- Sales performance and trends.
- Product contribution and Pareto analysis.
- Customer value and RFM segmentation.
- Cohort and repeat-purchase analysis.
- Basket analysis.
- Geographic performance.
- Cancellation investigation.

Each analysis must include the question, method, evidence, interpretation, limitations, and potential business implication.

### Phase 05 — Tableau Dashboards

Proposed dashboard areas:
- Executive / commercial overview.
- Product performance.
- Customer value and retention.
- Purchasing behavior and geography.

Build only after metric definitions and analytical data sources are validated. Test usability, filters, interactions, labels, formatting, and consistency with SQL outputs.

### Phase 06 — Business Insights & Recommendations

Proposed work:
- Validate findings against source data and alternative explanations.
- Investigate meaningful changes and outliers.
- Identify commercial opportunities supported by evidence.
- Develop practical recommendations.
- State expected impact direction without inventing financial impact estimates.
- Prepare an executive summary.

### Phase 07 — Portfolio & Final Delivery

Proposed work:
- Audit documentation and repository structure.
- Prepare executive presentation.
- Capture dashboard screenshots.
- Test reproduction from a clean environment.
- Review README and setup instructions.
- Remove temporary and unnecessary artifacts.
- Complete final portfolio quality review.

---

## 9. Target repository structure

This is a target-state proposal, not a request to create all directories immediately.

```text
behind-the-sales/
├── README.md
├── LICENSE
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── Makefile
│
├── config/
│   ├── project.yaml
│   ├── dataset.yaml
│   └── logging.yaml
│
├── docs/
│   ├── project-charter.md
│   ├── business-requirements.md
│   ├── analytical-scope.md
│   ├── dataset-documentation.md
│   ├── data-dictionary.md
│   ├── metric-dictionary.md
│   ├── assumptions-limitations.md
│   ├── architecture.md
│   ├── data-quality-report.md
│   ├── decisions/
│   └── phase-reports/
│
├── data/
│   ├── raw/
│   ├── staging/
│   ├── processed/
│   └── metadata/
│
├── database/
│   └── README.md
│
├── src/
│   └── behind_the_sales/
│       ├── __init__.py
│       ├── config.py
│       ├── ingestion/
│       ├── profiling/
│       ├── validation/
│       └── utils/
│
├── sql/
│   ├── 00_database_setup/
│   ├── 01_raw/
│   ├── 02_staging/
│   ├── 03_dimensions/
│   ├── 04_facts/
│   ├── 05_marts/
│   └── 06_metrics/
│
├── notebooks/
├── reports/
│   ├── profiling/
│   ├── data-quality/
│   └── business-analysis/
│
├── dashboards/
│   ├── tableau/
│   └── screenshots/
│
├── presentation/
└── tests/
    ├── unit/
    ├── integration/
    └── data_quality/
```

---

## 10. Git and data-handling rules

- Do not commit original Excel source files.
- Do not commit generated DuckDB databases or large generated Parquet files by default.
- Keep useful metadata, manifests, checksums, documentation, SQL, code, tests, and small evidence artifacts in Git.
- Ensure `.gitignore` prevents accidental tracking of raw data, local environments, caches, temporary files, and generated databases.
- Do not delete, rename, overwrite, or move existing user files without approval.
- Do not commit or push unless explicitly instructed.
- Before any Git operation that changes repository history or remote state, explain the action and wait for approval.

---

## 11. Antigravity task execution protocol

Work in small, reviewable tasks. Do not implement an entire phase in one operation.

For every task, follow this protocol:

### A. Before implementation
1. Read relevant project documentation.
2. Inspect the current repository state.
3. Identify dependencies and existing conventions.
4. Restate the task objective and scope.
5. Identify files expected to be created or modified.
6. Identify risks and assumptions.
7. Define test and acceptance criteria.

If a required detail is unknown, inspect the workspace or ask. Do not invent paths, file names, data characteristics, or environment versions.

### B. During implementation
1. Stay within the approved task scope.
2. Prefer small, modular, maintainable changes.
3. Avoid unnecessary dependencies.
4. Keep source data immutable.
5. Add or update tests for implemented behavior.
6. Update documentation to reflect actual behavior.
7. Do not silently change architecture or business definitions.

### C. After implementation
Provide an implementation report containing:

- Task ID and objective.
- Summary of work completed.
- Files created, modified, or deleted.
- Important technical decisions.
- Commands executed.
- Tests executed and their actual results.
- Acceptance criteria: passed, failed, or not tested.
- Evidence and output locations.
- Known issues and outstanding items.
- Recommended next task.

Do not report a test as passed unless it was actually executed and passed.

### D. Review gate
Stop after the report. Wait for the project owner to review and approve the next task.

Use these task statuses:

- `Pending`
- `In Progress`
- `In Review`
- `Done`
- `Blocked`

A task can be marked `Done` only when its acceptance criteria have been verified.

---

## 12. Brainstorming session — what to resolve before implementation

Start by reviewing the project and challenging the proposed plan. Do not simply agree with every decision.

Discuss these topics:

1. **Repository and environment:** What must be inspected before setup? Are there existing files, Git changes, or environment constraints?
2. **Dataset audit:** How should the downloaded workbooks be verified? What source metadata and lineage should be retained?
3. **Architecture:** Is the proposed Python, SQL, DuckDB, Parquet, and Tableau split appropriate? What are the practical integration risks?
4. **Data model:** What grains, dimensions, facts, and relationships are likely to be needed? What must wait until profiling is complete?
5. **Business definitions:** Which KPI definitions are ambiguous or potentially misleading?
6. **Analytical feasibility:** Can each proposed business question be supported by the available fields and observation period?
7. **Testing strategy:** What unit, integration, data-quality, and reconciliation tests should exist at each phase?
8. **Portfolio quality:** What evidence will make the work credible to a Senior Data Analyst hiring manager?
9. **Scope control:** What should explicitly remain out of scope to avoid turning this into a Data Science or ML Engineering project?
10. **Risks and dependencies:** Which decisions need to be made early, and which should wait for actual profiling results?

For each proposed change, explain:
- Current proposal
- Identified issue or opportunity
- Recommended adjustment
- Trade-offs
- Whether owner approval is required

Maintain a distinction between:
- Confirmed project decisions
- Recommendations
- Open questions
- Assumptions awaiting validation

---

## 13. First requested activity: inspection-only reconnaissance

Begin with **Task 00A-0 — Repository & Environment Reconnaissance**.

Inspect only:

### Repository
- Repository root and current structure.
- Git initialization and current branch.
- Git remote configuration.
- Git status and existing commits.

### Development environment
- Operating system.
- Python version.
- Available package manager.
- Existing virtual environment, if any.
- Git availability.
- Existing relevant Python packages.

### Dataset
- Locate the downloaded UCI Online Retail II files within the project workspace or explicitly provided data location.
- Report actual file paths, names, sizes, formats, workbook sheets, and whether both periods are present, if safely inspectable.
- Do not search unrelated directories.

### Constraints
- Do not create, modify, move, or delete files.
- Do not install packages.
- Do not download another copy of the dataset.
- Do not run commands that alter Git history or remote state.
- Do not commit or push.
- Do not modify source data.

### Required response
Return a structured reconnaissance report with:
1. Actual findings.
2. Unverified items.
3. Risks or blockers.
4. Recommended Task 00A-1.
5. Any decisions requiring owner input.

**Stop after the report and wait for approval.**

---

## 14. Definition of project success

The project is successful when a reviewer can:

- Understand the fictional business context and the questions being answered.
- Trace each important metric to a documented definition and SQL implementation.
- Understand the source data, its limitations, and the treatment of anomalies.
- Reproduce the data pipeline and analytical outputs from documented instructions.
- Inspect tests and evidence supporting data quality and metric consistency.
- Navigate Tableau dashboards that answer meaningful business questions.
- Understand the findings, limitations, and recommended actions.
- Review a clean, coherent GitHub repository that demonstrates professional analytical practice.

**The objective is not to maximize the number of files, tools, charts, or techniques. The objective is to produce a defensible, reproducible, business-relevant Senior Data Analyst portfolio project.**
