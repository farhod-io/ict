import React, { useState, useEffect } from "react";
import { Plus, AlertTriangle, ChevronDown, MoreHorizontal, LayoutGrid, Save, Trash2, TrendingUp, TrendingDown, Zap } from "lucide-react";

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
  contracts?: number;
  contract_size?: string;
  use_partials?: boolean;
  tp1_price?: number | null;
  commission_paid?: number;
  slippage_points?: number;
  pnl_usd?: number;
}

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

interface JournalPanelProps {
  currentDate: string;
  autoTrades: AutoTrade[];
  savedTrades: SavedTrade[];
  onAddTrade: (trade: any) => Promise<void>;
  onDeleteTrade: (id: number) => Promise<void>;
  newsEvents: any[];
  activeSymbol: string;
  onActiveSymbolChange: (symbol: string) => void;
}

interface WatchlistItem {
  symbol: string;
  name: string;
  category: "INDICES" | "STOCKS";
  last: string;
  chg: string;
  chgPercent: string;
  isPositive: boolean;
  exchange: string;
  sector: string;
}

const WATCHLIST_ITEMS: WatchlistItem[] = [
  {
    symbol: "NQ=F",
    name: "Nasdaq 100 Futures",
    category: "INDICES",
    last: "30,407.00",
    chg: "-163.40",
    chgPercent: "-0.53%",
    isPositive: false,
    exchange: "NQ1! • CME",
    sector: "Indices • US"
  },
  {
    symbol: "ES=F",
    name: "S&P 500 Futures",
    category: "INDICES",
    last: "7,584.32",
    chg: "30.65",
    chgPercent: "0.41%",
    isPositive: true,
    exchange: "ES1! • CME",
    sector: "Indices • US"
  },
  {
    symbol: "YM=F",
    name: "Dow Jones Futures",
    category: "INDICES",
    last: "51,567.00",
    chg: "875.10",
    chgPercent: "1.73%",
    isPositive: true,
    exchange: "YM1! • CBOT",
    sector: "Indices • US"
  },
  {
    symbol: "DX=F",
    name: "Dollar Index Futures",
    category: "INDICES",
    last: "99.431",
    chg: "-0.119",
    chgPercent: "-0.12%",
    isPositive: false,
    exchange: "DX1! • ICE",
    sector: "Currencies • US"
  }
];

