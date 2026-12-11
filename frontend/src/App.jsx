import { useEffect, useState } from 'react'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '')

function apiUrl(path) {
  return `${API_BASE_URL}${path}`
}

async function readApiResponse(response) {
  const contentType = response.headers.get('content-type') || ''
  if (!contentType.includes('application/json')) {
    throw new Error(`Backend returned a non-JSON response (HTTP ${response.status}). Check VITE_API_BASE_URL in Vercel and redeploy.`)
  }

  const body = await response.json()
  if (!response.ok) {
    const detail = body.detail
    throw new Error(typeof detail === 'object' ? detail?.message || 'The API request failed.' : detail || 'The API request failed.')
  }
  return body
}

function formatAmount(amount) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(amount)
}

function formatSignedAmount(transaction) {
  const direction = transaction.direction
  const sign = direction === 'income' || direction === 'refund'
    ? '+'
    : direction === 'expense' || direction === 'transfer'
      ? '-'
      : ''
  return `${sign}${formatAmount(Math.abs(Number(transaction.amount) || 0))}`
}

function getAnalytics(transactions) {
  let income = 0
  let expenses = 0
  const categoryTotals = new Map()
  const monthlyTotals = new Map()
  const transactionDates = transactions
    .map((transaction) => transaction.date)
    .filter((date) => /^\d{4}-\d{2}-\d{2}$/.test(date || ''))
    .sort()

  for (const transaction of transactions) {
    const amount = Number(transaction.amount) || 0
    const month = transaction.date?.slice(0, 7)

    if (month && /^\d{4}-\d{2}$/.test(month)) {
      if (!monthlyTotals.has(month)) monthlyTotals.set(month, { month, income: 0, expenses: 0 })
      const monthTotals = monthlyTotals.get(month)
      if (transaction.direction === 'income') monthTotals.income += amount
      if (transaction.direction === 'expense') monthTotals.expenses += amount
    }

    if (transaction.direction === 'income') income += amount
    if (transaction.direction === 'expense') {
      expenses += amount
      const category = transaction.category || 'Other'
      categoryTotals.set(category, (categoryTotals.get(category) || 0) + amount)
    }
  }

  const categoryColors = ['#167d72', '#e16b4b', '#d2a72c', '#3976a8', '#8d5b78', '#65a368', '#7766a8', '#bd7440', '#65717d']
  const categories = [...categoryTotals.entries()]
    .sort((left, right) => right[1] - left[1])
    .map(([category, amount], index) => ({ category, amount, percentage: null, color: categoryColors[index % categoryColors.length] }))

  return {
    income,
    expenses,
    net: income - expenses,
    periodStart: transactionDates[0] || null,
    periodEnd: transactionDates[transactionDates.length - 1] || null,
    categories,
    months: [...monthlyTotals.values()].sort((left, right) => left.month.localeCompare(right.month)),
  }
}

function getPieBackground(categories, total) {
  if (!total) return '#e8edf2'
  let offset = 0
  const slices = categories.map(({ amount, color }) => {
    const start = offset
    offset += (amount / total) * 100
    return `${color} ${start}% ${offset}%`
  })
  return `conic-gradient(${slices.join(', ')})`
}

function getMonthlyRecurringAmount(payment) {
  const amount = Number(payment.average_amount) || 0
  const frequency = payment.frequency.toLowerCase()
  if (frequency === 'weekly') return amount * (52 / 12)
  if (frequency === 'biweekly') return amount * (26 / 12)
  if (frequency === 'quarterly') return amount / 3
  if (frequency === 'yearly') return amount / 12
  const interval = frequency.match(/^every (\d+(?:\.\d+)?) days$/)
  if (interval) return amount * (30 / Number(interval[1]))
  return amount
}

