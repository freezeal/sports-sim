import { useMemo } from "react";
import type { MatchDetail, MatchEventRead } from "../types/api";

interface PitchViewProps {
  match: MatchDetail;
}

interface PlayerDot {
  id: string;
  num: number;
  x: number; // 0..100 (left to right)
  y: number; // 0..64 (top to bottom)
  role: "GK" | "DF" | "MF" | "FW";
}

// 4-3-3 기본 포메이션 좌표 (홈: 왼쪽 → 오른쪽 공격)
const HOME_BASE: Omit<PlayerDot, "id">[] = [
  { num: 1, x: 6, y: 32, role: "GK" },
  { num: 2, x: 20, y: 10, role: "DF" },
  { num: 4, x: 18, y: 24, role: "DF" },
  { num: 5, x: 18, y: 40, role: "DF" },
  { num: 3, x: 20, y: 54, role: "DF" },
  { num: 6, x: 34, y: 20, role: "MF" },
  { num: 8, x: 36, y: 32, role: "MF" },
  { num: 10, x: 34, y: 44, role: "MF" },
  { num: 7, x: 46, y: 12, role: "FW" },
  { num: 9, x: 48, y: 32, role: "FW" },
  { num: 11, x: 46, y: 52, role: "FW" },
];

// 원정: 오른쪽 → 왼쪽 공격 (대칭)
const AWAY_BASE: Omit<PlayerDot, "id">[] = HOME_BASE.map((p) => ({
  ...p,
  x: 100 - p.x,
  y: 64 - p.y,
}));

function seededJitter(seed: number, idx: number, amp: number): number {
  const x = Math.sin(seed * 12.9898 + idx * 78.233) * 43758.5453;
  return ((x - Math.floor(x)) - 0.5) * 2 * amp;
}

function derivePitchState(match: MatchDetail, latest: MatchEventRead | undefined) {
  const seed = match.id * 100 + match.minute;
  let ballX = 50;
  let ballY = 32;
  let lineShiftHome = 0;
  let lineShiftAway = 0;
  let banner: { text: string; tone: "goal" | "shot" | "card" | "sub" | "info" } | null = null;
  let shotArc: { x1: number; y1: number; x2: number; y2: number; isGoal: boolean } | null = null;

  if (!latest || match.status === "scheduled") {
    return { ballX, ballY, lineShiftHome, lineShiftAway, banner, shotArc, seed };
  }

  const isHome = latest.team_side === "home";

  switch (latest.event_type) {
    case "goal": {
      if (isHome) {
        ballX = 97.5;
        ballY = 32 + seededJitter(seed, 1, 2.5);
        lineShiftHome = 18;
        lineShiftAway = 8;
        shotArc = { x1: 84, y1: 28, x2: ballX, y2: ballY, isGoal: true };
      } else {
        ballX = 2.5;
        ballY = 32 + seededJitter(seed, 2, 2.5);
        lineShiftHome = -8;
        lineShiftAway = -18;
        shotArc = { x1: 16, y1: 36, x2: ballX, y2: ballY, isGoal: true };
      }
      banner = { text: `⚽ GOAL! ${latest.description}`, tone: "goal" };
      break;
    }
    case "shot_on_target": {
      if (isHome) {
        ballX = 93;
        ballY = 32 + seededJitter(seed, 3, 4);
        lineShiftHome = 15;
        lineShiftAway = 10;
        shotArc = { x1: 80, y1: 30, x2: ballX, y2: ballY, isGoal: false };
      } else {
        ballX = 7;
        ballY = 32 + seededJitter(seed, 4, 4);
        lineShiftHome = -10;
        lineShiftAway = -15;
        shotArc = { x1: 20, y1: 34, x2: ballX, y2: ballY, isGoal: false };
      }
      banner = { text: `🧤 유효슈팅! ${latest.description}`, tone: "shot" };
      break;
    }
    case "shot": {
      if (isHome) {
        ballX = 95;
        ballY = seededJitter(seed, 5, 1) > 0 ? 22 : 42;
        lineShiftHome = 12;
        lineShiftAway = 8;
        shotArc = { x1: 78, y1: 32, x2: ballX, y2: ballY, isGoal: false };
      } else {
        ballX = 5;
        ballY = seededJitter(seed, 6, 1) > 0 ? 22 : 42;
        lineShiftHome = -8;
        lineShiftAway = -12;
        shotArc = { x1: 22, y1: 32, x2: ballX, y2: ballY, isGoal: false };
      }
      banner = { text: `슈팅 — ${latest.description}`, tone: "shot" };
      break;
    }
    case "yellow_card": {
      ballX = isHome ? 38 : 62;
      ballY = 20 + Math.abs(seededJitter(seed, 7, 24));
      banner = { text: `🟨 ${latest.description}`, tone: "card" };
      break;
    }
    case "substitution": {
      ballX = 50;
      ballY = 61;
      banner = { text: `🔄 ${latest.description}`, tone: "sub" };
      break;
    }
    case "fulltime": {
      banner = { text: `🏁 ${latest.description}`, tone: "info" };
      break;
    }
    default: {
      ballX = 50 + seededJitter(seed, 8, 12);
      ballY = 32 + seededJitter(seed, 9, 10);
      banner = { text: latest.description, tone: "info" };
    }
  }

  return { ballX, ballY, lineShiftHome, lineShiftAway, banner, shotArc, seed };
}

