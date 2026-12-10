# RupeeRadar Edge-Case and Corner-Case Guide

## 1. Purpose

This document defines expected behavior for unusual, ambiguous, malformed, or privacy-sensitive scenarios identified by the RupeeRadar architecture and implementation plan.

The system should prefer:

- A visible warning over a silent assumption
- A recoverable partial result over complete failure
- A deterministic rule over an invented value
- Original source data preservation for auditability
- Conservative recurrence and category confidence
- Local-first and privacy-conscious processing

## 2. Upload and File Validation

| Edge case | Expected behavior |
|---|---|
| No file selected | Reject the request and explain that a statement is required. Do not start processing. |
| Empty file | Return `invalid_file` and do not create a transaction list. |
| Unsupported extension | Return `unsupported_format` and list supported formats. |
| Valid extension with incorrect content | Verify file content or magic bytes; report `invalid_file` rather than relying only on extension. |
| File larger than configured limit | Reject before parsing and display the maximum accepted size. |
| Password-protected PDF or XLSX | Return `encrypted_or_unreadable_file`; do not attempt to guess credentials. |
| Corrupted CSV/XLSX/PDF | Return a parsing failure with a safe, non-technical summary. |
| PDF containing scanned text | Mark OCR/scan uncertainty and only process rows with sufficient confidence. |
| PDF with multiple statements or accounts | Detect ambiguous scope, reject or isolate account/period sections for review. |
| Statement with no recognizable transaction table | Return `missing_transaction_columns` or `unsupported_format`. |
| Statement in an unknown locale or currency | Report unsupported locale/currency instead of silently converting values. |
| Duplicate upload of the same statement | Detect the file hash and offer reuse or duplicate confirmation. |
| Duplicate upload with the same file hash but changed name | Reuse only after explaining that the content is identical. |
| Upload interrupted or cancelled | Clean temporary partial files and mark the session cancelled. |
| Concurrent uploads for one session | Prevent conflicting processing; process through a single owner or job state. |
| Invalid or expired upload session ID | Return a not-found or expired-session response. |
| Delete requested during processing | Cancel or mark processing obsolete and remove raw and derived data where practical. |

## 3. Format and Header Detection

| Edge case | Expected behavior |
|---|---|
| Missing headers | Attempt positional parsing only for a documented format; otherwise return an error. |
| Extra or unexpected columns | Ignore documented extras and preserve unknown fields for review. |
| Repeated headers or header merged across rows | Select the best candidate header row and flag uncertain mappings. |
| Header translated or renamed | Support only configured aliases; do not silently guess unknown meanings. |
| Mixed separators or encodings | Detect common delimiters and UTF encodings; reject if decoding remains ambiguous. |
| CSV with unescaped commas or newline characters | Use robust CSV parsing and route malformed rows to review. |
| XLSX with merged cells | Preserve visible values safely and document that merged layouts may parse inconsistently. |
| XLSX with formula cells | Use cached values when available; mark formula-dependent values as uncertain if no value exists. |
| XLSX with hidden rows or sheets | Process only the selected or transaction-relevant sheet; do not inspect unrelated sheets automatically. |
| PDF text ordered incorrectly | Use table-aware extraction or retain source position; avoid joining unrelated columns. |
| Header has both debit and credit fields | Parse both separately and verify that only one direction is populated per row. |
| Header has only an ambiguous `Amount` field | Infer direction using sign or transaction context; never rely on sign alone if another indicator exists. |
| Statement has an opening/closing balance column | Preserve or validate balances, but do not count balances as transactions. |
| Totals or summary rows appear among transactions | Exclude summary rows and flag them as non-transaction rows. |
| Page headers repeat on every PDF page | Deduplicate repeated headers before transaction parsing. |
| Page footers or disclaimer text appear in rows | Exclude footer text and avoid categorizing it as an expense. |

## 4. Date Parsing