function getStatementInsights(transactions, analytics, recurring) {
  const period = analytics.periodStart && analytics.periodEnd
    ? `${analytics.periodStart} to ${analytics.periodEnd}`
    : 'this period'
  const largestCategory = analytics.categories[0]
  const largestExpense = transactions
    .filter((transaction) => transaction.direction === 'expense')
    .reduce((largest, transaction) => Number(transaction.amount) > Number(largest?.amount || 0) ? transaction : largest, null)
  const savingsRate = analytics.income > 0 ? ((analytics.net / analytics.income) * 100).toFixed(1) : null
  const monthlyRecurring = recurring.reduce((total, payment) => total + getMonthlyRecurringAmount(payment), 0)
  const savingsInsight = analytics.income > 0
    ? analytics.net >= 0
      ? `You saved ${formatAmount(analytics.net)} (${savingsRate}% of income) over this period.`
      : `Expenses exceeded income by ${formatAmount(Math.abs(analytics.net))} over this period.`
    : 'Income was not identified, so savings could not be calculated.'

  return [
    largestCategory
      ? `You spent ${formatAmount(largestCategory.amount)} on ${largestCategory.category} - your largest spending category.`
      : 'No categorized expenses were found in this statement.',
    largestExpense
      ? `Your biggest transaction was ${formatAmount(Number(largestExpense.amount))} to ${largestExpense.cleaned_description} on ${largestExpense.date}.`
      : 'No debit transactions were found in this statement.',
    `Total spend for ${period} was ${formatAmount(analytics.expenses)}.`,
    savingsInsight,
    recurring.length
      ? `You have ${recurring.length} recurring payments totaling ${formatAmount(monthlyRecurring)} per month.`
      : 'No recurring payments were detected in this statement.',
  ]
}

