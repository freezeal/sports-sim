import { useMemo, useState } from "react";
import { Building2, Car, Crown, Home, Sparkles } from "lucide-react";
import type { ShopItemRead, UserAssetRead } from "../types/api";

interface TycoonTownProps {
  assets: UserAssetRead[];
  shopItems: ShopItemRead[];
  onEquip: (assetId: number) => void;
  onSelectShopCategory: (cat: "house" | "vehicle") => void;
}

const TYCOON_RANKS = [
  { min: 0, title: "루키", badge: "ROOKIE", color: "text-slate-300" },
  { min: 15_000, title: "첫 자산 오너", badge: "OWNER", color: "text-emerald-400" },
  { min: 200_000, title: "타운 자산가", badge: "INVESTOR", color: "text-sky-400" },
  { min: 800_000, title: "럭셔리 거물", badge: "MOGUL", color: "text-purple-300" },
  { min: 2_000_000, title: "스포츠 타이쿤", badge: "TYCOON", color: "text-amber-400" },
];

function getTycoonRank(netWorth: number) {
  let current = TYCOON_RANKS[0];
  let next = TYCOON_RANKS[1];
  for (let i = 0; i < TYCOON_RANKS.length; i++) {
    if (netWorth >= TYCOON_RANKS[i].min) {
      current = TYCOON_RANKS[i];
      next = TYCOON_RANKS[i + 1] ?? null;
    }
  }
  const progress = next
    ? Math.min(100, Math.round(((netWorth - current.min) / (next.min - current.min)) * 100))
    : 100;
  return { current, next, progress };
}

// 아이소메트릭 건물 SVG (좌표 중심 cx, cy 기준)
function IsometricBuilding({
  code,
  cx,
  cy,
  owned,
  equipped,
  onClick,
}: {
  code: string;
  cx: number;
  cy: number;
  owned: boolean;
  equipped: boolean;
  onClick: () => void;
}) {
  if (!owned) {
    return (
      <g onClick={onClick} className="cursor-pointer opacity-75 transition hover:opacity-100">
        <polygon
          points={`${cx},${cy - 10} ${cx + 22},${cy} ${cx},${cy + 10} ${cx - 22},${cy}`}
          fill="rgba(15, 23, 42, 0.7)"
          stroke="rgba(148, 163, 184, 0.35)"
          strokeDasharray="2 1.5"
          strokeWidth="0.7"
        />
        <text x={cx} y={cy + 1.5} textAnchor="middle" fontSize="3.3" fill="#64748b" fontWeight="bold">
          공터 (FOR SALE)
        </text>
      </g>
    );
  }

  // 등급별 높이/컬러
  const spec =
    code === "house_penthouse"
      ? { h: 42, top: "#fde68a", left: "#1e293b", right: "#0f172a", win: "#fbbf24", glow: true }
      : code === "house_villa"
        ? { h: 20, top: "#bae6fd", left: "#0284c7", right: "#0369a1", win: "#e0f2fe", pool: true }
        : code === "house_apt"
          ? { h: 30, top: "#cbd5e1", left: "#334155", right: "#1e293b", win: "#38bdf8" }
          : { h: 16, top: "#a7f3d0", left: "#059669", right: "#047857", win: "#fef08a" };

  return (
    <g onClick={onClick} className="cursor-pointer transition-transform hover:-translate-y-1">
      {/* Equipped Spotlight */}
      {equipped && (
        <ellipse
          cx={cx}
          cy={cy + 2}
          rx="25"
          ry="12"
          fill="rgba(251, 191, 36, 0.18)"
          stroke="#fbbf24"
          strokeWidth="0.7"
        />
      )}

      {/* Villa Pool */}
      {spec.pool && (
        <polygon
          points={`${cx + 8},${cy + 4} ${cx + 24},${cy + 11} ${cx + 12},${cy + 17} ${cx - 4},${cy + 10}`}
          fill="#06b6d4"
          stroke="#67e8f9"
          strokeWidth="0.5"
        />
      )}

      {/* Left Face */}
      <polygon
        points={`${cx - 18},${cy} ${cx},${cy + 9} ${cx},${cy + 9 - spec.h} ${cx - 18},${cy - spec.h}`}
        fill={spec.left}
        stroke="rgba(255,255,255,0.15)"
        strokeWidth="0.4"
      />
      {/* Right Face */}
      <polygon
        points={`${cx},${cy + 9} ${cx + 18},${cy} ${cx + 18},${cy - spec.h} ${cx},${cy + 9 - spec.h}`}
        fill={spec.right}
        stroke="rgba(255,255,255,0.12)"
        strokeWidth="0.4"
      />
      {/* Roof */}
      <polygon
        points={`${cx},${cy - 9 - spec.h} ${cx + 18},${cy - spec.h} ${cx},${cy + 9 - spec.h} ${cx - 18},${cy - spec.h}`}
        fill={spec.top}
        stroke="rgba(255,255,255,0.35)"
        strokeWidth="0.4"
      />

      {/* Windows */}
      {Array.from({ length: Math.floor(spec.h / 7) }).map((_, row) => {
        const wy = cy - 4 - row * 6.5;
        return (
          <g key={row} fill={spec.win} opacity="0.9">
            <rect x={cx - 13} y={wy - 3} width="3" height="3" rx="0.4" />
            <rect x={cx - 7} y={wy - 0.5} width="3" height="3" rx="0.4" />
            <rect x={cx + 4} y={wy - 0.5} width="3" height="3" rx="0.4" />
            <rect x={cx + 10} y={wy - 3} width="3" height="3" rx="0.4" />
          </g>
        );
      })}

      {/* Penthouse Helipad / Crown */}
      {spec.glow && (
        <circle
          cx={cx}
          cy={cy - spec.h}
          r="5"
          fill="none"
          stroke="#f59e0b"
          strokeWidth="0.8"
          strokeDasharray="1.5 1"
        />
      )}

      {equipped && (
        <text x={cx} y={cy - spec.h - 12} textAnchor="middle" fontSize="5">
          👑
        </text>
      )}
    </g>
  );
}

