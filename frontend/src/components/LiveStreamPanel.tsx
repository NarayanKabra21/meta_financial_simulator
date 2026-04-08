import { LiveStreamAnalysis, LiveStreamEvent, LiveStreamStatus } from "../types";

type LiveStreamPanelProps = {
  loading: boolean;
  status: LiveStreamStatus | null;
  analysis: LiveStreamAnalysis | null;
  events: LiveStreamEvent[];
  intervalSeconds: number;
  onIntervalChange: (value: number) => void;
  onStart: () => Promise<unknown>;
  onStop: () => Promise<unknown>;
  onRefresh: () => Promise<void>;
};

export function LiveStreamPanel({
  loading,
  status,
  analysis,
  events,
  intervalSeconds,
  onIntervalChange,
  onStart,
  onStop,
  onRefresh,
}: LiveStreamPanelProps) {
  const activeAnalysis = analysis ?? status?.analysis;

  return (
    <div className="rounded-2xl border border-white/20 bg-white/10 p-5 shadow-glass backdrop-blur-xl">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h3 className="font-display text-xl text-white">Continuous Agent Stream</h3>
          <p className="mt-1 text-sm text-white/70">Keeps running random scenario variants so you can observe behavior, grades, and explanations over time.</p>
        </div>
        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] ${
            status?.running ? "bg-mint/20 text-mint" : "bg-white/15 text-white/70"
          }`}
        >
          {status?.running ? "LIVE" : "PAUSED"}
        </span>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-[1fr_auto_auto_auto] md:items-end">
        <label className="flex flex-col gap-2 text-sm text-white/80">
          Interval (seconds)
          <input
            type="number"
            min={1}
            step={0.5}
            value={intervalSeconds}
            onChange={(event) => onIntervalChange(Number(event.target.value || 1))}
            className="rounded-xl border border-white/20 bg-black/20 px-3 py-2 text-white outline-none transition focus:border-mint/50"
          />
        </label>
        <button
          type="button"
          disabled={loading}
          onClick={() => void onStart()}
          className="rounded-xl bg-mint px-4 py-2 text-sm font-semibold text-ink transition hover:brightness-110 disabled:opacity-50"
          title="Start continuous random scenario streaming"
        >
          Start Stream
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => void onStop()}
          className="rounded-xl bg-coral px-4 py-2 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-50"
          title="Stop continuous random scenario streaming"
        >
          Stop Stream
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => void onRefresh()}
          className="rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-sm font-semibold text-white transition hover:bg-white/20 disabled:opacity-50"
          title="Refresh latest stream events and analysis"
        >
          Refresh
        </button>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Events" value={String(status?.total_events ?? 0)} />
        <Metric label="Avg Grade" value={activeAnalysis ? `${(activeAnalysis.average_grade * 100).toFixed(1)}%` : "0%"} />
        <Metric label="Avg Reward" value={activeAnalysis ? activeAnalysis.average_reward.toFixed(3) : "0.000"} />
        <Metric
          label="Alignment"
          value={activeAnalysis ? `${(activeAnalysis.recommended_alignment_rate * 100).toFixed(1)}%` : "0%"}
        />
      </div>

      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        <div className="rounded-xl border border-white/15 bg-black/20 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-white/55">Strongest Signal</p>
          <p className="mt-2 text-sm text-white/80">{activeAnalysis?.strongest_signal || "No signal yet."}</p>
        </div>
        <div className="rounded-xl border border-white/15 bg-black/20 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-white/55">Top Concern</p>
          <p className="mt-2 text-sm text-white/80">{activeAnalysis?.top_concern || "No concern yet."}</p>
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-white/15 bg-black/20 p-4">
        <p className="text-xs uppercase tracking-[0.2em] text-white/55">Action Distribution</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {activeAnalysis && Object.keys(activeAnalysis.action_distribution).length > 0 ? (
            Object.entries(activeAnalysis.action_distribution).map(([action, count]) => (
              <span key={action} className="rounded-full bg-white/10 px-3 py-1 text-xs uppercase tracking-[0.18em] text-white/80">
                {action.replace(/_/g, " ")} ({count})
              </span>
            ))
          ) : (
            <span className="text-sm text-white/65">No actions tracked yet.</span>
          )}
        </div>
      </div>

      <div className="mt-4 space-y-2">
        <p className="text-xs uppercase tracking-[0.2em] text-white/55">Recent Live Events</p>
        {events.length === 0 && <p className="text-sm text-white/65">No live events yet. Start stream to observe ongoing behavior.</p>}
        {events.slice(0, 6).map((event) => (
          <div key={event.event_id} className="rounded-xl border border-white/10 bg-white/5 p-3 text-sm text-white/85">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="font-semibold">{event.scenario_title}</span>
              <span className="rounded-full bg-white/10 px-2 py-1 text-xs uppercase tracking-[0.16em] text-white/70">
                grade {(event.grade.overall * 100).toFixed(0)}%
              </span>
            </div>
            <p className="mt-1 text-white/75">
              Action: {event.decision.action.replace(/_/g, " ")} | Reward: {event.step.reward.toFixed(3)} | Verdict: {event.grade.verdict}
            </p>
            {event.step.transaction && (
              <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                <AmountChip label="Balance" value={event.step.transaction.ending_balance} delta={event.step.transaction.balance_delta} />
                <AmountChip label="Investments" value={event.step.transaction.ending_investments} delta={event.step.transaction.investments_delta} />
                <AmountChip label="Debt" value={event.step.transaction.ending_debt} delta={event.step.transaction.debt_delta} />
                <AmountChip label="Invested" value={event.step.transaction.invested_amount} />
                <AmountChip label="Debt Paid" value={event.step.transaction.debt_paid} />
                <AmountChip label="Loan Taken" value={event.step.transaction.loan_cash_received} />
                <AmountChip label="Market Return" value={event.step.transaction.live_market_return * 100} suffix="%" />
                <AmountChip label="Market Price" value={event.step.transaction.live_market_price} />
              </div>
            )}
            <p className="mt-1 text-white/70">{event.explanation.summary}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

type MetricProps = {
  label: string;
  value: string;
};

function Metric({ label, value }: MetricProps) {
  return (
    <div className="rounded-xl border border-white/15 bg-black/20 p-3">
      <p className="text-xs uppercase tracking-[0.18em] text-white/55">{label}</p>
      <p className="mt-1 font-display text-xl text-white">{value}</p>
    </div>
  );
}

type AmountChipProps = {
  label: string;
  value: number;
  delta?: number;
  suffix?: string;
};

function AmountChip({ label, value, delta, suffix = "" }: AmountChipProps) {
  const deltaText = typeof delta === "number" ? ` (${delta >= 0 ? "+" : ""}${delta.toFixed(2)})` : "";
  return (
    <div className="rounded-lg border border-white/10 bg-black/20 px-2 py-1 text-xs text-white/80">
      <span className="text-white/60">{label}: </span>
      <span>{suffix === "%" ? value.toFixed(2) : `$${value.toFixed(2)}`}{suffix}</span>
      <span className="text-white/55">{deltaText}</span>
    </div>
  );
}
