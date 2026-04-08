import { useCallback, useEffect, useMemo, useState } from "react";

import { api } from "../services/api";
import {
  ActionType,
  DecisionExplanation,
  FinancialState,
  LiveStreamAnalysis,
  LiveStreamEvent,
  LiveStreamStatus,
  ScenarioRunResult,
  ScenarioSpec,
  StepResult,
  TaskResult,
} from "../types";

const ACTIONS: ActionType[] = [
  "save_money",
  "invest_stock",
  "pay_debt",
  "take_loan",
  "spend_luxury",
  "buy_insurance",
];

export function useSimulation() {
  const [state, setState] = useState<FinancialState | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>("");
  const [lastReward, setLastReward] = useState<number>(0);
  const [lastDecision, setLastDecision] = useState<{ action: ActionType; reason: string } | null>(null);
  const [lastExplanation, setLastExplanation] = useState<DecisionExplanation | null>(null);
  const [taskResult, setTaskResult] = useState<TaskResult | null>(null);
  const [leaderboard, setLeaderboard] = useState<Array<{ difficulty: string; score: number; timestamp: string }>>([]);
  const [scenarios, setScenarios] = useState<ScenarioSpec[]>([]);
  const [scenarioRuns, setScenarioRuns] = useState<ScenarioRunResult[]>([]);
  const [streamStatus, setStreamStatus] = useState<LiveStreamStatus | null>(null);
  const [streamEvents, setStreamEvents] = useState<LiveStreamEvent[]>([]);
  const [streamAnalysis, setStreamAnalysis] = useState<LiveStreamAnalysis | null>(null);
  const [streamIntervalSeconds, setStreamIntervalSeconds] = useState<number>(3);

  const mapScenarioRunToLiveEvent = useCallback(
    (run: ScenarioRunResult): LiveStreamEvent => {
      const scenario = scenarios.find((item) => item.id === run.scenario_id);
      const aligned = scenario ? run.decision.action === scenario.recommended_action : false;
      const alignment = aligned ? 1 : 0.55;
      const rewardQuality = Math.max(0, Math.min(1, 0.5 + run.step.reward / 3));
      const explanationQuality = Math.max(0, Math.min(1, run.explanation.confidence));
      const riskManagement = Math.max(0, Math.min(1, (alignment + explanationQuality) / 2));
      const overall = Number((0.35 * alignment + 0.25 * rewardQuality + 0.25 * riskManagement + 0.15 * explanationQuality).toFixed(3));

      return {
        event_id: `${run.batch_id}-${run.scenario_id}-${run.streamed_at}`,
        timestamp: run.streamed_at,
        scenario_id: run.scenario_id,
        scenario_title: run.scenario_title,
        decision: run.decision,
        explanation: run.explanation,
        grade: {
          overall,
          alignment: Number(alignment.toFixed(3)),
          reward_quality: Number(rewardQuality.toFixed(3)),
          risk_management: Number(riskManagement.toFixed(3)),
          explanation_quality: Number(explanationQuality.toFixed(3)),
          verdict: overall >= 0.82 ? "excellent" : overall >= 0.65 ? "good" : "watch",
        },
        step: run.step,
      };
    },
    [scenarios]
  );

  const applyStreamToDashboard = useCallback((events: LiveStreamEvent[]) => {
    if (!events.length) {
      return;
    }

    const latest = events[0];
    const mergedHistory = [...events]
      .reverse()
      .map((event, index) => ({
        month: index + 1,
        action: event.decision.action,
        reward: event.step.reward,
        net_worth: event.step.state.balance + event.step.state.investments - event.step.state.debt,
        balance: event.step.state.balance,
        investments: event.step.state.investments,
        debt: event.step.state.debt,
        credit_score: event.step.state.credit_score,
        event: event.step.state.history[0]?.event,
        transaction: event.step.transaction ?? undefined,
      }));

    setState({
      ...latest.step.state,
      history: mergedHistory,
    });
    setLastReward(latest.step.reward);
    setLastDecision(latest.decision);
    setLastExplanation(latest.explanation);
  }, []);

  const refreshState = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.state();
      setState(data);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshState();
    void api
      .scenarios()
      .then(setScenarios)
      .catch((e) => setError((e as Error).message));
    void api
      .scenarioHistory()
      .then(setScenarioRuns)
      .catch(() => {
        // History is optional for the initial load.
      });
    void api
      .continuousStatus()
      .then((status) => {
        setStreamStatus(status);
        setStreamAnalysis(status.analysis);
        setStreamIntervalSeconds(status.interval_seconds || 3);
      })
      .catch(() => {
        // Live stream is optional for initial load.
      });
    void api
      .continuousEvents(18)
      .then((events) => {
        setStreamEvents(events);
        applyStreamToDashboard(events);
      })
      .catch(() => {
        // Live stream is optional for initial load.
      });
  }, [applyStreamToDashboard, refreshState]);

  useEffect(() => {
    const timer = setInterval(() => {
      void api
        .continuousStatus()
        .then((status) => {
          setStreamStatus(status);
          setStreamAnalysis(status.analysis);
          if (status.running) {
            return api.continuousEvents(18);
          }
          return null;
        })
        .then((events) => {
          if (events) {
            setStreamEvents(events);
            applyStreamToDashboard(events);
          }
        })
        .catch(() => {
          // Avoid noisy polling errors in UI.
        });
    }, 3000);

    return () => clearInterval(timer);
  }, [applyStreamToDashboard]);

  const reset = useCallback(async () => {
    setLoading(true);
    setError("");
    setTaskResult(null);
    try {
      const next = await api.reset();
      setState(next);
      setLastReward(0);
      setLastDecision(null);
      setLastExplanation(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  const performAction = useCallback(async (action: ActionType) => {
    setLoading(true);
    setError("");
    try {
      const result: StepResult = await api.step(action);
      setState(result.state);
      setLastReward(result.reward);
      setLastDecision(result.decision ?? null);
      setLastExplanation(result.explanation ?? null);
      return result;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const runAgent = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await api.runAgent();
      setState(result.state);
      setLastReward(result.reward);
      setLastDecision(result.decision ?? null);
      setLastExplanation(result.explanation ?? null);
      return result;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const runTask = useCallback(async (difficulty: "easy" | "medium" | "hard") => {
    setLoading(true);
    setError("");
    try {
      const result = await api.runTask(difficulty);
      setTaskResult(result);
      setState(result.final_state);
      const board = await api.leaderboard();
      setLeaderboard(board);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  const runScenario = useCallback(async (scenarioId: string) => {
    setLoading(true);
    setError("");
    try {
      const result = await api.runScenario(scenarioId);
      setScenarioRuns((previous) => [result, ...previous].slice(0, 12));
      const liveEvent = mapScenarioRunToLiveEvent(result);
      setStreamEvents((previous) => {
        const merged = [liveEvent, ...previous].slice(0, 18);
        applyStreamToDashboard(merged);
        return merged;
      });
      setLastDecision(result.decision);
      setLastExplanation(result.explanation);
      return result;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  }, [applyStreamToDashboard, mapScenarioRunToLiveEvent]);

  const runScenarioStream = useCallback(async (scenarioIds?: string[]) => {
    setLoading(true);
    setError("");
    try {
      const results = await api.runScenarioStream(scenarioIds);
      setScenarioRuns((previous) => [...results, ...previous].slice(0, 12));
      const liveEvents = results.map(mapScenarioRunToLiveEvent);
      setStreamEvents((previous) => {
        const merged = [...liveEvents, ...previous].slice(0, 18);
        applyStreamToDashboard(merged);
        return merged;
      });
      if (results[0]) {
        setLastDecision(results[0].decision);
        setLastExplanation(results[0].explanation);
      }
      return results;
    } catch (e) {
      setError((e as Error).message);
      return [];
    } finally {
      setLoading(false);
    }
  }, [applyStreamToDashboard, mapScenarioRunToLiveEvent]);

  const startContinuousStream = useCallback(async (intervalSeconds?: number) => {
    setLoading(true);
    setError("");
    try {
      const interval = intervalSeconds ?? streamIntervalSeconds;
      const status = await api.startContinuous(interval);
      setStreamStatus(status);
      setStreamAnalysis(status.analysis);
      const events = await api.continuousEvents(18);
      setStreamEvents(events);
      applyStreamToDashboard(events);
      return status;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  }, [applyStreamToDashboard, streamIntervalSeconds]);

  const stopContinuousStream = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const status = await api.stopContinuous();
      setStreamStatus(status);
      setStreamAnalysis(status.analysis);
      const events = await api.continuousEvents(18);
      setStreamEvents(events);
      applyStreamToDashboard(events);
      return status;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  }, [applyStreamToDashboard]);

  const refreshContinuousStream = useCallback(async () => {
    try {
      const [status, analysis, events] = await Promise.all([api.continuousStatus(), api.continuousAnalysis(), api.continuousEvents(18)]);
      setStreamStatus(status);
      setStreamAnalysis(analysis);
      setStreamEvents(events);
      applyStreamToDashboard(events);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [applyStreamToDashboard]);

  const exportCsv = useCallback(async () => {
    setError("");
    try {
      const blob = await api.exportCsv();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "finagent_simulation.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  const netWorth = useMemo(() => {
    if (!state) {
      return 0;
    }
    return state.balance + state.investments - state.debt;
  }, [state]);

  return {
    state,
    loading,
    error,
    actions: ACTIONS,
    lastReward,
    lastDecision,
    lastExplanation,
    netWorth,
    taskResult,
    leaderboard,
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
  };
}
