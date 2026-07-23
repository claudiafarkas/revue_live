type CreditTransaction = {
  id: number;
  amount: number;
  transaction_type: string;
  bundle_id: string | null;
  report_job_id: string | null;
  description: string | null;
  created_at: string;
};

type CreditActivityPanelProps = {
  transactions: CreditTransaction[];
  loading: boolean;
  error: string;
  formatDate: (value: string | null | undefined) => string;
  formatTransactionType: (value: string) => string;
  formatTransactionAmount: (amount: number) => string;
};

export function CreditActivityPanel({
  transactions,
  loading,
  error,
  formatDate,
  formatTransactionType,
  formatTransactionAmount,
}: CreditActivityPanelProps) {
  return (
    <div className="account-transactions account-transactions--compact" aria-label="Credit activity">
      <div className="section-intro account-transactions__intro">
        <p className="eyebrow">Credit activity</p>
        <h2>Recent transactions</h2>
        <p className="lede lede--full-span">Purchases, spends, and upgrades recorded in your account ledger.</p>
      </div>

      {error ? <p className="field-group__message field-group__message--error">{error}</p> : null}
      {loading ? <p className="field-group__message">Loading transactions...</p> : null}
      {!loading && !transactions.length ? <p className="field-group__message">No credit transactions yet.</p> : null}

      {transactions.length ? (
        <div className="account-transactions__table-wrap account-transactions__table-wrap--scroll">
          <table className="account-transactions__table">
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Type</th>
                <th scope="col">Amount</th>
                <th scope="col">Details</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((transaction) => (
                <tr key={transaction.id}>
                  <td>{formatDate(transaction.created_at)}</td>
                  <td>{formatTransactionType(transaction.transaction_type)}</td>
                  <td>{formatTransactionAmount(transaction.amount)}</td>
                  <td>{transaction.description || transaction.report_job_id || transaction.bundle_id || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
