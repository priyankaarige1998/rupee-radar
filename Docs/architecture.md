# RupeeRadar Architecture

## 1. Purpose

RupeeRadar is a prototype personal finance assistant that converts uploaded bank statement data into cleaned transactions, spending categories, recurring-payment information, financial metrics, personalized insights, and a shareable dashboard or report.

The architecture prioritizes:

- A complete upload-to-insights workflow
- Support for a limited set of clearly documented statement formats
- Accuracy and explainability over opaque automation
- Privacy-conscious handling of financial data
- A reusable pipeline that can evolve from a local prototype into a deployed application

This is a recommended implementation architecture based on the project context. The stack is intentionally technology-agnostic.

## 2. Architectural Goals

1. **Modularity:** Parsing, cleaning, categorization, recurrence detection, analytics, and presentation should be independent components.
2. **Determinism:** Core calculations and categorization rules should be reproducible and testable.
3. **Explainability:** Users and evaluators should be able to understand why a transaction was categorized or marked recurring.
4. **Privacy:** Raw statements and account details should be minimized, encrypted or isolated where possible, and not logged unnecessarily.
5. **Fault tolerance:** Invalid files, unsupported formats, ambiguous rows, and parsing failures should produce useful errors without losing valid transactions.
6. **Extensibility:** New statement formats and category or recurrence rules should be addable without redesigning the application.
7. **Prototype usability:** The implementation should prefer a locally runnable, end-to-end system over perfect support for every bank format.

## 3. Recommended System Architecture

```mermaid
flowchart LR
    U[User] --> UI[Web Dashboard]
    UI --> API[Application API]
    API --> UP[Upload and Validation]
    UP --> PA[Format Parser]
    PA --> CL[Transaction Cleaner]
    CL --> CA[Categorization Engine]
    CA --> RD[Recurring Payment Detector]
    RD --> AN[Financial Analytics]
    AN --> IN[Insight Generator]
    IN --> RP[Report and Dashboard Builder]
    RP --> UI

    PA -.->|Unsupported format| ER[Validation Error]
    ER --> UI

    API --> JOB[Temporary Processing Store]
    API --> LOG[Minimal Audit Log]
```

A browser-based frontend is the preferred user interface. It submits statements to an application backend that performs processing synchronously for small prototype files or asynchronously for larger documents. A database is optional for a local prototype, but is useful for session state, generated reports, and privacy-controlled retention.

## 4. Logical Components

### 4.1 Statement Upload Interface

Responsibilities:

- Accept supported file types such as CSV, XLSX, or PDF
- Display file type and size limits
- Validate that the file is readable
- Start parsing and processing
- Show progress and meaningful error messages
- Prevent duplicate uploads where practical
- Provide a way to delete uploaded and derived data

The frontend should not display unnecessary account numbers or full raw descriptions in public pages.

### 4.2 Upload and Validation Service

Responsibilities:

- Verify file type and size
- Reject encrypted or unreadable files
- Strip or isolate document metadata
- Confirm that the document contains recognizable transaction columns or rows
- Enforce a maximum processing size
- Create a temporary processing session identifier

The service should distinguish between:

- Invalid file
- Unsupported bank format
- Missing required columns
- Partially parseable statement
- Valid statement ready for analysis

### 4.3 Statement Format Parser

Each supported format should have a dedicated parser adapter.

Examples:

- CSV parser
- XLSX parser
- PDF text-table parser
- Generic column-based parser

A parser returns a normalized raw transaction candidate model rather than directly applying financial calculations.

```mermaid
flowchart TD
    F[Uploaded Statement] --> D{Detected Format}
    D -->|CSV| CSV[CSV Adapter]
    D -->|Excel| XLS[XLSX Adapter]
    D -->|PDF| PDF[PDF Text/Table Adapter]
    D -->|Unknown| UE[Unsupported Format]
    CSV --> RT[Raw Transaction Candidates]
    XLS --> RT
    PDF --> RT
```

A parser adapter should expose:

