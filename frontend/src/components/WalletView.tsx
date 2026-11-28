import { useCallback, useEffect, useState } from "react";
import { ArrowDownLeft, ArrowUpRight, Coins, History, Loader2, ShieldAlert, Wallet } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { TransactionRead, TransactionType } from "../types/api";

interface WalletViewProps {
  onOpenAuth: () => void;
  onToast: (msg: string, tone?: "success" | "error") => void;
}

const TX_LABELS: Record<TransactionType, string> = {
  signup_bonus: "가입 축하 보너스",
  bankruptcy_relief: "파산 구제금",
  bet_stake: "경기 예측 참여",
  bet_payout: "예측 적중 정산",
  bet_refund: "예측 환불",
  simulation_fee: "시뮬레이션 이용",
  minigame_reward: "미니게임 보상",
  shop_purchase: "상점 자산 구매",
  asset_upkeep: "자산 유지비",
  admin_adjust: "관리자 조정",
};

export function WalletView({ onOpenAuth, onToast }: WalletViewProps) {
  const { user, wallet, claimRelief } = useAuth();
  const [items, setItems] = useState<TransactionRead[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [claiming, setClaiming] = useState(false);

  const loadTx = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    try {
      const res = await api.transactions(30, 0);
      setItems(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void loadTx();
  }, [loadTx, wallet?.balance]);

  const handleRelief = async () => {
    setClaiming(true);
    try {
      const next = await claimRelief();
      onToast(`파산 구제금 1,000 P 지급 완료! (잔액 ${next.toLocaleString()} P)`, "success");
      await loadTx();
    } catch (err) {
      onToast(err instanceof Error ? err.message : "구제금 신청에 실패했습니다.", "error");
    } finally {
      setClaiming(false);
    }
  };

  if (!user || !wallet) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-800/80 bg-[#131A26] py-20 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-400">
          <Wallet className="h-7 w-7" />
        </div>
        <h2 className="mt-4 text-lg font-bold text-white">로그인이 필요합니다</h2>
        <p className="mt-1 text-xs text-slate-400">
          회원가입 시 무료 게임머니 10,000 P가 즉시 지급되며 모든 입출금 내역이 원장에 기록됩니다.
        </p>
        <button
          onClick={onOpenAuth}
          className="mt-5 rounded-xl bg-emerald-500 px-5 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-emerald-400"
        >
          로그인 / 회원가입
        </button>
      </div>
    );
  }

  const eligibleForRelief = wallet.balance < 100;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
        {/* Balance Card */}
        <div className="rounded-2xl border border-slate-800/80 bg-gradient-to-br from-[#162032] to-[#111723] p-6 md:col-span-7">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-400">
            <Coins className="h-4 w-4 text-amber-400" />
            보유 게임머니 ({user.username})
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-4xl font-black tracking-tight text-white tabular-nums">
              {wallet.balance.toLocaleString()}
            </span>
            <span className="text-lg font-bold text-amber-400">P</span>
          </div>
          <p className="mt-3 text-xs text-slate-400">
            현금으로 사거나 환전할 수 없는 순수 게임 포인트입니다. 모든 잔액 변경은 아래 원장에 기록됩니다.
          </p>
        </div>

        {/* Bankruptcy Relief Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#131A26] p-6 md:col-span-5">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
              <ShieldAlert className="h-4 w-4" />
              파산 구제 지원금 (하루 1회)
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-400">
              보유 잔액이 <strong className="text-white">100 P 미만</strong>일 때 하루 한 번{" "}
              <strong className="text-amber-400">1,000 P</strong>를 다시 받을 수 있습니다.
            </p>
          </div>
          <button
            onClick={handleRelief}
            disabled={!eligibleForRelief || claiming}
            className={`mt-4 flex w-full items-center justify-center gap-2 rounded-xl py-2.5 text-xs font-bold transition ${
              eligibleForRelief
                ? "bg-amber-400 text-slate-950 hover:bg-amber-300"
                : "cursor-not-allowed border border-slate-800 bg-[#0B0F17] text-slate-500"
            }`}
          >
            {claiming && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {eligibleForRelief ? "구제금 1,000 P 받기" : "현재 잔액이 100 P 이상입니다"}
          </button>
        </div>
      </div>

      {/* Ledger Table */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#131A26] p-5">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-sm font-bold text-white">
            <History className="h-4 w-4 text-emerald-400" />
            거래 원장 ({total}건)
          </h3>
        </div>

        {loading ? (
          <div className="flex h-40 items-center justify-center">
            <Loader2 className="h-5 w-5 animate-spin text-emerald-400" />
          </div>
        ) : items.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-500">거래 내역이 없습니다.</div>
        ) : (
          <div className="divide-y divide-slate-800/70">
            {items.map((tx) => {
              const isPlus = tx.amount >= 0;
              return (
                <div key={tx.id} className="flex items-center justify-between py-3 text-xs">
                  <div className="flex items-center gap-3">
                    <div
                      className={`flex h-8 w-8 items-center justify-center rounded-xl ${
                        isPlus ? "bg-emerald-500/15 text-emerald-400" : "bg-rose-500/15 text-rose-400"
                      }`}
                    >
                      {isPlus ? <ArrowDownLeft className="h-4 w-4" /> : <ArrowUpRight className="h-4 w-4" />}
                    </div>
                    <div>
                      <div className="font-semibold text-white">{TX_LABELS[tx.type] ?? tx.type}</div>
                      <div className="text-[11px] text-slate-400">
                        {tx.memo ?? tx.reference ?? "-"} •{" "}
                        {new Date(tx.created_at + "Z").toLocaleString("ko-KR")}
                      </div>
                    </div>
                  </div>
                  <div className="text-right tabular-nums">
                    <div className={`text-sm font-bold ${isPlus ? "text-emerald-400" : "text-rose-400"}`}>
                      {isPlus ? `+${tx.amount.toLocaleString()}` : tx.amount.toLocaleString()} P
                    </div>
                    <div className="text-[11px] text-slate-500">
                      잔액 {tx.balance_after.toLocaleString()} P
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
