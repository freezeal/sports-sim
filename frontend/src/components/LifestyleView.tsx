import { Car, Gamepad2, Home, Lock, Sparkles } from "lucide-react";

const MINIGAMES = [
  {
    title: "승부차기 챌린지",
    sport: "축구",
    reward: "+300 ~ 1,500 P",
    desc: "키퍼의 움직임을 읽고 코스를 선택해 보너스 포인트를 획득하세요.",
  },
  {
    title: "홈런 더비",
    sport: "야구",
    reward: "+500 ~ 2,000 P",
    desc: "타이밍에 맞춰 스윙하고 연속 홈런 보너스를 노리세요.",
  },
  {
    title: "클러치 자유투",
    sport: "농구",
    reward: "+200 ~ 1,200 P",
    desc: "제한 시간 안에 연속 자유투를 성공시켜 게임머니를 모으세요.",
  },
];

const SHOP_ASSETS = [
  {
    category: "차량",
    name: "GT 스포츠 쿠페",
    price: "150,000 P",
    tier: "RARE",
    icon: Car,
  },
  {
    category: "주택",
    name: "한강뷰 스카이 펜트하우스",
    price: "1,200,000 P",
    tier: "LEGENDARY",
    icon: Home,
  },
  {
    category: "차량",
    name: "하이퍼카 V12 에디션",
    price: "850,000 P",
    tier: "EPIC",
    icon: Car,
  },
  {
    category: "주택",
    name: "지중해 오션프론트 빌라",
    price: "600,000 P",
    tier: "EPIC",
    icon: Home,
  },
];

export function LifestyleView({ onToast }: { onToast: (msg: string, tone?: "success" | "error") => void }) {
  return (
    <div className="space-y-8">
      {/* Minigames */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-bold text-white">
              <Gamepad2 className="h-5 w-5 text-emerald-400" />
              게임머니 재획득 미니게임 (P4 예정)
            </h1>
            <p className="mt-0.5 text-xs text-slate-400">
              예측에서 게임머니를 잃어도 미니게임과 일일 파산 구제로 다시 일어설 수 있습니다.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {MINIGAMES.map((g) => (
            <div
              key={g.title}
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
              <button
                onClick={() => onToast("미니게임 서버 판정 로직은 P4 단계에서 구현됩니다.", "success")}
                className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-[#0B0F17] py-2 text-xs font-semibold text-slate-300 transition hover:border-emerald-500/40 hover:text-white"
              >
                <Sparkles className="h-3.5 w-3.5 text-emerald-400" />
                도전하기 (준비 중)
              </button>
            </div>
          ))}
        </div>
      </section>

      {/* Asset Shop */}
      <section className="space-y-4">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-bold text-white">
            <Home className="h-5 w-5 text-amber-400" />
            라이프스타일 자산 상점 — 주택 & 차량 (P4 예정)
          </h2>
          <p className="mt-0.5 text-xs text-slate-400">
            모은 게임머니로 나만의 주택과 차량을 구매해 프로필 쇼룸을 채워보세요.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {SHOP_ASSETS.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.name}
                className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#131A26] p-5"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
                      {item.category}
                    </span>
                    <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold text-amber-400">
                      {item.tier}
                    </span>
                  </div>
                  <div className="my-5 flex h-20 items-center justify-center rounded-xl bg-[#0B0F17] text-slate-500">
                    <Icon className="h-9 w-9 text-amber-400/80" />
                  </div>
                  <h3 className="text-sm font-bold text-white">{item.name}</h3>
                  <div className="mt-1 text-base font-black text-amber-400 tabular-nums">{item.price}</div>
                </div>
                <button
                  onClick={() => onToast("상점 및 인벤토리는 P4 단계에서 열립니다.", "success")}
                  className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-800 bg-[#0B0F17] py-2 text-xs font-semibold text-slate-400 transition hover:border-amber-500/40 hover:text-amber-300"
                >
                  <Lock className="h-3.5 w-3.5" />
                  구매하기 (준비 중)
                </button>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
