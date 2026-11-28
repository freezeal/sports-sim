import { useEffect, useMemo, useState } from "react";
import { Award, ChevronRight, Loader2, Shield, Users } from "lucide-react";
import { api } from "../lib/api";
import type { AttributeSetRead, LeagueRead, SportRead, TeamDetail, TeamRead } from "../types/api";
import { PlayerModal } from "./PlayerModal";

const SPORT_EMOJI: Record<string, string> = {
  soccer: "⚽",
  baseball: "⚾",
  basketball: "🏀",
};

export function ScoutView() {
  const [sports, setSports] = useState<SportRead[]>([]);
  const [leagues, setLeagues] = useState<LeagueRead[]>([]);
  const [attrMeta, setAttrMeta] = useState<Record<string, AttributeSetRead>>({});

  const [selectedSport, setSelectedSport] = useState<string>("all");
  const [selectedLeague, setSelectedLeague] = useState<string>("");
  const [teams, setTeams] = useState<TeamRead[]>([]);
  const [selectedTeamId, setSelectedTeamId] = useState<number | null>(null);
  const [teamDetail, setTeamDetail] = useState<TeamDetail | null>(null);
  const [posFilter, setPosFilter] = useState<string>("ALL");
  const [selectedPlayerId, setSelectedPlayerId] = useState<number | null>(null);
  const [loadingTeam, setLoadingTeam] = useState(false);

  useEffect(() => {
    Promise.all([api.sports(), api.leagues(), api.attributeMeta()]).then(([sp, lg, meta]) => {
      setSports(sp);
      setLeagues(lg);
      setAttrMeta(Object.fromEntries(meta.map((m) => [m.key, m])));
      if (lg.length > 0) {
        setSelectedLeague(lg[0].code);
      }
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
      if (list.length > 0) {
        setSelectedTeamId(list[0].id);
      } else {
        setSelectedTeamId(null);
        setTeamDetail(null);
      }
    });
  }, [selectedLeague]);

  useEffect(() => {
    if (!selectedTeamId) return;
    setLoadingTeam(true);
    setPosFilter("ALL");
    api
      .teamDetail(selectedTeamId)
      .then(setTeamDetail)
      .finally(() => setLoadingTeam(false));
  }, [selectedTeamId]);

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
      {/* Top Sport & League Filter */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold text-white">리그 & 구단 스카우트</h1>
            <p className="text-xs text-slate-400">
              선수를 클릭하면 종목별 능력치 레이더 차트와 세부 스탯을 확인할 수 있습니다.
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

      {/* Main Grid: Teams List + Team Detail */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Teams Sidebar */}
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
                  <div>
                    <div className="flex items-center gap-2 text-sm font-semibold">
                      <span className="inline-flex h-6 w-8 items-center justify-center rounded bg-slate-800 text-[10px] font-bold text-slate-300">
                        {team.short_name ?? "TM"}
                      </span>
                      {team.name}
                    </div>
                    {team.is_demo && (
                      <span className="mt-1 inline-block text-[10px] text-slate-500">가상 데모 구단</span>
                    )}
                  </div>
                  <ChevronRight className={`h-4 w-4 ${active ? "text-emerald-400" : "text-slate-600"}`} />
                </button>
              );
            })}
          </div>
        </div>

        {/* Team Detail & Squad */}
        <div className="lg:col-span-9">
          {loadingTeam || !teamDetail ? (
            <div className="flex h-80 items-center justify-center rounded-2xl border border-slate-800/80 bg-[#131A26]">
              <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
            </div>
          ) : (
            <div className="space-y-5">
              {/* Team + Manager Card */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
                <div className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#131A26] p-5 md:col-span-5">
                  <div>
                    <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-400">
                      {teamDetail.league.name_ko} • {teamDetail.league.current_season}
                    </span>
                    <h2 className="mt-2.5 text-2xl font-extrabold text-white">{teamDetail.name}</h2>
                    <p className="mt-1 text-xs text-slate-400">
                      등록 선수 {teamDetail.players.length}명
                      {teamDetail.is_demo && " • P1에서 실제 로스터로 교체 예정"}
                    </p>
                  </div>
                  <div className="mt-4 flex items-center gap-3 border-t border-slate-800/80 pt-3 text-xs text-slate-400">
                    <span className="flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5 text-emerald-400" />
                      선수단 평균 OVR{" "}
                      <strong className="text-white tabular-nums">
                        {Math.round(
                          teamDetail.players.reduce((acc, p) => acc + (p.current_rating?.overall ?? 0), 0) /
                            Math.max(1, teamDetail.players.length),
                        )}
                      </strong>
                    </span>
                  </div>
                </div>

                {/* Manager Card */}
                {teamDetail.manager && (
                  <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-5 md:col-span-7">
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
                          {teamDetail.manager.overall}
                        </span>
                      </div>
                    </div>

                    <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
                      {Object.entries(teamDetail.manager.attributes).map(([key, val]) => {
                        const label =
                          managerMeta?.attributes.find((a) => a.key === key)?.label_ko ?? key;
                        return (
                          <div key={key} className="space-y-1">
                            <div className="flex justify-between text-[11px]">
                              <span className="text-slate-400">{label}</span>
                              <span className="font-bold text-slate-200 tabular-nums">{val}</span>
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
                  </div>
                )}
              </div>

              {/* Squad Table */}
              <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-white">
                    <Shield className="h-4 w-4 text-emerald-400" />
                    선수단 스탯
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
                        <th className="pb-2.5 font-medium">주요 능력치</th>
                        <th className="pb-2.5 pr-2 text-right font-medium">상세</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {filteredPlayers.map((p) => {
                        const rating = p.current_rating;
                        const meta = rating ? attrMeta[rating.attribute_set] : undefined;
                        const topAttrs = rating
                          ? Object.entries(rating.attributes)
                              .sort((a, b) => b[1] - a[1])
                              .slice(0, 3)
                          : [];

                        return (
                          <tr
                            key={p.id}
                            onClick={() => setSelectedPlayerId(p.id)}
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
                              {rating && (
                                <span
                                  className={`inline-block rounded-md px-2 py-0.5 font-bold tabular-nums ${
                                    rating.overall >= 75
                                      ? "bg-emerald-500/15 text-emerald-400"
                                      : rating.overall >= 65
                                        ? "bg-amber-500/15 text-amber-400"
                                        : "bg-slate-800 text-slate-300"
                                  }`}
                                >
                                  {rating.overall}
                                </span>
                              )}
                            </td>
                            <td className="py-2.5">
                              <div className="flex flex-wrap gap-1.5">
                                {topAttrs.map(([k, v]) => {
                                  const label =
                                    meta?.attributes.find((a) => a.key === k)?.label_ko ?? k;
                                  return (
                                    <span
                                      key={k}
                                      className="rounded bg-[#0B0F17] px-2 py-0.5 text-[11px] text-slate-300 tabular-nums"
                                    >
                                      {label} <strong className="text-emerald-400">{v}</strong>
                                    </span>
                                  );
                                })}
                              </div>
                            </td>
                            <td className="py-2.5 pr-2 text-right text-emerald-400">그래프 보기 →</td>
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
