import React from "react";
import { BarChart3, Percent, DollarSign, Award, ThumbsUp, ThumbsDown, ShieldAlert } from "lucide-react";

interface Stats {
  total_trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  net_pnl_usd: number;
  current_balance: number;
  total_commissions: number;
  total_slippage: number;
  avg_rr: number;
}

interface StatsDashboardProps {
  stats: Stats | null;
}

export const StatsDashboard: React.FC<StatsDashboardProps> = ({ stats }) => {
  if (!stats || stats.total_trades === 0) {
    return (
      <div className="glass-card rounded-2xl p-6 border border-slate-800 text-center flex flex-col justify-center h-full min-h-[140px] bg-slate-950/20">
        <BarChart3 className="h-7 w-7 text-slate-600 mx-auto mb-2" />
        <h3 className="text-slate-350 font-semibold text-xs uppercase tracking-wider">Statistika Mavjud Emas</h3>
        <p className="text-slate-500 text-[11px] mt-1 leading-relaxed max-w-xs mx-auto">
          Hisob balansi va win-rate ko'rsatkichlarini ko'rish uchun avval biror kun savdosini jurnalga saqlang.
        </p>
      </div>
    );
  }

  // Calculate colors based on win rate
  const getWinRateColor = (rate: number) => {
    if (rate >= 60) return "text-emerald-400";
    if (rate >= 40) return "text-yellow-400";
    return "text-rose-400";
  };

  const getPnlColor = (pnl: number) => {
    if (pnl > 0) return "text-emerald-400";
    if (pnl < 0) return "text-rose-400";
    return "text-slate-400";
  };

  return (
    <div className="w-full glass-card rounded-2xl p-5 border border-slate-800 bg-slate-950/40">
      <div className="flex items-center gap-2 mb-4 border-b border-slate-800/80 pb-3">
        <BarChart3 className="h-5 w-5 text-blue-400" />
        <h2 className="text-slate-200 font-semibold text-sm uppercase tracking-wider">Jurnal Statistikasi ($100k Capital)</h2>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        {/* Account Balance Card */}
        <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-3.5 flex flex-col justify-between">
          <div className="flex justify-between items-start text-slate-500 mb-1">
            <span className="text-[10px] font-bold uppercase tracking-wider">Hisob Balansi</span>
            <DollarSign className="h-4 w-4 text-blue-400" />
          </div>
          <div>
            <span className="text-xl font-black text-slate-100">${stats.current_balance.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</span>
            <div className={`text-[10px] mt-1 font-semibold ${getPnlColor(stats.net_pnl_usd)}`}>
              {stats.net_pnl_usd >= 0 ? `+${stats.net_pnl_usd.toFixed(2)}` : stats.net_pnl_usd.toFixed(2)} (Net P&L)
            </div>
          </div>
        </div>

        {/* Win Rate Card */}
        <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-3.5 flex flex-col justify-between">
          <div className="flex justify-between items-start text-slate-500 mb-1">
            <span className="text-[10px] font-bold uppercase tracking-wider">Win Rate</span>
            <Percent className="h-4 w-4 text-purple-400" />
          </div>
          <div>
            <span className={`text-xl font-black ${getWinRateColor(stats.win_rate)}`}>
              {stats.win_rate.toFixed(1)}%
            </span>
            <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
              <div 
                className={`h-full rounded-full ${
                  stats.win_rate >= 60 ? "bg-emerald-500" : stats.win_rate >= 40 ? "bg-yellow-500" : "bg-rose-500"
                }`}
                style={{ width: `${stats.win_rate}%` }}
              />
            </div>
          </div>
        </div>

        {/* Total Trades Card */}
        <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-3.5 flex flex-col justify-between">
          <div className="flex justify-between items-start text-slate-500 mb-1">
            <span className="text-[10px] font-bold uppercase tracking-wider">Jami Savdolar</span>
            <Award className="h-4 w-4 text-amber-400" />
          </div>
          <div>
            <span className="text-xl font-black text-slate-100">{stats.total_trades}</span>
            <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-400">
              <span className="flex items-center gap-0.5 text-emerald-400 font-semibold">
                <ThumbsUp className="h-3 w-3" /> {stats.wins} Yutdi
              </span>
              <span>•</span>
              <span className="flex items-center gap-0.5 text-rose-400 font-semibold">
                <ThumbsDown className="h-3 w-3" /> {stats.losses} Yutqazdi
              </span>
            </div>
          </div>
        </div>

        {/* Fees and Avg R:R Card */}
        <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-3.5 flex flex-col justify-between">
          <div className="flex justify-between items-start text-slate-500 mb-1">
            <span className="text-[10px] font-bold uppercase tracking-wider">Xarajatlar & R:R</span>
            <ShieldAlert className="h-4 w-4 text-rose-400" />
          </div>
          <div>
            <span className="text-xl font-black text-slate-100">1 : {stats.avg_rr.toFixed(1)}</span>
            <div className="text-[10px] text-rose-400 mt-1 font-semibold">
              Komissiya: ${stats.total_commissions.toFixed(2)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
