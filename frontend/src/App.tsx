import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, AlertCircle } from "lucide-react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AdminView } from "./components/AdminView";
import { AuthModal } from "./components/AuthModal";
import { Header, WalletQuickBanner, type NavTab } from "./components/Header";
import { LifestyleView } from "./components/LifestyleView";
import { MatchCenterView } from "./components/MatchCenterView";
import { ScoutView } from "./components/ScoutView";
import { WalletView } from "./components/WalletView";

function AppShell() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTabState] = useState<NavTab>(() =>
    window.location.pathname.startsWith("/admin") ? "admin" : "matches",
  );
  const [authOpen, setAuthOpen] = useState(false);
  const [toast, setToast] = useState<{ msg: string; tone: "success" | "error" } | null>(null);

  const setActiveTab = useCallback((tab: NavTab) => {
    setActiveTabState(tab);
    const nextPath = tab === "admin" ? "/admin" : "/";
    if (window.location.pathname !== nextPath) {
      window.history.pushState(null, "", nextPath);
    }
  }, []);

  useEffect(() => {
    const onPop = () => {
      setActiveTabState(window.location.pathname.startsWith("/admin") ? "admin" : "matches");
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const showToast = useCallback((msg: string, tone: "success" | "error" = "success") => {
    setToast({ msg, tone });
    setTimeout(() => {
      setToast((prev) => (prev?.msg === msg ? null : prev));
    }, 3600);
  }, []);

  return (
    <div className="min-h-screen bg-[#0B0F17] text-slate-100">
      <Header
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onOpenAuth={() => setAuthOpen(true)}
        onToast={showToast}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {!loading && !user && <WalletQuickBanner onOpenAuth={() => setAuthOpen(true)} />}

        {activeTab === "matches" && (
          <MatchCenterView
            onNavigate={setActiveTab}
            onOpenAuth={() => setAuthOpen(true)}
            onToast={showToast}
          />
        )}
        {activeTab === "scout" && (
          <ScoutView onOpenAuth={() => setAuthOpen(true)} onToast={showToast} />
        )}
        {activeTab === "wallet" && (
          <WalletView onOpenAuth={() => setAuthOpen(true)} onToast={showToast} />
        )}
        {activeTab === "lifestyle" && (
          <LifestyleView onOpenAuth={() => setAuthOpen(true)} onToast={showToast} />
        )}
        {activeTab === "admin" && <AdminView onToast={showToast} />}
      </main>

      <AuthModal
        open={authOpen}
        onClose={() => setAuthOpen(false)}
        onSuccess={(msg) => showToast(msg, "success")}
      />

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 flex items-center gap-2.5 rounded-xl border border-slate-700 bg-[#182233] px-4 py-3 text-xs font-semibold text-white shadow-2xl">
          {toast.tone === "success" ? (
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          ) : (
            <AlertCircle className="h-4 w-4 text-rose-400" />
          )}
          <span>{toast.msg}</span>
        </div>
      )}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
