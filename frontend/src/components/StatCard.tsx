import { motion } from "framer-motion";

type StatCardProps = {
  label: string;
  value: string;
  tone?: "positive" | "negative" | "neutral";
};

export function StatCard({ label, value, tone = "neutral" }: StatCardProps) {
  const toneClass =
    tone === "positive"
      ? "from-mint/30 to-sky/20"
      : tone === "negative"
      ? "from-coral/35 to-rose-300/20"
      : "from-white/15 to-white/5";

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className={`rounded-2xl border border-white/20 bg-gradient-to-br ${toneClass} p-5 shadow-glass backdrop-blur-xl`}
    >
      <p className="text-xs uppercase tracking-[0.2em] text-white/70">{label}</p>
      <p className="mt-2 font-display text-2xl text-white">{value}</p>
    </motion.div>
  );
}
