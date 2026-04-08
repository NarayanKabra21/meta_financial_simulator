import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { FinancialState } from "../types";

type ChartsPanelProps = {
  state: FinancialState;
};

export function ChartsPanel({ state }: ChartsPanelProps) {
  const chartData = state.history.map((h) => ({
    month: h.month,
    balance: h.balance,
    investments: h.investments,
    debt: h.debt,
    netWorth: h.net_worth,
    reward: h.reward,
  }));

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-lg">
        <h3 className="mb-3 font-display text-lg text-white">Balance, Investments, and Net Worth</h3>
        <div className="h-64">
          <ResponsiveContainer>
            <LineChart data={chartData}>
              <CartesianGrid stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="month" stroke="white" />
              <YAxis stroke="white" />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="balance" stroke="#5ecbff" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="investments" stroke="#ffd166" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="netWorth" stroke="#00d29f" strokeWidth={3} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-lg">
        <h3 className="mb-3 font-display text-lg text-white">Debt Trajectory</h3>
        <div className="h-64">
          <ResponsiveContainer>
            <LineChart data={chartData}>
              <CartesianGrid stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="month" stroke="white" />
              <YAxis stroke="white" />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="debt" stroke="#ff6f61" strokeWidth={3} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