| Edge case | Expected behavior |
|---|---|
| Missing date | Mark the transaction for review and exclude it from period totals. |
| Ambiguous date format such as `01/02/2026` | Use format metadata or a configured locale. If uncertain, flag the row rather than selecting a date arbitrarily. |
| Unsupported date format | Mark `date_parse_warning` and retain the original text. |
| Invalid date such as `31/02/2026` | Reject date normalization and keep the row unassigned to a period. |
| Blank year or rolling date | Do not infer silently unless the statement period provides an unambiguous value. |
| Timestamp or time included | Normalize to the transaction date and preserve time separately if supported. |
| Future-dated transaction | Include it only if it is a clearly valid future-scheduled transaction; otherwise mark for review. |
| Transactions outside the declared statement period | Include with a period warning or route to manual review instead of silently mixing periods. |
| Mixed date formats in one statement | Apply one parser first, fallback parsers second, and flag mixed-format rows. |
| Duplicate transaction date and amount | Deduplicate only with strong evidence, as identical purchases may be legitimate. |
| Leap-day transaction | Parse with standard calendar rules. |
| Month-end or timezone date shift | Use the transaction date as provided and avoid timezone conversion unless the source requires it. |

## 5. Amount and Currency Parsing

| Edge case | Expected behavior |
|---|---|
| Missing amount | Mark for review and exclude from totals. |
| Amount with commas, rupee symbols, or decimal separators | Parse according to the configured locale and use decimal arithmetic. |
| Both comma and dot present | Interpret from locale rules and reject ambiguous values. |
| Negative and positive amounts | Resolve direction from explicit debit/credit columns plus sign context. |
| Separate debit and credit columns with both populated | Mark the row ambiguous and do not count it twice. |
| Amount zero | Record it when valid, but exclude it from category spending and recurrence commitments unless it represents a meaningful record. |
| Extremely large or small amount | Preserve precision and display a data-quality warning if outside configured limits. |
| Floating-point rounding | Use decimal or integer minor-unit arithmetic for totals. |
| Currency code or symbol missing | Mark currency unavailable or use one documented statement currency. Never infer another currency silently. |
| Mixed currencies in one statement | Separate or reject aggregation and avoid adding unlike currencies. |
| Multiple locale decimal formats | Keep a format-specific parser and prevent a dot/comma mismatch. |
| Amount already in lakhs or millions | Display without hidden conversion and document the source-unit assumption. |

## 6. Transaction Direction and Type

| Edge case | Expected behavior |
|---|---|
| Credit that is not salary | Classify it as income or credit, not Salary, unless description rules confirm salary or payroll. |
| Debit that appears positive | Use column direction and sign conventions consistently. |
| Salary refund or reversed salary credit | Classify as reversal/refund and exclude or reverse according to the documented rule. |
| Bank transfer | Classify as transfer rather than income or expense unless the transfer type can be resolved. |
| UPI transfer to a person | Categorize as expense or transfer based on source-direction data and available context. |
| Credit card payment to the card account | Classify as transfer and exclude from spending to avoid double counting. |
| Refund or chargeback | Apply a net refund rule or store the refund separately; do not treat it as a normal purchase. |
| Reversal with the original transaction | Match the original transaction when possible and prevent the original plus reversal from inflating spend. |
| ATM withdrawal | Categorize as cash withdrawal or transfer rather than guessing spending categories. |
| Cheque deposit or cleared cheque | Classify as income/credit only if it is a confirmed credit. |
| Failed or pending transaction | Exclude pending entries from completed totals or identify them separately. |
| Cancelled order | Exclude cancelled or reversed transactions from spend. |
| Split payments | Treat each source row as a transaction unless there is strong evidence that it is a duplicate entry. |

## 7. Duplicate and Repeated Transactions

| Edge case | Expected behavior |
|---|---|
| Exact duplicate rows | Detect and count once while preserving duplicate evidence. |
| Duplicate row separated by minor time or description differences | Flag for review rather than assuming a duplicate. |
| Multiple identical subscriptions for the same merchant | Preserve separate transactions and do not merge without a stable account or plan identifier. |
| Two transactions with same amount on the same day | Do not remove solely on equal date and amount. |
| Refund row with same amount as purchase | Link it to the purchase if identifiable and subtract or net it according to summary rules. |
| Bank fees repeated monthly | Classify as Bills and evaluate recurrence separately. |
| Duplicate PDF table rows at page boundaries | Merge or remove only complete repeated transaction blocks. |

