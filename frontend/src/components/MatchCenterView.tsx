import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  FastForward,
  Flame,
  Loader2,
  Pause,
  Play,
  Plus,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { BetRead, LeagueRead, MatchDetail, MatchRead, SimulationResponse, TeamRead } from "../types/api";
import type { NavTab } from "./Header";
import { PitchView } from "./PitchView";

interface MatchCenterViewProps {
  onNavigate: (tab: NavTab) => void;
  onOpenAuth: () => void;
  onToast: (msg: string, tone?: "success" | "error") => void;
}

export function MatchCenterView({ onNavigate, onOpenAuth, onToast }: MatchCenterViewProps) {
  const { user, wallet, refreshWallet } = useAuth();
  const [matches, setMatches] = useState<MatchRead[]>([]);
  const [activeMatch, setActiveMatch] = useState<MatchDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [ticking, setTicking] = useState(false);
  const [autoPlay, setAutoPlay] = useState(false);

  // Create match state
  const [soccerLeagues, setSoccerLeagues] = useState<LeagueRead[]>([]);
  const [newLeague, setNewLeague] = useState("EPL");
  const [leagueTeams, setLeagueTeams] = useState<TeamRead[]>([]);
  const [homeId, setHomeId] = useState<number>(0);
  const [awayId, setAwayId] = useState<number>(0);
  const [creating, setCreating] = useState(false);

  // Bet slip & User simulation
  const [pick, setPick] = useState<"home" | "draw" | "away">("home");
  const [stake, setStake] = useState<number>(1000);
  const [placingBet, setPlacingBet] = useState(false);
  const [myBets, setMyBets] = useState<BetRead[]>([]);
  const [simResult, setSimResult] = useState<SimulationResponse | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  const loadMyBets = useCallback(async () => {
    if (!user) {
      setMyBets([]);
      return;
    }
    try {
      const list = await api.myBets();
      setMyBets(list);
    } catch {
      // ignore
    }
  }, [user]);

  useEffect(() => {
    void loadMyBets();
  }, [loadMyBets]);

  const loadMatches = useCallback(async (selectId?: number) => {
    const list = await api.matches();
    setMatches(list);
    const targetId = selectId ?? list[0]?.id;
    if (targetId) {
      const detail = await api.matchDetail(targetId);
      setActiveMatch(detail);
    } else {
      setActiveMatch(null);
    }
  }, []);

  useEffect(() => {
    Promise.all([loadMatches(), api.leagues("soccer")])
      .then(([, lgs]) => {
        setSoccerLeagues(lgs);
        if (lgs.length > 0) setNewLeague(lgs[0].code);
      })
      .finally(() => setLoading(false));
  }, [loadMatches]);

  useEffect(() => {
    if (!newLeague) return;
    api.leagueTeams(newLeague).then((tms) => {
      setLeagueTeams(tms);
      if (tms.length >= 2) {
        setHomeId(tms[0].id);
        setAwayId(tms[1].id);
      }
    });
  }, [newLeague]);

  const handleSelectMatch = async (matchId: number) => {
    setAutoPlay(false);
    setSimResult(null);
    const detail = await api.matchDetail(matchId);
    setActiveMatch(detail);
  };

  const handleCreateMatch = async () => {
    if (!homeId || !awayId || homeId === awayId) {
      onToast("서로 다른 두 팀을 선택하세요.", "error");
      return;
    }
    setCreating(true);
    try {
      const created = await api.createMatch(homeId, awayId);
      await loadMatches(created.id);
      setSimResult(null);
      onToast(`${created.home_team.name} vs ${created.away_team.name} 경기가 생성되었습니다.`, "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "경기 생성 실패", "error");
    } finally {
      setCreating(false);
    }
  };

  const handleTick = useCallback(async (minutes: number) => {
    if (!activeMatch) return;
    setTicking(true);
    try {
      const updated = await api.tickMatch(activeMatch.id, minutes);
      setActiveMatch(updated);
      setMatches((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
      if (updated.status === "finished") {
        setAutoPlay(false);
        await Promise.all([refreshWallet(), loadMyBets()]);
        onToast(`경기 종료! ${updated.home_score} : ${updated.away_score} (예측 정산 완료)`, "success");
      }
    } catch (err) {
      setAutoPlay(false);
      onToast(err instanceof Error ? err.message : "진행 실패", "error");
    } finally {
      setTicking(false);
    }
  }, [activeMatch, loadMyBets, onToast, refreshWallet]);

  const handlePlaceBet = async () => {
    if (!activeMatch) return;
    if (!user) {
      onOpenAuth();
      return;
    }
    setPlacingBet(true);
    try {
      const res = await api.placeBet(activeMatch.id, pick, stake);
      await Promise.all([refreshWallet(), loadMyBets()]);
      onToast(
        `예측 참여 완료! (${stake.toLocaleString()} P, 예상 환급 ${res.bet.potential_payout.toLocaleString()} P)`,
        "success",
      );
    } catch (err) {
      onToast(err instanceof Error ? err.message : "예측 참여에 실패했습니다.", "error");
    } finally {
      setPlacingBet(false);
    }
  };

  useEffect(() => {
    if (!autoPlay || !activeMatch || activeMatch.status === "finished" || ticking) return;
    const timer = setTimeout(() => {
      void handleTick(5);
    }, 1100);
    return () => clearTimeout(timer);
  }, [autoPlay, activeMatch, ticking, handleTick]);

  const handleRunSimulation = async () => {
    if (!activeMatch) return;
    setSimLoading(true);
    try {
      const res = await api.simulateSoccer({
        home_team_id: activeMatch.home_team.id,
        away_team_id: activeMatch.away_team.id,
        minute: Math.min(89, activeMatch.minute),
        home_score: activeMatch.home_score,
        away_score: activeMatch.away_score,
        iterations: 2000,
      });
      setSimResult(res);
      onToast("2,000회 몬테카를로 시뮬레이션 완료!", "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "시뮬레이션 실패", "error");
    } finally {
      setSimLoading(false);
    }
  };

  const selectedOdds = activeMatch
    ? pick === "home"
      ? activeMatch.home_odds
      : pick === "draw"
        ? activeMatch.draw_odds
        : activeMatch.away_odds
    : 1;

  if (loading) {
    return (
      <div className="flex h-72 items-center justify-center">
        <Loader2 className="h-7 w-7 animate-spin text-emerald-400" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Create New Soccer Match Bar */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-bold text-white">
              <Flame className="h-5 w-5 text-rose-400" />
              축구 가상 경기 센터 (P2 엔진)
            </h1>
            <p className="mt-0.5 text-xs text-slate-400">
              선수·감독 능력치 기반 포아송 엔진으로 경기를 진행하고, 실시간 배당 변화와 내 시뮬레이션을 확인하세요.
            </p>
          </div>
          <button
            onClick={() => onNavigate("scout")}
            className="text-xs font-semibold text-emerald-400 hover:underline"
          >
            구단/선수 능력치 보기 →
          </button>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-800/80 pt-4 text-xs">
          <select
            value={newLeague}
            onChange={(e) => setNewLeague(e.target.value)}
            className="rounded-xl border border-slate-700 bg-[#0B0F17] px-3 py-2 text-white outline-none"
          >
            {soccerLeagues.map((lg) => (
              <option key={lg.code} value={lg.code}>
                {lg.name_ko}
              </option>
            ))}
          </select>

          <select
            value={homeId}
            onChange={(e) => setHomeId(Number(e.target.value))}
            className="rounded-xl border border-slate-700 bg-[#0B0F17] px-3 py-2 text-white outline-none"
          >
            {leagueTeams.map((t) => (
              <option key={t.id} value={t.id}>
                홈: {t.name}
              </option>
            ))}
          </select>

          <span className="font-bold text-slate-500">VS</span>

          <select
            value={awayId}
            onChange={(e) => setAwayId(Number(e.target.value))}
            className="rounded-xl border border-slate-700 bg-[#0B0F17] px-3 py-2 text-white outline-none"
          >
            {leagueTeams.map((t) => (
              <option key={t.id} value={t.id}>
                원정: {t.name}
              </option>
            ))}
          </select>

          <button
            onClick={handleCreateMatch}
            disabled={creating}
            className="flex items-center gap-1.5 rounded-xl bg-emerald-500 px-4 py-2 font-bold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-60"
          >
            {creating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
            새 경기 생성
          </button>
        </div>
      </div>

      {/* Main Split */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Match List + Active Match Live Console */}
        <div className="space-y-4 lg:col-span-8">
          {/* Match Tabs */}
          <div className="flex gap-2 overflow-x-auto pb-1">
            {matches.map((m) => {
              const active = activeMatch?.id === m.id;
              return (
                <button
                  key={m.id}
                  onClick={() => handleSelectMatch(m.id)}
                  className={`shrink-0 rounded-xl border px-3.5 py-2.5 text-left text-xs transition ${
                    active
                      ? "border-emerald-500/60 bg-[#182233] text-white"
                      : "border-slate-800 bg-[#131A26] text-slate-400 hover:border-slate-700 hover:text-white"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <span className="font-bold text-slate-400">{m.league.code}</span>
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                        m.status === "live"
                          ? "bg-rose-500/20 text-rose-400"
                          : m.status === "finished"
                            ? "bg-slate-700 text-slate-300"
                            : "bg-emerald-500/15 text-emerald-400"
                      }`}
                    >
                      {m.status === "live" ? `${m.minute}' LIVE` : m.status === "finished" ? "종료" : "예정"}
                    </span>
                  </div>
                  <div className="mt-1 font-semibold text-white tabular-nums">
                    {m.home_team.short_name ?? m.home_team.name} {m.home_score} : {m.away_score}{" "}
                    {m.away_team.short_name ?? m.away_team.name}
                  </div>
                </button>
              );
            })}
          </div>

          {activeMatch ? (
            <div className="space-y-4 rounded-2xl border border-slate-800/80 bg-[#131A26] p-5">
              {/* Scoreboard */}
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-800 px-2 py-0.5 font-bold text-slate-300">
                    {activeMatch.league.name_ko}
                  </span>
                  {activeMatch.status === "live" && (
                    <span className="flex items-center gap-1 rounded-full bg-rose-500/15 px-2.5 py-0.5 font-bold text-rose-400">
                      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-rose-400" />
                      {activeMatch.minute}&apos; 진행 중
                    </span>
                  )}
                  {activeMatch.status === "scheduled" && (
                    <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 font-semibold text-emerald-400">
                      경기 시작 전 (0&apos;)
                    </span>
                  )}
                  {activeMatch.status === "finished" && (
                    <span className="rounded-full bg-slate-700 px-2.5 py-0.5 font-semibold text-slate-300">
                      경기 종료 (90&apos;)
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap gap-2">
                  {activeMatch.status !== "finished" && (
                    <>
                      <button
                        onClick={() => setAutoPlay((v) => !v)}
                        className={`flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                          autoPlay
                            ? "bg-rose-500 text-white hover:bg-rose-400"
                            : "bg-emerald-500 text-slate-950 hover:bg-emerald-400"
                        }`}
                      >
                        {autoPlay ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
                        {autoPlay ? "중계 정지" : "자동 중계"}
                      </button>
                      <button
                        onClick={() => handleTick(5)}
                        disabled={ticking || autoPlay}
                        className="flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/20 disabled:opacity-50"
                      >
                        +5분
                      </button>
                      <button
                        onClick={() => handleTick(15)}
                        disabled={ticking || autoPlay}
                        className="flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/20 disabled:opacity-50"
                      >
                        <FastForward className="h-3 w-3" />
                        +15분
                      </button>
                    </>
                  )}
                  <button
                    onClick={handleRunSimulation}
                    disabled={simLoading}
                    className="flex items-center gap-1 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 transition hover:bg-amber-500/20 disabled:opacity-60"
                  >
                    {simLoading ? <Loader2 className="h-3 w-3 animate-spin" /> : <BarChart3 className="h-3 w-3" />}
                    내 시뮬레이션 (2,000회)
                  </button>
                </div>
              </div>

              {/* FM 2D Pitch GUI */}
              <PitchView match={activeMatch} />

              {/* Big Score & Odds */}
              <div className="rounded-2xl border border-slate-800 bg-[#0B0F17] p-5">
                <div className="grid grid-cols-3 items-center text-center">
                  <div>
                    <div className="text-base font-extrabold text-white">{activeMatch.home_team.name}</div>
                    <div className="mt-0.5 text-[11px] text-slate-400">HOME</div>
                  </div>
                  <div className="text-4xl font-black tracking-tight text-white tabular-nums">
                    {activeMatch.home_score} <span className="text-slate-600">:</span> {activeMatch.away_score}
                  </div>
                  <div>
                    <div className="text-base font-extrabold text-white">{activeMatch.away_team.name}</div>
                    <div className="mt-0.5 text-[11px] text-slate-400">AWAY</div>
                  </div>
                </div>

                <div className="mt-5 grid grid-cols-3 gap-2.5">
                  {(
                    [
                      { key: "home", label: `${activeMatch.home_team.short_name ?? "홈"} 승`, val: activeMatch.home_odds },
                      { key: "draw", label: "무승부", val: activeMatch.draw_odds },
                      { key: "away", label: `${activeMatch.away_team.short_name ?? "원정"} 승`, val: activeMatch.away_odds },
                    ] as const
                  ).map((opt) => (
                    <button
                      key={opt.key}
                      onClick={() => setPick(opt.key)}
                      className={`rounded-xl border py-2.5 transition ${
                        pick === opt.key
                          ? "border-emerald-400 bg-emerald-500/20 text-white"
                          : "border-slate-800 bg-[#131A26] text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      <div className="text-[11px] text-slate-400">{opt.label}</div>
                      <div className="mt-0.5 text-base font-black text-emerald-400 tabular-nums">
                        {opt.val.toFixed(2)}
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              {/* User Simulation Output */}
              {simResult && (
                <div className="rounded-2xl border border-amber-500/30 bg-[#0B0F17] p-4 text-xs">
                  <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                    <span className="flex items-center gap-1.5 font-bold text-amber-300">
                      <BarChart3 className="h-4 w-4" />
                      내 시뮬레이션 결과 ({simResult.iterations.toLocaleString()}회)
                    </span>
                    <span className="text-slate-400 tabular-nums">
                      기대 득점: <strong className="text-white">{simResult.expected_home_goals}</strong> :{" "}
                      <strong className="text-white">{simResult.expected_away_goals}</strong>
                    </span>
                  </div>

                  <div className="flex h-3 overflow-hidden rounded-full bg-slate-800">
                    <div className="bg-emerald-500" style={{ width: `${simResult.home_win_prob * 100}%` }} />
                    <div className="bg-slate-500" style={{ width: `${simResult.draw_prob * 100}%` }} />
                    <div className="bg-sky-500" style={{ width: `${simResult.away_win_prob * 100}%` }} />
                  </div>
                  <div className="mt-1.5 flex justify-between text-[11px] text-slate-300 tabular-nums">
                    <span>홈 승 {(simResult.home_win_prob * 100).toFixed(1)}%</span>
                    <span>무승부 {(simResult.draw_prob * 100).toFixed(1)}%</span>
                    <span>원정 승 {(simResult.away_win_prob * 100).toFixed(1)}%</span>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-800 pt-3">
                    <span className="text-slate-400">예상 스코어 Top 5:</span>
                    {simResult.top_scores.map((s) => (
                      <span
                        key={`${s.home_score}-${s.away_score}`}
                        className="rounded-lg bg-[#131A26] px-2.5 py-1 font-semibold text-white tabular-nums"
                      >
                        {s.home_score}:{s.away_score}{" "}
                        <span className="text-emerald-400">({(s.probability * 100).toFixed(1)}%)</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Live Event Timeline */}
              <div>
                <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-400">
                  <Activity className="h-3.5 w-3.5 text-emerald-400" />
                  라이브 중계 타임라인 ({activeMatch.events.length})
                </h3>
                {activeMatch.events.length === 0 ? (
                  <div className="rounded-xl border border-slate-800 bg-[#0B0F17] py-6 text-center text-xs text-slate-500">
                    아직 경기 이벤트가 없습니다. 상단의 &apos;+5분 진행&apos;을 눌러보세요.
                  </div>
                ) : (
                  <div className="max-h-64 space-y-1.5 overflow-y-auto pr-1">
                    {activeMatch.events.map((ev) => (
                      <div
                        key={ev.id}
                        className={`flex items-center gap-3 rounded-xl border px-3 py-2 text-xs ${
                          ev.event_type === "goal"
                            ? "border-emerald-500/40 bg-emerald-500/10 text-white"
                            : "border-slate-800/80 bg-[#0B0F17] text-slate-300"
                        }`}
                      >
                        <span className="w-8 shrink-0 font-mono font-bold text-emerald-400 tabular-nums">
                          {ev.minute}&apos;
                        </span>
                        <span className="flex-1">{ev.description}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="rounded-2xl border border-slate-800 bg-[#131A26] py-16 text-center text-xs text-slate-400">
              상단에서 새 가상 경기를 생성해 보세요.
            </div>
          )}
        </div>

        {/* Right: Sticky Bet Slip (P3 연결 대기) */}
        <div className="lg:col-span-4">
          <div className="sticky top-24 rounded-2xl border border-slate-800/80 bg-[#131A26] p-5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h2 className="flex items-center gap-2 text-sm font-bold text-white">
                <TrendingUp className="h-4 w-4 text-emerald-400" />
                예측 슬립 (Bet Slip)
              </h2>
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-400">
                실시간 정산
              </span>
            </div>

            {activeMatch && (
              <div className="mt-4 space-y-4">
                <div className="rounded-xl border border-slate-800 bg-[#0B0F17] p-3.5">
                  <div className="text-[11px] text-slate-400">
                    {activeMatch.league.code} • {activeMatch.home_team.name} vs {activeMatch.away_team.name}
                  </div>
                  <div className="mt-1.5 flex items-center justify-between">
                    <span className="text-sm font-bold text-white">
                      {pick === "home"
                        ? `${activeMatch.home_team.name} 승`
                        : pick === "away"
                          ? `${activeMatch.away_team.name} 승`
                          : "무승부"}
                    </span>
                    <span className="rounded-lg bg-emerald-500/15 px-2.5 py-1 text-sm font-black text-emerald-400 tabular-nums">
                      x{selectedOdds.toFixed(2)}
                    </span>
                  </div>
                </div>

                <div>
                  <div className="mb-1.5 flex justify-between text-xs text-slate-400">
                    <span>참여 금액</span>
                    <span className="tabular-nums">
                      보유: {wallet ? `${wallet.balance.toLocaleString()} P` : "로그인 필요"}
                    </span>
                  </div>
                  <input
                    type="number"
                    min={100}
                    step={100}
                    value={stake}
                    onChange={(e) => setStake(Math.max(0, Number(e.target.value)))}
                    className="w-full rounded-xl border border-slate-700 bg-[#0B0F17] px-3.5 py-2.5 text-right text-base font-bold text-white tabular-nums outline-none focus:border-emerald-500"
                  />
                  <div className="mt-2 grid grid-cols-4 gap-1.5">
                    {[500, 1000, 5000].map((amt) => (
                      <button
                        key={amt}
                        type="button"
                        onClick={() => setStake((s) => s + amt)}
                        className="rounded-lg border border-slate-800 bg-[#0B0F17] py-1.5 text-[11px] font-semibold text-slate-300 transition hover:border-slate-700 hover:text-white"
                      >
                        +{amt.toLocaleString()}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={() => setStake(wallet?.balance ?? 10000)}
                      className="rounded-lg border border-amber-500/30 bg-amber-500/10 py-1.5 text-[11px] font-bold text-amber-300 transition hover:bg-amber-500/20"
                    >
                      MAX
                    </button>
                  </div>
                </div>

                <div className="space-y-1.5 rounded-xl bg-[#0B0F17] p-3.5 text-xs">
                  <div className="flex justify-between text-slate-400">
                    <span>실시간 배당률</span>
                    <span className="font-semibold text-white tabular-nums">{selectedOdds.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-slate-400">
                    <span>예상 적중 환급금</span>
                    <span className="text-base font-black text-emerald-400 tabular-nums">
                      {Math.round(stake * selectedOdds).toLocaleString()} P
                    </span>
                  </div>
                </div>

                <button
                  type="button"
                  disabled={placingBet || activeMatch.status === "finished"}
                  onClick={handlePlaceBet}
                  className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-500 py-3 text-xs font-extrabold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {placingBet ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                  {activeMatch.status === "finished"
                    ? "종료된 경기입니다"
                    : user
                      ? "예측 참여하기"
                      : "로그인하고 예측 참여하기"}
                </button>
              </div>
            )}

            {/* My Recent Bets */}
            {user && (
              <div className="mt-6 border-t border-slate-800 pt-4">
                <div className="mb-2.5 flex items-center justify-between text-xs font-bold text-slate-300">
                  <span>내 최근 예측 ({myBets.length})</span>
                </div>
                {myBets.length === 0 ? (
                  <p className="py-4 text-center text-[11px] text-slate-500">아직 참여한 예측이 없습니다.</p>
                ) : (
                  <div className="max-h-56 space-y-2 overflow-y-auto pr-1">
                    {myBets.slice(0, 8).map((b) => (
                      <div
                        key={b.id}
                        className="rounded-xl border border-slate-800/80 bg-[#0B0F17] p-2.5 text-[11px]"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-slate-300">
                            {b.match.home_team.short_name ?? b.match.home_team.name} vs{" "}
                            {b.match.away_team.short_name ?? b.match.away_team.name}
                          </span>
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                              b.status === "won"
                                ? "bg-emerald-500/15 text-emerald-400"
                                : b.status === "lost"
                                  ? "bg-rose-500/15 text-rose-400"
                                  : "bg-amber-500/15 text-amber-300"
                            }`}
                          >
                            {b.status === "won" ? "적중" : b.status === "lost" ? "미적중" : "진행 중"}
                          </span>
                        </div>
                        <div className="mt-1 flex items-center justify-between text-slate-400 tabular-nums">
                          <span>
                            {b.pick === "home" ? "홈 승" : b.pick === "draw" ? "무승부" : "원정 승"} (x
                            {b.odds.toFixed(2)}) • {b.stake.toLocaleString()}P
                          </span>
                          <span className={b.status === "won" ? "font-bold text-emerald-400" : "text-slate-300"}>
                            {b.status === "won"
                              ? `+${b.payout.toLocaleString()}P`
                              : b.status === "lost"
                                ? "0P"
                                : `예상 ${b.potential_payout.toLocaleString()}P`}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