// 아이소메트릭 차량 SVG
function IsometricCar({
  code,
  x,
  y,
  owned,
  equipped,
  onClick,
}: {
  code: string;
  x: number;
  y: number;
  owned: boolean;
  equipped: boolean;
  onClick: () => void;
}) {
  if (!owned) {
    return (
      <g onClick={onClick} className="cursor-pointer opacity-60 hover:opacity-100">
        <polygon
          points={`${x},${y - 5} ${x + 12},${y} ${x},${y + 5} ${x - 12},${y}`}
          fill="rgba(15,23,42,0.5)"
          stroke="rgba(148,163,184,0.3)"
          strokeDasharray="1.5 1"
          strokeWidth="0.5"
        />
        <text x={x} y={y + 1} textAnchor="middle" fontSize="2.7" fill="#64748b">
          P
        </text>
      </g>
    );
  }

  const palette =
    code === "car_bespoke"
      ? { body: "#f59e0b", roof: "#fef3c7", len: 14 }
      : code === "car_hyper"
        ? { body: "#f43f5e", roof: "#fecdd3", len: 12 }
        : code === "car_gt"
          ? { body: "#38bdf8", roof: "#bae6fd", len: 11 }
          : { body: "#10b981", roof: "#a7f3d0", len: 9.5 };

  const l = palette.len;
  return (
    <g onClick={onClick} className="cursor-pointer transition-transform hover:-translate-y-0.5">
      {equipped && (
        <ellipse
          cx={x}
          cy={y + 1.5}
          rx={l + 3}
          ry="6"
          fill="rgba(251, 191, 36, 0.2)"
          stroke="#fbbf24"
          strokeWidth="0.6"
        />
      )}
      {/* Shadow */}
      <ellipse cx={x} cy={y + 2} rx={l} ry="4.2" fill="rgba(0,0,0,0.45)" />
      {/* Body */}
      <polygon
        points={`${x - l},${y} ${x},${y - 4.5} ${x + l},${y} ${x},${y + 4.5}`}
        fill={palette.body}
        stroke="#0f172a"
        strokeWidth="0.4"
      />
      {/* Cabin */}
      <polygon
        points={`${x - l * 0.45},${y - 1.5} ${x},${y - 4.5} ${x + l * 0.45},${y - 1.5} ${x},${y + 1}`}
        fill={palette.roof}
      />
      {/* Headlights */}
      <circle cx={x + l * 0.72} cy={y + 1.2} r="0.9" fill="#fef08a" />
      <circle cx={x + l * 0.35} cy={y + 2.8} r="0.9" fill="#fef08a" />
      {equipped && (
        <text x={x} y={y - 7} textAnchor="middle" fontSize="4.2">
          ⭐
        </text>
      )}
    </g>
  );
}

