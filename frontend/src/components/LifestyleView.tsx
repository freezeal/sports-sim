import { useCallback, useEffect, useMemo, useState } from "react";
import { Car, Check, Gamepad2, Home, Loader2, ShoppingBag, Sparkles, Tag } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type {
  AssetCategory,
  MinigamePlayRead,
  MinigameType,
  ShopItemRead,
  UserAssetRead,
} from "../types/api";
import { TycoonTown } from "./TycoonTown";

interface LifestyleViewProps {
  onOpenAuth: () => void;
  onToast: (msg: string, tone?: "success" | "error") => void;
}

const MINIGAMES: {
  type: MinigameType;
  title: string;
  sport: string;
  reward: string;
  desc: string;
  choices: { id: string; label: string }[];
}[] = [
  {
    type: "penalty_kick",
    title: "승부차기 챌린지",
    sport: "⚽ 축구",
    reward: "성공 시 +900 P",
    desc: "골키퍼의 다이빙을 피해 슈팅 코스를 선택하세요.",
    choices: [
      { id: "left", label: "↖ 왼쪽" },
      { id: "center", label: "⬆ 중앙" },
      { id: "right", label: "↗ 오른쪽" },
    ],
  },
  {
    type: "home_run_derby",
    title: "홈런 더비",
    sport: "⚾ 야구",
    reward: "+500 ~ 1,200 P",
    desc: "안정적인 안타(65%)와 초대형 홈런(38%) 중 선택하세요.",
    choices: [
      { id: "contact", label: "컨택 스윙" },
      { id: "power", label: "풀스윙 홈런" },
    ],
  },
  {
    type: "free_throw",
    title: "클러치 자유투",
    sport: "🏀 농구",
    reward: "+450 ~ 900 P",
    desc: "높은 포물선(72%) 또는 딥쓰리 버저비터(45%)에 도전하세요.",
    choices: [
      { id: "arc", label: "높은 포물선" },
      { id: "fast", label: "딥쓰리 샷" },
    ],
  },
];

const TIER_STYLE: Record<string, string> = {
  common: "bg-slate-700/70 text-slate-300",
  rare: "bg-sky-500/15 text-sky-400",
  epic: "bg-purple-500/15 text-purple-300",
  legendary: "bg-amber-500/15 text-amber-400",
};