- Format identifier
- Header mappings
- Date parsing rules
- Debit and credit extraction rules
- Balance handling
- Row validation rules
- Confidence or quality score

### 4.4 Transaction Cleaning Engine

The cleaning engine converts parser output into a consistent internal format.

Required operations include:

- Normalize dates into a single ISO-compatible representation
- Parse currencies and remove formatting characters
- Convert signed or separate debit/credit values into positive amounts
- Determine whether a transaction is income or expense
- Remove duplicate spaces and control characters
- Normalize uppercase, abbreviations, punctuation, and known merchant prefixes
- Preserve the original description for auditability
- Deduplicate or flag possible duplicate transactions
- Detect credits, refunds, reversals, transfers, and ambiguous entries
- Split or retain unrecognized rows for manual review

Core transaction model:

```text
Transaction
├── transaction_id
├── date
├── original_description
├── cleaned_merchant
├── amount
├── transaction_type: income | expense | transfer | refund | unknown
├── category
├── category_source: rule | model | unknown
├── is_recurring
├── recurrence_type
├── recurrence_frequency
├── recurrence_confidence
├── source_row
└── review_required
```

Do not infer a transaction type only from a positive or negative sign. It must be resolved using statement column mappings and refund or reversal context where available.

### 4.5 Categorization Engine

Categorization can use rule-based matching initially and optionally combine it with an AI or embedding model.

Recommended category order:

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

A rule should include:

- Merchant or description patterns
- Positive or negative amount context
- Optional amount ranges
- Category
- Priority
- Explanation text
- Confidence score

Rule examples include:

- Salary and payroll descriptions → Salary
- Known housing or broker descriptions → Rent
- Loan, EMI, or finance institution descriptions → EMI
- Streaming, cloud, software, and membership names → Subscriptions
- Electricity, water, telecom, broadband, or gas descriptions → Bills
- Mutual fund, SIP, demat, or broker investment descriptions → Investments
- Restaurants, groceries, and food-delivery names → Food
- Airlines, railways, taxis, and fuel names → Travel
- Retail and marketplace names → Shopping

Recommended matching process:

```mermaid
flowchart TD
    T[Cleaned Transaction] --> V{Verified Income or Transfer?}
    V -->|Salary/credit pattern| S[Salary Rules]
    V -->|No| R[High-Confidence Merchant Rules]
    R -->|Match| C[Category]
    R -->|No match| W[Keyword and Pattern Rules]
    W -->|Match| C
    W -->|No match| O[Other]
    C --> E[Store category source and explanation]
```

AI categorization should be optional or used as a fallback. It should receive only normalized text and amount context needed for classification, not account numbers or unrelated personal fields. Results should include a confidence score and should be reviewed if confidence is low.

### 4.6 Recurring Payment Detector

The recurrence detector analyzes merchant similarity, amount similarity, intervals, and repeated patterns.

Potential recurrence types:

- Subscription
- EMI
- Rent
- SIP or insurance payment
- Regular bank transfer
- Other recurring expense

Detection features:

- Normalized merchant identity
- Amount tolerance for minor variations
- Date intervals
- Number of occurrences
- Calendar-day pattern
- Category
- Debit or expense direction

Suggested base algorithm:

1. Group transactions by normalized merchant or semantic merchant key.
2. Reject unrelated low-frequency or single-occurrence groups.
3. Compute date intervals between consecutive transactions.
4. Identify interval families such as 7, 14, 30, or 365 days.
5. Compare transaction amounts within a configurable tolerance.
6. Apply category and description penalties or bonuses.
7. Assign a recurrence confidence score.
8. Return the detected frequency and evidence.

Example recurrence record:

```text
RecurringPayment
├── merchant_key
├── display_name
├── category
├── average_amount
├── frequency
├── occurrence_count
├── first_seen
├── last_seen
├── confidence
└── evidence
```

A record should not be classified solely by equal amounts or recurring dates. The system should support explainable evidence and human review for uncertain matches.

