import type {
  AdminBetRow,
  AdminLeagueRow,
  AdminMatchRow,
  AdminOverview,
  AdminTransactionRow,
  AdminUserRow,
  AssetCategory,
  AttributeSetRead,
  BetPick,
  BetPlaceResponse,
  BetRead,
  FogTeamDetail,
  LeagueRead,
  MatchDetail,
  MatchRead,
  MinigamePlayResponse,
  MinigameStatusResponse,
  MinigameType,
  PlayerDetail,
  ReliefResponse,
  ScoutProfileRead,
  ScoutRunResult,
  ShopItemRead,
  SimulationResponse,
  SportRead,
  StandingRow,
  TeamDetail,
  TeamRead,
  Token,
  TransactionList,
  UserAssetRead,
  UserRead,
  WalletRead,
} from "../types/api";

const TOKEN_KEY = "sports_sim_token";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (init.body && !(init.body instanceof URLSearchParams) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`/api/v1${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = `요청 실패 (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") {
        detail = data.detail;
      } else if (Array.isArray(data.detail) && data.detail[0]?.msg) {
        detail = data.detail[0].msg;
      }
    } catch {
      // ignore json parse error
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  // Auth
  register: (email: string, username: string, password: string) =>
    request<UserRead>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, username, password }),
    }),

  login: (username: string, password: string) =>
    request<Token>("/auth/login", {
      method: "POST",
      body: new URLSearchParams({ username, password }),
    }),

  me: () => request<UserRead>("/users/me"),

  // Wallet
  wallet: () => request<WalletRead>("/wallet"),

  transactions: (limit = 20, offset = 0) =>
    request<TransactionList>(`/wallet/transactions?limit=${limit}&offset=${offset}`),

  claimRelief: () =>
    request<ReliefResponse>("/wallet/relief", {
      method: "POST",
    }),

  // Sports & Scout
  sports: () => request<SportRead[]>("/sports"),
  leagues: (sport?: string) => request<LeagueRead[]>(sport ? `/leagues?sport=${sport}` : "/leagues"),
  leagueTeams: (code: string) => request<TeamRead[]>(`/leagues/${encodeURIComponent(code)}/teams`),
  leagueStandings: (code: string) =>
    request<StandingRow[]>(`/leagues/${encodeURIComponent(code)}/standings`),
  generateRound: (code: string) =>
    request<{ league_code: string; created_count: number; match_ids: number[] }>(
      `/leagues/${encodeURIComponent(code)}/rounds/generate`,
      { method: "POST" },
    ),
  teamDetail: (teamId: number) => request<TeamDetail>(`/teams/${teamId}`),
  playerDetail: (playerId: number) => request<PlayerDetail>(`/players/${playerId}`),
  attributeMeta: () => request<AttributeSetRead[]>("/meta/attributes"),

  // Matches & Simulation (P2)
  matches: (league?: string) => request<MatchRead[]>(league ? `/matches?league=${league}` : "/matches"),
  matchDetail: (matchId: number) => request<MatchDetail>(`/matches/${matchId}`),
  createMatch: (homeTeamId: number, awayTeamId: number) =>
    request<MatchDetail>("/matches", {
      method: "POST",
      body: JSON.stringify({ home_team_id: homeTeamId, away_team_id: awayTeamId }),
    }),
  tickMatch: (matchId: number, minutes = 5) =>
    request<MatchDetail>(`/matches/${matchId}/tick`, {
      method: "POST",
      body: JSON.stringify({ minutes }),
    }),
  simulateSoccer: (payload: {
    home_team_id: number;
    away_team_id: number;
    minute?: number;
    home_score?: number;
    away_score?: number;
    iterations?: number;
  }) =>
    request<SimulationResponse>("/simulations/soccer", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Bets (P3)
  placeBet: (matchId: number, pick: BetPick, stake: number) =>
    request<BetPlaceResponse>("/bets", {
      method: "POST",
      body: JSON.stringify({ match_id: matchId, pick, stake }),
    }),
  myBets: (matchId?: number) =>
    request<BetRead[]>(matchId ? `/bets?match_id=${matchId}` : "/bets"),

  // Lifestyle: Minigames & Shop (P4)
  minigameStatus: () => request<MinigameStatusResponse>("/minigames/status"),
  playMinigame: (gameType: MinigameType, choice: string) =>
    request<MinigamePlayResponse>("/minigames/play", {
      method: "POST",
      body: JSON.stringify({ game_type: gameType, choice }),
    }),
  shopItems: (category?: AssetCategory) =>
    request<ShopItemRead[]>(category ? `/shop/items?category=${category}` : "/shop/items"),
  buyItem: (itemId: number) =>
    request<{ asset: UserAssetRead; balance: number }>(`/shop/items/${itemId}/buy`, { method: "POST" }),
  myAssets: () => request<UserAssetRead[]>("/assets"),
  equipAsset: (assetId: number) =>
    request<UserAssetRead>(`/assets/${assetId}/equip`, { method: "POST" }),
  sellAsset: (assetId: number) =>
    request<{ refund: number; balance: number }>(`/assets/${assetId}/sell`, { method: "POST" }),

  // Admin (/admin)
  adminOverview: () => request<AdminOverview>("/admin/overview"),
  adminUsers: () => request<AdminUserRow[]>("/admin/users"),
  adminAdjustBalance: (userId: number, amount: number, memo = "관리자 조정") =>
    request<{ user_id: number; balance: number }>(`/admin/users/${userId}/adjust-balance`, {
      method: "POST",
      body: JSON.stringify({ amount, memo }),
    }),
  adminMatches: () => request<AdminMatchRow[]>("/admin/matches"),
  adminDeleteMatch: (matchId: number) =>
    request<{ deleted_match_id: number; refunded_bets: number }>(`/admin/matches/${matchId}`, {
      method: "DELETE",
    }),
  adminBets: () => request<AdminBetRow[]>("/admin/bets"),
  adminTransactions: () => request<AdminTransactionRow[]>("/admin/transactions"),
  adminLeagues: () => request<AdminLeagueRow[]>("/admin/leagues-summary"),
  syncLeague: (code: string) =>
    request<{ league_code: string; source: string; teams_synced: number; players_synced: number }>(
      `/leagues/${encodeURIComponent(code)}/sync`,
      { method: "POST" },
    ),

  // Scout RPG & Fog of War
  scoutProfile: () => request<ScoutProfileRead>("/scout/profile"),
  allocateScoutStat: (statKey: string, points = 1) =>
    request<ScoutProfileRead>("/scout/profile/allocate", {
      method: "POST",
      body: JSON.stringify({ stat_key: statKey, points }),
    }),
  fogTeamDetail: (teamId: number) => request<FogTeamDetail>(`/scout/teams/${teamId}`),
  toggleFollowTeam: (teamId: number) =>
    request<{ team_id: number; is_followed: boolean }>(`/scout/teams/${teamId}/follow`, {
      method: "POST",
    }),
  runScouting: (teamId: number) =>
    request<ScoutRunResult>(`/scout/teams/${teamId}/run`, { method: "POST" }),
};