export function LifestyleView({ onOpenAuth, onToast }: LifestyleViewProps) {
  const { user, wallet, refreshWallet } = useAuth();
  const [items, setItems] = useState<ShopItemRead[]>([]);
  const [assets, setAssets] = useState<UserAssetRead[]>([]);
  const [remaining, setRemaining] = useState<number>(15);
  const [dailyLimit, setDailyLimit] = useState<number>(15);
  const [lastPlay, setLastPlay] = useState<MinigamePlayRead | null>(null);
  const [catFilter, setCatFilter] = useState<"all" | AssetCategory>("all");
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    const shopList = await api.shopItems();
    setItems(shopList);
    if (user) {
      const [mg, myAssets] = await Promise.all([api.minigameStatus(), api.myAssets()]);
      setRemaining(mg.remaining_today);
      setDailyLimit(mg.daily_limit);
      setAssets(myAssets);
      if (mg.recent_plays.length > 0) setLastPlay(mg.recent_plays[0]);
    } else {
      setAssets([]);
    }
  }, [user]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handlePlay = async (gameType: MinigameType, choice: string) => {
    if (!user) {
      onOpenAuth();
      return;
    }
    setBusyKey(`${gameType}:${choice}`);
    try {
      const res = await api.playMinigame(gameType, choice);
      setLastPlay(res.play);
      setRemaining(res.remaining_today);
      await refreshWallet();
      onToast(res.play.detail, res.play.outcome === "win" ? "success" : "error");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "미니게임 실행 실패", "error");
    } finally {
      setBusyKey(null);
    }
  };

  const handleBuy = async (item: ShopItemRead) => {
    if (!user) {
      onOpenAuth();
      return;
    }
    setBusyKey(`buy:${item.id}`);
    try {
      await api.buyItem(item.id);
      await Promise.all([refreshWallet(), loadAll()]);
      onToast(`${item.name} 구매 완료! 쇼룸에서 대표 자산으로 장착해 보세요.`, "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "구매 실패", "error");
    } finally {
      setBusyKey(null);
    }
  };

  const handleEquip = async (assetId: number) => {
    setBusyKey(`equip:${assetId}`);
    try {
      await api.equipAsset(assetId);
      await loadAll();
      onToast("대표 자산으로 장착했습니다.", "success");
    } finally {
      setBusyKey(null);
    }
  };

  const handleSell = async (asset: UserAssetRead) => {
    setBusyKey(`sell:${asset.id}`);
    try {
      const res = await api.sellAsset(asset.id);
      await Promise.all([refreshWallet(), loadAll()]);
      onToast(`${asset.item.name} 매각 완료 (+${res.refund.toLocaleString()} P)`, "success");
    } finally {
      setBusyKey(null);
    }
  };

  const filteredItems = useMemo(
    () => (catFilter === "all" ? items : items.filter((i) => i.category === catFilter)),
    [items, catFilter],
  );

  return (
    <div className="space-y-8">
      {/* Tycoon My Town 2.5D Diorama */}
      <TycoonTown
        assets={assets}
        shopItems={items}
        onEquip={handleEquip}
        onSelectShopCategory={(cat) => setCatFilter(cat)}
      />

      {/* Minigames Section */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-bold text-white">
              <Gamepad2 className="h-5 w-5 text-emerald-400" />
              게임머니 재획득 미니게임
            </h1>
            <p className="mt-0.5 text-xs text-slate-400">
              모든 판정은 서버에서 공정하게 처리됩니다. (무료 플레이)
            </p>
          </div>
          {user && (
            <div className="rounded-xl border border-slate-800 bg-[#131A26] px-3.5 py-2 text-xs text-slate-300 tabular-nums">
              오늘 남은 횟수: <strong className="text-emerald-400">{remaining}</strong> / {dailyLimit}
            </div>
          )}
        </div>

        {lastPlay && (
          <div
            className={`rounded-xl border px-4 py-2.5 text-xs font-semibold ${
              lastPlay.outcome === "win"
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                : "border-slate-800 bg-[#131A26] text-slate-300"
            }`}
          >
            최근 결과: {lastPlay.detail}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {MINIGAMES.map((g) => (
            <div
              key={g.type}
              className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#131A26] p-5"
            >
              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-semibold text-emerald-400">
                    {g.sport}
                  </span>
                  <span className="font-bold text-amber-400 tabular-nums">{g.reward}</span>
                </div>
                <h3 className="mt-3 text-base font-bold text-white">{g.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{g.desc}</p>
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                {g.choices.map((c) => {
                  const key = `${g.type}:${c.id}`;
                  return (
                    <button
                      key={c.id}
                      disabled={busyKey !== null || (user !== null && remaining <= 0)}
                      onClick={() => handlePlay(g.type, c.id)}
                      className="flex flex-1 items-center justify-center gap-1 rounded-xl border border-slate-700 bg-[#0B0F17] px-2.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/50 hover:text-white disabled:opacity-50"
                    >
                      {busyKey === key && <Loader2 className="h-3 w-3 animate-spin" />}
                      {c.label}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* My Showroom (User Assets) */}
      {user && (
        <section className="space-y-3">
          <h2 className="flex items-center gap-2 text-base font-bold text-white">
            <Sparkles className="h-4 w-4 text-amber-400" />
            내 보유 자산 쇼룸 ({assets.length})
          </h2>
          {assets.length === 0 ? (
            <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] py-8 text-center text-xs text-slate-500">
              아직 보유한 주택이나 차량이 없습니다. 아래 상점에서 첫 자산을 구매해 보세요!
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {assets.map((asset) => {
                const Icon = asset.item.category === "house" ? Home : Car;
                return (
                  <div
                    key={asset.id}
                    className={`rounded-2xl border p-4 ${
                      asset.is_equipped
                        ? "border-amber-400/60 bg-amber-500/10"
                        : "border-slate-800 bg-[#131A26]"
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="flex items-center gap-1.5 font-semibold text-slate-300">
                        <Icon className="h-3.5 w-3.5 text-amber-400" />
                        {asset.item.category === "house" ? "주택" : "차량"}
                      </span>
                      {asset.is_equipped && (
                        <span className="flex items-center gap-1 rounded bg-amber-400 px-1.5 py-0.5 text-[10px] font-bold text-slate-950">
                          <Check className="h-3 w-3" />
                          대표 장착
                        </span>
                      )}
                    </div>
                    <div className="mt-2 text-sm font-bold text-white">{asset.item.name}</div>
                    <div className="mt-3 flex gap-2">
                      {!asset.is_equipped && (
                        <button
                          onClick={() => handleEquip(asset.id)}
                          disabled={busyKey !== null}
                          className="flex-1 rounded-lg bg-slate-800 py-1.5 text-[11px] font-semibold text-white hover:bg-slate-700"
                        >
                          대표 장착
                        </button>
                      )}
                      <button
                        onClick={() => handleSell(asset)}
                        disabled={busyKey !== null}
                        className="flex-1 rounded-lg border border-rose-500/30 bg-rose-500/10 py-1.5 text-[11px] font-semibold text-rose-300 hover:bg-rose-500/20"
                      >
                        매각 ({Math.round(asset.purchased_price * 0.7).toLocaleString()}P)
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {/* Asset Shop */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-bold text-white">
              <ShoppingBag className="h-5 w-5 text-amber-400" />
              라이프스타일 자산 상점 — 주택 & 차량
            </h2>
            <p className="mt-0.5 text-xs text-slate-400">
              예측으로 모은 게임머니로 주택과 차량을 구매하세요. (매각 시 구매가의 70% 환급)
            </p>
          </div>

          <div className="flex gap-1.5 rounded-xl border border-slate-800 bg-[#131A26] p-1 text-xs">
            {(
              [
                { id: "all", label: "전체" },
                { id: "house", label: "🏠 주택" },
                { id: "vehicle", label: "🚗 차량" },
              ] as const
            ).map((f) => (
              <button
                key={f.id}
                onClick={() => setCatFilter(f.id)}
                className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                  catFilter === f.id ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {filteredItems.map((item) => {
            const Icon = item.category === "house" ? Home : Car;
            const canAfford = wallet ? wallet.balance >= item.price : false;
            return (
              <div
                key={item.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#131A26] p-5"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
                      {item.category === "house" ? "주택" : "차량"}
                    </span>
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                        TIER_STYLE[item.tier] ?? TIER_STYLE.common
                      }`}
                    >
                      {item.tier}
                    </span>
                  </div>
                  <div className="my-4 flex h-20 items-center justify-center rounded-xl bg-[#0B0F17]">
                    <Icon className="h-9 w-9 text-amber-400/85" />
                  </div>
                  <h3 className="text-sm font-bold text-white">{item.name}</h3>
                  <p className="mt-1 text-[11px] leading-relaxed text-slate-400">{item.description}</p>
                  <div className="mt-2.5 flex items-center gap-1 text-base font-black text-amber-400 tabular-nums">
                    <Tag className="h-3.5 w-3.5" />
                    {item.price.toLocaleString()} P
                  </div>
                </div>
                <button
                  onClick={() => handleBuy(item)}
                  disabled={busyKey !== null || (user !== null && !canAfford)}
                  className={`mt-4 flex w-full items-center justify-center gap-1.5 rounded-xl py-2 text-xs font-bold transition ${
                    !user || canAfford
                      ? "bg-amber-400 text-slate-950 hover:bg-amber-300"
                      : "cursor-not-allowed border border-slate-800 bg-[#0B0F17] text-slate-500"
                  }`}
                >
                  {busyKey === `buy:${item.id}` && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  {!user ? "로그인 후 구매" : canAfford ? "구매하기" : "잔액 부족"}
                </button>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
