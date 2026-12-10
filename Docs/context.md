# RupeeRadar Project Context

## Source

This document summarizes the project requirements from `Docs/problemStatement.txt`.

## Project Overview

RupeeRadar is an AI-powered personal finance assistant that converts raw bank statement data into clear, useful spending insights. It is intended to help working professionals understand transactions, categories, recurring payments, savings, and overall financial behavior through a simple dashboard or report.

The project should prioritize a working end-to-end prototype over support for every possible bank statement format.

## Problem Statement

Working professionals generate many monthly transactions across UPI, cards, bank transfers, subscriptions, EMIs, rent, shopping, food delivery, travel, and investments. Bank statements contain this information, but transaction descriptions are often messy, inconsistent, and difficult to categorize manually.

RupeeRadar should turn this raw statement data into meaningful personal finance insights that answer:

- What are my biggest spending categories?
- How much did I spend this month?
- Which transactions are recurring subscriptions or EMIs?
- What was my biggest transaction?
- What are the top insights from my spending behavior?

## Core Objectives

The application should:

1. Accept bank statement data as input.
2. Extract and clean transactions into a structured format.
3. Categorize transactions into meaningful categories.
4. Detect recurring payments.
5. Calculate important financial metrics.
6. Generate human-readable, personalized insights using actual transaction amounts.
7. Present results through an easy-to-use dashboard or downloadable report.

## Supported Transaction Categories

The prototype should support at least:

- Food
- Travel
- Shopping
- Bills
- EMI
- Subscriptions
- Salary
- Rent
- Investments
- Other

## Expected Transaction Data

Raw statement data should be processed into a consistent transaction structure containing, as applicable:

- Transaction date
- Cleaned or standardized merchant/description
- Original transaction description
- Amount
- Transaction type: income or expense
- Assigned category
- Recurring-payment indicator
- Recurrence details, such as frequency or detected pattern

The implementation should handle real-world noisy descriptions, inconsistent capitalization, abbreviations, payment identifiers, and merchant-name variations.

## Recurring Transaction Detection

The solution should identify recurring payments, including:

- Subscriptions
- EMIs
- Rent
- SIPs
- Insurance payments
- Other regular fixed or recurring transfers

Detection may use merchant similarity, amount similarity, and repeated dates or intervals. The prototype should clearly indicate the identified recurring payment and its confidence or pattern where appropriate.

## Financial Metrics

The application should calculate:

- Total income
- Total spending
- Savings
- Category-wise spending totals
- Biggest spending categories
- Biggest individual transactions
- Monthly spending totals
- Other useful summaries derived from the uploaded statement

Savings may be calculated as:

`total income - total expenses`

The implementation should also account for reversals, refunds, credits, transfers, and incomplete or ambiguous values carefully so that metrics remain understandable.

## Personalized Insights

The dashboard or report must contain at least three clear, human-readable insights based on actual uploaded transaction data. Examples include:

- The largest spending category and its total or percentage share.
- A recurring subscription or EMI commitment and its monthly cost.
- A high-value transaction that significantly affected spending.
- Month-over-month or category-level spending changes when sufficient data is available.
- A practical observation about frequent merchants or spending patterns.

Insights should avoid generic statements and refer to real categories, merchants, amounts, or transactions whenever the source data supports them.

## Expected User Workflow

1. User uploads a bank statement or transaction data file.
2. The application validates and parses the input.
3. Transactions are extracted and cleaned.
4. Each transaction is classified into a category.
5. Repeated payment patterns are detected.
6. Financial metrics and comparisons are calculated.
7. Personalized insights are generated.
8. Results are shown in a dashboard or report that can be shared or downloaded.

## Expected Deliverables

A working prototype should demonstrate:

- Cleaned transaction data
- Categorized expenses
- Recurring payment detection
- A spend-summary dashboard
- At least three personalized financial insights
- A final report or visual summary that can be shared

## User Interface Requirements

The UI should be simple and useful. It may be a dashboard or report and should make it easy to understand:

- Income, spending, and savings
- Category-wise spending
- Top transactions
- Recurring payments
- Key insights
- The data period represented by the statement

The UI should avoid exposing unnecessary raw account or transaction details and should present summaries clearly.

## Data Privacy and Security

Financial statements are sensitive. The prototype should:

- Keep uploaded and derived data access-controlled or local where feasible.
- Avoid unnecessary logging of account numbers or transaction descriptions.
- Clearly communicate whether data is stored, processed locally, or sent to an external service.
- Avoid exposing personal financial data in URLs, error messages, or public reports.
- Provide an option or workflow to remove uploaded data when practical.
- Prefer secure handling and secure transmission for any networked deployment.

## Evaluation Criteria

The solution will be judged on:

- Accuracy of transaction cleaning and categorization
- Quality and specificity of financial insights
- Ability to handle real-world messy transaction descriptions
- Simplicity and usefulness of the user experience
- Completeness of the end-to-end workflow
- Privacy-conscious handling of sensitive financial data

## Implementation Guidance

The technology stack is open. The implementation may use a web application, local application, notebook, script, or API-backed prototype. A practical prototype should focus on:

- Reliable parsing of at least one or more common statement formats
- A consistent internal transaction model
- Reusable cleaning and categorization logic
- Explainable recurring-payment detection
- Clear calculation logic for summaries and insights
- A clean dashboard or downloadable report
- Graceful handling of unsupported formats and invalid input

## Scope Boundary

Perfect support for every bank format is not required. The implementation should demonstrate a complete workflow and prioritize correctness for a limited, clearly identified set of bank statement formats or input structures.
