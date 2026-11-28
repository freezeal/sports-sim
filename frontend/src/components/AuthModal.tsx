import { useState, type FormEvent } from "react";
import { Loader2, Sparkles, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface AuthModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (msg: string) => void;
}

export function AuthModal({ open, onClose, onSuccess }: AuthModalProps) {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(username, password);
        onSuccess("로그인되었습니다.");
      } else {
        await register(email, username, password);
        onSuccess("가입 완료! 축하 보너스 10,000 P가 지급되었습니다.");
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "요청 처리 중 오류가 발생했습니다.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-md rounded-2xl border border-slate-800 bg-[#131A26] p-6 shadow-2xl">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-5">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-400">
            <Sparkles className="h-3 w-3" />
            무료 게임머니 10,000 P 지급
          </div>
          <h2 className="mt-2.5 text-xl font-bold text-white">
            {mode === "login" ? "SPORTS SIM 로그인" : "새 계정 만들기"}
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            {mode === "login"
              ? "아이디 또는 이메일로 로그인하세요."
              : "아이디는 영문, 숫자, 밑줄(_) 3~30자로 입력하세요."}
          </p>
        </div>

        {/* Mode Switch */}
        <div className="mb-5 grid grid-cols-2 rounded-xl border border-slate-800 bg-[#0B0F17] p-1">
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError(null);
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition ${
              mode === "login" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            로그인
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("register");
              setError(null);
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition ${
              mode === "register" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            회원가입
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === "register" && (
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">이메일</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-xl border border-slate-700/80 bg-[#0B0F17] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500"
              />
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">
              {mode === "login" ? "아이디 또는 이메일" : "아이디"}
            </label>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={mode === "login" ? "tester 또는 you@example.com" : "sports_master"}
              className="w-full rounded-xl border border-slate-700/80 bg-[#0B0F17] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">
              {mode === "login" ? "비밀번호" : "비밀번호 (8자 이상)"}
            </label>
            <input
              type="password"
              required
              minLength={mode === "register" ? 8 : undefined}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-slate-700/80 bg-[#0B0F17] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500"
            />
          </div>

          {error && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-500 py-2.5 text-sm font-bold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-60"
          >
            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
            {mode === "login" ? "로그인" : "가입하고 10,000 P 받기"}
          </button>

          {mode === "login" && (
            <button
              type="button"
              disabled={submitting}
              onClick={async () => {
                setError(null);
                setSubmitting(true);
                try {
                  await login("admin", "admin");
                  onSuccess("admin 계정으로 로그인되었습니다.");
                  onClose();
                } catch (err) {
                  setError(err instanceof Error ? err.message : "로그인 실패");
                } finally {
                  setSubmitting(false);
                }
              }}
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700 bg-[#0B0F17] py-2 text-xs font-semibold text-slate-300 transition hover:border-emerald-500/50 hover:text-white disabled:opacity-60"
            >
              테스트 계정 바로 로그인 (admin / admin)
            </button>
          )}
        </form>
      </div>
    </div>
  );
}
