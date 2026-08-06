import React, { useEffect, useRef, useState } from "react";
import { createChart, LineStyle, CandlestickSeries, LineSeries, createSeriesMarkers } from "lightweight-charts";
import type { IChartApi, UTCTimestamp, SeriesMarker } from "lightweight-charts";
import { TrendingUp, Activity, Layers, Columns, Rows, Play, Pause, RotateCcw, ChevronRight, Eye, EyeOff } from "lucide-react";

interface Candle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface Level {
  midnight_open: number | null;
  premarket_high: number | null;
  premarket_low: number | null;
  open_930: number | null;
  equilibrium?: number | null;
  pdh?: number | null;
  pdl?: number | null;
  asian_high?: number | null;
  asian_low?: number | null;
}

interface SMT {
  time: number;
  type: string;
  description: string;
  nq_price: number;
  es_price: number;
}

interface MSS {
  time: number;
  type: string;
  price: number;
  description: string;
}

interface FVG {
  time: number;
  type: string;
  top: number;
  bottom: number;
  candle_time: string;
  status: string;
}

interface AutoTrade {
  asset: string;
  direction: string;
  entry_time: string;
  entry_price: number;
  sl_price: number;
  tp_price: number;
  exit_time: string | null;
  exit_price: number | null;
  outcome: string;
  notes: string;
}

interface NewsEvent {
  time: number;
  time_str: string;
  name: string;
  impact: string;
  description: string;
}

interface DailyBias {
  bias: string;
  confidence: string;
  explanation: string;
}

interface DayAnalysis {
  date: string;
  levels_nq: Level;
  levels_es: Level;
  smt_divergence: SMT[];
  mss: MSS[];
  fvgs: FVG[];
  automated_trades: AutoTrade[];
  firstTime: number;
  lastTime: number;
  daily_bias?: DailyBias;
}

interface ChartData {
  candles_nq: Candle[];
  candles_es: Candle[];
  days: DayAnalysis[];
  news_events?: NewsEvent[];
}

interface BacktestChartProps {
  data: ChartData | null;
  loading: boolean;
  timeframe: string;
  onTimeframeChange: (tf: string) => void;
  onHoverDateChange: (dateStr: string) => void;
  activeSymbol?: string;
}

interface IndicatorVisibility {
  midnightOpen: boolean;
  open930: boolean;
  premarketRange: boolean;
  equilibrium: boolean;
  pdhPdl: boolean;
  asianRange: boolean;
  fvgs: boolean;
  smt: boolean;
  mss: boolean;
  trades: boolean;
  news: boolean;
  sessions: boolean;
}