## 8. Merchant Cleaning and Normalization

| Edge case | Expected behavior |
|---|---|
| Merchant name contains UPI transaction ID | Strip identifiers and preserve original text separately. |
| Short merchant names or acronyms | Use high-confidence rules and avoid assigning unsupported categories. |
| Same merchant shown with multiple names | Normalize to a stable merchant key for recurrence and frequency analysis. |
| Names with accidental spelling differences | Use conservative similarity; avoid merging unrelated merchants. |
| Merchant name containing only a bank or transfer code | Return `unknown`/`Other` unless a reliable mapping exists. |
| Number or emoji in merchant name | Clean presentation text while preserving a technical normalized key. |
| Merchant name contains a person's name | Prefer Transfer or Other rather than guessing a category. |
| Description contains two merchant names | Flag low-confidence categorization and do not choose blindly. |
| Foreign merchant name or address | Support English normalization where possible and otherwise fall back to Other. |
| Rebranded merchant | Use alias mappings and explain merged identity if recurrence spans brands. |

## 9. Categorization

| Edge case | Expected behavior |
|---|---|
| Keyword appears in an irrelevant context | Apply priority and context rules; do not match keywords only by substring. |
| Transaction could belong to multiple categories | Choose the highest-confidence rule or route to review. |
| Similar merchant name maps to different categories | Include amount, direction, and category context in the final match. |
| Unknown merchant | Assign Other and record category source as unknown. |
| Refund of a categorized purchase | Preserve category context or exclude the refund from category spend according to netting rules. |
| Investment debit such as SIP | Categorize as Investments rather than expense unless the product explicitly defines savings differently. |
| EMI contains merchant and loan-provider text | Prioritize EMI rules over a generic bank or financial category. |
| Rent paid to a person | Categorize only with strong description or repeat-pattern evidence; otherwise mark review. |
| Food delivery versus restaurant | Categorize both under Food. |
| Fuel, taxi, and airfare | Categorize under Travel. |
| Utility payment to a third-party app | Categorize under Bills if the service context is clear. |
| Salary credit with unusual description | Use strict salary patterns and low confidence for ambiguous payroll credits. |
| Cash withdrawal later followed by spending | Neither original nor unknown cash-spending details should be fabricated. |
| Category rule changed after prior processing | Store rule or methodology version and optionally reprocess the statement. |
| User overrides a category | Preserve the override and do not overwrite it during later rule reruns unless explicitly requested. |

## 10. Recurring Payment Detection

| Edge case | Expected behavior |
|---|---|
| Only one occurrence | Do not mark it recurring. |
| Two occurrences | Mark provisional or low confidence with clear evidence. |
| Three occurrences with irregular intervals | Use consistency scoring and avoid a strong monthly claim. |
| Missing one monthly payment | Detect a recurring pattern if remaining interval evidence is sufficient. |
| Amount changes slightly | Use configurable amount tolerance and show average or typical amount. |
| Amount changes significantly | Mark low confidence or split into separate periods. |
| Amount differs every month by design | Detect merchant recurrence by interval and context, but label amount variability. |
| Merchant appears twice monthly | Do not automatically mark as monthly; inspect interval distribution. |
| Similar merchant names with unrelated entities | Require conservative normalized merchant identity and reference similarity. |
| Common merchant such as a bank or payment app | Avoid recurrence false positives without category or description evidence. |
| Rent paid with slightly different descriptions | Normalize landlord names cautiously and require repeated interval evidence. |
| EMI, insurance, and SIP | Classify the recurrence type by category and description context. |
| Annual subscription | Detect a 365-day interval with enough evidence rather than dividing by 12 unless explicitly defined. |
| Weekly or quarterly billing | Support 7-day and 90-day families or clearly label custom intervals. |
| Statement duration shorter than the recurrence interval | Return insufficient data rather than guessing. |
| Subscription cancelled or discontinued | Report the latest known recurrence but add a recency or status warning if possible. |
| Refund or reversal included in recurrence group | Exclude reversals from recurring debit commitment calculations. |
| Planned payment in the future | Do not include future entries as actual historical recurring payments. |