const HOUSE_SLOTS = [
  { code: "house_studio", cx: 68, cy: 52 },
  { code: "house_apt", cx: 112, cy: 40 },
  { code: "house_villa", cx: 158, cy: 54 },
  { code: "house_penthouse", cx: 114, cy: 76 },
];

const CAR_SLOTS = [
  { code: "car_compact", x: 52, y: 102 },
  { code: "car_gt", x: 86, y: 112 },
  { code: "car_hyper", x: 122, y: 114 },
  { code: "car_bespoke", x: 156, y: 102 },
];

export function TycoonTown({ assets, shopItems, onEquip, onSelectShopCategory }: TycoonTownProps) {
  const [selectedCode, setSelectedCode] = useState<string | null>(null);

  const netWorth = useMemo(
    () => assets.reduce((sum, a) => sum + a.purchased_price, 0),
    [assets],
  );
  const rank = useMemo(() => getTycoonRank(netWorth), [netWorth]);

  const assetByCode = useMemo(() => {
    const map = new Map<string, UserAssetRead>();
    for (const a of assets) {
      const existing = map.get(a.item.code);
      if (!existing || a.is_equipped) {
        map.set(a.item.code, a);
      }
    }
    return map;
  }, [assets]);

  const itemByCode = useMemo(() => {
    return new Map(shopItems.map((i) => [i.code, i]));
  }, [shopItems]);

  const selectedAsset = selectedCode ? assetByCode.get(selectedCode) : undefined;
  const selectedShopItem = selectedCode ? itemByCode.get(selectedCode) : undefined;

  return (
    <div className="rounded-2xl border border-amber-500/25 bg-gradient-to-b from-[#111928] to-[#0B0F17] p-5 shadow-xl">
      {/* Tycoon HUD Top */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-bold text-amber-400">
              <Crown className="h-3 w-3" />
              {rank.current.badge}
            </span>
            <h2 className="text-base font-extrabold text-white">
              마이 스포츠 타운 & 차고 ({rank.current.title})
            </h2>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            주택과 차량을 구매할수록 공터가 채워지며 나만의 타운이 성장합니다. 건물이나 차량을 클릭해 보세요.
          </p>
        </div>

        <div className="min-w-[210px] rounded-xl border border-slate-800 bg-[#0B0F17] px-3.5 py-2.5">
          <div className="flex items-center justify-between text-[11px]">
            <span className="text-slate-400">총 자산 가치</span>
            <span className="font-black text-amber-400 tabular-nums">{netWorth.toLocaleString()} P</span>
          </div>
          <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-amber-400 transition-all duration-500"
              style={{ width: `${rank.progress}%` }}
            />
          </div>
          <div className="mt-1 text-right text-[10px] text-slate-500 tabular-nums">
            {rank.next
              ? `다음 등급(${rank.next.title})까지 ${(rank.next.min - netWorth).toLocaleString()} P`
              : "최고 타이쿤 등급 달성!"}
          </div>
        </div>
      </div>

      {/* 2.5D Isometric SVG Diorama */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-[#070b12]">
        <svg viewBox="0 0 220 135" className="block w-full select-none">
          <defs>
            <radialGradient id="townGlow" cx="50%" cy="45%" r="60%">
              <stop offset="0%" stopColor="#1e293b" />
              <stop offset="100%" stopColor="#070b12" />
            </radialGradient>
          </defs>

          <rect x="0" y="0" width="220" height="135" fill="url(#townGlow)" />

          {/* Isometric Town Island Platform */}
          <polygon
            points="110,16 205,64 110,126 15,64"
            fill="#111d2b"
            stroke="rgba(56, 189, 248, 0.25)"
            strokeWidth="0.8"
          />
          {/* Grass / Residential Zone */}
          <polygon
            points="110,21 192,62 110,96 28,62"
            fill="#102a27"
            stroke="rgba(16, 185, 129, 0.2)"
            strokeWidth="0.5"
          />

          {/* Main Boulevard Road */}
          <polygon
            points="28,76 192,76 174,104 46,104"
            fill="#1e293b"
            stroke="rgba(148,163,184,0.2)"
            strokeWidth="0.4"
          />
          <line
            x1="40"
            y1="90"
            x2="180"
            y2="90"
            stroke="#fbbf24"
            strokeWidth="0.5"
            strokeDasharray="3 3"
            opacity="0.55"
          />

          {/* Houses */}
          {HOUSE_SLOTS.map((slot) => {
            const owned = assetByCode.get(slot.code);
            return (
              <IsometricBuilding
                key={slot.code}
                code={slot.code}
                cx={slot.cx}
                cy={slot.cy}
                owned={Boolean(owned)}
                equipped={Boolean(owned?.is_equipped)}
                onClick={() => setSelectedCode(slot.code)}
              />
            );
          })}

          {/* Vehicles */}
          {CAR_SLOTS.map((slot) => {
            const owned = assetByCode.get(slot.code);
            return (
              <IsometricCar
                key={slot.code}
                code={slot.code}
                x={slot.x}
                y={slot.y}
                owned={Boolean(owned)}
                equipped={Boolean(owned?.is_equipped)}
                onClick={() => setSelectedCode(slot.code)}
              />
            );
          })}
        </svg>

        {/* Bottom Legend */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 bg-[#0B0F17]/90 px-4 py-2.5 text-[11px]">
          <div className="flex items-center gap-4 text-slate-400">
            <span className="flex items-center gap-1">
              <Building2 className="h-3.5 w-3.5 text-emerald-400" />
              보유 주택 {assets.filter((a) => a.item.category === "house").length}채
            </span>
            <span className="flex items-center gap-1">
              <Car className="h-3.5 w-3.5 text-sky-400" />
              보유 차량 {assets.filter((a) => a.item.category === "vehicle").length}대
            </span>
          </div>

          {selectedShopItem ? (
            <div className="flex items-center gap-2.5">
              <span className="font-semibold text-white">
                {selectedShopItem.category === "house" ? "🏠" : "🚗"} {selectedShopItem.name}
              </span>
              {selectedAsset ? (
                !selectedAsset.is_equipped ? (
                  <button
                    onClick={() => onEquip(selectedAsset.id)}
                    className="rounded-lg bg-amber-400 px-2.5 py-1 text-[10px] font-bold text-slate-950 hover:bg-amber-300"
                  >
                    대표 장착하기
                  </button>
                ) : (
                  <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-bold text-amber-300">
                    대표 장착 중
                  </span>
                )
              ) : (
                <button
                  onClick={() => onSelectShopCategory(selectedShopItem.category)}
                  className="flex items-center gap-1 rounded-lg bg-emerald-500 px-2.5 py-1 text-[10px] font-bold text-slate-950 hover:bg-emerald-400"
                >
                  <Sparkles className="h-3 w-3" />
                  상점에서 보기 ({selectedShopItem.price.toLocaleString()} P)
                </button>
              )}
            </div>
          ) : (
            <span className="flex items-center gap-1 text-slate-500">
              <Home className="h-3 w-3" />
              부지나 차량을 클릭해 상세 정보를 확인하세요
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