### 4.7 Financial Analytics Service

The analytics service produces statement-level and period-level aggregates.

Metrics:

- Total income
- Total expenses
- Savings
- Savings rate
- Monthly spend
- Monthly income
- Category totals
- Category percentages
- Largest category
- Biggest transactions
- Recurring payment commitment
- Merchant frequency
- Refund or reversal totals

Savings should default to:

```text
Savings = Total Income - Total Expenses
```

Transfers should not be counted as income or expenses unless explicitly resolved. Refunds and reversals should be excluded from expense totals or applied according to a documented rule.

For a period with no income or an invalid period, the analytics service should return zero or unavailable values rather than divide by zero.

### 4.8 Insight Generator

The system must produce at least three personalized insights for a dashboard or report.

Each insight should contain:

- Insight type
- Human-readable title
- Description with actual amount or transaction context
- Supporting data
- Confidence or completeness state

Example generators:

- Largest category insight
- Biggest transaction insight
- Monthly or category change insight
- Recurring commitment insight
- Frequent merchant insight
- Savings-rate insight
- Subscription concentration insight

Generated text should use actual uploaded values. Generic fallback text should be used only when sufficient data is unavailable and should clearly indicate that limitation.

### 4.9 Report and Dashboard Builder

The builder formats analytics and insights for presentation.

Recommended dashboard sections:

- Statement period
- Total income, spend, and savings cards
- Savings-rate indicator
- Spending by category chart
- Biggest transactions table
- Recurring payment list
- Personalized insights
- Cleaned transaction table
- Data-quality warnings

A PDF or printable HTML report is recommended for sharing. Public sharing should redact account numbers and unnecessary merchant identifiers when appropriate.

## 5. API and Processing Design

### 5.1 Proposed Endpoints

```text
POST   /api/uploads
GET    /api/uploads/{id}/status
POST   /api/uploads/{id}/process
GET    /api/uploads/{id}/transactions
GET    /api/uploads/{id}/recurring
GET    /api/uploads/{id}/summary
GET    /api/uploads/{id}/insights
GET    /api/uploads/{id}/report
DELETE /api/uploads/{id}
```

Endpoints may be implemented as server functions or library calls in a single prototype instead of separate microservices.

### 5.2 Processing States

```mermaid
stateDiagram-v2
    [*] --> Uploaded
    Uploaded --> Validating
    Validating --> Parsing: Valid
    Validating --> Failed: Invalid or unsupported
    Parsing --> Cleaning
    Cleaning --> Categorizing
    Categorizing --> RecurrenceDetection
    RecurrenceDetection --> Analytics
    Analytics --> Completed
    Parsing --> Partial: Some rows parsed
    Partial --> Cleaning
    Completed --> [*]
    Failed --> [*]
```

### 5.3 Asynchronous Processing

For prototype-sized statements, processing may remain synchronous. Asynchronous processing is recommended for PDFs or statements with many transactions.

An asynchronous design can use:

- Upload session record
- Queue or background task
- Processing status API
- Temporary result storage
- Periodic polling or server-sent updates

## 6. Data Model

### 6.1 Upload Session

```text
UploadSession
├── upload_id
├── original_filename
├── file_hash
├── format_type
├── upload_time
├── processing_status
├── statement_period_start
├── statement_period_end
├── data_quality_score
└── deletion_status
```

### 6.2 Parsed Transaction

```text
ParsedTransaction
├── transaction_id
├── upload_id
├── date
├── description
├── cleaned_description
├── amount
├── direction
├── category
├── category_confidence
├── source_row
├── recurring_payment_id
└── needs_review
```

### 6.3 Summary

```text
FinancialSummary
├── upload_id
├── period_start
├── period_end
├── total_income
├── total_expenses
├── savings
├── savings_rate
├── category_totals
├── top_transactions
├── recurring_payments
├── generated_at
└── methodology_version
```

### 6.4 Data Retention

Prototype storage options:

