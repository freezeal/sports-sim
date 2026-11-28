import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Award,
  ChevronRight,
  EyeOff,
  Loader2,
  Plus,
  Search,
  Shield,
  Sparkles,
  Star,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type {
  AttributeSetRead,
  FogTeamDetail,
  LeagueRead,
  ScoutProfileRead,
  SportRead,
  TeamRead,
} from "../types/api";
import { PlayerModal } from "./PlayerModal";

const SPORT_EMOJI: Record<string, string> = {
  soccer: "⚽",
  baseball: "⚾",
  basketball: "🏀",
};

const STAT_META = [
  { key: "potential_eye", label: "잠재 능력", desc: "정밀 해금(exact) 확률 상승" },
  { key: "current_eye", label: "현재 능력", desc: "1회 스카우팅당 해금 선수 수 증가" },
  { key: "tactical_iq", label: "전술 이해도", desc: "감독 능력치 해금 확률 상승" },
  { key: "intel", label: "정보력", desc: "전반적 스카우팅 성공률 상승" },
] as const;

interface ScoutViewProps {
  onOpenAuth: () => void;
  onToast: (msg: string, tone?: "success" | "error") => void;
}

export function ScoutView({ onOpenAuth, onToast }: ScoutViewProps) {
  const { user, refreshWallet } = useAuth();
  const [sports, setSports] = useState<SportRead[]>([]);
  const [leagues, setLeagues] = useState<LeagueRead[]>([]);
  const [attrMeta, setAttrMeta] = useState<Record<string, AttributeSetRead>>({});
  const [profile, setProfile] = useState<ScoutProfileRead | null>(null);

  const [selectedSport, setSelectedSport] = useState<string>("soccer");
  const [selectedLeague, setSelectedLeague] = useState<string>("");
  const [teams, setTeams] = useState<TeamRead[]>([]);
  const [selectedTeamId, setSelectedTeamId] = useState<number | null>(null);
  const [teamDetail, setTeamDetail] = useState<FogTeamDetail | null>(null);
  const [posFilter, setPosFilter] = useState<string>("ALL");
  const [selectedPlayerId, setSelectedPlayerId] = useState<number | null>(null);
  const [loadingTeam, setLoadingTeam] = useState(false);
  const [scouting, setScouting] = useState(false);

  const loadProfile = useCallback(async () => {
    if (!user) {
      setProfile(null);
      return;
    }
    try {
      const p = await api.scoutProfile();
      setProfile(p);
    } catch {
      // ignore
    }
  }, [user]);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  useEffect(() => {
    Promise.all([api.sports(), api.leagues(), api.attributeMeta()]).then(([sp, lg, meta]) => {
      setSports(sp);
      setLeagues(lg);
      setAttrMeta(Object.fromEntries(meta.map((m) => [m.key, m])));
      if (lg.length > 0) setSelectedLeague(lg[0].code);
    });
  }, []);

  const visibleLeagues = useMemo(
    () => (selectedSport === "all" ? leagues : leagues.filter((l) => l.sport_code === selectedSport)),
    [leagues, selectedSport],
  );

  useEffect(() => {
    if (visibleLeagues.length > 0 && !visibleLeagues.some((l) => l.code === selectedLeague)) {
      setSelectedLeague(visibleLeagues[0].code);
    }
  }, [visibleLeagues, selectedLeague]);

  useEffect(() => {
    if (!selectedLeague) return;
    api.leagueTeams(selectedLeague).then((list) => {
      setTeams(list);
      if (list.length > 0) setSelectedTeamId(list[0].id);
      else {
        setSelectedTeamId(null);
        setTeamDetail(null);
      }
    });
  }, [selectedLeague]);

  const loadTeamFog = useCallback(async (teamId: number) => {
    setLoadingTeam(true);
    setPosFilter("ALL");
    try {
      const d = await api.fogTeamDetail(teamId);
      setTeamDetail(d);
    } finally {
      setLoadingTeam(false);
    }
  }, []);

  useEffect(() => {
    if (selectedTeamId) void loadTeamFog(selectedTeamId);
  }, [selectedTeamId, user, loadTeamFog]);

  const handleAllocate = async (statKey: string) => {
    try {
      const next = await api.allocateScoutStat(statKey, 1);
      setProfile(next);
      onToast("스카우트 능력치가 상승했습니다!", "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "포인트 투자 실패", "error");
    }
  };

  const handleToggleFollow = async () => {
    if (!teamDetail) return;
    if (!user) {
      onOpenAuth();
      return;
    }
    const res = await api.toggleFollowTeam(teamDetail.id);
    await loadTeamFog(teamDetail.id);
    onToast(res.is_followed ? "구단을 팔로우했습니다 (스카우팅 20% 할인)" : "팔로우를 해제했습니다", "success");
  };

  const handleRunScouting = async () => {
    if (!teamDetail) return;
    if (!user) {
      onOpenAuth();
      return;
    }
    setScouting(true);
    try {
      const res = await api.runScouting(teamDetail.id);
      await Promise.all([refreshWallet(), loadProfile(), loadTeamFog(teamDetail.id)]);
      onToast(res.message, res.outcome === "success" ? "success" : "error");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "스카우팅 실패", "error");
    } finally {
      setScouting(false);
    }
  };

  const positionGroups = useMemo(() => {
    if (!teamDetail) return [];
    return Array.from(new Set(teamDetail.players.map((p) => p.position_group)));
  }, [teamDetail]);

  const filteredPlayers = useMemo(() => {
    if (!teamDetail) return [];
    return posFilter === "ALL"
      ? teamDetail.players
      : teamDetail.players.filter((p) => p.position_group === posFilter);
  }, [teamDetail, posFilter]);

  const managerMeta = attrMeta["manager"];

  return (
    <div className="space-y-6">
      {/* My Scout RPG Profile */}
      {profile && (
        <div className="rounded-2xl border border-amber-500/25 bg-gradient-to-r from-[#131A26] via-[#162032] to-[#131A26] p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded-lg bg-amber-400 px-2 py-0.5 text-xs font-black text-slate-950">
                  LV.{profile.level}
                </span>
                <h2 className="text-sm font-bold text-white">내 스카우트 능력치</h2>
                {profile.stat_points > 0 && (
                  <span className="animate-pulse rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[11px] font-bold text-emerald-400">
                    투자 가능 포인트 +{profile.stat_points}
                  </span>
                )}
              </div>
              <div className="mt-2 flex items-center gap-2 text-[11px] text-slate-400 tabular-nums">
                <span>
                  경험치 {profile.xp} / {profile.next_level_xp} XP
                </span>
                <div className="h-1.5 w-32 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full bg-amber-400 transition-all"
                    style={{ width: `${Math.min(100, (profile.xp / profile.next_level_xp) * 100)}%` }}
                  />
                </div>
                <span className="text-slate-500">• 상점에서 주택/차량 장착 시 추가 보너스!</span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {STAT_META.map((st) => {
                const baseVal = profile.base[st.key];
                const bonusVal = profile.item_bonuses[st.key];
                const totalVal = profile.total[st.key];
                return (
                  <div
                    key={st.key}
                    title={st.desc}
                    className="rounded-xl border border-slate-800 bg-[#0B0F17] px-3 py-2 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-slate-400">{st.label}</span>
                      {profile.stat_points > 0 && (
                        <button
                          onClick={() => handleAllocate(st.key)}
                          className="rounded bg-emerald-500/20 p-0.5 text-emerald-400 hover:bg-emerald-500 hover:text-slate-950"
                        >
                          <Plus className="h-3 w-3" />
                        </button>
                      )}
                    </div>
                    <div className="mt-1 flex items-baseline gap-1 tabular-nums">
                      <span className="text-base font-black text-white">{totalVal}</span>
                      {bonusVal > 0 && (
                        <span className="text-[10px] font-bold text-amber-400">
                          ({baseVal}+{bonusVal})
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Top Sport & League Filter */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold text-white">구단 스카우트 & 블라인드 정보망</h1>
            <p className="text-xs text-slate-400">
              미확인 선수·감독은 ???로 가려져 있습니다. 구단을 스카우팅해 정보를 캐내면 시뮬레이션과 예측에 유리해집니다.
            </p>
          </div>

          <div className="flex flex-wrap gap-1.5 rounded-xl border border-slate-800 bg-[#0B0F17] p-1">
            <button
              onClick={() => setSelectedSport("all")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                selectedSport === "all" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
              }`}
            >
              전체 ({leagues.length})
            </button>
            {sports.map((sp) => (
              <button
                key={sp.code}
                onClick={() => setSelectedSport(sp.code)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  selectedSport === sp.code ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
                }`}
              >
                {SPORT_EMOJI[sp.code] ?? ""} {sp.name_ko}
              </button>
            ))}
          </div>
        </div>

        {/* League Pills */}
        <div className="mt-4 flex flex-wrap gap-2">
          {visibleLeagues.map((lg) => {
            const active = lg.code === selectedLeague;
            return (
              <button
                key={lg.code}
                onClick={() => setSelectedLeague(lg.code)}
                className={`flex items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition ${
                  active
                    ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-300"
                    : "border-slate-800 bg-[#0B0F17] text-slate-300 hover:border-slate-700 hover:text-white"
                }`}
              >
                <span>{SPORT_EMOJI[lg.sport_code] ?? ""}</span>
                <span>{lg.name_ko}</span>
                <span className="text-[10px] text-slate-500">{lg.country}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-2 lg:col-span-3">
          <div className="px-1 text-xs font-semibold uppercase tracking-wider text-slate-400">
            소속 구단 ({teams.length})
          </div>
          <div className="space-y-1.5">
            {teams.map((team) => {
              const active = team.id === selectedTeamId;
              return (
                <button
                  key={team.id}
                  onClick={() => setSelectedTeamId(team.id)}
                  className={`flex w-full items-center justify-between rounded-xl border px-3.5 py-3 text-left transition ${
                    active
                      ? "border-emerald-500/50 bg-[#182233] text-white shadow-lg shadow-emerald-500/5"
                      : "border-slate-800/80 bg-[#131A26] text-slate-300 hover:border-slate-700 hover:text-white"
                  }`}
                >
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <span className="inline-flex h-6 w-8 items-center justify-center rounded bg-slate-800 text-[10px] font-bold text-slate-300">
                      {team.short_name ?? "TM"}
                    </span>
                    {team.name}
                  </div>
                  <ChevronRight className={`h-4 w-4 ${active ? "text-emerald-400" : "text-slate-600"}`} />
                </button>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-9">
          {loadingTeam || !teamDetail ? (
            <div className="flex h-80 items-center justify-center rounded-2xl border border-slate-800/80 bg-[#131A26]">
              <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
            </div>
          ) : (
            <div className="space-y-5">
              {/* Team + Scouting Action + Manager Card */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
                <div className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#131A26] p-5 md:col-span-6">
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-400">
                        {teamDetail.league.name_ko}
                      </span>
                      <button
                        onClick={handleToggleFollow}
                        className={`flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
                          teamDetail.is_followed
                            ? "border-amber-400/50 bg-amber-400/15 text-amber-300"
                            : "border-slate-700 bg-[#0B0F17] text-slate-400 hover:text-white"
                        }`}
                      >
                        <Star className={`h-3 w-3 ${teamDetail.is_followed ? "fill-amber-400" : ""}`} />
                        {teamDetail.is_followed ? "팔로우 중 (-20%)" : "팀 팔로우"}
                      </button>
                    </div>
                    <h2 className="mt-2.5 text-2xl font-extrabold text-white">{teamDetail.name}</h2>
                    <div className="mt-2 flex items-center gap-2 text-xs text-slate-400">
                      <Users className="h-3.5 w-3.5 text-emerald-400" />
                      <span>
                        정보 파악률 <strong className="text-white tabular-nums">{teamDetail.knowledge_coverage}%</strong>
                      </span>
                    </div>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full bg-emerald-400 transition-all duration-500"
                        style={{ width: `${teamDetail.knowledge_coverage}%` }}
                      />
                    </div>
                  </div>

                  <button
                    onClick={handleRunScouting}
                    disabled={scouting}
                    className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-500 py-2.5 text-xs font-extrabold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400 disabled:opacity-60"
                  >
                    {scouting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                    {user
                      ? `스카우팅 파견 (${teamDetail.scout_cost.toLocaleString()} P)`
                      : "로그인하고 스카우팅 시작하기"}
                  </button>
                </div>

                {/* Manager Card (Fog-aware) */}
                {teamDetail.manager && (
                  <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-5 md:col-span-6">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
                          <Award className="h-5 w-5" />
                        </div>
                        <div>
                          <div className="text-[11px] font-medium text-slate-400">감독 (Manager)</div>
                          <div className="text-sm font-bold text-white">{teamDetail.manager.name}</div>
                        </div>
                      </div>
                      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 text-center">
                        <span className="text-[10px] text-amber-300">OVR </span>
                        <span className="text-sm font-black text-amber-400 tabular-nums">
                          {teamDetail.manager.scout_status === "hidden"
                            ? "??"
                            : teamDetail.manager.scout_status === "approx"
                              ? `~${teamDetail.manager.overall}`
                              : teamDetail.manager.overall}
                        </span>
                      </div>
                    </div>

                    {teamDetail.manager.attributes ? (
                      <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
                        {Object.entries(teamDetail.manager.attributes).map(([key, val]) => {
                          const label = managerMeta?.attributes.find((a) => a.key === key)?.label_ko ?? key;
                          return (
                            <div key={key} className="space-y-1">
                              <div className="flex justify-between text-[11px]">
                                <span className="text-slate-400">{label}</span>
                                <span className="font-bold text-slate-200 tabular-nums">
                                  {teamDetail.manager?.scout_status === "approx" ? `~${val}` : val}
                                </span>
                              </div>
                              <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
                                <div
                                  className={`h-full rounded-full ${
                                    key === "aggression" ? "bg-rose-400" : "bg-amber-400"
                                  }`}
                                  style={{ width: `${val}%` }}
                                />
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="mt-6 flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-[#0B0F17] py-6 text-xs text-slate-500">
                        <EyeOff className="mb-1.5 h-5 w-5 text-slate-600" />
                        감독 전술 정보 미확인 (스카우팅 필요)
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Squad Table (Fog-aware) */}
              <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-white">
                    <Shield className="h-4 w-4 text-emerald-400" />
                    선수단 스카우팅 현황
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    <button
                      onClick={() => setPosFilter("ALL")}
                      className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                        posFilter === "ALL" ? "bg-slate-700 text-white" : "text-slate-400 hover:text-white"
                      }`}
                    >
                      전체
                    </button>
                    {positionGroups.map((grp) => (
                      <button
                        key={grp}
                        onClick={() => setPosFilter(grp)}
                        className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                          posFilter === grp ? "bg-slate-700 text-white" : "text-slate-400 hover:text-white"
                        }`}
                      >
                        {grp}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400">
                        <th className="pb-2.5 pl-2 font-medium">#</th>
                        <th className="pb-2.5 font-medium">선수명</th>
                        <th className="pb-2.5 font-medium">포지션</th>
                        <th className="pb-2.5 font-medium">OVR</th>
                        <th className="pb-2.5 font-medium">파악된 능력치</th>
                        <th className="pb-2.5 pr-2 text-right font-medium">상태</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {filteredPlayers.map((p) => {
                        const rating = p.current_rating;
                        const status = rating?.scout_status ?? "hidden";
                        const meta = rating ? attrMeta[rating.attribute_set] : undefined;
                        const topAttrs =
                          rating?.attributes
                            ? Object.entries(rating.attributes).sort((a, b) => b[1] - a[1]).slice(0, 3)
                            : [];

                        return (
                          <tr
                            key={p.id}
                            onClick={() => {
                              if (status !== "hidden") setSelectedPlayerId(p.id);
                              else onToast("아직 스카우팅되지 않은 선수입니다. '스카우팅 파견'을 눌러보세요.", "error");
                            }}
                            className="cursor-pointer transition hover:bg-slate-800/40"
                          >
                            <td className="py-2.5 pl-2 font-mono text-slate-500 tabular-nums">
                              {p.shirt_number ?? "-"}
                            </td>
                            <td className="py-2.5 font-semibold text-white">{p.name}</td>
                            <td className="py-2.5">
                              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-slate-300">
                                {p.position}
                              </span>
                            </td>
                            <td className="py-2.5">
                              {status === "hidden" ? (
                                <span className="rounded bg-slate-800 px-2 py-0.5 font-bold text-slate-500">??</span>
                              ) : (
                                <span
                                  className={`inline-block rounded-md px-2 py-0.5 font-bold tabular-nums ${
                                    (rating?.overall ?? 0) >= 75
                                      ? "bg-emerald-500/15 text-emerald-400"
                                      : "bg-amber-500/15 text-amber-400"
                                  }`}
                                >
                                  {status === "approx" ? `~${rating?.overall}` : rating?.overall}
                                </span>
                              )}
                            </td>
                            <td className="py-2.5">
                              {status === "hidden" ? (
                                <span className="text-slate-500">??? (미확인)</span>
                              ) : (
                                <div className="flex flex-wrap gap-1.5">
                                  {topAttrs.map(([k, v]) => {
                                    const label = meta?.attributes.find((a) => a.key === k)?.label_ko ?? k;
                                    return (
                                      <span
                                        key={k}
                                        className="rounded bg-[#0B0F17] px-2 py-0.5 text-[11px] text-slate-300 tabular-nums"
                                      >
                                        {label}{" "}
                                        <strong className="text-emerald-400">
                                          {status === "approx" ? `~${v}` : v}
                                        </strong>
                                      </span>
                                    );
                                  })}
                                </div>
                              )}
                            </td>
                            <td className="py-2.5 pr-2 text-right">
                              {status === "exact" ? (
                                <span className="inline-flex items-center gap-1 text-emerald-400">
                                  <Sparkles className="h-3 w-3" />
                                  정밀 확인 →
                                </span>
                              ) : status === "approx" ? (
                                <span className="text-amber-300">추정치 →</span>
                              ) : (
                                <span className="text-slate-500">미확인</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      <PlayerModal
        playerId={selectedPlayerId}
        attributeMeta={attrMeta}
        onClose={() => setSelectedPlayerId(null)}
      />
    </div>
  );
}