## 11. Analytics and Calculations

| Edge case | Expected behavior |
|---|---|
| No transactions | Return a valid empty summary and no fabricated percentages or insights. |
| No income | Set income to zero and report savings rate as unavailable rather than dividing by zero. |
| No expenses | Set spending and category totals to zero. |
| Negative savings | Display a negative savings value and explain that expenses exceed income in the statement period. |
| Savings before refunds | Document whether refunds are deducted before savings is calculated. |
| Income and expense in different currencies | Do not aggregate; return currency-specific or unavailable values. |
| Partial statement month | Mark period as partial and avoid calling the data a complete-month summary. |
| Month contains zero expenses but savings is positive | Generate no spending-category insight where there is no category total. |
| Category total should equal total spend | Reconcile category totals with the reported expense total and flag rounding or excluded rows. |
| Largest category is tied | Present all tied categories or apply a documented stable tie-break. |
| Biggest transaction is a transfer | Exclude transfers from expense ranking or clearly label it as an account transfer. |
| Biggest transaction is a refund | Exclude refunds from top spending unless the UI explicitly reports net transactions. |
| Duplicate transactions remain after cleaning | Exclude from totals and show duplicate warning if a duplicate is likely. |
| Unknown or unclassified transaction | Include it in total spending but keep it in Other or review state if the category is not confirmed. |
| Average monthly spend with one month | Return a single-period average only if clearly labeled. |
| Month-over-month comparison with unequal periods | Compare only complete periods or normalize and label partial periods. |
| Statement contains a leap month or unusual period | Use exact date boundaries rather than fixed 30-day assumptions. |
| No enough data for recurring commitment | Report no commitment estimate and use a low-confidence state. |

## 12. Insight Generation

| Edge case | Expected behavior |
|---|---|
| Insufficient data for a category insight | Suppress the insight or state that insufficient data is available. |
| Largest category is also only 1% of spending | Generate the insight only when there are enough records; do not imply concern from a small category. |
| No recurring payments detected | Explicitly state that no recurring payments could be identified with confidence. |
| Same top transaction appears as refund and purchase | Avoid ranking the refund as spending or explain net behavior. |
| Insight could reveal an account number or unnecessary detail | Redact identifiers and preserve only the category or merchant name needed for the insight. |
| Insight text templates fail for locale values | Use a locale-aware currency formatter and fallback text. |
| Contradictory metrics | Stop insight generation and report a calculation warning. |
| Trend is based on only two partial periods | Mark the trend as incomplete. |
| AI insight provider unavailable | Fall back to deterministic template-based insights. |
| AI output is not supported by uploaded transaction values | Reject or regenerate the insight using verified computed fields. |
| AI output includes invented merchant or amount | Never display it; keep AI results confined to supporting narrative fields or verified data. |

## 13. Dashboard and Report Rendering

| Edge case | Expected behavior |
|---|---|
| Chart data is empty | Show an empty state rather than an empty or misleading chart. |
| Category percentage totals do not reach 100% | Label based on expense categories and round values consistently. |
| Long merchant names | Truncate visually and retain an accessible full value. |
| Very large number or tiny percentage | Use consistent compact and full formatting. |
| Currency has no local display formatting | Use a clear code such as `INR` and fallback formatting. |
| Browser loses network while processing | Retain processing state and allow status polling or retry. |
| Processing takes longer than expected | Show progress or remain in processing state; do not repeat the upload automatically. |
| Report requested before processing completes | Return a processing state or disable export until completion. |
| PDF generation fails | Offer printable HTML or JSON/CSV export. |
| Browser print layout is missing charts | Provide table summaries as a print-friendly fallback. |
| Shared report contains account details | Apply redaction rules before export or sharing. |
| Same report reopened after deletion | Return expired or unavailable report state. |

## 14. Privacy and Security

