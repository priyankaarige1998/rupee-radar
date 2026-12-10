# RupeeRadar Phase-Wise Implementation Plan

## 1. Purpose

This implementation plan translates `Docs/architecture.md` into an executable, phase-wise delivery plan for a working RupeeRadar prototype. Each phase has clear objectives, deliverables, implementation tasks, dependencies, validation criteria, and acceptance checks.

The plan follows a modular, local-first approach and prioritizes a complete end-to-end MVP before optional AI or broad bank-format features.

## 2. Delivery Strategy

### 2.1 Recommended MVP

Build the first release using:

- Generic CSV or tabular statement upload
- A Python backend
- Rule-based transaction cleaning and categorization
- A React or simple browser-based dashboard
- SQLite or temporary local storage
- HTML/PDF report export
- Local-only processing as the default

### 2.2 Delivery Principles

- Start with one supported statement format and make it reliable.
- Keep the transaction model stable across all processing stages.
- Make calculations and rules deterministic and testable.
- Preserve original transaction descriptions for auditability.
- Expose data-quality warnings instead of silently making assumptions.
- Avoid external AI services unless explicitly enabled.
- Add advanced formats and features only after the core pipeline is complete.

## 3. Phase 0: Project Foundation

### Objective

Establish the repository, development workflow, core domain models, and implementation conventions.

### Tasks

1. Create the application directory structure.
2. Select and configure the frontend and backend frameworks.
3. Define Python or package dependency management.
4. Configure environment variables and local settings.
5. Create sample and test-data directories.
6. Define coding, formatting, and linting conventions.
7. Add baseline automated test setup.
8. Define supported file formats and limits for the MVP.

### Suggested Structure

```text
RupeeRadar/
├── Docs/
│   ├── problemStatement.txt
│   ├── context.md
│   ├── architecture.md
│   └── implementation_plan.md
├── backend/
│   ├── app/
│   ├── tests/
│   └── fixtures/
├── frontend/
│   ├── src/
│   └── public/
└── README.md
```

### Backend Modules

```text
backend/app/
├── api/
├── models/
├── parsers/
├── cleaning/
├── categorization/
├── recurrence/
├── analytics/
├── insights/
├── reports/
└── storage/
```

### Deliverables

- Initialized backend and frontend projects
- Development and test commands
- Core configuration
- Initial README setup
- Test directories and fixtures

### Exit Criteria

- The backend starts locally.
- The frontend starts locally.
- Automated test discovery works.
- Environment configuration is documented.

## 4. Phase 1: Transaction Foundation

### Objective

Build statement upload, format detection, parsing, cleaning, validation, and the stable transaction model.

### 4.1 Implement the Internal Models

Create models for:

- Upload session
- Raw transaction candidate
- Cleaned transaction
- Data-quality warning
- Processing status
- Recurring payment
- Financial summary
- Generated insight

The cleaned transaction model should include:

- Transaction ID
- Transaction date
- Original description
- Cleaned merchant or description
- Amount
- Income, expense, refund, transfer, or unknown direction
- Category
- Category confidence
- Source row or parser metadata
- Recurring-payment reference
- Review requirement

### 4.2 Upload API

Implement:

- File upload endpoint
- File type validation
- File size validation
- Readability validation
- Processing session creation
- Upload deletion endpoint
- Processing status response

No account details or raw descriptions should be returned in logs or error messages.

### 4.3 CSV and Tabular Parsing

Implement adapters for:

- Generic CSV
- Delimiter detection
- Header normalization
- Separate debit and credit columns
- Signed amount columns
- Date parsing
- Amount and currency parsing

Support configurable or common mappings such as:

- Date / Transaction Date
- Description / Narration / Details
- Debit / Withdrawal
- Credit / Deposit
- Amount
- Balance

The parser should return raw transaction candidates and quality metadata rather than final category or recurring-payment results.

### 4.4 Cleaning Pipeline

Implement:

- ISO date normalization
- Currency and thousands-separator removal
- Decimal amount conversion
- Debit and credit direction resolution
- Refund and reversal recognition
- Duplicate description whitespace removal
- Uppercase and punctuation normalization
- Duplicate transaction detection
- Known payment-prefix removal
- Ambiguous transaction flagging

### 4.5 Data-Quality Handling

Detect and return warnings such as:

- Missing date column
- Missing amount or direction column
- Unsupported format
- Invalid date values
- Invalid amount values
- Ambiguous transaction type
- Duplicate-looking transactions
- Few valid transactions
- Partial parsing success

### Phase 1 Deliverables

- Upload interface and API
- One reliable CSV/table parser
- Transaction model
- Cleaning pipeline
- Data-quality warnings
- Unit fixtures for valid and malformed statements

### Phase 1 Exit Criteria

