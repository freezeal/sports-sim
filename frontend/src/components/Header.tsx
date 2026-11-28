import { Coins, LogIn, LogOut, ShieldAlert, Sparkles, Trophy, UserCheck, Wallet } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export type NavTab = "matches" | "scout" | "wallet" | "lifestyle" | "admin";

interface HeaderProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  onOpenAuth: () => void;
  onToast: (msg: string, tone?: "success" | "error") => void;
}

const TABS: { id: NavTab; label: string; badge?: string }[] = [
  { id: "matches", label: "매치 센터", badge: "LIVE" },
  { id: "scout", label: "리그 & 스카우트" },
  { id: "wallet", label: "지갑 & 원장" },
  { id: "lifestyle", label: "미니게임 & 상점" },
];

export function Header({ activeTab, onTabChange, onOpenAuth, onToast }: HeaderProps) {
  const { user, wallet, logout, claimRelief } = useAuth();

  const handleQuickRelief = async () => {
    try {
      const nextBalance = await claimRelief();
      onToast(`파산 구제금 지급 완료! 현재 잔액: ${nextBalance.toLocaleString()} P`, "success");
    } catch (err) {
      onToast(err instanceof Error ? err.message : "구제금 신청에 실패했습니다.", "error");
    }
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#0B0F17]/90 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        {/* Brand */}
        <button
          onClick={() => onTabChange("matches")}
          className="flex items-center gap-2.5 text-left transition hover:opacity-90"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 to-teal-600 text-slate-950 shadow-lg shadow-emerald-500/20">
            <Trophy className="h-5 w-5 stroke-[2.2]" />
          </div>
          <div>
            <div className="flex items-center gap-1.5 text-sm font-extrabold tracking-tight text-white">
              SPORTS SIM
              <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-400">
                BETA
              </span>
            </div>
            <p className="hidden text-[11px] text-slate-400 sm:block">가상 경기 시뮬레이션 & 예측</p>
          </div>
        </button>

        {/* Nav Tabs */}
        <nav className="hidden items-center gap-1 rounded-xl border border-slate-800/80 bg-[#111723] p-1 md:flex">
          {TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => onTabChange(tab.id)}
                className={`flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
                  active
                    ? "bg-slate-800 text-white shadow-sm"
                    : "text-slate-400 hover:bg-slate-800/50 hover:text-slate-200"
                }`}
              >
                {tab.label}
                {tab.badge === "LIVE" && (
                  <span className="flex items-center gap-1 rounded-full bg-rose-500/15 px-1.5 py-0.5 text-[10px] font-bold text-rose-400">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-rose-400" />
                    LIVE
                  </span>
                )}
              </button>
            );
          })}
          {user?.is_admin && (
            <button
              onClick={() => onTabChange("admin")}
              className={`flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
                activeTab === "admin"
                  ? "bg-amber-400 text-slate-950 shadow-sm"
                  : "text-amber-300 hover:bg-slate-800/50"
              }`}
            >
              /admin
            </button>
          )}
        </nav>

        {/* Right Wallet & Auth */}
        <div className="flex items-center gap-2.5">
          {user && wallet ? (
            <>
              {wallet.balance < 100 && (
                <button
                  onClick={handleQuickRelief}
                  className="hidden items-center gap-1.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 transition hover:bg-amber-500/20 sm:flex"
                >
                  <ShieldAlert className="h-3.5 w-3.5" />
                  파산 구제 +1,000P
                </button>
              )}

              <button
                onClick={() => onTabChange("wallet")}
                className="flex items-center gap-2 rounded-xl border border-slate-700/80 bg-[#131A26] px-3 py-1.5 transition hover:border-emerald-500/40"
              >
                <Coins className="h-4 w-4 text-amber-400" />
                <span className="text-sm font-bold text-white tabular-nums">
                  {wallet.balance.toLocaleString()}
                </span>
                <span className="text-[11px] font-semibold text-amber-400">P</span>
              </button>

              <div className="hidden items-center gap-2 rounded-xl border border-slate-800 bg-[#111723] px-3 py-1.5 text-xs text-slate-300 sm:flex">
                <UserCheck className="h-3.5 w-3.5 text-emerald-400" />
                <span className="font-medium">{user.username}</span>
              </div>

              <button
                onClick={logout}
                title="로그아웃"
                className="rounded-xl border border-slate-800 bg-[#111723] p-2 text-slate-400 transition hover:border-slate-700 hover:text-white"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <button
              onClick={onOpenAuth}
              className="flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
            >
              <LogIn className="h-4 w-4" />
              로그인 / 가입 (+10,000P)
            </button>
          )}
        </div>
      </div>

      {/* Mobile Nav */}
      <div className="flex items-center gap-1 overflow-x-auto border-t border-slate-800/70 px-3 py-1.5 md:hidden">
        {TABS.map((tab) => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`shrink-0 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                active ? "bg-slate-800 text-white" : "text-slate-400"
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
    </header>
  );
}

export function WalletQuickBanner({ onOpenAuth }: { onOpenAuth: () => void }) {
  return (
    <div className="mb-6 flex flex-col items-start justify-between gap-4 rounded-2xl border border-emerald-500/25 bg-gradient-to-r from-emerald-500/10 via-[#131A26] to-amber-500/10 p-5 sm:flex-row sm:items-center">
      <div className="flex items-center gap-3.5">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-white">지금 가입하고 무료 게임머니 10,000 P를 받으세요</h2>
          <p className="mt-0.5 text-xs text-slate-400">
            현금 결제·환전 없는 순수 시뮬레이션 예측 게임입니다. 파산 시 일일 구제금도 지원됩니다.
          </p>
        </div>
      </div>
      <button
        onClick={onOpenAuth}
        className="flex shrink-0 items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 transition hover:bg-emerald-400"
      >
        <Wallet className="h-4 w-4" />
        무료 시작하기
      </button>
    </div>
  );
}