export const BacktestChart: React.FC<BacktestChartProps> = ({ 
  data, 
  loading, 
  timeframe, 
  onTimeframeChange,
  onHoverDateChange,
  activeSymbol
}) => {
  const [viewMode, setViewMode] = useState<"NQ" | "ES" | "SPLIT_V" | "SPLIT_H">("NQ");

  useEffect(() => {
    if (activeSymbol === "NQ" || activeSymbol === "ES") {
      setViewMode(activeSymbol);
    } else {
      setViewMode("NQ");
    }
  }, [activeSymbol]);

  // Indicator Visibility States
  const [indicatorVisibility, setIndicatorVisibility] = useState<IndicatorVisibility>({
    midnightOpen: true,
    open930: true,
    premarketRange: true,
    equilibrium: true,
    pdhPdl: true,
    asianRange: true,
    fvgs: true,
    smt: true,
    mss: true,
    trades: true,
    news: true,
    sessions: true,
  });
  const [isIndicatorsOpen, setIsIndicatorsOpen] = useState<boolean>(false);
  const indicatorsRef = useRef<HTMLDivElement>(null);

  // Timezone States
  const [chartTimezone, setChartTimezone] = useState<"local" | "NY" | "UTC">("NY");
  const [isTimezoneOpen, setIsTimezoneOpen] = useState<boolean>(false);
  const timezoneRef = useRef<HTMLDivElement>(null);

  // Close dropdowns on click outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (indicatorsRef.current && !indicatorsRef.current.contains(event.target as Node)) {
        setIsIndicatorsOpen(false);
      }
      if (timezoneRef.current && !timezoneRef.current.contains(event.target as Node)) {
        setIsTimezoneOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  // Replay Mode States
  const [isReplayMode, setIsReplayMode] = useState<boolean>(false);
  const [replayIndex, setReplayIndex] = useState<number>(0);
  const [replaySpeed, setReplaySpeed] = useState<number>(1); // 1x, 2x, 5x, 10x
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const playIntervalRef = useRef<any | null>(null);

  const nqChartContainerRef = useRef<HTMLDivElement>(null);
  const esChartContainerRef = useRef<HTMLDivElement>(null);

  const nqChartRef = useRef<IChartApi | null>(null);
  const esChartRef = useRef<IChartApi | null>(null);

  const getChartHeight = () => {
    if (viewMode === "NQ" || viewMode === "ES") return 520;
    if (viewMode === "SPLIT_V") return 280;
    return 480; // SPLIT_H
  };

  // Replay: Reset to NY Open (09:30 AM EST)
  const resetReplay = () => {
    if (!data || data.candles_nq.length === 0) return;
    setIsPlaying(false);
    const openIndex = data.candles_nq.findIndex((c) => {
      const nyTime = new Date(c.time * 1000).toLocaleTimeString("en-US", {
        timeZone: "America/New_York",
        hour12: false,
      });
      return nyTime >= "09:30:00";
    });
    setReplayIndex(openIndex !== -1 ? openIndex : 0);
  };

  // Replay: Initialize or clear
  useEffect(() => {
    if (isReplayMode) {
      resetReplay();
    } else {
      setIsPlaying(false);
    }
  }, [isReplayMode]);

  // Replay Playback Engine Interval
  useEffect(() => {
    if (isPlaying && isReplayMode && data) {
      const maxIndex = data.candles_nq.length;
      // Interval duration depends on speed (e.g. 1000ms / speed)
      const intervalMs = Math.max(100, 1000 / replaySpeed);
      
      playIntervalRef.current = setInterval(() => {
        setReplayIndex((prev) => {
          if (prev >= maxIndex - 1) {
            setIsPlaying(false);
            return prev;
          }
          return prev + 1;
        });
      }, intervalMs);
    } else {
      if (playIntervalRef.current) {
        clearInterval(playIntervalRef.current);
      }
    }
    
    return () => {
      if (playIntervalRef.current) {
        clearInterval(playIntervalRef.current);
      }
    };
  }, [isPlaying, isReplayMode, replaySpeed, data]);

  // Main Chart Drawing Effect
  useEffect(() => {
    // 1. Cleanup old charts first
    const cleanup = () => {
      if (nqChartRef.current) {
        nqChartRef.current.remove();
        nqChartRef.current = null;
      }
      if (esChartRef.current) {
        esChartRef.current.remove();
        esChartRef.current = null;
      }
    };

    cleanup();

    if (!data) return;

    const showNQ = viewMode === "NQ" || viewMode === "SPLIT_V" || viewMode === "SPLIT_H";
    const showES = viewMode === "ES" || viewMode === "SPLIT_V" || viewMode === "SPLIT_H";

    // Dynamic Slices for replay mode
    const visibleCandlesNQ = isReplayMode 
      ? data.candles_nq.slice(0, replayIndex + 1)
      : data.candles_nq;

    const visibleCandlesES = isReplayMode 
      ? data.candles_es.slice(0, replayIndex + 1)
      : data.candles_es;

    if (visibleCandlesNQ.length === 0) return;

    const maxVisibleTime = isReplayMode && data.candles_nq[replayIndex]
      ? data.candles_nq[replayIndex].time
      : Infinity;

    const createSingleChart = (
      container: HTMLDivElement, 
      symbol: "NQ" | "ES", 
      candles: Candle[]
    ) => {
      if (!candles || candles.length === 0) return null;

      const tz = chartTimezone === "NY" ? "America/New_York" : chartTimezone === "UTC" ? "UTC" : undefined;

      const chart = createChart(container, {
        width: container.clientWidth || 500,
        height: getChartHeight(),
        layout: {
          background: { color: "#0f172a" },
          textColor: "#94a3b8",
        },
        grid: {
          vertLines: { color: "#1e293b" },
          horzLines: { color: "#1e293b" },
        },
        crosshair: {
          mode: 0,
        },
        localization: {
          timeFormatter: (timestamp: number) => {
            const date = new Date(timestamp * 1000);
            return date.toLocaleString("en-US", {
              timeZone: tz,
              month: "short",
              day: "numeric",
              hour: "2-digit",
              minute: "2-digit",
              hour12: false
            });
          },
        },
        timeScale: {
          timeVisible: true,
          secondsVisible: false,
          borderColor: "#334155",
          tickMarkFormatter: (time: number, tickMarkType: number) => {
            const date = new Date(time * 1000);
            if (tickMarkType < 3) {
              return date.toLocaleDateString("en-US", {
                timeZone: tz,
                month: "short",
                day: "numeric"
              });
            }
            return date.toLocaleTimeString("en-US", {
              timeZone: tz,
              hour: "2-digit",
              minute: "2-digit",
              hour12: false
            });
          }
        },
      });

      // Add Candlestick Series
      const candleSeries = chart.addSeries(CandlestickSeries, {
        upColor: "#10b981",
        downColor: "#f43f5e",
        borderVisible: false,
        wickUpColor: "#10b981",
        wickDownColor: "#f43f5e",
      });

      // Set candle data
      const chartCandles = candles.map((c) => ({
        time: c.time as UTCTimestamp,
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close,
      }));
      candleSeries.setData(chartCandles);

      // Draw level segment lines for each day
      const drawLevelLine = (value: number | null, color: string, name: string, firstTime: number, lastTime: number, style: LineStyle = LineStyle.Dashed) => {
        if (value === null || value === undefined || firstTime === 0 || lastTime === 0) return;
        const lineSeries = chart.addSeries(LineSeries, {
          color,
          lineWidth: 2,
          lineStyle: style,
          title: name,
          priceLineVisible: false,
        });
        const dataPoints = firstTime === lastTime
          ? [{ time: firstTime as UTCTimestamp, value }]
          : [
              { time: firstTime as UTCTimestamp, value },
              { time: lastTime as UTCTimestamp, value },
            ];
        lineSeries.setData(dataPoints);
      };

      // Loop through each day and draw its levels
      data.days.forEach((dayAnalysis) => {
        const levels = symbol === "NQ" ? dayAnalysis.levels_nq : dayAnalysis.levels_es;
        const dayFirstTime = dayAnalysis.firstTime;
        const dayLastTime = dayAnalysis.lastTime;
        
        // If in replay mode, we only show levels for days that have printed
        if (isReplayMode && dayFirstTime > maxVisibleTime) return;

        if (indicatorVisibility.midnightOpen) {
          drawLevelLine(levels.midnight_open, "#3b82f6", "Midnight Open", dayFirstTime, dayLastTime, LineStyle.Dotted);
        }
        if (indicatorVisibility.open930) {
          drawLevelLine(levels.open_930, "#a855f7", "9:30 Open", dayFirstTime, dayLastTime, LineStyle.Dashed);
        }
        if (indicatorVisibility.premarketRange) {
          drawLevelLine(levels.premarket_high, "#ef4444", "Pre-Market High", dayFirstTime, dayLastTime, LineStyle.Solid);
          drawLevelLine(levels.premarket_low, "#10b981", "Pre-Market Low", dayFirstTime, dayLastTime, LineStyle.Solid);
        }
        if (indicatorVisibility.equilibrium) {
          drawLevelLine(levels.equilibrium || null, "#eab308", "Equilibrium (50%)", dayFirstTime, dayLastTime, LineStyle.Dashed);
        }
        if (indicatorVisibility.pdhPdl) {
          drawLevelLine(levels.pdh || null, "#f97316", "Prev Day High", dayFirstTime, dayLastTime, LineStyle.Solid);
          drawLevelLine(levels.pdl || null, "#f97316", "Prev Day Low", dayFirstTime, dayLastTime, LineStyle.Solid);
        }
        if (indicatorVisibility.asianRange) {
          drawLevelLine(levels.asian_high || null, "#06b6d4", "Asian High", dayFirstTime, dayLastTime, LineStyle.Dashed);
          drawLevelLine(levels.asian_low || null, "#06b6d4", "Asian Low", dayFirstTime, dayLastTime, LineStyle.Dashed);
        }
      });

      // Draw Fair Value Gaps (FVGs) - primarily NQ in backend calculations
      if (symbol === "NQ" && indicatorVisibility.fvgs) {
        data.days.forEach((dayAnalysis) => {
          const dayLastTime = dayAnalysis.lastTime;
          dayAnalysis.fvgs.forEach((fvg, idx) => {
            if (fvg.time > maxVisibleTime) return;

            const color = fvg.type === "BULLISH" ? "rgba(16, 185, 129, 0.45)" : "rgba(244, 63, 94, 0.45)";
            const duration = 3600; 
            const endTime = Math.min(fvg.time + duration, dayLastTime);

            const topLine = chart.addSeries(LineSeries, {
              color,
              lineWidth: 1,
              lineStyle: LineStyle.Solid,
              title: `FVG ${idx + 1}`,
              priceLineVisible: false,
            });
            topLine.setData([
              { time: fvg.time as UTCTimestamp, value: fvg.top },
              { time: endTime as UTCTimestamp, value: fvg.top },
            ]);

            const bottomLine = chart.addSeries(LineSeries, {
              color,
              lineWidth: 1,
              lineStyle: LineStyle.Solid,
              priceLineVisible: false,
            });
            bottomLine.setData([
              { time: fvg.time as UTCTimestamp, value: fvg.bottom },
              { time: endTime as UTCTimestamp, value: fvg.bottom },
            ]);
          });
        });
      }

      // Markers (SMT, MSS, sessions, news, trades) compiled across all days
      const markers: SeriesMarker<UTCTimestamp>[] = [];

      data.days.forEach((dayAnalysis) => {
        // SMT Markers (on both charts if times match)
        if (dayAnalysis.smt_divergence && indicatorVisibility.smt) {
          dayAnalysis.smt_divergence.forEach((smt) => {
            if (smt.time > maxVisibleTime) return;
            const matchingCandle = candles.find((c) => Math.abs(c.time - smt.time) < 180);
            if (matchingCandle) {
              markers.push({
                time: matchingCandle.time as UTCTimestamp,
                position: smt.type === "BULLISH" ? "belowBar" : "aboveBar",
                color: smt.type === "BULLISH" ? "#10b981" : "#f43f5e",
                shape: "circle",
                text: `SMT ${smt.type}`,
                size: 1,
              });
            }
          });
        }

        // MSS Markers (primarily on NQ)
        if (symbol === "NQ" && dayAnalysis.mss && indicatorVisibility.mss) {
          dayAnalysis.mss.forEach((mss) => {
            if (mss.time > maxVisibleTime) return;
            markers.push({
              time: mss.time as UTCTimestamp,
              position: mss.type === "BULLISH" ? "belowBar" : "aboveBar",
              color: mss.type === "BULLISH" ? "#a855f7" : "#ec4899",
              shape: mss.type === "BULLISH" ? "arrowUp" : "arrowDown",
              text: `MSS ${mss.type}`,
              size: 1,
            });
          });
        }

        // Automated Trades (primarily on NQ)
        if (symbol === "NQ" && dayAnalysis.automated_trades && indicatorVisibility.trades) {
          dayAnalysis.automated_trades.forEach((trade) => {
            const entryHourMinSec = trade.entry_time; // HH:MM:SS
            // Match with candle.time
            const entryCandle = candles.find((c) => {
              const cTime = new Date(c.time * 1000).toLocaleTimeString("en-US", {
                timeZone: "America/New_York",
                hour12: false
              });
              return cTime === entryHourMinSec;
            });

            if (entryCandle && entryCandle.time <= maxVisibleTime) {
              markers.push({
                time: entryCandle.time as UTCTimestamp,
                position: trade.direction === "BUY" ? "belowBar" : "aboveBar",
                color: trade.outcome === "WIN" ? "#10b981" : "#f43f5e",
                shape: trade.direction === "BUY" ? "arrowUp" : "arrowDown",
                text: `SB Entry: ${trade.direction} (${trade.outcome})`,
                size: 1.3,
              });
            }
          });
        }

        // Session boundary indicators
        if (indicatorVisibility.sessions) {
          const dayCandles = candles.filter((c) => c.time >= dayAnalysis.firstTime && c.time <= dayAnalysis.lastTime);
          dayCandles.forEach((c) => {
            if (c.time > maxVisibleTime) return;
            const nyTime = new Date(c.time * 1000).toLocaleTimeString("en-US", {
              timeZone: "America/New_York",
              hour12: false,
            });

            if (nyTime === "02:00:00") {
              markers.push({
                time: c.time as UTCTimestamp,
                position: "belowBar",
                color: "#38bdf8",
                shape: "circle",
                text: "London Open",
                size: 0.8,
              });
            } else if (nyTime === "05:00:00") {
              markers.push({
                time: c.time as UTCTimestamp,
                position: "aboveBar",
                color: "#0284c7",
                shape: "circle",
                text: "London Close",
                size: 0.8,
              });
            } else if (nyTime === "08:30:00") {
              markers.push({
                time: c.time as UTCTimestamp,
                position: "belowBar",
                color: "#c084fc",
                shape: "circle",
                text: "NY Pre-Market",
                size: 0.8,
              });
            } else if (nyTime === "10:00:00") {
              markers.push({
                time: c.time as UTCTimestamp,
                position: "belowBar",
                color: "#f59e0b",
                shape: "circle",
                text: "SB Start",
                size: 0.8,
              });
            } else if (nyTime === "11:00:00") {
              markers.push({
                time: c.time as UTCTimestamp,
                position: "aboveBar",
                color: "#d97706",
                shape: "circle",
                text: "SB End",
                size: 0.8,
              });
            }
          });
        }
      });

      // 2. Economic News Overlay markers
      if (data.news_events && indicatorVisibility.news) {
        data.news_events.forEach((news) => {
          if (news.time > maxVisibleTime) return;
          const matchingCandle = candles.find((c) => Math.abs(c.time - news.time) < 180);
          if (matchingCandle) {
            markers.push({
              time: matchingCandle.time as UTCTimestamp,
              position: "aboveBar",
              color: "#f43f5e",
              shape: "circle",
              text: `🚨 NEWS: ${news.name}`,
              size: 1.1,
            });
          }
        });
      }

      markers.sort((a, b) => a.time - b.time);
      createSeriesMarkers(candleSeries, markers);

      // Subscribe to crosshair movement to notify dynamic date selection
      chart.subscribeCrosshairMove((param) => {
        if (!param.time) return;
        const date = new Date((param.time as number) * 1000);
        // Format as YYYY-MM-DD
        const yyyy = date.toLocaleDateString("en-US", { timeZone: "America/New_York", year: "numeric" });
        const mm = date.toLocaleDateString("en-US", { timeZone: "America/New_York", month: "2-digit" });
        const dd = date.toLocaleDateString("en-US", { timeZone: "America/New_York", day: "2-digit" });
        onHoverDateChange(`${yyyy}-${mm}-${dd}`);
      });

      if (isReplayMode) {
        chart.timeScale().scrollToPosition(0, true);
      } else {
        chart.timeScale().fitContent();
      }

      return chart;
    };

    // Create active charts
    let nqChart: IChartApi | null = null;
    let esChart: IChartApi | null = null;

    if (showNQ && nqChartContainerRef.current) {
      nqChart = createSingleChart(nqChartContainerRef.current, "NQ", visibleCandlesNQ);
      nqChartRef.current = nqChart;
    }

    if (showES && esChartContainerRef.current) {
      esChart = createSingleChart(esChartContainerRef.current, "ES", visibleCandlesES);
      esChartRef.current = esChart;
    }

    // Sync Time Scales
    if (nqChart && esChart) {
      let isSyncing = false;
      const nqTS = nqChart.timeScale();
      const esTS = esChart.timeScale();

      const syncES = (range: any) => {
        if (isSyncing || !range) return;
        isSyncing = true;
        esTS.setVisibleLogicalRange(range);
        isSyncing = false;
      };

      const syncNQ = (range: any) => {
        if (isSyncing || !range) return;
        isSyncing = true;
        nqTS.setVisibleLogicalRange(range);
        isSyncing = false;
      };

      nqTS.subscribeVisibleLogicalRangeChange(syncES);
      esTS.subscribeVisibleLogicalRangeChange(syncNQ);
    }

    // Resize handler
    const handleResize = () => {
      if (nqChartRef.current && nqChartContainerRef.current && showNQ) {
        nqChartRef.current.applyOptions({
          width: nqChartContainerRef.current.clientWidth,
          height: getChartHeight(),
        });
      }
      if (esChartRef.current && esChartContainerRef.current && showES) {
        esChartRef.current.applyOptions({
          width: esChartContainerRef.current.clientWidth,
          height: getChartHeight(),
        });
      }
    };

    window.addEventListener("resize", handleResize);

    const timeoutId = setTimeout(handleResize, 50);

    return () => {
      window.removeEventListener("resize", handleResize);
      clearTimeout(timeoutId);
      cleanup();
    };
  }, [data, viewMode, timeframe, isReplayMode, replayIndex, indicatorVisibility, chartTimezone]);

  if (loading) {
    return (
      <div className="w-full h-[520px] bg-slate-900/60 rounded-2xl flex items-center justify-center border border-slate-800">
        <div className="flex flex-col items-center gap-3">
          <Activity className="h-10 w-10 text-blue-500 animate-spin" />
          <p className="text-slate-400 text-sm">Ma'lumotlar yuklanmoqda va tahlil qilinmoqda...</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="w-full h-[520px] bg-slate-900/40 rounded-2xl flex items-center justify-center border border-slate-800 border-dashed">
        <div className="flex flex-col items-center gap-2 max-w-md text-center p-6">
          <Layers className="h-12 w-12 text-slate-600 mb-2" />
          <h3 className="text-slate-200 font-semibold text-lg">Grafik bo'sh</h3>
          <p className="text-slate-400 text-sm">
            Tahlil darajalarini, FVG va SMT farqlarini ko'rish uchun chap paneldan biror kunni tanlang yoki tarixiy ma'lumotlarni yuklang.
          </p>
        </div>
      </div>
    );
  }

  const showNQ = viewMode === "NQ" || viewMode === "SPLIT_V" || viewMode === "SPLIT_H";
  const showES = viewMode === "ES" || viewMode === "SPLIT_V" || viewMode === "SPLIT_H";

  const getSymbolLabel = (sym: string) => {
    if (sym === "NQ" || sym === "NSDQ" || sym === "NQ=F") return "NQ=F (Nasdaq Futures)";
    if (sym === "ES" || sym === "SPX" || sym === "ES=F") return "ES=F (S&P 500 Futures)";
    if (sym === "DJI" || sym === "DJ" || sym === "YM=F") return "YM=F (Dow Jones Futures)";
    if (sym === "DXY" || sym === "DX=F" || sym === "DX-Y.NYB") return "DX=F (Dollar Index Futures)";
    return `${sym} (Selected Asset)`;
  };

  return (
    <div className="w-full glass-card rounded-2xl p-4 border border-slate-800 flex flex-col gap-4">

      {/* 2. Controls header */}
      <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-4 border-b border-slate-800/80 pb-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-blue-500/10 rounded-lg text-blue-400">
            <TrendingUp className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-slate-200 font-semibold text-base">Bozor Grafik Tahlili</h2>
            <p className="text-xs text-slate-400">Sinxronlashtirilgan Multi-Chart & Simulyator Platformasi</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Replay mode button & controls */}
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800/80 p-1 rounded-lg">
            <button
              onClick={() => setIsReplayMode((prev) => !prev)}
              className={`px-3 py-1 rounded-md text-[10px] font-bold transition-all ${
                isReplayMode 
                  ? "bg-amber-600 text-white shadow-sm"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {isReplayMode ? "Replay Faol" : "Replay Mode"}
            </button>

            {isReplayMode && (
              <div className="flex items-center gap-1.5 px-2 border-l border-slate-800 ml-1">
                <button
                  onClick={() => setIsPlaying((prev) => !prev)}
                  title={isPlaying ? "Pause" : "Play"}
                  className="p-1 hover:text-white text-slate-400 transition-colors"
                >
                  {isPlaying ? <Pause className="h-3.5 w-3.5 text-amber-500" /> : <Play className="h-3.5 w-3.5 text-emerald-400" />}
                </button>
                <button
                  onClick={() => {
                    setIsPlaying(false);
                    setReplayIndex((p) => Math.min(data.candles_nq.length - 1, p + 1));
                  }}
                  title="Step Forward"
                  className="p-1 hover:text-white text-slate-400 transition-colors"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
                <button
                  onClick={resetReplay}
                  title="Reset to 09:30"
                  className="p-1 hover:text-white text-slate-400 transition-colors"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                </button>
                
                {/* Speed selector */}
                <select
                  value={replaySpeed}
                  onChange={(e) => setReplaySpeed(Number(e.target.value))}
                  className="bg-slate-950 border border-slate-800 text-[10px] text-amber-400 font-bold px-1.5 py-0.5 rounded focus:outline-none"
                >
                  <option value={1}>1x</option>
                  <option value={2}>2x</option>
                  <option value={5}>5x</option>
                  <option value={10}>10x</option>
                </select>
              </div>
            )}
          </div>

          {/* Indicators Visibility Dropdown */}
          <div className="relative" ref={indicatorsRef}>
            <button
              onClick={() => setIsIndicatorsOpen((prev) => !prev)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-[10px] font-bold transition-all duration-200 cursor-pointer ${
                isIndicatorsOpen
                  ? "bg-blue-600 border-blue-500 text-white shadow-lg"
                  : "bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <Eye className="h-3.5 w-3.5" />
              <span>Ko'rsatkichlar</span>
            </button>

            {isIndicatorsOpen && (
              <div className="absolute right-0 mt-2 w-64 bg-slate-950/95 backdrop-blur-md border border-slate-800 rounded-xl shadow-2xl p-2.5 z-50 flex flex-col gap-1 text-[11px]">
                <div className="text-[10px] uppercase font-bold text-slate-500 px-2 py-1 border-b border-slate-800/80 mb-1">
                  TradingView Qatlamlari
                </div>
                {[
                  { key: "midnightOpen", label: "Midnight Open (00:00)", color: "bg-blue-500" },
                  { key: "open930", label: "Market Open (09:30)", color: "bg-purple-500" },
                  { key: "premarketRange", label: "Pre-Market High/Low", color: "bg-red-500" },
                  { key: "equilibrium", label: "Equilibrium (50% PD)", color: "bg-yellow-500" },
                  { key: "pdhPdl", label: "PDH / PDL (Kechagi H/L)", color: "bg-orange-500" },
                  { key: "asianRange", label: "Asian Session (19:00-00:00)", color: "bg-cyan-500" },
                  { key: "fvgs", label: "Fair Value Gaps (FVG)", color: "bg-emerald-500" },
                  { key: "smt", label: "SMT Divergence", color: "bg-pink-500" },
                  { key: "mss", label: "Market Structure Shift (MSS)", color: "bg-purple-400" },
                  { key: "trades", label: "Automated SB Trades", color: "bg-amber-500" },
                  { key: "news", label: "Muhim Yangiliklar (News)", color: "bg-rose-500" },
                  { key: "sessions", label: "London/NY Seanslari", color: "bg-sky-400" },
                ].map((item) => {
                  const isVisible = indicatorVisibility[item.key as keyof IndicatorVisibility];
                  return (
                    <button
                      key={item.key}
                      onClick={() => setIndicatorVisibility((prev) => ({
                        ...prev,
                        [item.key]: !isVisible,
                      }))}
                      className="flex items-center justify-between w-full px-2 py-1.5 rounded-lg hover:bg-slate-900 text-slate-300 hover:text-white text-left transition-colors cursor-pointer"
                    >
                      <div className="flex items-center gap-2">
                        <span className={`w-2 h-2 rounded-full ${item.color}`} />
                        <span>{item.label}</span>
                      </div>
                      {isVisible ? (
                        <Eye className="h-3.5 w-3.5 text-blue-400" />
                      ) : (
                        <EyeOff className="h-3.5 w-3.5 text-slate-600" />
                      )}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div className="h-6 w-px bg-slate-800 hidden xl:block" />

          {/* Timeframe Selectors */}
          <div className="flex bg-slate-900 border border-slate-800/80 p-1 rounded-lg">
            {["1m", "3m", "5m", "15m", "1h"].map((tf) => (
              <button
                key={tf}
                onClick={() => onTimeframeChange(tf)}
                className={`px-2 py-1 rounded-md text-[10px] font-bold uppercase transition-all ${
                  timeframe === tf
                    ? "bg-blue-600 text-white shadow-sm"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {tf}
              </button>
            ))}
          </div>

          <div className="h-6 w-px bg-slate-800 hidden sm:block" />

          {/* View Mode Toggle Buttons */}
          <div className="flex bg-slate-900 border border-slate-800/80 p-1 rounded-lg gap-1">
            <button
              onClick={() => setViewMode("NQ")}
              title="Faqat NQ"
              className={`px-2.5 py-1 rounded-md text-[10px] font-bold transition-all ${
                viewMode === "NQ"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-500 hover:text-slate-300"
              }`}
            >
              NQ Only
            </button>
            <button
              onClick={() => setViewMode("ES")}
              title="Faqat ES"
              className={`px-2.5 py-1 rounded-md text-[10px] font-bold transition-all ${
                viewMode === "ES"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-500 hover:text-slate-300"
              }`}
            >
              ES Only
            </button>
            <button
              onClick={() => setViewMode("SPLIT_V")}
              title="Split Stacked (Ustma-ust)"
              className={`px-2.5 py-1 rounded-md text-[10px] font-bold transition-all flex items-center gap-1 ${
                viewMode === "SPLIT_V"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-500 hover:text-slate-300"
              }`}
            >
              <Rows className="h-3 w-3" />
              <span>Split (V)</span>
            </button>
            <button
              onClick={() => setViewMode("SPLIT_H")}
              title="Split Side-by-Side (Yonma-yon)"
              className={`px-2.5 py-1 rounded-md text-[10px] font-bold transition-all flex items-center gap-1 ${
                viewMode === "SPLIT_H"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-500 hover:text-slate-300"
              }`}
            >
              <Columns className="h-3 w-3" />
              <span>Split (H)</span>
            </button>
          </div>
        </div>
      </div>

      {/* 3. Chart Containers Grid */}
      <div className={`w-full ${viewMode === "SPLIT_H" ? "grid grid-cols-1 xl:grid-cols-2 gap-4" : "flex flex-col gap-4"}`}>
        {/* NQ Container */}
        <div 
          className="relative rounded-xl border border-slate-800/80 overflow-hidden bg-[#0f172a]"
          style={{ display: showNQ ? "block" : "none" }}
        >
          <div className="absolute top-3 left-3 z-10 bg-slate-950/80 border border-slate-800/60 text-[10px] text-blue-400 font-bold px-2 py-0.5 rounded shadow-sm">
            {getSymbolLabel(activeSymbol || "NQ")}
          </div>
          <div ref={nqChartContainerRef} className="w-full" style={{ height: `${getChartHeight()}px` }} />
        </div>

        {/* ES Container */}
        <div 
          className="relative rounded-xl border border-slate-800/80 overflow-hidden bg-[#0f172a]"
          style={{ display: showES ? "block" : "none" }}
        >
          <div className="absolute top-3 left-3 z-10 bg-slate-950/80 border border-slate-800/60 text-[10px] text-indigo-400 font-bold px-2 py-0.5 rounded shadow-sm">
            ES=F (S&P 500 Futures)
          </div>
          <div ref={esChartContainerRef} className="w-full" style={{ height: `${getChartHeight()}px` }} />
        </div>
      </div>

      {/* 4. Legend / Key levels descriptions & Timezone Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mt-2 pt-3 border-t border-slate-800/60 text-xs">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2.5 flex-1">
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 border-t-2 border-dotted border-blue-500 inline-block"></span>
            <span className="text-slate-400">Midnight Open (00:00 EST)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 border-t-2 border-dashed border-purple-500 inline-block"></span>
            <span className="text-slate-400">Market Open (09:30 EST)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 bg-red-500 inline-block"></span>
            <span className="text-slate-400">Pre-Market High</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 bg-emerald-500 inline-block"></span>
            <span className="text-slate-400">Pre-Market Low</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 border-t-2 border-dashed border-yellow-500 inline-block"></span>
            <span className="text-slate-400">Equilibrium (50% PD)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 bg-orange-500 inline-block"></span>
            <span className="text-slate-400">PDH / PDL (Prev Day H/L)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 border-t-2 border-dashed border-cyan-500 inline-block"></span>
            <span className="text-slate-400">Asian High/Low</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 bg-emerald-500/30 border border-emerald-500/70 inline-block rounded font-normal text-center text-[10px] text-emerald-400 leading-none">FVG</span>
            <span className="text-slate-400">Fair Value Gap</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-purple-400 font-bold text-[10px] uppercase">MSS</span>
            <span className="text-slate-400">Market Structure Shift</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-cyan-400 inline-block"></span>
            <span className="text-slate-400">Seans chegarasi belgilari</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 bg-rose-500 rounded-full inline-block"></span>
            <span className="text-slate-400">SMT / NEWS Marker</span>
          </div>
        </div>

        {/* Timezone Selector Widget */}
        <div className="relative self-end md:self-auto" ref={timezoneRef}>
          <button
            onClick={() => setIsTimezoneOpen((prev) => !prev)}
            className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-[10px] text-slate-350 hover:text-white hover:border-slate-700 transition-colors font-bold cursor-pointer"
          >
            <span>Vaqt zonasi:</span>
            <span className="text-blue-400">
              {chartTimezone === "NY" ? "Nyu-York (EST)" : chartTimezone === "UTC" ? "UTC" : "Mahalliy (Local)"}
            </span>
          </button>

          {isTimezoneOpen && (
            <div className="absolute right-0 bottom-full mb-1.5 w-40 bg-slate-950/95 backdrop-blur-md border border-slate-800 rounded-lg shadow-2xl p-1 z-50 flex flex-col gap-0.5 text-[10px]">
              {[
                { key: "NY", label: "Nyu-York (EST)" },
                { key: "local", label: "Mahalliy (Local)" },
                { key: "UTC", label: "UTC" },
              ].map((opt) => (
                <button
                  key={opt.key}
                  onClick={() => {
                    setChartTimezone(opt.key as any);
                    setIsTimezoneOpen(false);
                  }}
                  className={`w-full px-2 py-1.5 rounded text-left transition-colors cursor-pointer ${
                    chartTimezone === opt.key
                      ? "bg-blue-600/20 text-blue-400 font-bold"
                      : "text-slate-450 hover:bg-slate-900 hover:text-white"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