- A supported statement can be uploaded successfully.
- Valid transactions appear in a structured transaction table.
- Invalid rows do not crash the process.
- Raw and cleaned descriptions are both retained.
- Date and amount formats are normalized.
- Income and expense directions are handled correctly.

## 5. Phase 2: Categorization and Recurrence Detection

### Objective

Convert cleaned transactions into meaningful categories and detect repeated payments.

### 5.1 Merchant Normalization

Implement a normalization layer that:

- Removes common UPI and card prefixes
- Removes transaction references and identifiers
- Consolidates capitalization and punctuation
- Preserves a display name
- Creates a stable normalized merchant key

Example normalized fields:

- Original description
- Cleaned description
- Normalized merchant key
- Display merchant name

### 5.2 Rule-Based Categorization

Implement a prioritized category rule engine.

Initial category order:

1. Salary
2. Rent
3. EMI
4. Subscriptions
5. Bills
6. Investments
7. Food
8. Travel
9. Shopping
10. Other

Each rule should include:

- Matching pattern
- Category
- Priority
- Confidence
- Explanation

### Recommended Rule Sources

- Salary: payroll, employer, salary, wages
- Rent: rent, landlord, housing society, broker
- EMI: loan, EMI, finance, mortgage
- Subscriptions: streaming, cloud, software, membership
- Bills: utility, electricity, water, telecom, broadband, gas
- Investments: SIP, mutual fund, demat, broker
- Food: restaurant, grocery, food delivery
- Travel: airline, railway, cab, fuel, hotel
- Shopping: marketplace, retail, ecommerce

### 5.3 Category Output

Store:

- Final category
- Source: rule or unknown
- Confidence
- Matching explanation
- Optional manual override

Unmatched transactions should default to `Other` and remain reviewable.

### 5.4 Recurrence Detection

Implement deterministic recurrence detection using:

- Normalized merchant key
- Amount similarity
- Date intervals
- Occurrence count
- Frequency family
- Category context
- Description similarity

Suggested frequency detection:

- 7-day interval
- 14-day interval
- 28–31-day interval
- 365-day interval
- Custom interval based on a consistent pattern

### 5.5 Recurrence Output

Each recurring payment should include:

- Merchant or display name
- Category
- Average or typical amount
- Frequency
- First seen date
- Last seen date
- Occurrence count
- Confidence score
- Evidence summary

### 5.6 Validation Dataset

Create synthetic fixtures containing:

- Three or more Netflix-like subscriptions
- Monthly rent
- Monthly EMI
- SIP payments
- Insurance premiums
- Irregular shopping transactions
- Refunds
- Similar names with different merchants

### Phase 2 Deliverables

- Merchant normalization service
- Rule-based category engine
- Category confidence and explanations
- Recurrence detector
- Transaction review metadata
- Synthetic recurrence test fixtures

### Phase 2 Exit Criteria

- Salary, rent, EMI, subscriptions, bills, investments, food, travel, shopping, and other are supported.
- Repeated merchants are identified consistently.
- Recurring records expose frequency, amount, and evidence.
- False positives are minimized enough for a prototype demo.
- Manual or rule-overridden categories can be traced.

## 6. Phase 3: Analytics and Insight Generation

### Objective

Calculate financial metrics and produce at least three human-readable, personalized insights.

### 6.1 Analytics Calculations

Implement:

- Total income
- Total expense
- Savings
- Savings rate
- Statement period
- Monthly spend
- Category totals and percentages
- Largest category
- Biggest transactions
- Recurring-payment commitments
- Frequent merchant totals
- Refund and reversal totals

Savings formula:

```text
Savings = Total Income - Total Expenses
```

Only count validated income and expense transactions. Exclude or separately report transfers. Document refund and reversal behavior.

### 6.2 Edge-Case Rules

- Return zero or unavailable savings rate when income is zero.
- Calculate partial-period totals only within the represented statement period.
- Do not merge different currencies silently.
- Mark insufficient trend data as unavailable.
- Exclude duplicates from totals.
- Present large or negative values consistently.

### 6.3 Insight Types for MVP

Implement at least:

1. Largest category insight
2. Biggest transaction insight
3. Recurring commitment insight
4. Frequent merchant insight
5. Savings or savings-rate insight

Each insight should include:

- Insight type
- Title
- Description
- Supporting metric values
- Confidence or data completeness

### 6.4 Insight Quality Rules

- Use actual transaction amounts and category totals.
- Avoid generic statements when real data exists.
- Explain when an insight is unavailable.
- Do not claim trends without multiple periods.
- Limit claims to the uploaded statement period.

### Example Outputs

- “Food spending was ₹18,450, the largest category this month.”
- “Your largest single transaction was ₹12,000 for Rent.”
- “Recurring subscriptions and EMIs require approximately ₹6,900 per month.”