| Edge case | Expected behavior |
|---|---|
| Account number appears in uploaded file | Mask or exclude it from derived models and logs where feasible. |
| Transaction description contains phone number or identifier | Apply sensitive-field detection or preserve only for local review, never in public logs. |
| User attempts to share a public report URL | Require consent and redact sensitive fields before generating a share link. |
| External AI service is enabled | Explicitly disclose sending data and send only sanitized normalized fields. |
| User withdraws consent or deletes data | Delete raw and derived records and invalidate report or API access. |
| Server log contains the uploaded filename | Minimize filename logging and exclude account/transaction details. |
| Session ID appears in browser URL | Prefer random opaque session IDs and avoid sensitive content in URLs. |
| Deleted file remains in temporary storage | Include temporary and cache cleanup in deletion logic. |
| Database backup retains deleted data | Document backup retention or remove personal data according to policy. |
| Automated AI prompt log stores personal text | Disable prompt retention or sanitize prompts before logging. |
| Malicious file contains embedded scripts or links | Do not render raw file content as HTML or execute embedded content. |

## 15. Storage and Processing Failures

| Edge case | Expected behavior |
|---|---|
| Database unavailable | Return a temporary processing failure without exposing stack traces. |
| Temporary storage fills up | Reject new large uploads and clean completed temporary sessions according to policy. |
| Processing job crashes | Mark session as failed and allow retry without duplicating transactions. |
| Worker restarts during processing | Make processing stages idempotent and restore or re-run safely. |
| Partial output is written | Use atomic result replacement or versioned processing output. |
| Cache contains stale summary after category override | Invalidate summary, insights, and report caches after mutation. |
| File is deleted while parser is reading | Cancel safely and report a session/file unavailable state. |
| Process timeout for large PDF | Return partial or timeout status and offer retry or a smaller file. |

## 16. API and Error Handling

| Edge case | Expected behavior |
|---|---|
| API receives malformed JSON | Return a validated bad-request response. |
| API receives an unsupported HTTP method | Return a method-not-allowed response. |
| User requests too many uploads | Apply rate limiting and display a retry message. |
| Status endpoint called before upload completes | Return uploaded or validating state. |
| Report requested for unsupported or failed session | Return not-ready or failed-processing state. |
| Same API operation retried | Make processing and deletion idempotent where possible. |
| Internal parser exception | Catch at component boundaries and return a safe error code. |
| Error message includes sensitive description | Sanitize all parser and API errors. |

## 17. Test Matrix

Every release should include automated fixtures or test cases for:

- Valid CSV with signed amounts
- Valid CSV with separate debit and credit columns
- CSV with mixed capitalization and spaces
- CSV with unknown or missing headers
- CSV with malformed and extra rows
- XLSX with hidden and extra sheets
- Password-protected or corrupted PDF
- Scanned PDF
- Multiple currencies
- Mixed date formats
- Missing date or amount
- Duplicate purchase rows
- Refund and reversal pairs
- Card payments and bank transfers
- Salary credit and other credits
- Rent and EMI
- Subscription and insurance payments
- SIP or investment transactions
- Unknown merchant transactions
- Two-transaction recurrence sample
- Monthly recurrence with a missing month
- Annual and weekly recurrence samples
- Single-month and partial-month analytics
- Zero-income and zero-expense summaries
- Negative savings
- Empty statement
- Unsupported format
- Delete during processing
- Data deletion after report generation
- External-AI unavailable fallback

## 18. Severity Classification

| Severity | Definition | Required behavior |
|---|---|---|
| Critical | Produces incorrect financial totals or exposes sensitive data | Block processing or export until fixed; add strict tests and warnings. |
| High | Fails core categorization, recurrence, or parsing behavior | Prevent misleading output and show an explicit limitation. |
| Medium | Degrades insight quality or usability | Continue with lower-confidence data and clear messaging. |
| Low | Formatting or minor presentation issue | Correct without changing financial calculations. |

## 19. Acceptance Rules

An edge case is handled successfully when it satisfies all applicable conditions:

- It does not crash the processing pipeline.
- It does not silently invent missing financial values.
- It does not expose sensitive fields in logs or public output.
- It preserves valid transactions that can be safely processed.
- It returns a clear status, warning, or review state.
- It uses documented handling for refunds, reversals, transfers, and currencies.
- It reconciles category totals and summary metrics.
- It does not overstate recurrence or trend confidence.
- It supports deletion or cancellation of temporary data.
