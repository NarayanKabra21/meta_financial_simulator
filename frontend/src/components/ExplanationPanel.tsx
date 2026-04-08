import { DecisionExplanation, AgentDecision } from "../types";

type ExplanationPanelProps = {
  title?: string;
  decision: AgentDecision | null;
  explanation: DecisionExplanation | null;
  contextLabel?: string;
};

export function ExplanationPanel({ title = "Decision Explanation", decision, explanation, contextLabel }: ExplanationPanelProps) {
  return (
    <div className="rounded-2xl border border-white/20 bg-white/10 p-5 shadow-glass backdrop-blur-xl">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-display text-xl text-white">{title}</h3>
          <p className="mt-1 text-sm text-white/70">{contextLabel || "The latest decision and reasoning from the agent."}</p>
        </div>
        {decision && (
          <span className="rounded-full border border-mint/30 bg-mint/15 px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-mint">
            {decision.action.replace(/_/g, " ")}
          </span>
        )}
      </div>

      {!decision || !explanation ? (
        <p className="mt-4 text-sm text-white/70">Run the agent or a scenario to populate the explanation module.</p>
      ) : (
        <div className="mt-4 space-y-4 text-sm text-white/85">
          <div className="rounded-xl border border-white/15 bg-black/20 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/55">Decision</p>
            <p className="mt-2 font-semibold text-white">{decision.action.replace(/_/g, " ")}</p>
            <p className="mt-1 text-white/75">{decision.reason}</p>
          </div>

          <div className="rounded-xl border border-white/15 bg-black/20 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/55">Why</p>
            <p className="mt-2 text-white/80">{explanation.summary}</p>
            <p className="mt-2 text-xs uppercase tracking-[0.2em] text-white/55">Confidence: {Math.round(explanation.confidence * 100)}%</p>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-white/15 bg-black/20 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-white/55">Signals</p>
              <ul className="mt-2 space-y-2">
                {explanation.signals.length === 0 && <li className="text-white/60">No strong signals were captured.</li>}
                {explanation.signals.map((signal) => (
                  <li key={signal} className="rounded-lg bg-white/5 px-3 py-2 text-white/80">
                    {signal}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-white/15 bg-black/20 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-white/55">Tradeoffs</p>
              <ul className="mt-2 space-y-2">
                {explanation.tradeoffs.length === 0 && <li className="text-white/60">No tradeoffs were recorded.</li>}
                {explanation.tradeoffs.map((tradeoff) => (
                  <li key={tradeoff} className="rounded-lg bg-white/5 px-3 py-2 text-white/80">
                    {tradeoff}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl border border-white/15 bg-black/20 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/55">How Profit Is Maximized</p>
            <ul className="mt-2 space-y-2">
              {explanation.profit_strategy.length === 0 && <li className="text-white/60">No explicit profit strategy available.</li>}
              {explanation.profit_strategy.map((item) => (
                <li key={item} className="rounded-lg bg-white/5 px-3 py-2 text-white/80">
                  {item}
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-white/15 bg-black/20 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/55">Next best actions</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {explanation.next_best_actions.length === 0 && <span className="text-white/60">No backup actions available.</span>}
              {explanation.next_best_actions.map((action) => (
                <span key={action} className="rounded-full bg-white/10 px-3 py-1 text-xs uppercase tracking-[0.18em] text-white/75">
                  {action.replace(/_/g, " ")}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}