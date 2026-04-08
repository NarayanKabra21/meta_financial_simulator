import { motion } from "framer-motion";

import { ActionType, FinancialState, ScenarioRunResult, ScenarioSpec } from "../types";

type SimulationPanelProps = {
  state: FinancialState;
  actions: ActionType[];
  scenarios: ScenarioSpec[];
  scenarioRuns: ScenarioRunResult[];
  loading: boolean;
  onAction: (action: ActionType) => Promise<unknown>;
  onAgent: () => Promise<unknown>;
  onReset: () => Promise<void>;
  onTask: (difficulty: "easy" | "medium" | "hard") => Promise<void>;
  onScenario: (scenarioId: string) => Promise<unknown>;
  onScenarioStream: (scenarioIds?: string[]) => Promise<unknown>;
};

type HoverButtonProps = {
  icon: string;
  label: string;
  tooltip: string;
  onClick: () => void;
  disabled?: boolean;
  tone?: "neutral" | "mint" | "sky" | "soft";
};

function HoverButton({ icon, label, tooltip, onClick, disabled, tone = "neutral" }: HoverButtonProps) {
  const toneClass =
    tone === "mint"
      ? "border-mint/40 bg-mint/15 text-white hover:bg-mint/25"
      : tone === "sky"
      ? "border-sky/40 bg-sky/15 text-white hover:bg-sky/25"
      : tone === "soft"
      ? "border-white/20 bg-white/10 text-white hover:bg-white/20"
      : "border-white/20 bg-black/20 text-white hover:bg-white/15";

  return (
    <div className="group relative">
      <button
        type="button"
        onClick={onClick}
        disabled={disabled}
        className={`flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm font-semibold uppercase tracking-wide transition disabled:opacity-50 ${toneClass}`}
      >
        <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/20 bg-white/10 text-xs font-bold text-white/90">
          {icon}
        </span>
        <span>{label}</span>
      </button>
      <span className="pointer-events-none absolute left-1/2 top-[calc(100%+8px)] z-10 w-max max-w-60 -translate-x-1/2 rounded-lg border border-white/15 bg-[#09111f] px-3 py-2 text-xs text-white/85 opacity-0 shadow-xl transition group-hover:opacity-100">
        {tooltip}
      </span>
    </div>
  );
}

export function SimulationPanel({
  state,
  actions,
  scenarios,
  scenarioRuns,
  loading,
  onAction,
  onAgent,
  onReset,
  onTask,
  onScenario,
  onScenarioStream,
}: SimulationPanelProps) {
  return (
    <div className="rounded-2xl border border-white/20 bg-white/10 p-5 shadow-glass backdrop-blur-xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="font-display text-xl text-white">Simulation Panel</h3>
        <div className="text-sm text-white/80">Month {state.month}</div>
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {actions.map((action, idx) => (
          <motion.button
            key={action}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.97 }}
            disabled={loading}
            onClick={() => onAction(action)}
            className="rounded-xl border border-white/20 bg-white/10 px-4 py-3 text-sm font-semibold uppercase tracking-wide text-white transition hover:bg-white/20 disabled:opacity-50"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.03 }}
          >
            {action.replace(/_/g, " ")}
          </motion.button>
        ))}
      </div>

      <div className="mt-5 grid gap-3 lg:grid-cols-3">
        <HoverButton
          icon="AI"
          label="Agent Decision"
          tooltip="Ask the Ollama-backed agent to choose the next action for the current live environment."
          tone="mint"
          disabled={loading}
          onClick={() => void onAgent()}
        />
        <HoverButton
          icon="RST"
          label="Reset"
          tooltip="Reset the live simulation back to its default financial starting state."
          tone="sky"
          disabled={loading}
          onClick={() => void onReset()}
        />
        <HoverButton
          icon="BCH"
          label="Stream All"
          tooltip="Push the scenario catalog through Kafka and review the agent decisions in one batch."
          tone="soft"
          disabled={loading}
          onClick={() => void onScenarioStream(scenarios.map((scenario) => scenario.id))}
        />
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        <HoverButton icon="E" label="Run EASY" tooltip="Keep the built-in EASY benchmark exactly as-is." disabled={loading} onClick={() => void onTask("easy")} />
        <HoverButton icon="M" label="Run MEDIUM" tooltip="Keep the built-in MEDIUM benchmark exactly as-is." disabled={loading} onClick={() => void onTask("medium")} />
        <HoverButton icon="H" label="Run HARD" tooltip="Keep the built-in HARD benchmark exactly as-is." disabled={loading} onClick={() => void onTask("hard")} />
      </div>

      <div className="mt-6 rounded-2xl border border-white/15 bg-black/20 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h4 className="font-display text-lg text-white">Kafka Scenario Lab</h4>
            <p className="text-sm text-white/70">Run new scenarios without touching the existing EASY, MEDIUM, and HARD tasks.</p>
          </div>
          <button
            type="button"
            onClick={() => void onScenarioStream()}
            disabled={loading}
            className="rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-sm font-semibold text-white transition hover:bg-white/20 disabled:opacity-50"
          >
            Stream Catalog
          </button>
        </div>

        <div className="mt-4 grid gap-3 lg:grid-cols-2 xl:grid-cols-3">
          {scenarios.map((scenario, idx) => (
            <motion.div
              key={scenario.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.03 }}
              className="rounded-xl border border-white/15 bg-white/5 p-4 text-white"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h5 className="font-display text-base">{scenario.title}</h5>
                  <p className="mt-1 text-xs uppercase tracking-[0.18em] text-white/55">{scenario.focus}</p>
                </div>
                <span className="rounded-full border border-white/20 px-2 py-1 text-[10px] uppercase tracking-[0.18em] text-white/70">
                  {scenario.recommended_action.replace(/_/g, " ")}
                </span>
              </div>
              <p className="mt-3 text-sm text-white/75">{scenario.description}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {scenario.tags.map((tag) => (
                  <span key={tag} className="rounded-full bg-white/10 px-2 py-1 text-[11px] uppercase tracking-[0.16em] text-white/70">
                    {tag}
                  </span>
                ))}
              </div>
              <button
                type="button"
                onClick={() => void onScenario(scenario.id)}
                disabled={loading}
                className="mt-4 w-full rounded-xl bg-mint px-3 py-2 text-sm font-semibold text-ink transition hover:brightness-110 disabled:opacity-50"
              >
                Run Scenario
              </button>
            </motion.div>
          ))}
        </div>

        <div className="mt-5">
          <h4 className="font-display text-base text-white">Recent Scenario Runs</h4>
          <div className="mt-3 space-y-2">
            {scenarioRuns.length === 0 && <p className="text-sm text-white/65">No scenario runs yet. Stream the catalog to compare decisions.</p>}
            {scenarioRuns.slice(0, 4).map((run) => (
              <div key={`${run.batch_id}-${run.scenario_id}-${run.streamed_at}`} className="rounded-xl border border-white/10 bg-white/5 p-3 text-sm text-white/85">
                <div className="flex items-center justify-between gap-3">
                  <span className="font-semibold">{run.scenario_title}</span>
                  <span className="text-xs uppercase tracking-[0.18em] text-white/55">{run.decision.action.replace(/_/g, " ")}</span>
                </div>
                <p className="mt-1 text-white/70">{run.explanation.summary}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
