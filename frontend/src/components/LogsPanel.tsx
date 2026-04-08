import { FinancialState } from "../types";

type LogsPanelProps = {
  state: FinancialState;
};

export function LogsPanel({ state }: LogsPanelProps) {
  const logs = [...state.history].reverse();

  return (
    <div className="rounded-2xl border border-white/20 bg-white/10 p-5 shadow-glass backdrop-blur-xl">
      <h3 className="font-display text-xl text-white">Logs Panel</h3>
      <div className="mt-4 max-h-72 space-y-2 overflow-y-auto pr-1">
        {logs.length === 0 && <p className="text-sm text-white/70">No actions yet.</p>}
        {logs.map((entry) => (
          <div key={`${entry.month}-${entry.action}`} className="rounded-xl border border-white/15 bg-black/20 p-3 text-sm text-white/90">
            <div className="flex items-center justify-between">
              <span className="font-semibold">Month {entry.month}</span>
              <span className={entry.reward >= 0 ? "text-mint" : "text-coral"}>{entry.reward.toFixed(3)}</span>
            </div>
            <p className="mt-1">Action: {entry.action}</p>
            <p>
              Net worth: {entry.net_worth.toFixed(2)} | Balance: {entry.balance.toFixed(2)} | Investments: {entry.investments.toFixed(2)} |
              Debt: {entry.debt.toFixed(2)}
            </p>
            {entry.transaction && (
              <p className="mt-1 text-white/75">
                Invested: {entry.transaction.invested_amount.toFixed(2)} | Debt paid: {entry.transaction.debt_paid.toFixed(2)} | Loan cash:
                {entry.transaction.loan_cash_received.toFixed(2)} | Market: {entry.transaction.market_data_source} {" "}
                {(entry.transaction.live_market_return * 100).toFixed(2)}%
              </p>
            )}
            {entry.event && <p className="text-coral">Event: {entry.event.event_type} ({entry.event.note})</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
