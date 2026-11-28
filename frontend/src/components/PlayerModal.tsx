import { useEffect, useState } from "react";
import { Loader2, Shield, User, X } from "lucide-react";
import { api } from "../lib/api";
import type { AttributeSetRead, PlayerDetail } from "../types/api";
import { RadarChart } from "./RadarChart";

interface PlayerModalProps {
  playerId: number | null;
  attributeMeta: Record<string, AttributeSetRead>;
  onClose: () => void;
}

export function PlayerModal({ playerId, attributeMeta, onClose }: PlayerModalProps) {
  const [player, setPlayer] = useState<PlayerDetail | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!playerId) {
      setPlayer(null);
      return;
    }
    setLoading(true);
    api
      .playerDetail(playerId)
      .then(setPlayer)
      .finally(() => setLoading(false));
  }, [playerId]);

  if (!playerId) return null;

  const rating = player?.current_rating;
  const metaSet = rating ? attributeMeta[rating.attribute_set] : undefined;
  const radarItems =
    rating && metaSet
      ? metaSet.attributes.map((a) => ({
          key: a.key,
          label: a.label_ko,
          value: rating.attributes[a.key] ?? 0,
        }))
      : rating
        ? Object.entries(rating.attributes).map(([k, v]) => ({ key: k, label: k, value: v }))
        : [];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-lg rounded-2xl border border-slate-800 bg-[#131A26] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>

        {loading || !player ? (
          <div className="flex h-64 items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
          </div>
        ) : (
          <>
            <div className="flex items-start justify-between gap-4 pr-8">
              <div className="flex items-center gap-3.5">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-700 bg-[#0B0F17] text-emerald-400">
                  <User className="h-6 w-6" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-lg font-bold text-white">{player.name}</h3>
                    {player.shirt_number && (
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-xs font-bold text-slate-300 tabular-nums">
                        #{player.shirt_number}
                      </span>
                    )}
                  </div>
                  <div className="mt-1 flex items-center gap-2 text-xs text-slate-400">
                    <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 font-semibold text-emerald-400">
                      {player.position} ({player.position_group})
                    </span>
                    {player.nationality && <span>{player.nationality}</span>}
                    {rating && <span>• 시즌 {rating.season}</span>}
                  </div>
                </div>
              </div>

              {rating && (
                <div className="flex flex-col items-center rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-1.5">
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-amber-300">OVR</span>
                  <span className="text-xl font-black text-amber-400 tabular-nums">{rating.overall}</span>
                </div>
              )}
            </div>

            {rating && (
              <div className="mt-5 rounded-2xl border border-slate-800/90 bg-[#0B0F17] p-4">
                <div className="mb-2 flex items-center justify-between text-xs text-slate-400">
                  <span className="flex items-center gap-1.5 font-medium text-slate-300">
                    <Shield className="h-3.5 w-3.5 text-emerald-400" />
                    {metaSet?.label_ko ?? rating.attribute_set}
                  </span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-slate-400">
                    source: {rating.source}
                  </span>
                </div>

                <RadarChart items={radarItems} size={250} accent="emerald" />

                <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-800/80 pt-3 sm:grid-cols-3">
                  {radarItems.map((item) => (
                    <div
                      key={item.key}
                      className="flex items-center justify-between rounded-lg bg-[#131A26] px-2.5 py-1.5 text-xs"
                    >
                      <span className="text-slate-400">{item.label}</span>
                      <span
                        className={`font-bold tabular-nums ${
                          item.value >= 80
                            ? "text-emerald-400"
                            : item.value >= 65
                              ? "text-amber-400"
                              : "text-slate-300"
                        }`}
                      >
                        {item.value}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