export const JournalPanel: React.FC<JournalPanelProps> = ({
  currentDate,
  autoTrades,
  savedTrades,
  onAddTrade,
  onDeleteTrade,
  newsEvents,
  activeSymbol,
  onActiveSymbolChange,
}) => {
  const [selectedTicker, setSelectedTicker] = useState<string>("NQ=F");
  const [indicesExpanded, setIndicesExpanded] = useState<boolean>(true);
  const [stocksExpanded, setStocksExpanded] = useState<boolean>(true);

  const [watchlist, setWatchlist] = useState<WatchlistItem[]>(WATCHLIST_ITEMS);
  const [lastUpdatedStr, setLastUpdatedStr] = useState<string>(
    new Date().toLocaleTimeString("uz-UZ", { hour: '2-digit', minute: '2-digit' }) + " GMT+5"
  );

  const fetchWatchlist = async () => {
    try {
      const res = await fetch("/api/watchlist");
      if (res.ok) {
        const data = await res.json();
        if (data.watchlist) {
          setWatchlist(data.watchlist);
          setLastUpdatedStr(new Date().toLocaleTimeString("uz-UZ", { hour: '2-digit', minute: '2-digit' }) + " GMT+5");
        }
      }
    } catch (err) {
      console.error("Error fetching watchlist:", err);
    }
  };

  useEffect(() => {
    fetchWatchlist();
    const interval = setInterval(fetchWatchlist, 15000); // 15s polling
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (activeSymbol === "NQ" || activeSymbol === "NSDQ") {
      setSelectedTicker("NQ=F");
    } else if (activeSymbol === "ES" || activeSymbol === "SPX") {
      setSelectedTicker("ES=F");
    } else if (activeSymbol === "DJI" || activeSymbol === "DJ") {
      setSelectedTicker("YM=F");
    } else if (activeSymbol === "DXY") {
      setSelectedTicker("DX=F");
    } else {
      setSelectedTicker(activeSymbol);
    }
  }, [activeSymbol]);

  const handleSelectSymbol = (symbol: string) => {
    setSelectedTicker(symbol);
    onActiveSymbolChange(symbol);
  };

  const selectedItem = watchlist.find(item => item.symbol === selectedTicker) || watchlist[0];

  const renderBadge = (symbol: string) => {
    switch (symbol) {
      case "SPX":
        return <div className="h-5 w-5 rounded-full bg-rose-600 flex items-center justify-center text-[7px] font-black text-white shrink-0">500</div>;
      case "NSDQ":
        return <div className="h-5 w-5 rounded-full bg-blue-600 flex items-center justify-center text-[7px] font-black text-white shrink-0">100</div>;
      case "DJI":
        return <div className="h-5 w-5 rounded-full bg-sky-500 flex items-center justify-center text-[7px] font-black text-white shrink-0">30</div>;
      case "VIX":
        return <div className="h-5 w-5 rounded-full bg-amber-500 flex items-center justify-center text-[8px] font-black text-white shrink-0">V</div>;
      case "DXY":
        return <div className="h-5 w-5 rounded-full bg-emerald-600 flex items-center justify-center text-[9px] font-black text-white shrink-0">$</div>;
      case "AAPL":
        return <div className="h-5 w-5 rounded-full bg-zinc-800 flex items-center justify-center text-[9px] font-black text-white shrink-0"></div>;
      case "TSLA":
        return <div className="h-5 w-5 rounded-full bg-rose-700 flex items-center justify-center text-[8px] font-black text-white shrink-0">T</div>;
      case "NVDA":
        return <div className="h-5 w-5 rounded-full bg-lime-600 flex items-center justify-center text-[8px] font-black text-white shrink-0">N</div>;
      case "MSFT":
        return <div className="h-5 w-5 rounded-full bg-sky-650 flex items-center justify-center text-[8px] font-black text-white shrink-0">M</div>;
      case "GOOGL":
        return <div className="h-5 w-5 rounded-full bg-red-500 flex items-center justify-center text-[8px] font-black text-white shrink-0">G</div>;
      default:
        return <div className="h-5 w-5 rounded-full bg-slate-700 flex items-center justify-center text-[8px] font-black text-white shrink-0">{symbol.slice(0, 2)}</div>;
    }
  };

  const [direction, setDirection] = useState<"BUY" | "SELL">("BUY");
  const asset = "NQ";
  const [entryTime, setEntryTime] = useState<string>("10:00:00");
  const [entryPrice, setEntryPrice] = useState<string>("");
  const [slPrice, setSlPrice] = useState<string>("");
  const [tpPrice, setTpPrice] = useState<string>("");
  const [exitTime, setExitTime] = useState<string>("10:30:00");
  const [exitPrice, setExitPrice] = useState<string>("");
  const [outcome, setOutcome] = useState<string>("WIN");
  const [notes, setNotes] = useState<string>("FVG retestida kirildi...");
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  // Advanced Simulator States
  const [contracts, setContracts] = useState<number>(1);
  const [contractSize, setContractSize] = useState<"MINI" | "MICRO">("MINI");
  const [usePartials, setUsePartials] = useState<boolean>(false);

  const calculateTP1 = () => {
    const entry = parseFloat(entryPrice);
    const sl = parseFloat(slPrice);
    if (isNaN(entry) || isNaN(sl)) return null;
    const risk = Math.abs(entry - sl);
    return direction === "BUY" ? entry + risk : entry - risk;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!entryPrice || !slPrice || !tpPrice) return;

    setIsSubmitting(true);
    try {
      const tp1 = usePartials ? calculateTP1() : null;
      await onAddTrade({
        date: currentDate,
        asset,
        direction,
        entry_time: entryTime,
        entry_price: parseFloat(entryPrice),
        sl_price: parseFloat(slPrice),
        tp_price: parseFloat(tpPrice),
        exit_time: exitTime || null,
        exit_price: exitPrice ? parseFloat(exitPrice) : null,
        outcome,
        notes: notes || null,
        is_automated: false,
        contracts,
        contract_size: contractSize,
        use_partials: usePartials,
        tp1_price: tp1
      });

      // Reset form
      setEntryPrice("");
      setSlPrice("");
      setTpPrice("");
      setExitPrice("");
      setNotes("");
      setUsePartials(false);
    } catch (err) {
      console.error(err);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleQuickLog = async (trade: AutoTrade) => {
    try {
      await onAddTrade({
        date: currentDate,
        asset: trade.asset,
        direction: trade.direction,
        entry_time: trade.entry_time,
        entry_price: trade.entry_price,
        sl_price: trade.sl_price,
        tp_price: trade.tp_price,
        exit_time: trade.exit_time,
        exit_price: trade.exit_price,
        outcome: trade.outcome,
        notes: trade.notes,
        is_automated: true,
        contracts: trade.contracts || 2,
        contract_size: trade.contract_size || "MINI",
        use_partials: trade.use_partials || true,
        tp1_price: trade.tp1_price || null,
        commission_paid: trade.commission_paid || 0.0,
        slippage_points: trade.slippage_points || 0.0,
        pnl_usd: trade.pnl_usd || 0.0
      });
    } catch (err) {
      console.error("Failed to log automated trade", err);
    }
  };

  const filteredSavedTrades = savedTrades.filter((t) => t.date === currentDate);
  const watchlistIndices = watchlist.filter(item => item.category === "INDICES");
  const watchlistStocks = watchlist.filter(item => item.category === "STOCKS");

  const renderRow = (item: WatchlistItem) => {
    const isSelected = selectedTicker === item.symbol;
    const hasFlag = item.symbol === "NSDQ";
    
    // Format change strings
    const prefix = item.isPositive ? "+" : "";
    
    return (
      <div 
        key={item.symbol}
        onClick={() => handleSelectSymbol(item.symbol)}
        className={`grid grid-cols-12 px-3 py-2 text-xs font-semibold cursor-pointer items-center border-l-2 select-none transition-all duration-150 relative ${
          isSelected 
            ? "bg-[#2a2e39]/65 border-l-[#2962ff] text-[#f0f3fa] outline outline-1 outline-slate-700/60" 
            : "hover:bg-[#1e222d] border-l-transparent text-[#b2b5be] hover:text-[#f0f3fa]"
        }`}
      >
        <div className="col-span-5 flex items-center gap-1.5 min-w-0">
          {/* Flag Bookmark */}
          <div className="w-3.5 flex items-center justify-center shrink-0">
            {hasFlag ? (
              <svg className="h-3.5 w-3.5 text-[#f23645]" fill="currentColor" viewBox="0 0 24 24">
                <path d="M17 3H7c-1.1 0-2 .9-2 2v16l7-3 7 3V5c0-1.1-.9-2-2-2z" />
              </svg>
            ) : null}
          </div>
          {renderBadge(item.symbol)}
          <div className="flex items-center gap-1 min-w-0">
            <span className="font-bold text-[#f0f3fa] truncate">{item.symbol}</span>
            {item.symbol === "VIX" && (
              <span className="bg-[#ff9800] text-black text-[7px] font-black px-0.5 rounded leading-none shrink-0 scale-90 origin-left">D</span>
            )}
            <span className={`h-1.5 w-1.5 rounded-full shrink-0 ${
              item.category === "INDICES" ? "bg-slate-500" : "bg-[#2962ff]"
            }`} />
          </div>
        </div>
        <div className="col-span-3 text-right font-mono tabular-nums text-[#f0f3fa]">{item.last}</div>
        <div className={`col-span-2 text-right font-mono tabular-nums ${item.isPositive ? "text-[#089981]" : "text-[#f23645]"}`}>
          {prefix}{item.chg}
        </div>
        <div className={`col-span-2 text-right font-mono tabular-nums ${item.isPositive ? "text-[#089981]" : "text-[#f23645]"}`}>
          {prefix}{item.chgPercent}
        </div>
      </div>
    );
  };

  return (
    <div className="flex flex-row bg-[#131722] text-[#d1d4dc] border border-[#2a2e39] rounded-2xl overflow-hidden min-h-[750px] shadow-2xl relative font-sans w-full">
      {/* Main Watchlist & Details Side */}
      <div className="flex-1 flex flex-col min-w-0 border-r border-[#2a2e39]">
        {/* Watchlist Header */}
        <div className="flex items-center justify-between p-3 border-b border-[#2a2e39]">
          <div className="flex items-center gap-1.5 cursor-pointer hover:text-white">
            <span className="font-semibold text-sm text-[#f0f3fa]">Watchlist</span>
            <ChevronDown className="h-3.5 w-3.5 text-[#868993]" />
          </div>
          <div className="flex items-center gap-3.5 text-[#868993]">
            <Plus className="h-4 w-4 hover:text-white cursor-pointer" />
            <LayoutGrid className="h-4 w-4 hover:text-white cursor-pointer" />
            <MoreHorizontal className="h-4 w-4 hover:text-white cursor-pointer" />
          </div>
        </div>

        {/* Watchlist Headers */}
        <div className="grid grid-cols-12 px-3 py-1.5 text-[10px] font-bold text-[#868993] border-b border-[#2a2e39] select-none">
          <div className="col-span-5 flex items-center gap-1.5">
            <div className="w-3.5 shrink-0" />
            <span>Symb</span>
          </div>
          <div className="col-span-3 text-right">Last</div>
          <div className="col-span-2 text-right">Chg</div>
          <div className="col-span-2 text-right">Chg%</div>
        </div>

        {/* Watchlist Rows (Scrollable) */}
        <div className="flex-1 overflow-y-auto max-h-[380px] scrollbar-thin select-none py-1">
          {/* Indices Section */}
          <div className="mb-2">
            <div 
              className="flex items-center gap-1 px-3 py-1 text-[10px] font-bold text-[#868993] hover:text-white cursor-pointer"
              onClick={() => setIndicesExpanded(!indicesExpanded)}
            >
              <ChevronDown className={`h-3 w-3 transition-transform ${indicesExpanded ? "" : "-rotate-90"}`} />
              <span>INDICES</span>
            </div>
            
            {indicesExpanded && (
              <div className="flex flex-col mt-0.5">
                {watchlistIndices.map(renderRow)}
              </div>
            )}
          </div>

          {/* Stocks Section */}
          <div>
            <div 
              className="flex items-center gap-1 px-3 py-1 text-[10px] font-bold text-[#868993] hover:text-white cursor-pointer"
              onClick={() => setStocksExpanded(!stocksExpanded)}
            >
              <ChevronDown className={`h-3 w-3 transition-transform ${stocksExpanded ? "" : "-rotate-90"}`} />
              <span>STOCKS</span>
            </div>
            
            {stocksExpanded && (
              <div className="flex flex-col mt-0.5">
                {watchlistStocks.map(renderRow)}
              </div>
            )}
          </div>
        </div>

        {/* Divider */}
        <div className="border-t border-[#2a2e39]" />

        {/* Selected Ticker Details Section */}
        {selectedItem && (
          <div className="p-4 bg-[#1e222d]/30 flex flex-col gap-2.5 border-b border-[#2a2e39]">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                {renderBadge(selectedItem.symbol)}
                <span className="font-bold text-base text-[#f0f3fa] tracking-tight">{selectedItem.symbol}</span>
              </div>
              <div className="flex items-center gap-3.5 text-[#868993]">
                <LayoutGrid className="h-4 w-4 hover:text-white cursor-pointer" />
                <svg className="h-4 w-4 hover:text-white cursor-pointer" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                </svg>
                <MoreHorizontal className="h-4 w-4 hover:text-white cursor-pointer" />
              </div>
            </div>

            <div>
              <div className="flex items-center gap-1 text-[11px] font-medium text-[#b2b5be]">
                <span>{selectedItem.name}</span>
                <span>•</span>
                <span className="text-[#2962ff] hover:underline cursor-pointer">{selectedItem.exchange.split("•")[1]?.trim() || selectedItem.exchange}</span>
              </div>
              <div className="text-[10px] text-[#868993] mt-0.5">{selectedItem.sector}</div>
            </div>

            <div className="flex items-baseline gap-2.5 mt-1">
              <span className="text-2xl font-extrabold text-[#f0f3fa] tracking-tight">{selectedItem.last}</span>
              <span className="text-[10px] text-[#868993] font-bold">USD</span>
            </div>

            <div className={`flex items-center gap-2 text-xs font-bold ${selectedItem.isPositive ? "text-[#089981]" : "text-[#f23645]"}`}>
              <span>{selectedItem.isPositive ? "+" : ""}{selectedItem.chg}</span>
              <span>{selectedItem.isPositive ? "+" : ""}{selectedItem.chgPercent}</span>
            </div>

            <div className="text-[10px] text-[#868993] mt-1 select-none">
              Last update at {lastUpdatedStr}
            </div>
          </div>
        )}

        {/* Economic News Section */}
        <div className="flex-1 p-4 flex flex-col min-h-[220px]">
          <div className="flex items-center gap-2 mb-3 select-none">
            <AlertTriangle className="h-4.5 w-4.5 text-rose-500 animate-pulse shrink-0" />
            <h3 className="text-[#f0f3fa] font-bold text-xs uppercase tracking-wider">Bugungi Muhim Iqtisodiy Yangiliklar (EST)</h3>
          </div>
          
          {newsEvents.length === 0 ? (
            <div className="text-[#868993] text-xs italic text-center py-6 flex-1 flex items-center justify-center border border-dashed border-[#2a2e39] rounded-xl bg-[#1e222d]/10 select-none">
              Ushbu savdo kunida e'lon qilinadigan muhim iqtisodiy yangiliklar (CPI, FOMC, Unemployment Claims, NFP) mavjud emas.
            </div>
          ) : (
            <div className="flex flex-col gap-2.5 overflow-y-auto max-h-[250px] pr-1">
              {newsEvents.map((news: any, idx: number) => (
                <div key={idx} className="bg-[#1e222d] hover:bg-[#2a2e39] p-3 rounded-xl border border-[#2a2e39] flex flex-col gap-1.5 text-xs transition-colors">
                  <div className="flex justify-between items-start gap-2">
                    <span className="font-bold text-[#f0f3fa]">{news.name}</span>
                    <span className="bg-rose-500/20 text-[#f23645] font-extrabold px-1.5 py-0.5 rounded text-[9px] uppercase tracking-wider shrink-0">
                      {news.time_str.slice(0, 5)} - {news.impact}
                    </span>
                  </div>
                  <p className="text-[11px] text-[#868993] leading-relaxed">{news.description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Right Strip Toolbar (TradingView Icons) */}
      <div className="w-[48px] bg-[#1c2030]/50 flex flex-col items-center py-4 border-l border-[#2a2e39] justify-between text-[#868993] shrink-0">
        <div className="flex flex-col items-center gap-6 w-full">
          {/* Watchlist (Active/Selected) */}
          <div className="w-full flex items-center justify-center relative cursor-pointer group text-[#2962ff]" title="Watchlist">
            <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-[20px] bg-[#2962ff] rounded-r-md" />
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
            </svg>
          </div>

          {/* Clock Icon (Alerts) */}
          <div className="w-full flex items-center justify-center cursor-pointer hover:text-white transition-colors" title="Alerts">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>

          {/* Chat Icon (Ideas) */}
          <div className="w-full flex items-center justify-center cursor-pointer hover:text-white transition-colors" title="Chat & Ideas">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
          </div>

          {/* Technical/Gauge Icon */}
          <div className="w-full flex items-center justify-center cursor-pointer hover:text-white transition-colors" title="Technicals">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>

          {/* Calendar Icon */}
          <div className="w-full flex items-center justify-center cursor-pointer hover:text-white transition-colors" title="Calendar">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          </div>
        </div>

        {/* Bottom Settings Icon */}
        <div className="w-full flex items-center justify-center cursor-pointer hover:text-white transition-colors" title="Settings">
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
        </div>
      </div>

      {/* Automated Silver Bullet Trades — Quick Log */}
      {autoTrades.length > 0 && (
        <div className="p-4 flex flex-col gap-2.5 border-t border-[#2a2e39]">
          <div className="flex items-center gap-2 select-none">
            <Zap className="h-4 w-4 text-amber-400 shrink-0" />
            <h3 className="text-[#f0f3fa] font-bold text-xs uppercase tracking-wider">
              Avtomatik SB Savdolar ({currentDate})
            </h3>
          </div>
          <div className="flex flex-col gap-2 overflow-y-auto max-h-[220px] pr-1">
            {autoTrades.map((trade: AutoTrade, idx: number) => (
              <div key={idx} className="bg-[#1e222d] hover:bg-[#2a2e39] p-3 rounded-xl border border-[#2a2e39] flex flex-col gap-1.5 text-xs transition-colors">
                <div className="flex justify-between items-center">
                  <div className="flex items-center gap-1.5">
                    {trade.direction === "BUY" ? (
                      <TrendingUp className="h-3.5 w-3.5 text-emerald-400" />
                    ) : (
                      <TrendingDown className="h-3.5 w-3.5 text-rose-400" />
                    )}
                    <span className="font-bold text-[#f0f3fa]">{trade.direction} {trade.asset}</span>
                  </div>
                  <span className={`text-[9px] font-extrabold px-1.5 py-0.5 rounded ${
                    trade.outcome === "WIN"
                      ? "bg-emerald-500/20 text-emerald-400"
                      : trade.outcome === "LOSS"
                        ? "bg-rose-500/20 text-rose-400"
                        : "bg-amber-500/20 text-amber-400"
                  }`}>
                    {trade.outcome}
                  </span>
                </div>
                <div className="flex justify-between text-[10px] text-[#868993]">
                  <span>Entry: {trade.entry_time} @ {trade.entry_price.toFixed(2)}</span>
                  <span>SL: {trade.sl_price.toFixed(2)} / TP: {trade.tp_price.toFixed(2)}</span>
                </div>
                {trade.exit_time && (
                  <div className="flex justify-between text-[10px] text-[#868993]">
                    <span>Exit: {trade.exit_time} @ {trade.exit_price?.toFixed(2)}</span>
                    <span className={trade.pnl_usd && trade.pnl_usd > 0 ? "text-emerald-400" : "text-rose-400"}>
                      {trade.pnl_usd?.toFixed(2) ?? "—"} USD
                    </span>
                  </div>
                )}
                <button
                  onClick={() => handleQuickLog(trade)}
                  className="mt-1 flex items-center justify-center gap-1.5 bg-[#2962ff]/10 border border-[#2962ff]/30 hover:bg-[#2962ff]/20 text-[#2962ff] text-[10px] font-bold px-3 py-1.5 rounded-lg transition-all cursor-pointer"
                >
                  <Save className="h-3 w-3" />
                  Jurnalga saqlash
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Manual Trade Entry Form */}
      <div className="p-4 flex flex-col gap-2.5 border-t border-[#2a2e39]">
        <div className="flex items-center gap-2 select-none">
          <Plus className="h-4 w-4 text-blue-400 shrink-0" />
          <h3 className="text-[#f0f3fa] font-bold text-xs uppercase tracking-wider">Qo'lda Savdo Qo'shish</h3>
        </div>
        <form onSubmit={handleSubmit} className="flex flex-col gap-2">
          <div className="grid grid-cols-2 gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#868993] font-bold uppercase">Yo'nalish</label>
              <div className="flex gap-1">
                <button
                  type="button"
                  onClick={() => setDirection("BUY")}
                  className={`flex-1 text-[10px] font-bold py-1.5 rounded-lg transition-all cursor-pointer ${
                    direction === "BUY"
                      ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/40"
                      : "bg-[#1e222d] text-[#868993] border border-[#2a2e39] hover:text-[#f0f3fa]"
                  }`}
                >BUY</button>
                <button
                  type="button"
                  onClick={() => setDirection("SELL")}
                  className={`flex-1 text-[10px] font-bold py-1.5 rounded-lg transition-all cursor-pointer ${
                    direction === "SELL"
                      ? "bg-rose-500/20 text-rose-400 border border-rose-500/40"
                      : "bg-[#1e222d] text-[#868993] border border-[#2a2e39] hover:text-[#f0f3fa]"
                  }`}
                >SELL</button>
              </div>
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#868993] font-bold uppercase">Natija</label>
              <div className="flex gap-1">
                <button
                  type="button"
                  onClick={() => setOutcome("WIN")}
                  className={`flex-1 text-[10px] font-bold py-1.5 rounded-lg transition-all cursor-pointer ${
                    outcome === "WIN"
                      ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/40"
                      : "bg-[#1e222d] text-[#868993] border border-[#2a2e39] hover:text-[#f0f3fa]"
                  }`}
                >WIN</button>
                <button
                  type="button"
                  onClick={() => setOutcome("LOSS")}
                  className={`flex-1 text-[10px] font-bold py-1.5 rounded-lg transition-all cursor-pointer ${
                    outcome === "LOSS"
                      ? "bg-rose-500/20 text-rose-400 border border-rose-500/40"
                      : "bg-[#1e222d] text-[#868993] border border-[#2a2e39] hover:text-[#f0f3fa]"
                  }`}
                >LOSS</button>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="text"
              value={entryTime}
              onChange={(e) => setEntryTime(e.target.value)}
              placeholder="Kirish vaqti (HH:MM:SS)"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
            <input
              type="text"
              value={exitTime}
              onChange={(e) => setExitTime(e.target.value)}
              placeholder="Chiqish vaqti (HH:MM:SS)"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <input
              type="number"
              step="any"
              value={entryPrice}
              onChange={(e) => setEntryPrice(e.target.value)}
              placeholder="Entry narxi"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
            <input
              type="number"
              step="any"
              value={slPrice}
              onChange={(e) => setSlPrice(e.target.value)}
              placeholder="SL narxi"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
            <input
              type="number"
              step="any"
              value={tpPrice}
              onChange={(e) => setTpPrice(e.target.value)}
              placeholder="TP narxi"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <input
              type="number"
              step="any"
              value={exitPrice}
              onChange={(e) => setExitPrice(e.target.value)}
              placeholder="Exit narxi (ixtiyoriy)"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
            <input
              type="number"
              min="1"
              max="10"
              value={contracts}
              onChange={(e) => setContracts(parseInt(e.target.value) || 1)}
              placeholder="Kontraktlar"
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59]"
            />
            <select
              value={contractSize}
              onChange={(e) => setContractSize(e.target.value as "MINI" | "MICRO")}
              className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff]"
            >
              <option value="MINI">MINI</option>
              <option value="MICRO">MICRO</option>
            </select>
          </div>
          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-[11px] text-[#868993] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={usePartials}
                onChange={(e) => setUsePartials(e.target.checked)}
                className="accent-[#2962ff]"
              />
              Partials (50% TP1)
            </label>
          </div>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Eslatma (ixtiyoriy)..."
            rows={2}
            className="bg-[#1e222d] border border-[#2a2e39] text-[#f0f3fa] text-[11px] px-2.5 py-2 rounded-lg focus:outline-none focus:border-[#2962ff] placeholder-[#4a4e59] resize-none"
          />
          <button
            type="submit"
            disabled={isSubmitting || !entryPrice || !slPrice || !tpPrice}
            className="flex items-center justify-center gap-2 bg-[#2962ff] hover:bg-[#2962ff]/80 disabled:bg-[#2962ff]/30 disabled:text-[#868993] text-white text-[11px] font-bold px-4 py-2.5 rounded-lg transition-all cursor-pointer disabled:cursor-not-allowed"
          >
            <Plus className="h-3.5 w-3.5" />
            {isSubmitting ? "Saqlanmoqda..." : "Savdoni saqlash"}
          </button>
        </form>
      </div>

      {/* Saved Trades List */}
      {filteredSavedTrades.length > 0 && (
        <div className="p-4 flex flex-col gap-2.5 border-t border-[#2a2e39]">
          <div className="flex items-center justify-between select-none">
            <h3 className="text-[#f0f3fa] font-bold text-xs uppercase tracking-wider">
              Saqlangan Savdolar ({filteredSavedTrades.length})
            </h3>
          </div>
          <div className="flex flex-col gap-1.5 overflow-y-auto max-h-[200px] pr-1">
            {filteredSavedTrades.map((t: SavedTrade) => (
              <div key={t.id} className="bg-[#1e222d] hover:bg-[#2a2e39] p-2.5 rounded-lg border border-[#2a2e39] flex items-center justify-between text-[11px] transition-colors">
                <div className="flex items-center gap-2 min-w-0">
                  {t.direction === "BUY" ? (
                    <TrendingUp className="h-3 w-3 text-emerald-400 shrink-0" />
                  ) : (
                    <TrendingDown className="h-3 w-3 text-rose-400 shrink-0" />
                  )}
                  <span className="text-[#f0f3fa] font-bold truncate">{t.direction}</span>
                  <span className="text-[#868993] text-[10px]">{t.entry_time}</span>
                  <span className="text-[#868993] text-[10px]">@{t.entry_price.toFixed(2)}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className={`font-bold ${t.outcome === "WIN" ? "text-emerald-400" : t.outcome === "LOSS" ? "text-rose-400" : "text-amber-400"}`}>
                    {t.outcome}
                  </span>
                  {t.pnl_usd != null && (
                    <span className={`text-[10px] ${t.pnl_usd > 0 ? "text-emerald-400" : "text-rose-400"}`}>
                      {t.pnl_usd > 0 ? "+" : ""}{t.pnl_usd.toFixed(2)}
                    </span>
                  )}
                  {t.is_automated && (
                    <span className="text-[8px] font-bold text-amber-400 bg-amber-500/10 px-1 py-0.5 rounded">AUTO</span>
                  )}
                  <button
                    onClick={() => onDeleteTrade(t.id)}
                    className="text-[#868993] hover:text-rose-400 transition-colors cursor-pointer p-0.5"
                    title="O'chirish"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