### Phase 3 Deliverables

- Financial summary service
- Category breakdown calculations
- Top-transaction analytics
- Recurring-payment analytics
- Minimum three insight generators
- Insight tests using synthetic values

### Phase 3 Exit Criteria

- Totals reconcile with cleaned transaction records.
- Summary values update for each upload.
- Category totals sum to the displayed spending total.
- At least three specific insights are generated.
- Missing or insufficient data is handled gracefully.

## 7. Phase 4: Dashboard and Report Interface

### Objective

Present the processing workflow and financial summary in a simple, privacy-conscious interface.

### 7.1 Required Pages or Views

1. Upload view
2. Processing status view
3. Summary dashboard
4. Category breakdown
5. Top transactions
6. Recurring payments
7. Cleaned transaction table
8. Insights panel
9. Report or export view

### 7.2 Upload Experience

The upload view should display:

- Supported formats
- File size limit
- Processing privacy message
- Upload button
- Processing progress
- Clear error or unsupported-format feedback

### 7.3 Dashboard Summary

Display:

- Statement period
- Total income
- Total expenses
- Savings
- Savings rate
- Largest category
- Biggest transaction

### 7.4 Visualizations

Implement:

- Spending-by-category chart
- Income-versus-expense summary
- Recurring-payment list
- Top-five transaction list
- Optional monthly trend chart

Use clear labels and accessible colors. Show empty states when data is unavailable.

### 7.5 Transactions and Review

Provide:

- Cleaned transaction table
- Original description
- Date
- Amount
- Category
- Income or expense direction
- Recurring indicator
- Review warning indicators
- Optional category override

Do not expose account numbers or unrelated balance data unnecessarily.

### 7.6 Report Generation

Create a printable HTML report or PDF containing:

- Statement period
- Income, expenses, and savings
- Category summary
- Top transactions
- Recurring payments
- At least three insights
- Data-quality limitations

Report sharing should support redaction of account numbers and sensitive details.

### Phase 4 Deliverables

- End-to-end upload interface
- Summary dashboard
- Charts and tables
- Cleaned transaction view
- Printable or downloadable report
- Delete-data control

### Phase 4 Exit Criteria

- A user can complete the workflow without technical intervention.
- Summary values are understandable at a glance.
- Insights are visible with supporting numbers.
- The report represents the dashboard accurately.
- Uploaded data can be removed through the UI.

## 8. Phase 5: Privacy, Security, and Hardening

### Objective

Strengthen sensitive-data handling, validate error behavior, and improve deployment readiness.

### 8.1 Security Tasks

- Use TLS for deployed applications.
- Validate file extension, MIME type, size, and content.
- Prevent path traversal and unsafe filenames.
- Generate random upload identifiers.
- Avoid transaction data in URLs and logs.
- Add authentication if sessions are stored server-side.
- Add deletion and configurable retention behavior.
- Redact sensitive fields in shared reports.
- Protect API endpoints against excessive requests.

### 8.2 Privacy Tasks

- Default to local or temporary storage.
- Document if data is stored or sent externally.
- Send only normalized text to any external AI service.
- Exclude account numbers and original descriptions from AI prompts.
- Add a visible data-processing disclosure.
- Implement raw and processed-data deletion.

### 8.3 Robustness Tasks

- Handle malformed CSV files.
- Handle malformed XLSX or PDF input if supported.
- Detect unsupported formats early.
- Add partial-processing and resume behavior where practical.
- Provide consistent API error responses.
- Ensure processing failures do not expose stack traces.

### Phase 5 Deliverables

- Privacy and retention implementation
- Secure upload handling
- Redacted report behavior
- Hardened API error handling
- Deployment configuration

### Phase 5 Exit Criteria

- Sensitive values are absent from application logs.
- Deletion removes raw and derived session data.
- Invalid files cannot crash the application.
- Exported reports do not expose unnecessary account details.
- Local-first processing behavior is clearly communicated.

## 9. Phase 6: Testing and Evaluation

### Objective

Validate correctness, reliability, usability, and privacy behavior across the complete workflow.

### 9.1 Unit Testing

Test:

- Date parsing
- Amount parsing
- Debit and credit handling
- Refund and reversal handling
- Duplicate detection
- Merchant normalization
- Category rules
- Recurrence intervals
- Category totals
- Savings calculations
- Insight text
- Report generation inputs

### 9.2 Integration Testing

Use synthetic fixtures that cover:

- Salary and credits
- UPI transactions
- Card purchases
- Rent
- EMI
- Subscriptions
- SIPs
- Insurance
- Refunds
- Duplicate or malformed rows
- Unsupported input

Run tests from upload through report generation.

### 9.3 Accuracy Metrics

