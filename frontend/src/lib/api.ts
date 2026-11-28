import type {
  AttributeSetRead,
  BetPick,
  BetPlaceResponse,
  BetRead,
  LeagueRead,
  MatchDetail,
  MatchRead,
  PlayerDetail,
  ReliefResponse,
  SimulationResponse,
  SportRead,
  TeamDetail,
  TeamRead,
  Token,
  TransactionList,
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
};