- In-memory processing with no persistence
- Temporary local database
- Session-scoped storage
- Authenticated, server-side database for a deployed version

For a privacy-conscious prototype, the default should be temporary processing and explicit deletion. Sensitive fields should not be placed in URLs or analytics events.

## 7. Data Privacy and Security Architecture

Recommended controls:

- TLS for deployed network communication
- Strict file upload size and extension validation
- Malware or unsafe archive checks where relevant
- No account numbers or statement data in application logs
- Minimal client-side persistence
- Access control for persisted reports
- Random, non-guessable session identifiers
- Explicit delete operation for raw and processed data
- Configurable retention period
- Redaction in downloadable or shared reports
- Separate parsing and AI prompts from account-identifying fields

PDF and image OCR flows require additional warnings because OCR is less reliable and may accidentally capture unrelated document text.

## 8. Technology Options

The following is a practical reference stack; alternatives are acceptable under the project's open technology constraint.

| Layer | Recommended Option | Alternative |
|---|---|---|
| Frontend | React or Next.js | Streamlit, Vue, or plain HTML |
| Backend | Python FastAPI | Node.js, Flask, or Django |
| CSV/XLSX parsing | Pandas/OpenPyXL | Native parser libraries |
| PDF parsing | PDF text extraction library | OCR fallback for scanned statements |
| Categorization | Rule engine with optional ML | Embedding or local language model |
| Recurrence detection | Deterministic interval and similarity rules | Hybrid supervised model |
| Analytics | Python data calculations | SQL aggregations |
| Storage | SQLite or local temporary storage | PostgreSQL |
| Visualization | Recharts or Chart.js | Native frontend charts |
| Report export | HTML-to-PDF or PDF library | CSV/JSON export |

A modular Python backend is suitable for demonstrating parsing and analytics quickly.

## 9. Deployment Architectures

### 9.1 Local Prototype

```mermaid
flowchart LR
    B[Browser] --> F[Frontend]
    F --> A[Local API]
    A --> P[Processing Pipeline]
    P --> T[(Temporary Local Storage)]
```

This is the simplest privacy-conscious option. Uploaded files remain on the user's machine and no external AI provider receives personal statement data.

### 9.2 Single-Service Web Deployment

```mermaid
flowchart LR
    U[User] --> W[Web Application]
    W --> A[API and UI Server]
    A --> P[Processing Pipeline]
    P --> D[(Session Database)]
    P --> O[(Optional Object Storage)]
```

The frontend and backend may be deployed as one service or as separate components. Raw files should be deleted after processing or after the configurable retention period.

### 9.3 Privacy-Conscious AI Extension

External AI services should be optional. If enabled:

- Send only cleaned, normalized merchant text
- Exclude account numbers and original sensitive descriptions
- Document where data is sent
- Obtain explicit consent where appropriate
- Support a local or rule-only fallback

## 10. Error Handling and Data Quality

The system should expose data-quality information instead of silently producing inaccurate insights.

Examples:

- `unsupported_format`
- `missing_date_column`
- `missing_amount_column`
- `date_parse_warning`
- `ambiguous_transaction_direction`
- `duplicate_transaction_detected`
- `few_rows_found`
- `insufficient_data_for_recurrence`
- `insufficient_data_for_trend`

The UI should distinguish:

- Processing failure
- Partial parse success
- Successfully parsed transaction
- Requires manual review
- High-confidence analysis

## 11. Testing Strategy

### 11.1 Unit Tests

Test:

- Date parsing and normalization
- Amount and currency parsing
- Debit/credit direction handling
- Duplicate detection
- Category rule matching
- Recurrence interval calculation
- Savings and category totals
- Refund and reversal handling
- Insight text formatting

### 11.2 Integration Tests

Test the complete upload-to-dashboard workflow using fixture statements containing:

- Salary and other credits
- UPI merchant descriptions
- Card purchases
- Rent or EMI payments
- Subscriptions
- Investments
- Refunds and reversals
- Unknown or malformed rows

### 11.3 Format Tests

