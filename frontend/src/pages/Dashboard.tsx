import { motion } from "framer-motion";

import { ChartsPanel } from "../components/ChartsPanel";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { LiveStreamPanel } from "../components/LiveStreamPanel";
import { LogsPanel } from "../components/LogsPanel";
import { SimulationPanel } from "../components/SimulationPanel";
import { StatCard } from "../components/StatCard";
import { useSimulation } from "../hooks/useSimulation";

export function DashboardPage() {
  const {
    state,
    loading,
    error,
    lastReward,
    lastDecision,
    lastExplanation,
    netWorth,
    taskResult,
    leaderboard,
    actions,
    scenarios,
    scenarioRuns,
    streamStatus,
    streamEvents,
    streamAnalysis,
    streamIntervalSeconds,
    setStreamIntervalSeconds,
    reset,
    performAction,
    runAgent,
    runScenario,
    runScenarioStream,
    startContinuousStream,
    stopContinuousStream,
    refreshContinuousStream,
    runTask,
    exportCsv,
  } = useSimulation();

  if (!state) {
    return <div className="p-6 text-white">Loading environment...</div>;
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_10%_20%,#1f7ae0_0%,#0b1021_42%,#0b1021_100%)] px-4 py-8 font-body sm:px-8">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mx-auto max-w-7xl">
        <header className="mb-6">
          <h1 className="font-display text-3xl text-white sm:text-4xl">FinAgent OpenEnv</h1>
          <p className="mt-2 max-w-2xl text-white/75">
            AI Financial Life Simulator with OpenEnv-compatible actions and state transitions.
          </p>
        </header>

        <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Balance" value={`$${state.balance.toFixed(2)}`} tone="positive" />
          <StatCard label="Debt" value={`$${state.debt.toFixed(2)}`} tone="negative" />
          <StatCard label="Net Worth" value={`$${netWorth.toFixed(2)}`} tone={netWorth >= 0 ? "positive" : "negative"} />
          <StatCard label="Credit Score" value={`${state.credit_score}`} tone="neutral" />
        </section>

        <section className="mt-6 grid gap-6 lg:grid-cols-[1.5fr_1fr]">
          <div className="space-y-6">
            <ChartsPanel state={state} />
            <SimulationPanel
              state={state}
              actions={actions}
              scenarios={scenarios}
              scenarioRuns={scenarioRuns}
              loading={loading}
              onAction={performAction}
              onAgent={runAgent}
              onReset={reset}
              onTask={runTask}
              onScenario={runScenario}
              onScenarioStream={runScenarioStream}
            />
            <LiveStreamPanel
              loading={loading}
              status={streamStatus}
              analysis={streamAnalysis}
              events={streamEvents}
              intervalSeconds={streamIntervalSeconds}
              onIntervalChange={setStreamIntervalSeconds}
              onStart={() => startContinuousStream(streamIntervalSeconds)}
              onStop={stopContinuousStream}
              onRefresh={refreshContinuousStream}
            />
          </div>
          <div className="space-y-6">
            <ExplanationPanel
              decision={lastDecision}
              explanation={lastExplanation}
              contextLabel={scenarioRuns[0] ? `Latest scenario: ${scenarioRuns[0].scenario_title}` : "Latest live agent decision from the simulation."}
            />
            <LogsPanel state={state} />
            <div className="rounded-2xl border border-white/20 bg-white/10 p-4 text-white">
              <h3 className="font-display text-lg">Run Metrics</h3>
              <p className="mt-2 text-sm text-white/80">Last reward: {lastReward.toFixed(4)}</p>
              {taskResult && (
                <p className="mt-2 text-sm text-white/80">
                  Task {taskResult.difficulty.toUpperCase()} score: {taskResult.score.toFixed(2)}
                </p>
              )}
              <button
                onClick={() => void exportCsv()}
                className="mt-3 rounded-xl bg-white/20 px-3 py-2 text-sm font-semibold text-white hover:bg-white/30"
              >
                Export CSV
              </button>
              <div className="mt-4 space-y-1 text-xs text-white/80">
                <p className="font-semibold uppercase tracking-wide text-white/60">Leaderboard</p>
                {leaderboard.length === 0 && <p>No scores yet. Run a task.</p>}
                {leaderboard.slice(0, 3).map((row, idx) => (
                  <p key={`${row.timestamp}-${idx}`}>
                    #{idx + 1} {row.difficulty.toUpperCase()} - {Number(row.score).toFixed(2)}
                  </p>
                ))}
              </div>
              {error && <p className="mt-3 text-sm text-coral">{error}</p>}
            </div>
          </div>
        </section>
      </motion.div>
    </div>
  );
}