function App() {
  const [health, setHealth] = useState(null)
  const [file, setFile] = useState(null)
  const [upload, setUpload] = useState(null)
  const [transactions, setTransactions] = useState([])
  const [warnings, setWarnings] = useState([])
  const [recurring, setRecurring] = useState([])
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('insights')
  const localAnalytics = getAnalytics(transactions)
  const categoryColors = ['#167d72', '#e16b4b', '#d2a72c', '#3976a8', '#8d5b78', '#65a368', '#7766a8', '#bd7440', '#65717d']
  const analytics = summary ? {
    income: summary.total_income,
    expenses: summary.total_expenses,
    net: summary.savings,
    periodStart: summary.period_start,
    periodEnd: summary.period_end,
    categories: Object.entries(summary.category_totals).map(([category, amount], index) => ({
      category,
      amount,
      percentage: summary.category_percentages[category],
      color: categoryColors[index % categoryColors.length],
    })).sort((left, right) => right.amount - left.amount),
    months: localAnalytics.months,
  } : localAnalytics
  const statementInsights = summary?.insights?.map((insight) => insight.description) || getStatementInsights(transactions, analytics, recurring)
  const topTransactions = summary?.top_transactions || []
  const maxMonthlyAmount = Math.max(1, ...analytics.months.map((month) => Math.max(month.income, month.expenses)))

  useEffect(() => {
    fetch(apiUrl('/api/health'))
      .then(readApiResponse)
      .then(setHealth)
      .catch(() => setHealth({ status: 'unavailable' }))
  }, [])

  async function handleUpload(event) {
    event.preventDefault()
    if (!file) return

    setLoading(true)
    setError('')
    setUpload(null)
    setTransactions([])
    setWarnings([])
    setRecurring([])
    setSummary(null)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(apiUrl('/api/uploads'), { method: 'POST', body: formData })
      const body = await readApiResponse(response)

      setUpload(body)
      const result = await fetch(apiUrl(`/api/uploads/${body.upload_id}/transactions`)).then(readApiResponse)
      setTransactions(result.transactions || [])
      setWarnings(result.warnings || [])

      const recurringResult = await fetch(apiUrl(`/api/uploads/${body.upload_id}/recurring`)).then(readApiResponse)
      setRecurring(recurringResult.recurring_payments || [])
      const summaryResult = await fetch(apiUrl(`/api/uploads/${body.upload_id}/summary`)).then(readApiResponse)
      setSummary(summaryResult)
      setActiveTab('insights')
    } catch (uploadError) {
      setError(uploadError.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleDelete() {
    if (!upload) return
    const response = await fetch(apiUrl(`/api/uploads/${upload.upload_id}`), { method: 'DELETE' })
    if (!response.ok) await readApiResponse(response)
    setUpload(null)
    setTransactions([])
    setWarnings([])
    setRecurring([])
    setSummary(null)
    setFile(null)
  }

  return (
    <main className="shell">
      <section className="dashboard">
        <header className="topbar">
          <div>
            <p className="eyebrow">Personal finance intelligence</p>
            <h1>RupeeRadar</h1>
          </div>
          <div className="health">
            <span className={health?.status === 'ok' ? 'status-dot ok' : 'status-dot'} />
            {health?.status === 'ok' ? 'Backend connected' : 'Backend unavailable'}
          </div>
        </header>

        <section className="upload-card">
          <div>
            <h2>Analyze a bank statement</h2>
            <p>Upload a CSV to clean transactions, categorize expenses, and detect recurring payments.</p>
          </div>
          <form onSubmit={handleUpload}>
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
            />
            <button type="submit" disabled={!file || loading}>{loading ? 'Processing...' : 'Upload statement'}</button>
          </form>
          {error && <p className="error">{error}</p>}
        </section>

        {upload && (
          <>
            <section className="analysis-heading">
              <div>
                <h2>Spending Analysis</h2>
                <p>{file?.name || 'Uploaded statement'} · {transactions.length} transactions · {analytics.periodStart || 'Date unavailable'} to {analytics.periodEnd || 'Date unavailable'}</p>
              </div>
              <div className="analysis-actions">
                <span className="upload-status">{upload.status}</span>
                <button className="delete-button" type="button" onClick={handleDelete}>Delete data</button>
              </div>
            </section>

            <nav className="analysis-tabs" role="tablist" aria-label="Statement analysis views">
              {[
                ['summary', 'Summary'],
                ['transactions', 'Transactions'],
                ['recurring', 'Recurring'],
                ['insights', 'Insights'],
              ].map(([tab, label]) => (
                <button
                  className={`analysis-tab ${activeTab === tab ? 'active' : ''}`}
                  id={`${tab}-tab`}
                  key={tab}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab}
                  aria-controls={`${tab}-panel`}
                  onClick={() => setActiveTab(tab)}
                >
                  {label}
                  {tab === 'recurring' && recurring.length > 0 && <span className="tab-badge">{recurring.length}</span>}
                  {tab === 'transactions' && warnings.length > 0 && <span className="tab-badge warning-badge">{warnings.length}</span>}
                </button>
              ))}
            </nav>

            {activeTab === 'summary' && (
              <section className="tab-panel" id="summary-panel" role="tabpanel" aria-labelledby="summary-tab">
                <section className="metrics-grid" aria-label="Statement totals">
                  <article className="metric-card credit-metric"><span>Total credits</span><strong>+{formatAmount(analytics.income)}</strong></article>
                  <article className="metric-card debit-metric"><span>Total debits</span><strong>-{formatAmount(analytics.expenses)}</strong></article>
                  <article className="metric-card"><span>Savings</span><strong className={analytics.net >= 0 ? 'positive-value' : 'negative-value'}>{analytics.net >= 0 ? '+' : '-'}{formatAmount(Math.abs(analytics.net))}</strong></article>
                  <article className="metric-card"><span>Savings rate</span><strong>{summary?.savings_rate == null ? 'Unavailable' : `${summary.savings_rate.toFixed(1)}%`}</strong></article>
                </section>
                <p className="empty">Excluded from income and expense totals: refunds {formatAmount(summary?.refund_total || 0)} · transfers {formatAmount(summary?.transfer_total || 0)}.</p>
                <section className="analytics-grid" aria-label="Spending analytics">
                  <article className="analytics-panel">
                    <div className="panel-heading">
                      <div><p className="panel-kicker">Where it goes</p><h2>Spending by category</h2></div>
                      <span className="panel-total">{formatAmount(analytics.expenses)}</span>
                    </div>
                    {analytics.categories.length ? (
                      <div className="category-breakdown">
                        <div className="pie-chart" role="img" aria-label={`Expense category breakdown totaling ${formatAmount(analytics.expenses)}`} style={{ background: getPieBackground(analytics.categories, analytics.expenses) }}>
                          <div className="pie-center"><span>Total debits</span><strong>{formatAmount(analytics.expenses)}</strong></div>
                        </div>
                        <ul className="category-legend">
                          {analytics.categories.map(({ category, amount, percentage, color }) => (
                            <li key={category}><span className="legend-name"><i style={{ background: color }} />{category}{percentage !== null && ` · ${percentage}%`}</span><strong>{formatAmount(amount)}</strong></li>
                          ))}
                        </ul>
                      </div>
                    ) : <p className="empty">No debit transactions to chart.</p>}
                  </article>
                  <article className="analytics-panel">
                    <div className="panel-heading">
                      <div><p className="panel-kicker">Statement timeline</p><h2>Credits and debits</h2></div>
                      <div className="flow-legend"><span><i className="credit-swatch" />Credits</span><span><i className="debit-swatch" />Debits</span></div>
                    </div>
                    {analytics.months.length ? (
                      <div className="monthly-chart" role="img" aria-label="Monthly credits and debits bar chart">
                        {analytics.months.map((month) => (
                          <div className="month-column" key={month.month}>
                            <div className="month-bars">
                              <div className="bar-track">{month.income > 0 && <span className="bar credit-bar" style={{ height: `${(month.income / maxMonthlyAmount) * 100}%` }} title={`Credits ${formatAmount(month.income)}`} />}</div>
                              <div className="bar-track">{month.expenses > 0 && <span className="bar debit-bar" style={{ height: `${(month.expenses / maxMonthlyAmount) * 100}%` }} title={`Debits ${formatAmount(month.expenses)}`} />}</div>
                            </div>
                            <span className="month-label">{new Intl.DateTimeFormat('en-IN', { month: 'short', year: '2-digit' }).format(new Date(`${month.month}-01T00:00:00`))}</span>
                          </div>
                        ))}
                      </div>
                    ) : <p className="empty">No dated transactions to chart.</p>}
                  </article>
                </section>
                <section className="table-card">
                  <h2>Largest transactions</h2>
                  {topTransactions.length ? (
                    <div className="table-wrap">
                      <table>
                        <thead><tr><th>Date</th><th>Merchant</th><th>Category</th><th>Amount</th></tr></thead>
                        <tbody>{topTransactions.map((transaction) => (
                          <tr key={transaction.transaction_id || `${transaction.date}-${transaction.merchant}`}>
                            <td>{transaction.date}</td>
                            <td>{transaction.merchant}</td>
                            <td>{transaction.category}</td>
                            <td className="amount-cell expense">-{formatAmount(transaction.amount)}</td>
                          </tr>
                        ))}</tbody>
                      </table>
                    </div>
                  ) : <p className="empty">No validated expense transactions to rank.</p>}
                </section>
              </section>
            )}

            {activeTab === 'transactions' && (
              <section className="tab-panel" id="transactions-panel" role="tabpanel" aria-labelledby="transactions-tab">
                {warnings.length > 0 && <section className="warnings"><h2>Data-quality warnings</h2>{warnings.map((warning, index) => <p key={`${warning.code}-${index}`}><strong>{warning.code}</strong>: {warning.message}</p>)}</section>}
                <section className="table-card">
                  <h2>Transactions</h2>
                  {transactions.length === 0 ? <p className="empty">No valid transactions were parsed.</p> : (
                    <div className="table-wrap">
                      <table>
                        <thead><tr><th>Date</th><th>Description</th><th>Category</th><th>Direction</th><th>Amount</th><th>Review</th></tr></thead>
                        <tbody>{transactions.map((transaction) => (
                          <tr key={transaction.transaction_id}>
                            <td>{transaction.date}</td>
                            <td><strong>{transaction.cleaned_description}</strong><small>{transaction.original_description}</small></td>
                            <td>{transaction.category}</td>
                            <td><span className={`direction ${transaction.direction}`}>{transaction.direction}</span></td>
                            <td className={`amount-cell ${transaction.direction}`}>{formatSignedAmount(transaction)}</td>
                            <td>{transaction.needs_review ? 'Yes' : 'No'}</td>
                          </tr>
                        ))}</tbody>
                      </table>
                    </div>
                  )}
                </section>
              </section>
            )}

            {activeTab === 'recurring' && (
              <section className="tab-panel" id="recurring-panel" role="tabpanel" aria-labelledby="recurring-tab">
                <section className="recurring-card">
                  <h2>Recurring payments</h2>
                  {recurring.length ? (
                    <div className="recurring-grid">{recurring.map((payment) => (
                      <article key={payment.recurring_payment_id}>
                        <span className="category-pill">{payment.category}</span>
                        <strong>{payment.display_name}</strong>
                        <p>{formatAmount(payment.average_amount)} · {payment.frequency}</p>
                        <small>{payment.occurrence_count} occurrences · {Math.round(payment.confidence * 100)}% confidence</small>
                      </article>
                    ))}</div>
                  ) : <p className="empty">No recurring payments were detected.</p>}
                </section>
              </section>
            )}

            {activeTab === 'insights' && (
              <section className="tab-panel" id="insights-panel" role="tabpanel" aria-labelledby="insights-tab">
                <div className="insight-cards">
                  {statementInsights.map((insight, index) => (
                    <article className="insight-card" key={index}>
                      <span>INSIGHT {index + 1}</span>
                      <p>{insight}</p>
                    </article>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </section>
    </main>
  )
}

export default App