Maintain representative CSV, XLSX, and PDF fixtures for each supported format. Do not expose real financial statements in test files; use synthetic and anonymized data.

### 11.4 Evaluation Tests

Measure:

- Parsing accuracy
- Category precision and recall
- Recurrence detection precision and recall
- Percentage of valid transactions successfully cleaned
- Insight completeness
- Unsupported-format recovery
- Processing latency
- Privacy behavior

## 12. MVP Scope

The initial prototype should include:

1. CSV or generic tabular upload
2. Transaction extraction and cleaning
3. Rule-based categorization
4. Monthly income and spending calculations
5. Category breakdown
6. Top transaction list
7. Basic recurring-payment detection
8. At least three personalized insights
9. Dashboard and HTML/PDF report export
10. Delete uploaded data operation

Optional MVP extensions:

- XLSX and PDF support
- User corrections for category labels
- A merchant normalization dictionary
- Recurrence confidence labels
- Month-over-month comparisons
- Local AI-assisted categorization
- Multi-statement aggregation

## 13. Implementation Sequence

### Phase 1: Transaction Foundation

- Define the internal transaction model
- Implement one supported statement format
- Create cleaning and validation functions
- Build fixtures and unit tests

### Phase 2: Classification and Recurrence

- Implement category rules
- Add merchant normalization
- Implement recurring-payment detection
- Create review and confidence fields

### Phase 3: Analytics and Insights

- Implement summaries and monthly calculations
- Generate category and top-transaction data
- Generate at least three insight types
- Define edge-case behavior

### Phase 4: User Interface

- Build upload and processing screens
- Create summary cards and charts
- Add cleaned transaction and recurring-payment views
- Build exportable report view

### Phase 5: Hardening

- Add privacy controls and deletion
- Test unsupported formats and malformed data
- Add data-quality messages
- Document supported formats and calculation rules

## 14. Acceptance Criteria

The architecture is suitable when a user can:

- Upload a supported statement
- Receive cleaned and categorized transactions
- View income, expenses, and savings
- View the largest category and biggest transactions
- See recurring subscriptions or EMIs
- Receive at least three data-based insights
- Export or share a summarized report
- Understand any parsing limitations or data-quality warnings
- Delete uploaded financial data

## 15. Key Architectural Decisions

| Decision | Recommendation |
|---|---|
| Primary processing model | Pipeline-based and modular |
| Parsing strategy | Adapter pattern for supported formats |
| Categorization strategy | Deterministic rules first, AI fallback optional |
| Recurrence detection | Transparent interval and similarity scoring |
| Storage | Temporary/local-first for prototype |
| Insight generation | Template-based with actual metrics, optional AI enhancement |
| Report delivery | Dashboard plus downloadable HTML/PDF |
| Scope | One or two high-quality statement formats before broad format support |

## 16. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Messy merchant descriptions | Preserve original text and use normalization rules |
| Wrong category assignment | Store category source and confidence; support overrides |
| False recurring-payment matches | Require repeated occurrences, interval consistency, and evidence |
| Ambiguous debit/credit conventions | Parser mappings and explicit direction rules |
| PDF extraction inaccuracies | Support text extraction first and clearly label OCR uncertainty |
| Sensitive data exposure | Local-first processing, redaction, logging restrictions, deletion |
| Overreliance on external AI | Rule-based fallback and no-sensitive-field prompts |
| Unsupported bank formats | Detect unsupported input early and communicate the limitation |
| Inaccurate month calculations | Define period boundaries and handle partial statement months |

## 17. Summary

RupeeRadar should use a modular, local-first pipeline that transforms raw statement data through validation, parsing, cleaning, categorization, recurring-payment detection, analytics, insight generation, and report presentation.

The core architectural principle is that every derived result should be traceable to cleaned transaction data and that every financial conclusion should use transparent calculations. The prototype can begin with one statement format and rule-based processing, then expand format support and optional AI-assisted features without changing the central transaction model or workflow.
