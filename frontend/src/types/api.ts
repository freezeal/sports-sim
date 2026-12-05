export interface UserRead {
  id: number;
  email: string;
  username: string;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
}

export interface Token {
  access_token: string;
  token_type: string;
}

export interface WalletRead {
  balance: number;
  updated_at: string;
}

export type TransactionType =
  | "signup_bonus"
  | "bankruptcy_relief"
  | "bet_stake"
  | "bet_payout"
  | "bet_refund"
  | "simulation_fee"
  | "minigame_reward"
  | "shop_purchase"
  | "asset_upkeep"
  | "admin_adjust";

export interface TransactionRead {
  id: number;
  type: TransactionType;
  amount: number;
  balance_after: number;
  reference: string | null;
  memo: string | null;
  created_at: string;
}

export interface TransactionList {
  items: TransactionRead[];
  total: number;
  limit: number;
  offset: number;
}

export interface ReliefResponse {
  transaction: TransactionRead;
  balance: number;
}

export interface SportRead {
  id: number;
  code: "soccer" | "baseball" | "basketball" | string;
  name: string;
  name_ko: string;
}

export interface LeagueRead {
  id: number;
  code: string;
  name: string;
  name_ko: string;
  country: string;
  sport_code: string;
  current_season: string;
}

export interface TeamRead {
  id: number;
  league_id: number;
  name: string;
  short_name: string | null;
  city: string | null;
  is_demo: boolean;
}

export interface PlayerRatingRead {
  season: string;
  attribute_set: string;
  attributes: Record<string, number>;
  overall: number;
  source: string;
}

export interface PlayerRead {
  id: number;
  team_id: number | null;
  name: string;
  position: string;
  position_group: string;
  shirt_number: number | null;
  nationality: string | null;
  birth_date: string | null;
  current_rating: PlayerRatingRead | null;
}

export interface PlayerDetail extends PlayerRead {
  ratings: PlayerRatingRead[];
}

export interface ManagerRead {
  id: number;
  name: string;
  nationality: string | null;
  attributes: Record<string, number>;
  overall: number;
  source: string;
}

export interface TeamDetail extends TeamRead {
  league: LeagueRead;
  manager: ManagerRead | null;
  players: PlayerRead[];
}

export interface AttributeDefRead {
  key: string;
  label_ko: string;
  description: string;
}

export interface AttributeSetRead {
  key: string;
  label_ko: string;
  attributes: AttributeDefRead[];
}

export type MatchStatus = "scheduled" | "live" | "finished";

export interface MatchTeamBrief {
  id: number;
  name: string;
  short_name: string | null;
}

export interface MatchLeagueBrief {
  id: number;
  code: string;
  name_ko: string;
}

export interface MatchEventRead {
  id: number;
  minute: number;
  event_type: string;
  team_side: "home" | "away" | "neutral" | string;
  player_id: number | null;
  player_name?: string | null;
  description: string;
  created_at: string;
}

export interface OddsSnapshotRead {
  minute: number;
  home_odds: number;
  draw_odds: number;
  away_odds: number;
  home_prob: number;
  draw_prob: number;
  away_prob: number;
}

export interface MatchRead {
  id: number;
  league: MatchLeagueBrief;
  home_team: MatchTeamBrief;
  away_team: MatchTeamBrief;
  status: MatchStatus;
  minute: number;
  home_score: number;
  away_score: number;
  home_odds: number;
  draw_odds: number;
  away_odds: number;
  over_2_5_odds: number;
  under_2_5_odds: number;
  btts_yes_odds: number;
  btts_no_odds: number;
  created_at: string;
}

export interface MatchDetail extends MatchRead {
  events: MatchEventRead[];
  odds_snapshots: OddsSnapshotRead[];
}

export interface SimulationResponse {
  home_team: { team_id: number; team_name: string; attack: number; defense: number; midfield: number };
  away_team: { team_id: number; team_name: string; attack: number; defense: number; midfield: number };
  iterations: number;
  home_win_prob: number;
  draw_prob: number;
  away_win_prob: number;
  home_odds: number;
  draw_odds: number;
  away_odds: number;
  over_2_5_odds: number;
  under_2_5_odds: number;
  btts_yes_odds: number;
  btts_no_odds: number;
  expected_home_goals: number;
  expected_away_goals: number;
  home_coverage: number;
  away_coverage: number;
  uncertainty_pct: number;
  confidence_label: string;
  top_scores: { home_score: number; away_score: number; probability: number }[];
}

export interface StandingRow {
  rank: number;
  team_id: number;
  team_name: string;
  short_name: string | null;
  played: number;
  won: number;
  drawn: number;
  lost: number;
  gf: number;
  ga: number;
  gd: number;
  points: number;
}

