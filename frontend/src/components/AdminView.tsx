import { useCallback, useEffect, useState } from "react";
import {
  Coins,
  Database,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Trash2,
  TrendingUp,
  Trophy,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type {
  AdminBetRow,
  AdminLeagueRow,
  AdminMatchRow,
  AdminOverview,
  AdminTransactionRow,
  AdminUserRow,
} from "../types/api";

type AdminSection = "users" | "matches" | "bets" | "transactions" | "leagues";

export function AdminView({ onToast }: { onToast: (msg: string, tone?: "success" | "error") => void }) {
  const { user, login, refreshWallet } = useAuth();
  const [section, setSection] = useState<AdminSection>("users");
  const [loading, setLoading] = useState(false);

  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [matches, setMatches] = useState<AdminMatchRow[]>([]);
  const [bets, setBets] = useState<AdminBetRow[]>([]);
  const [txs, setTxs] = useState<AdminTransactionRow[]>([]);
  const [leagues, setLeagues] = useState<AdminLeagueRow[]>([]);

  const [customAmt, setCustomAmt] = useState<number>(10000);
  const [syncingCode, setSyncingCode] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!user?.is_admin) return;
    setLoading(true);
    try {
      const [ov, u, m, b, t, lg] = await Promise.all([
        api.adminOverview(),
        api.adminUsers(),
        api.adminMatches(),
        api.adminBets(),
        api.adminTransactions(),
        api.adminLeagues(),
      ]);
      setOverview(ov);
      setUsers(u);
      setMatches(m);
      setBets(b);
      setTxs(t);
      setLeagues(lg);
    } catch (err) {
      onToast(err instanceof Error ? err.message : "관리자 데이터 로드 실패", "error");
    } finally {
      setLoading(false);
    }
  }, [user, onToast]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleAdjust = async (userId: number, amount: number) => {
    try {
      await api.adminAdjustBalance(userId, amount, amount > 0 ? "관리자 지급" : "관리자 회수");
      await Promise.all([loadAll(), refreshWallet()]);
      onToast(`게임머니 ${amount > 0 ? `+${amount.toLocaleString()}` : amount.toLocaleString()} P 반영 완료`, "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "조정 실패", "error");
    }
  };

  const handleSync = async (code: string) => {
    setSyncingCode(code);
    try {
      const res = await api.syncLeague(code);
      await loadAll();
      onToast(`${res.league_code} 동기화 완료 (${res.teams_synced}팀, ${res.players_synced}명)`, "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "동기화 실패", "error");
    } finally {
      setSyncingCode(null);
    }
  };

  const handleDeleteMatch = async (matchId: number) => {
    try {
      const res = await api.adminDeleteMatch(matchId);
      await Promise.all([loadAll(), refreshWallet()]);
      onToast(
        `경기 #${res.deleted_match_id} 삭제 완료` +
          (res.refunded_bets > 0 ? ` (미정산 베팅 ${res.refunded_bets}건 환불)` : ""),
        "success",
      );
    } catch (err) {
      onToast(err instanceof Error ? err.message : "경기 삭제 실패", "error");
    }
  };

  if (!user || !user.is_admin) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-800 bg-[#131A26] py-20 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-500/15 text-amber-400">
          <ShieldCheck className="h-7 w-7" />
        </div>
        <h1 className="mt-4 text-lg font-bold text-white">관리자 대시보드 (/admin)</h1>
        <p className="mt-1 text-xs text-slate-400">
          전체 DB 데이터(유저, 게임머니 원장, 경기, 베팅, 리그)를 한눈에 조회하고 관리할 수 있습니다.
        </p>
        <button
          onClick={async () => {
            try {
              await login("admin", "admin");
              onToast("admin 계정으로 로그인되었습니다.", "success");
            } catch (err) {
              onToast(err instanceof Error ? err.message : "로그인 실패", "error");
            }
          }}
          className="mt-5 rounded-xl bg-emerald-500 px-5 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-emerald-400"
        >
          admin / admin 으로 바로 로그인
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <Database className="h-5 w-5 text-emerald-400" />
            데이터 & 운영 어드민 (/admin)
          </h1>
          <p className="mt-0.5 text-xs text-slate-400">
            SQLite DB의 모든 핵심 테이블 현황을 실시간으로 확인하고 제어합니다.
          </p>
        </div>

        <button
          onClick={() => void loadAll()}
          disabled={loading}
          className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-[#131A26] px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/40"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          새로고침
        </button>
      </div>

      {/* Overview KPI Cards */}
      {overview && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {[
            { label: "전체 유저", value: `${overview.users}명`, icon: Users, color: "text-sky-400" },
            { label: "유통 게임머니", value: `${overview.total_balance.toLocaleString()} P`, icon: Coins, color: "text-amber-400" },
            { label: "구단 / 선수", value: `${overview.teams}팀 / ${overview.players}명`, icon: Trophy, color: "text-emerald-400" },
            { label: "가상 경기", value: `${overview.matches}경기`, icon: TrendingUp, color: "text-rose-400" },
            { label: "누적 베팅", value: `${overview.bets}건`, icon: Database, color: "text-purple-400" },
            { label: "원장 / 자산", value: `${overview.transactions}건 / ${overview.user_assets}개`, icon: ShieldCheck, color: "text-teal-400" },
          ].map((card) => {
            const Icon = card.icon;
            return (
              <div key={card.label} className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-4">
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span>{card.label}</span>
                  <Icon className={`h-3.5 w-3.5 ${card.color}`} />
                </div>
                <div className="mt-1.5 text-sm font-extrabold text-white tabular-nums">{card.value}</div>
              </div>
            );
          })}
        </div>
      )}

      {/* Section Tabs */}
      <div className="flex flex-wrap gap-1.5 rounded-xl border border-slate-800 bg-[#131A26] p-1 text-xs">
        {(
          [
            { id: "users", label: `유저 & 잔액 (${users.length})` },
            { id: "matches", label: `가상 경기 (${matches.length})` },
            { id: "bets", label: `베팅 내역 (${bets.length})` },
            { id: "transactions", label: `원장 로그 (${txs.length})` },
            { id: "leagues", label: `리그 & API 동기화 (${leagues.length})` },
          ] as const
        ).map((t) => (
          <button
            key={t.id}
            onClick={() => setSection(t.id)}
            className={`rounded-lg px-3.5 py-2 font-semibold transition ${
              section === t.id ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Section Content */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-5">
        {loading && !overview ? (
          <div className="flex h-48 items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
          </div>
        ) : section === "users" ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-slate-400">유저별 게임머니 지급/회수 금액 설정:</span>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  step={1000}
                  value={customAmt}
                  onChange={(e) => setCustomAmt(Number(e.target.value))}
                  className="w-32 rounded-lg border border-slate-700 bg-[#0B0F17] px-2.5 py-1.5 text-right font-bold text-white tabular-nums"
                />
                <span className="text-slate-400">P</span>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="pb-2.5">ID</th>
                    <th className="pb-2.5">아이디</th>
                    <th className="pb-2.5">이메일</th>
                    <th className="pb-2.5">보유 잔액</th>
                    <th className="pb-2.5">베팅 / 자산</th>
                    <th className="pb-2.5 text-right">게임머니 조정</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="py-2.5 font-mono text-slate-500">{u.id}</td>
                      <td className="py-2.5 font-semibold text-white">
                        {u.username}{" "}
                        {u.is_admin && (
                          <span className="ml-1 rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] text-amber-400">
                            ADMIN
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 text-slate-400">{u.email}</td>
                      <td className="py-2.5 font-bold text-amber-400 tabular-nums">
                        {u.balance.toLocaleString()} P
                      </td>
                      <td className="py-2.5 text-slate-300 tabular-nums">
                        {u.bet_count}건 / {u.asset_count}개
                      </td>
                      <td className="py-2.5 text-right">
                        <div className="inline-flex gap-1.5">
                          <button
                            onClick={() => handleAdjust(u.id, Math.abs(customAmt) || 10000)}
                            className="rounded-lg bg-emerald-500/15 px-2.5 py-1 font-semibold text-emerald-400 hover:bg-emerald-500/25"
                          >
                            +{(Math.abs(customAmt) || 10000).toLocaleString()}
                          </button>
                          <button
                            onClick={() => handleAdjust(u.id, -(Math.abs(customAmt) || 10000))}
                            className="rounded-lg bg-rose-500/15 px-2.5 py-1 font-semibold text-rose-400 hover:bg-rose-500/25"
                          >
                            -{(Math.abs(customAmt) || 10000).toLocaleString()}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : section === "matches" ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5">ID</th>
                  <th className="pb-2.5">리그</th>
                  <th className="pb-2.5">매치업</th>
                  <th className="pb-2.5">상태 / 시간</th>
                  <th className="pb-2.5">스코어</th>
                  <th className="pb-2.5">배당 (홈/무/원정)</th>
                  <th className="pb-2.5">Seed</th>
                  <th className="pb-2.5 text-right">관리</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {matches.map((m) => (
                  <tr key={m.id}>
                    <td className="py-2.5 font-mono text-slate-500">{m.id}</td>
                    <td className="py-2.5 font-semibold text-slate-300">{m.league}</td>
                    <td className="py-2.5 font-semibold text-white">
                      {m.home_team} vs {m.away_team}
                    </td>
                    <td className="py-2.5">
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                        {m.status} ({m.minute}&apos;)
                      </span>
                    </td>
                    <td className="py-2.5 font-bold text-emerald-400 tabular-nums">
                      {m.home_score} : {m.away_score}
                    </td>
                    <td className="py-2.5 text-slate-300 tabular-nums">
                      {m.home_odds} / {m.draw_odds} / {m.away_odds}
                    </td>
                    <td className="py-2.5 font-mono text-[11px] text-slate-500">{m.seed}</td>
                    <td className="py-2.5 text-right">
                      <button
                        onClick={() => void handleDeleteMatch(m.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-rose-500/15 px-2.5 py-1 text-[11px] font-semibold text-rose-400 hover:bg-rose-500/25"
                      >
                        <Trash2 className="h-3 w-3" />
                        삭제
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : section === "bets" ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5">ID</th>
                  <th className="pb-2.5">유저</th>
                  <th className="pb-2.5">경기</th>
                  <th className="pb-2.5">선택 / 배당</th>
                  <th className="pb-2.5">금액</th>
                  <th className="pb-2.5">상태 / 정산</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {bets.map((b) => (
                  <tr key={b.id}>
                    <td className="py-2.5 font-mono text-slate-500">{b.id}</td>
                    <td className="py-2.5 font-semibold text-white">{b.username}</td>
                    <td className="py-2.5 text-slate-300">{b.match_label}</td>
                    <td className="py-2.5 tabular-nums">
                      {b.pick} (x{b.odds}) • {b.placed_minute}&apos;
                    </td>
                    <td className="py-2.5 font-semibold text-white tabular-nums">{b.stake.toLocaleString()} P</td>
                    <td className="py-2.5 tabular-nums">
                      <span className="font-semibold text-emerald-400">
                        {b.status} ({b.payout.toLocaleString()} P)
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : section === "transactions" ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5">ID</th>
                  <th className="pb-2.5">유저</th>
                  <th className="pb-2.5">유형</th>
                  <th className="pb-2.5">변동액</th>
                  <th className="pb-2.5">잔액</th>
                  <th className="pb-2.5">메모</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {txs.map((tx) => (
                  <tr key={tx.id}>
                    <td className="py-2.5 font-mono text-slate-500">{tx.id}</td>
                    <td className="py-2.5 font-semibold text-white">{tx.username}</td>
                    <td className="py-2.5 text-slate-300">{tx.type}</td>
                    <td
                      className={`py-2.5 font-bold tabular-nums ${
                        tx.amount >= 0 ? "text-emerald-400" : "text-rose-400"
                      }`}
                    >
                      {tx.amount >= 0 ? `+${tx.amount.toLocaleString()}` : tx.amount.toLocaleString()} P
                    </td>
                    <td className="py-2.5 text-slate-300 tabular-nums">{tx.balance_after.toLocaleString()} P</td>
                    <td className="py-2.5 text-slate-400">{tx.memo ?? tx.reference ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5">리그</th>
                  <th className="pb-2.5">종목</th>
                  <th className="pb-2.5">시즌</th>
                  <th className="pb-2.5">구단 / 선수</th>
                  <th className="pb-2.5 text-right">무료 API 동기화</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {leagues.map((lg) => (
                  <tr key={lg.id}>
                    <td className="py-2.5 font-semibold text-white">
                      {lg.name_ko} <span className="text-slate-500">({lg.code})</span>
                    </td>
                    <td className="py-2.5 text-slate-300">{lg.sport_code}</td>
                    <td className="py-2.5 text-slate-400">{lg.season}</td>
                    <td className="py-2.5 tabular-nums text-slate-300">
                      {lg.teams}팀 / {lg.players}명
                    </td>
                    <td className="py-2.5 text-right">
                      <button
                        onClick={() => handleSync(lg.code)}
                        disabled={syncingCode !== null}
                        className="rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-1 text-[11px] font-semibold text-emerald-400 hover:border-emerald-500/50 disabled:opacity-50"
                      >
                        {syncingCode === lg.code ? "동기화 중..." : "API 동기화"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
