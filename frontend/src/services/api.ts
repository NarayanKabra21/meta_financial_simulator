import { ActionType, FinancialState, LiveStreamAnalysis, LiveStreamEvent, LiveStreamStatus, ScenarioRunResult, ScenarioSpec, StepResult, TaskResult } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const msg = await res.text();
    throw new Error(msg || "Request failed");
  }
  return res.json() as Promise<T>;
}

export const api = {
  reset: async (): Promise<FinancialState> => handle(await fetch(`${API_BASE}/reset`, { method: "POST" })),
  state: async (): Promise<FinancialState> => handle(await fetch(`${API_BASE}/state`)),
  scenarios: async (): Promise<ScenarioSpec[]> => handle(await fetch(`${API_BASE}/scenarios`)),
  step: async (action: ActionType): Promise<StepResult> =>
    handle(
      await fetch(`${API_BASE}/step`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
      })
    ),
  runAgent: async (): Promise<StepResult> => handle(await fetch(`${API_BASE}/run-agent`, { method: "POST" })),
  runScenario: async (scenarioId: string): Promise<ScenarioRunResult> =>
    handle(await fetch(`${API_BASE}/scenario/${scenarioId}`, { method: "POST" })),
  runScenarioStream: async (scenarioIds?: string[]): Promise<ScenarioRunResult[]> =>
    handle(
      await fetch(`${API_BASE}/scenario-stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario_ids: scenarioIds }),
      })
    ),
  scenarioHistory: async (): Promise<ScenarioRunResult[]> => handle(await fetch(`${API_BASE}/scenario-stream/history`)),
  startContinuous: async (intervalSeconds = 4): Promise<LiveStreamStatus> =>
    handle(
      await fetch(`${API_BASE}/continuous/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ interval_seconds: intervalSeconds }),
      })
    ),
  stopContinuous: async (): Promise<LiveStreamStatus> => handle(await fetch(`${API_BASE}/continuous/stop`, { method: "POST" })),
  continuousStatus: async (): Promise<LiveStreamStatus> => handle(await fetch(`${API_BASE}/continuous/status`)),
  continuousEvents: async (limit = 24): Promise<LiveStreamEvent[]> => handle(await fetch(`${API_BASE}/continuous/events?limit=${limit}`)),
  continuousAnalysis: async (): Promise<LiveStreamAnalysis> => handle(await fetch(`${API_BASE}/continuous/analysis`)),
  runTask: async (difficulty: "easy" | "medium" | "hard"): Promise<TaskResult> =>
    handle(await fetch(`${API_BASE}/run-task/${difficulty}`, { method: "POST" })),
  leaderboard: async (): Promise<Array<{ difficulty: string; score: number; timestamp: string }>> =>
    handle(await fetch(`${API_BASE}/leaderboard`)),
  exportCsv: async (): Promise<Blob> => {
    const res = await fetch(`${API_BASE}/export`);
    if (!res.ok) {
      throw new Error("Failed to export simulation data");
    }
    return res.blob();
  },
};