export type BetPick = "home" | "draw" | "away" | "over_2_5" | "under_2_5" | "btts_yes" | "btts_no";
export type BetStatus = "pending" | "won" | "lost" | "refunded";

export interface BetRead {
  id: number;
  match_id: number;
  pick: BetPick;
  stake: number;
  odds: number;
  potential_payout: number;
  payout: number;
  placed_minute: number;
  status: BetStatus;
  settled_at: string | null;
  created_at: string;
  match: MatchRead;
}

export interface BetPlaceResponse {
  bet: BetRead;
  balance: number;
}

export type AssetCategory = "house" | "vehicle";
export type AssetTier = "common" | "rare" | "epic" | "legendary";
export type MinigameType = "penalty_kick" | "home_run_derby" | "free_throw";

export interface ShopItemRead {
  id: number;
  code: string;
  category: AssetCategory;
  name: string;
  tier: AssetTier;
  price: number;
  daily_upkeep: number;
  description: string;
}

export interface UserAssetRead {
  id: number;
  purchased_price: number;
  is_equipped: boolean;
  purchased_at: string;
  item: ShopItemRead;
}

export interface MinigamePlayRead {
  id: number;
  game_type: MinigameType;
  choice: string;
  outcome: "win" | "lose" | string;
  reward: number;
  detail: string;
  played_at: string;
}

export interface MinigameStatusResponse {
  remaining_today: number;
  daily_limit: number;
  recent_plays: MinigamePlayRead[];
}

export interface MinigamePlayResponse {
  play: MinigamePlayRead;
  balance: number;
  remaining_today: number;
}

export interface AdminOverview {
  users: number;
  total_balance: number;
  leagues: number;
  teams: number;
  players: number;
  managers: number;
  matches: number;
  bets: number;
  total_bet_stake: number;
  shop_items: number;
  user_assets: number;
  transactions: number;
}

export interface AdminUserRow {
  id: number;
  username: string;
  email: string;
  is_admin: boolean;
  is_active: boolean;
  balance: number;
  bet_count: number;
  asset_count: number;
  created_at: string;
}

export interface AdminMatchRow {
  id: number;
  league: string;
  home_team: string;
  away_team: string;
  status: string;
  minute: number;
  home_score: number;
  away_score: number;
  home_odds: number;
  draw_odds: number;
  away_odds: number;
  seed: number;
  created_at: string;
}

export interface AdminBetRow {
  id: number;
  username: string;
  match_id: number;
  match_label: string;
  pick: string;
  stake: number;
  odds: number;
  potential_payout: number;
  payout: number;
  status: string;
  placed_minute: number;
  created_at: string;
}

export interface AdminTransactionRow {
  id: number;
  username: string;
  type: string;
  amount: number;
  balance_after: number;
  reference: string | null;
  memo: string | null;
  created_at: string;
}

export interface AdminLeagueRow {
  id: number;
  code: string;
  name_ko: string;
  sport_code: string;
  season: string;
  teams: number;
  players: number;
}

export type ScoutStatus = "exact" | "approx" | "hidden";

export interface ScoutStatsDict {
  potential_eye: number;
  current_eye: number;
  tactical_iq: number;
  intel: number;
}

export interface ScoutProfileRead {
  level: number;
  xp: number;
  next_level_xp: number;
  stat_points: number;
  base: ScoutStatsDict;
  item_bonuses: ScoutStatsDict;
  total: ScoutStatsDict;
}

export interface FogPlayerRating {
  season: string;
  attribute_set: string;
  attributes: Record<string, number> | null;
  overall: number | null;
  scout_status: ScoutStatus;
}

export interface FogPlayerRead {
  id: number;
  name: string;
  position: string;
  position_group: string;
  shirt_number: number | null;
  nationality: string | null;
  current_rating: FogPlayerRating | null;
}

export interface FogManagerRead {
  id: number;
  name: string;
  nationality: string | null;
  scout_status: ScoutStatus;
  attributes: Record<string, number> | null;
  overall: number | null;
}

export interface FogTeamDetail {
  id: number;
  league_id: number;
  name: string;
  short_name: string | null;
  is_demo: boolean;
  is_followed: boolean;
  scout_cost: number;
  knowledge_coverage: number;
  league: LeagueRead;
  manager: FogManagerRead | null;
  players: FogPlayerRead[];
}

export interface ScoutRunResult {
  outcome: "success" | "fail";
  cost: number;
  balance: number;
  revealed_players: number;
  revealed_manager: boolean;
  xp_gained: number;
  levels_up: number;
  message: string;
}