Measure:

- Transaction parsing success rate
- Category precision and recall
- Recurrence precision and recall
- Percentage of valid transactions cleaned
- Correctness of income and expense totals
- Insight completeness
- Unsupported-format recovery
- Processing latency

### 9.4 Usability and Privacy Checks

- Verify the workflow can be completed by a non-technical user.
- Verify empty and partial-data states are understandable.
- Verify no full account number appears in logs or reports.
- Verify deletion removes relevant data.
- Verify external AI processing is off by default.

### 9.5 Release Validation

Create a demo package containing:

- Synthetic bank statements
- Demo screenshots or dashboard preview
- Supported format documentation
- Known limitations
- Privacy behavior
- Setup instructions

### Phase 6 Exit Criteria

- The complete pipeline passes automated tests.
- The demo works on a clean local environment.
- Calculations reconcile with fixture transactions.
- At least three insights are demonstrated.
- The report can be generated and shared.

## 10. Optional Phase 7: Format and AI Extensions

### Objective

Expand supported input formats and optional assistance without weakening the core pipeline.

### Potential Extensions

- XLSX statement support
- PDF text extraction
- Scanned-PDF OCR
- Month-over-month comparisons
- Category override learning
- Merchant normalization dictionary
- Multiple-statement aggregation
- Optional local language model fallback
- Optional external AI categorization
- Confidence explanations for each category
- Budget or overspending alerts
- Scheduled recurring-payment forecasts

### AI Rules

- Keep rule-based categorization as the primary path.
- Use AI only for unmatched or low-confidence transactions.
- Send only sanitized, normalized text.
- Never send account identifiers or unrelated statement fields.
- Require clear consent for external AI processing.
- Store only category and confidence, not AI-generated sensitive metadata.

## 11. Recommended Milestones and Effort Split

The following is an indicative milestone sequence rather than fixed estimates:

| Milestone | Scope |
|---|---|
| M1 | Project setup and transaction model |
| M2 | CSV upload, parsing, cleaning, and validation |
| M3 | Categorization and recurrence detection |
| M4 | Analytics and three or more insights |
| M5 | Dashboard and report export |
| M6 | Privacy controls and hardening |
| M7 | Testing, demo, and final package |

Recommended implementation effort allocation:

- Parsing and cleaning: 25%
- Categorization and recurrence: 20%
- Analytics and insights: 15%
- Dashboard and report: 25%
- Privacy, testing, and hardening: 15%

## 12. Parallel Workstreams

Development can proceed in parallel after the model and API contracts are defined.

### Backend Workstream

- Statement parsing
- Cleaning
- Categorization
- Recurrence
- Analytics
- Reports
- Storage

### Frontend Workstream

- Upload flow
- Processing states
- Dashboard
- Charts
- Transaction table
- Export view
- Privacy controls

### Quality Workstream

- Synthetic fixtures
- Unit tests
- Integration tests
- Accuracy measurements
- Privacy checks
- Demo documentation

## 13. Dependencies and Sequencing

```mermaid
flowchart TD
    P0[Phase 0: Foundation] --> P1[Phase 1: Parsing and Cleaning]
    P1 --> P2[Phase 2: Categories and Recurrence]
    P2 --> P3[Phase 3: Analytics and Insights]
    P1 --> P4[Phase 4: Dashboard and Report]
    P3 --> P4
    P4 --> P5[Phase 5: Security and Hardening]
    P5 --> P6[Phase 6: Testing and Evaluation]
    P6 --> P7[Phase 7: Optional Extensions]
```

Some dashboard work can begin during Phase 1 using mock or fixture data, but production summary values should depend on verified backend calculations.

## 14. Final Deliverable Checklist

Before final submission, confirm:

- [ ] The application accepts a supported bank statement format.
- [ ] Transactions are extracted and cleaned.
- [ ] Dates, amounts, directions, and categories are represented consistently.
- [ ] Expense categories include the required category set.
- [ ] Recurring subscriptions, EMI, rent, SIP, or insurance patterns are identified.
- [ ] Total income, total spend, and savings are displayed.
- [ ] Largest category and biggest transactions are shown.
- [ ] At least three actual, data-based insights are visible.
- [ ] A dashboard or report is available.
- [ ] The report can be printed or downloaded.
- [ ] Unsupported or malformed input is handled gracefully.
- [ ] Uploaded data can be deleted.
- [ ] Privacy behavior is documented.
- [ ] Synthetic fixtures are included for demonstration.
- [ ] Setup and run instructions are included.

## 15. Completion Criteria

The implementation is complete when a user can upload one supported bank statement, receive cleaned and categorized transactions, view income, spending and savings, identify recurring payments, read at least three personalized insights, and export or share a clear summary while understanding any format or data-quality limitations.