export function PitchView({ match }: PitchViewProps) {
  const latestEvent = match.events[0];

  const { homeDots, awayDots, state } = useMemo(() => {
    const st = derivePitchState(match, latestEvent);

    const hDots: PlayerDot[] = HOME_BASE.map((p, i) => {
      const shift = p.role === "GK" ? 0 : st.lineShiftHome + seededJitter(st.seed, i, 3.2);
      const yJit = p.role === "GK" ? 0 : seededJitter(st.seed, i + 20, 3.5);
      return {
        ...p,
        id: `h-${p.num}`,
        x: Math.max(4, Math.min(92, p.x + shift)),
        y: Math.max(6, Math.min(58, p.y + yJit)),
      };
    });

    const aDots: PlayerDot[] = AWAY_BASE.map((p, i) => {
      const shift = p.role === "GK" ? 0 : st.lineShiftAway + seededJitter(st.seed, i + 40, 3.2);
      const yJit = p.role === "GK" ? 0 : seededJitter(st.seed, i + 60, 3.5);
      return {
        ...p,
        id: `a-${p.num}`,
        x: Math.max(8, Math.min(96, p.x + shift)),
        y: Math.max(6, Math.min(58, p.y + yJit)),
      };
    });

    return { homeDots: hDots, awayDots: aDots, state: st };
  }, [match, latestEvent]);

  // 최근 이벤트 기반 점유율/모멘텀 추정
  const homeEvents = match.events.filter((e) => e.team_side === "home").length;
  const awayEvents = match.events.filter((e) => e.team_side === "away").length;
  const totalSideEvents = homeEvents + awayEvents;
  const homePossession = totalSideEvents === 0 ? 50 : Math.round((homeEvents / totalSideEvents) * 40 + 30);
  const awayPossession = 100 - homePossession;

  return (
    <div className="space-y-2.5">
      {/* FM 2D Pitch Canvas */}
      <div className="relative overflow-hidden rounded-2xl border border-emerald-500/25 bg-[#0e3b24] shadow-inner">
        <svg viewBox="0 0 100 64" className="block w-full select-none">
          <defs>
            <pattern id="grassStripes" width="10" height="64" patternUnits="userSpaceOnUse">
              <rect x="0" y="0" width="5" height="64" fill="#124a2e" />
              <rect x="5" y="0" width="5" height="64" fill="#0f3f27" />
            </pattern>
            <filter id="ballGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="0.8" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Grass */}
          <rect x="0" y="0" width="100" height="64" fill="url(#grassStripes)" />

          {/* Pitch Markings */}
          <g stroke="rgba(255,255,255,0.45)" strokeWidth="0.35" fill="none">
            <rect x="3" y="3" width="94" height="58" />
            <line x1="50" y1="3" x2="50" y2="61" />
            <circle cx="50" cy="32" r="8.5" />
            <circle cx="50" cy="32" r="0.6" fill="rgba(255,255,255,0.7)" />

            {/* Left Penalty Area */}
            <rect x="3" y="13.5" width="14" height="37" />
            <rect x="3" y="22.5" width="5" height="19" />
            <circle cx="12.5" cy="32" r="0.5" fill="rgba(255,255,255,0.6)" />
            <path d="M 17 25.5 A 8.5 8.5 0 0 1 17 38.5" />

            {/* Right Penalty Area */}
            <rect x="83" y="13.5" width="14" height="37" />
            <rect x="92" y="22.5" width="5" height="19" />
            <circle cx="87.5" cy="32" r="0.5" fill="rgba(255,255,255,0.6)" />
            <path d="M 83 25.5 A 8.5 8.5 0 0 0 83 38.5" />

            {/* Goals */}
            <rect x="1.2" y="27.5" width="1.8" height="9" stroke="rgba(255,255,255,0.8)" fill="rgba(255,255,255,0.12)" />
            <rect x="97" y="27.5" width="1.8" height="9" stroke="rgba(255,255,255,0.8)" fill="rgba(255,255,255,0.12)" />
          </g>

          {/* Shot trajectory arc */}
          {state.shotArc && (
            <line
              x1={state.shotArc.x1}
              y1={state.shotArc.y1}
              x2={state.shotArc.x2}
              y2={state.shotArc.y2}
              stroke={state.shotArc.isGoal ? "#fbbf24" : "#38bdf8"}
              strokeWidth={state.shotArc.isGoal ? "0.6" : "0.4"}
              strokeDasharray="1.2 1"
              opacity="0.9"
            />
          )}

          {/* Home Team Dots (Emerald/Cyan) */}
          {homeDots.map((p) => (
            <g
              key={p.id}
              style={{
                transform: `translate(${p.x}px, ${p.y}px)`,
                transition: "transform 650ms cubic-bezier(0.22, 1, 0.36, 1)",
              }}
            >
              <circle
                cx="0"
                cy="0"
                r="2.15"
                fill={p.role === "GK" ? "#f59e0b" : "#10b981"}
                stroke="#ffffff"
                strokeWidth="0.45"
              />
              <text
                x="0"
                y="0.7"
                textAnchor="middle"
                fontSize="1.9"
                fontWeight="bold"
                fill="#06281e"
              >
                {p.num}
              </text>
            </g>
          ))}

          {/* Away Team Dots (Rose) */}
          {awayDots.map((p) => (
            <g
              key={p.id}
              style={{
                transform: `translate(${p.x}px, ${p.y}px)`,
                transition: "transform 650ms cubic-bezier(0.22, 1, 0.36, 1)",
              }}
            >
              <circle
                cx="0"
                cy="0"
                r="2.15"
                fill={p.role === "GK" ? "#38bdf8" : "#f43f5e"}
                stroke="#ffffff"
                strokeWidth="0.45"
              />
              <text
                x="0"
                y="0.7"
                textAnchor="middle"
                fontSize="1.9"
                fontWeight="bold"
                fill="#ffffff"
              >
                {p.num}
              </text>
            </g>
          ))}

          {/* Football */}
          <g
            filter="url(#ballGlow)"
            style={{
              transform: `translate(${state.ballX}px, ${state.ballY}px)`,
              transition: "transform 550ms cubic-bezier(0.22, 1, 0.36, 1)",
            }}
          >
            <circle cx="0" cy="0" r="1.4" fill="#ffffff" stroke="#0f172a" strokeWidth="0.4" />
            <circle cx="0" cy="0" r="0.45" fill="#0f172a" />
            {latestEvent?.player_name && (
              <g transform="translate(0, -3.5)">
                <rect
                  x="-11"
                  y="-2.6"
                  width="22"
                  height="3.4"
                  rx="1"
                  fill="rgba(11, 15, 23, 0.85)"
                  stroke="rgba(251, 191, 36, 0.65)"
                  strokeWidth="0.25"
                />
                <text
                  x="0"
                  y="-0.2"
                  textAnchor="middle"
                  fontSize="2.1"
                  fontWeight="bold"
                  fill="#fde68a"
                >
                  {latestEvent.player_name}
                </text>
              </g>
            )}
          </g>
        </svg>

        {/* Top-left Team Legend */}
        <div className="pointer-events-none absolute left-3 top-2.5 flex items-center gap-3 rounded-lg bg-black/55 px-2.5 py-1 text-[10px] font-semibold backdrop-blur-sm">
          <span className="flex items-center gap-1.5 text-emerald-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            {match.home_team.short_name ?? match.home_team.name}
          </span>
          <span className="text-slate-500">vs</span>
          <span className="flex items-center gap-1.5 text-rose-300">
            <span className="h-2 w-2 rounded-full bg-rose-500" />
            {match.away_team.short_name ?? match.away_team.name}
          </span>
        </div>

        {/* FM Commentary Ticker Overlay */}
        {state.banner && (
          <div
            className={`pointer-events-none absolute bottom-2.5 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-xl border px-3.5 py-1.5 text-xs font-bold shadow-xl backdrop-blur-md ${
              state.banner.tone === "goal"
                ? "animate-bounce border-amber-400 bg-amber-500/90 text-slate-950"
                : state.banner.tone === "card"
                  ? "border-yellow-400/50 bg-yellow-500/20 text-yellow-200"
                  : state.banner.tone === "shot"
                    ? "border-sky-400/50 bg-slate-900/85 text-sky-200"
                    : "border-slate-700 bg-slate-900/85 text-slate-100"
            }`}
          >
            {state.banner.text}
          </div>
        )}
      </div>

      {/* Possession / Momentum Bar */}
      <div className="rounded-xl border border-slate-800/80 bg-[#0B0F17] px-3.5 py-2 text-[11px]">
        <div className="mb-1 flex justify-between font-semibold text-slate-400 tabular-nums">
          <span className="text-emerald-400">
            {match.home_team.short_name ?? "HOME"} 점유율 {homePossession}%
          </span>
          <span className="text-slate-500">경기 모멘텀</span>
          <span className="text-rose-400">
            {awayPossession}% {match.away_team.short_name ?? "AWAY"}
          </span>
        </div>
        <div className="flex h-1.5 overflow-hidden rounded-full bg-slate-800">
          <div
            className="bg-emerald-500 transition-all duration-500"
            style={{ width: `${homePossession}%` }}
          />
          <div
            className="bg-rose-500 transition-all duration-500"
            style={{ width: `${awayPossession}%` }}
          />
        </div>
      </div>
    </div>
  );
}
