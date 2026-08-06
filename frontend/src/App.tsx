import { useEffect, useState } from "react";
import { BacktestChart } from "./components/BacktestChart";
import { JournalPanel } from "./components/JournalPanel";
import { StatsDashboard } from "./components/StatsDashboard";
import { RefreshCw, Layers, Sparkles, TrendingUp, ChevronRight } from "lucide-react";

interface SavedTrade {
  id: number;
  date: string;
  asset: string;
  direction: string;
  entry_time: string;
  entry_price: number;
  sl_price: number;
  tp_price: number;
  exit_time: string | null;
  exit_price: number | null;
  outcome: string;
  notes: string | null;
  is_automated: boolean;
  created_at: string;
  contracts?: number;
  contract_size?: string;
  use_partials?: boolean;
  tp1_price?: number | null;
  commission_paid?: number;
  slippage_points?: number;
  pnl_usd?: number;
}

export default function App() {
  const [selectedDate, setSelectedDate] = useState<string>("");
  const [chartData, setChartData] = useState<any>(null);
  const [loadingChart, setLoadingChart] = useState<boolean>(false);
  const [savedTrades, setSavedTrades] = useState<SavedTrade[]>([]);
  const [isFetchingData, setIsFetchingData] = useState<boolean>(false);
  const [timeframe, setTimeframe] = useState<string>("1m");
  const [stats, setStats] = useState<any>(null);

  // Sidebar Layout States (Left days list sidebar is removed, keeping right journal/bias togglable)
  const [rightSidebarOpen, setRightSidebarOpen] = useState<boolean>(true);
  const [activeSymbol, setActiveSymbol] = useState<string>("NQ=F");

  // 1. Fetch continuous candles and day-by-day analyses
  const fetchContinuousData = async (symbol: string, tf: string) => {
    setLoadingChart(true);
    try {
      const res = await fetch(`/api/continuous-data?symbol=${symbol}&timeframe=${tf}`);
      if (res.ok) {
        const data = await res.json();
        setChartData(data);
        
        // Default selected date to the latest day in the response
        if (data.days && data.days.length > 0) {
          const sortedDays = [...data.days].sort((a: any, b: any) => b.date.localeCompare(a.date));
          setSelectedDate(sortedDays[0].date);
        }
      } else {
        setChartData(null);
      }
    } catch (err) {
      console.error("Error fetching continuous chart data:", err);
      setChartData(null);
    } finally {
      setLoadingChart(false);
    }
  };

  // 2. Fetch logged trades and stats
  const fetchTradesAndStats = async () => {
    try {
      const tradesRes = await fetch("/api/trades");
      const tradesData = await tradesRes.json();
      setSavedTrades(tradesData);
    } catch (err) {
      console.error("Error fetching trades:", err);
    }
    try {
      const statsRes = await fetch("/api/stats");
      const statsData = await statsRes.json();
      setStats(statsData);
    } catch (err) {
      console.error("Error fetching stats:", err);
    }
  };

  // Trigger historical downloads
  const handleFetchRecentData = async () => {
    setIsFetchingData(true);
    try {
      const res = await fetch("/api/fetch-data?period=30d", { method: "POST" });
      if (res.ok) {
        alert("30 kunlik ma'lumotlar muvaffaqiyatli yuklandi!");
        await fetchContinuousData(activeSymbol, timeframe);
      } else {
        alert("Ma'lumot yuklashda xatolik yuz berdi.");
      }
    } catch (err) {
      console.error(err);
      alert("Aloqa xatoligi.");
    } finally {
      setIsFetchingData(false);
    }
  };

  useEffect(() => {
    fetchContinuousData(activeSymbol, timeframe);
    fetchTradesAndStats();
  }, [activeSymbol, timeframe]);

  const handleHoverDateChange = (dateStr: string) => {
    if (dateStr && dateStr !== selectedDate) {
      setSelectedDate(dateStr);
    }
  };

  // Log new trade
  const handleAddTrade = async (trade: any) => {
    const res = await fetch("/api/trades", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(trade),
    });
    if (res.ok) {
      await fetchTradesAndStats();
      await fetchContinuousData(activeSymbol, timeframe); // Re-fetch to update cached simulations!
    }
  };

  // Delete trade
  const handleDeleteTrade = async (id: number) => {
    const res = await fetch(`/api/trades/${id}`, { method: "DELETE" });
    if (res.ok) {
      await fetchTradesAndStats();
    }
  };
  const activeDayData = chartData?.days?.find((d: any) => d.date === selectedDate);
  const dailyBias = activeDayData?.daily_bias;

  const getNYDateStr = (timestamp: number) => {
    const date = new Date(timestamp * 1000);
    const yyyy = date.toLocaleDateString("en-US", { timeZone: "America/New_York", year: "numeric" });
    const mm = date.toLocaleDateString("en-US", { timeZone: "America/New_York", month: "2-digit" });
    const dd = date.toLocaleDateString("en-US", { timeZone: "America/New_York", day: "2-digit" });
    return `${yyyy}-${mm}-${dd}`;
  };

  const activeNewsEvents = chartData?.news_events?.filter((news: any) => {
    return getNYDateStr(news.time) === selectedDate;
  }) || [];

  return (
    <div className="min-h-screen bg-[#080b13] text-slate-100 flex flex-col font-sans">
      {/* Top Header Navigation */}
      <header className="border-b border-slate-900 bg-slate-950/80 sticky top-0 z-50 backdrop-blur-md px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 bg-gradient-to-tr from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20">
            <Layers className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent">
              ICT Core-Vision Backtester
            </h1>
            <p className="text-xs text-slate-500 font-medium">
              Midnight Open • SMT Divergence • Silver Bullet FVG Engine
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Panel Toggle Buttons */}
          <div className="flex bg-slate-900 border border-slate-800 p-1 rounded-xl">
            <button
              onClick={() => setRightSidebarOpen(prev => !prev)}
              className={`p-2 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
                rightSidebarOpen 
                  ? "bg-slate-800 text-blue-400 border border-slate-700 shadow-sm" 
                  : "text-slate-500 hover:text-slate-350"
              }`}
              title="Jurnal va AI Bias panelini yoqish/o'chirish"
            >
              <Layers className="h-4 w-4" />
              <span className="hidden sm:inline">Jurnal & Bias</span>
            </button>
          </div>

          <button
            onClick={handleFetchRecentData}
            disabled={isFetchingData}
            className="bg-blue-600/10 border border-blue-500/20 hover:bg-blue-600/20 text-blue-400 text-xs px-4 py-2.5 rounded-xl font-semibold flex items-center gap-2 transition-all"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isFetchingData ? "animate-spin" : ""}`} />
            {isFetchingData ? "Yuklanmoqda..." : "Oxirgi 30 kunlik ma'lumotni yuklash"}
          </button>
        </div>
      </header>

      {/* Main Layout Workspace (Continuous layout: Chart is first, news, analysis and stats sit underneath) */}
      <main className="flex-1 flex flex-col p-6 gap-6 max-w-[1600px] w-full mx-auto">


        {/* Row 1: Chart - Takes full screen width for optimal split view */}
        <div className="w-full">
          <BacktestChart 
            data={chartData} 
            loading={loadingChart} 
            timeframe={timeframe} 
            onTimeframeChange={setTimeframe} 
            onHoverDateChange={handleHoverDateChange}
            activeSymbol={activeSymbol}
          />
        </div>

        {/* Row 2: Analysis, News, and Journal Workspace - Under the chart */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 transition-all duration-300">
          {/* Left/Middle area: Daily Bias and Educational info */}
          <div className={`${rightSidebarOpen ? "lg:col-span-2" : "lg:col-span-3"} flex flex-col gap-6`}>
            {/* Stats Dashboard */}
            <StatsDashboard stats={stats} />

            {rightSidebarOpen && (
              /* Daily Bias Widget */
              <div className="glass-card rounded-2xl p-5 border border-slate-800 flex flex-col justify-between min-h-[140px] bg-gradient-to-tr from-slate-950/80 to-slate-900/50 backdrop-blur-md">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className={`h-2 w-2 rounded-full animate-pulse ${
                      dailyBias?.bias === "BULLISH" 
                        ? "bg-emerald-500 shadow-lg shadow-emerald-500/50" 
                        : dailyBias?.bias === "BEARISH" 
                          ? "bg-rose-500 shadow-lg shadow-rose-500/50" 
                          : "bg-blue-500"
                    }`} />
                    <h3 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                      AI Daily Bias {selectedDate && `• ${selectedDate}`}
                    </h3>
                  </div>
                  <div className="flex items-center gap-2">
                    {dailyBias && (
                      <span className={`px-2 py-0.5 rounded text-[9px] uppercase font-extrabold ${
                        dailyBias.confidence === "STRONG" 
                          ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30" 
                          : "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                      }`}>
                        {dailyBias.confidence} Ishonch
                      </span>
                    )}
                    <button 
                      onClick={() => setRightSidebarOpen(false)}
                      className="p-1 hover:bg-slate-900 rounded-lg text-slate-500 hover:text-slate-350 transition-colors cursor-pointer"
                      title="Panelni yopish"
                    >
                      <ChevronRight className="h-4 w-4" />
                    </button>
                  </div>
                </div>
                
                {dailyBias ? (
                  <div className="mt-3 flex-1 flex flex-col justify-center">
                    <div className="flex items-baseline gap-2">
                      <span className={`text-xl font-black tracking-tight ${
                        dailyBias.bias === "BULLISH" 
                          ? "text-emerald-400" 
                          : dailyBias.bias === "BEARISH" 
                            ? "text-rose-400" 
                            : "text-slate-400"
                      }`}>
                        {dailyBias.bias}
                      </span>
                      <span className="text-slate-500 text-[10px] font-semibold uppercase">yo'nalishi</span>
                    </div>
                    <p className="text-xs text-slate-400 mt-1.5 leading-relaxed font-medium">
                      {dailyBias.explanation}
                    </p>
                  </div>
                ) : (
                  <p className="text-xs text-slate-500 italic mt-3">
                    Grafik ustiga sichqonchani olib borsangiz, o'sha kunning Daily Bias tahlili chiqadi.
                  </p>
                )}
              </div>
            )}

            {/* Educational info cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="glass-card rounded-2xl p-4 border border-slate-800/80">
                <div className="flex items-center gap-2 mb-2">
                  <Sparkles className="h-4 w-4 text-purple-400" />
                  <h4 className="text-slate-200 font-semibold text-xs uppercase tracking-wider">SMT Divergence qoidasi</h4>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">
                  NQ va ES fyucheslarining bir-biri bilan korrelyatsiyasini tekshiradi. Agar NQ pre-market high/low darajasini yorib o'tsa-yu, lekin ES buni bajara olmasa, bu bozorning burilish nuqtasi (SMT divergence) hisoblanadi.
                </p>
              </div>
              <div className="glass-card rounded-2xl p-4 border border-slate-800/80">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="h-4 w-4 text-emerald-400" />
                  <h4 className="text-slate-200 font-semibold text-xs uppercase tracking-wider">Silver Bullet FVG Entry</h4>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">
                  GMT-4 bo'yicha 10:00 - 11:00 AM New York vaqtida hosil bo'lgan Fair Value Gap (FVG) bo'shliqlarining qayta retest qilinishi yuqori darajadagi ehtimollikli savdo kirish nuqtalari deb belgilanadi.
                </p>
              </div>
            </div>
          </div>

          {/* Right Area: Journal Panel */}
          <div className={`lg:col-span-1 ${rightSidebarOpen ? "block" : "hidden"}`}>
            <JournalPanel
              currentDate={selectedDate}
              autoTrades={activeDayData ? activeDayData.automated_trades : []}
              savedTrades={savedTrades}
              onAddTrade={handleAddTrade}
              onDeleteTrade={handleDeleteTrade}
              newsEvents={activeNewsEvents}
              activeSymbol={activeSymbol}
              onActiveSymbolChange={setActiveSymbol}
            />
          </div>
        </div>
      </main>

      <footer className="border-t border-slate-900 bg-slate-950 py-4 text-center text-xs text-slate-600">
        © 2026 ICT Core-Vision Backtester • 100% Bepul Tarixiy Tahlil Platformasi
      </footer>
    </div>
  );
}
