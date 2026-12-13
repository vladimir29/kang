import Constants from 'expo-constants';
import { Platform } from 'react-native';

import type { FestivalAccount, Lang } from './i18n';

export type Role = 'fan' | 'partner';

export type AvatarCategory =
  | 'fur'
  | 'expression'
  | 'outfit'
  | 'shoes'
  | 'hat'
  | 'glasses'
  | 'accessory';

/** Ce poartă cangurul acum. `null` la o categorie înseamnă „nimic”. */
export type AvatarConfig = {
  fur: string;
  expression: string;
  outfit: string | null;
  shoes: string | null;
  hat: string | null;
  glasses: string | null;
  accessory: string | null;
};

/** Cât știe desenul despre un lucru: culori pentru blăniță/haine sau emoji pentru accesorii. */
export type AvatarItemData = {
  color?: string;
  belly?: string;
  style?: string;
  accent?: string;
  emoji?: string;
  place?: string;
  number?: string;
};

export type AvatarItem = {
  id: string;
  category: AvatarCategory;
  name: Record<Lang, string>;
  price: number;
  data: AvatarItemData;
  owned: boolean;
  equipped: boolean;
};

export type AvatarState = {
  points: number;
  config: AvatarConfig;
  items: AvatarItem[];
};

export type User = {
  id: string;
  name: string;
  avatar: string;
  avatar_config: AvatarConfig;
  /** Rezervat pentru cangurul făcut de AI după un selfie. */
  avatar_image_url: string | null;
  role: Role;
  festival_account: FestivalAccount | null;
  lang: Lang;
  points: number;
  partner_name: string | null;
  friend_code: string | null;
};

/**
 * Adresa implicită a serverului: același calculator care servește aplicația, portul 8000.
 * În Expo Go, hostUri e de forma „192.168.1.5:8081”; pe web luăm numele din bara de adrese.
 * Se poate schimba din aplicație (ex. adresa tunelului Cloudflare).
 */
export function defaultServerUrl(): string {
  if (Platform.OS === 'web' && typeof window !== 'undefined') {
    return `http://${window.location.hostname}:8000`;
  }
  const host =
    Constants.expoConfig?.hostUri?.split(':')[0] ??
    Constants.expoGoConfig?.debuggerHost?.split(':')[0];
  return `http://${host ?? 'localhost'}:8000`;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

export async function api<T>(
  baseUrl: string,
  path: string,
  init?: { method?: string; body?: unknown; timeoutMs?: number },
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), init?.timeoutMs ?? 6000);
  try {
    const res = await fetch(`${baseUrl.replace(/\/+$/, '')}${path}`, {
      method: init?.method ?? 'GET',
      headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
      body: init?.body ? JSON.stringify(init.body) : undefined,
      signal: controller.signal,
    });
    if (!res.ok) throw new ApiError(await res.text(), res.status);
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

/** Config-ul unei misiuni „custom”, așa cum îl primește și îl trimite partenerul. */
export type PostTask = {
  hashtags: string[];
  handles: string[];
  /** Text gata de copiat în postare; conține tot ce se cere. */
  caption: Record<Lang, string> | null;
  /** Rețelele cerute; gol = oricare. */
  platforms: string[];
};

export type CustomConfig = Partial<PostTask> & {
  proof: 'qr' | 'text' | 'choice' | 'confirm' | 'post' | 'photo';
  /** Doar la dovada prin poză: ce trebuie să se vadă. */
  criteria?: Record<Lang, string>;
  question?: Record<Lang, string> | null;
  answers?: string[];
  options?: Record<Lang, string>[];
  correct?: number;
};

export type CustomTask = {
  question: Record<Lang, string> | null;
  options: Record<Lang, string>[];
  verified: boolean;
  /** Doar la misiunile de postat: ce trebuie să conțină postarea. */
  post?: PostTask;
  /** Doar la misiunile cu poză: ce trebuie să se vadă în ea. */
  photo?: { criteria: Record<Lang, string> | null };
};

export type MissionState = 'open' | 'upcoming' | 'ended' | 'full';

/** Secțiunea în care apare misiunea în listă. */
export type MissionCategory = 'story' | 'city' | 'festival' | 'partner' | 'app';

/** Ce arată tipul în plus: la oraș, câte puncte sunt aprinse; la postarea clipului, clipul și comentariul. */
export type MissionExtra =
  | { lit: number; total: number }
  | {
      /** null la misiunile demo: clipul nu există încă, doar comentariul. */
      clip_id: string | null;
      clip_url: string | null;
      comment_text: string;
      comment_author: string;
      expires_at: string | null;
    };

export type Mission = {
  id: string;
  type: string;
  category: MissionCategory;
  proof: 'qr' | 'location' | 'text' | 'choice' | 'confirm' | 'post' | 'photo' | 'custom' | 'comment' | null;
  /** Misiunea „custom”: întrebarea și variantele (răspunsul corect nu vine niciodată). */
  task?: CustomTask | null;
  extra: MissionExtra | null;
  title: Record<Lang, string>;
  description: Record<Lang, string>;
  partner_name: string | null;
  points: number;
  /** Bonusul de grup stabilit de partener; fanul nu îl poate schimba. */
  group_bonus_percent: number;
  group_bonus_points: number;
  cap: number | null;
  completions: number;
  remaining: number | null;
  starts_at: string | null;
  ends_at: string | null;
  state: MissionState;
  done: boolean;
  done_at: string | null;
};

export type GroupBonus = {
  group_id: string;
  group_name: string;
  bonus_points: number;
};

export type CompletionResult = {
  /** Doar la misiunile de postat: postarea așteaptă privirea partenerului, punctele nu au venit încă. */
  pending?: boolean;
  mission: Mission;
  points_awarded: number;
  total_points: number;
  /** Ce a păstrat serverul din dovadă; la misiunea din oraș, care punct s-a aprins și cum. */
  proof: { point?: number; demo?: boolean; had_location?: boolean; post?: { status: 'verified' | 'review'; method: 'link' | 'screenshot' | 'photo' } };
  /** Bonusurile de grup plătite acum, dacă odată cu asta s-a închis un grup. */
  group_bonus: GroupBonus[];
};

/** Starea hărții orașului, atât cât îi trebuie ecranului (punctele le desenează pagina hărții). */
export type City = {
  mission_id: string;
  title: Record<Lang, string>;
  reward: number;
  total: number;
  lit: number;
  mine: number | null;
  demo: boolean;
  /** Pragul de la care partenerul poate declanșa forma. */
  threshold: number;
  /** Punctul fanului (doar al lui, până pornește unirea); `name` e locul din București, dacă are. */
  my_point: { i: number; lat: number; lng: number; name: string | null; lit: boolean } | null;
  /** Cine se uită: fanul, partenerul care deține misiunea sau echipa. */
  view: 'fan' | 'owner' | 'team';
  is_owner: boolean;
  /** Partenerul poate prelua misiunea (nu are încă proprietar). */
  can_claim: boolean;
  owned: boolean;
  /** Pornit după ce a început unirea; altfel null. */
  reveal: { two_step?: boolean; final_at?: number | null } | null;
};

// ---------- Prieteni și grupuri ----------

export type SocialUser = {
  id: string;
  name: string;
  avatar: string;
  avatar_config: AvatarConfig;
  avatar_image_url: string | null;
  points: number;
};

export type FriendRequest = {
  id: string;
  created_at: string;
  user: SocialUser;
};

export type LeaderboardRow = SocialUser & {
  rank: number;
  is_me: boolean;
};

export type SocialOverview = {
  friend_code: string;
  friends: (SocialUser & { friendship_id: string })[];
  incoming: FriendRequest[];
  outgoing: FriendRequest[];
  leaderboard: LeaderboardRow[];
};

export type GroupMember = SocialUser & {
  done: boolean;
  done_at: string | null;
  bonus_points: number;
  bonus_paid: boolean;
  joined_at: string;
};

export type GroupMission = {
  id: string;
  title: Record<Lang, string>;
  points: number;
  proof: 'qr' | 'location' | null;
};

export type Group = {
  id: string;
  name: string;
  code: string;
  bonus_percent: number;
  bonus_points: number;
  status: 'open' | 'complete';
  owner_id: string;
  mission: GroupMission;
  members: GroupMember[];
  done_count: number;
  total_members: number;
  created_at: string;
  completed_at: string | null;
};

/** Codul de refuz trimis de server (ex. „already_done”), sau „unknown” dacă serverul nu a răspuns. */
export function errorCode(e: unknown): string {
  if (e instanceof ApiError) {
    try {
      const detail = (JSON.parse(e.message) as { detail?: unknown }).detail;
      if (typeof detail === 'string') return detail;
    } catch {
      // corpul nu era JSON
    }
  }
  return 'unknown';
}

// ---------- Fața partenerului ----------

type BothLangs = Record<Lang, string>;

/** Ciorna făcută din propoziția partenerului. Nu e salvată până la „Publică”. */
export type MissionDraft = {
  type: string;
  proof: 'qr' | 'text' | 'choice' | 'confirm' | 'post' | 'photo';
  /** Doar la tipul „custom”: cum dovedește fanul (cu răspunsul secret, pe care îl vede doar partenerul). */
  config: CustomConfig | null;
  rejected?: undefined;
  title_ro: string;
  title_en: string;
  desc_ro: string;
  desc_en: string;
  points: number;
  group_bonus_percent: number;
  cap: number;
  starts_at: string | null;
  ends_at: string | null;
  notes: BothLangs[];
  source: 'rules' | 'model';
  partner_name: string;
  price_per_visit_eur: number;
  max_cost_eur: number;
};

/** Propoziția n-a putut deveni o misiune: motivul, de arătat partenerului. */
export type DraftRejected = { rejected: BothLangs; source: 'rules' | 'model' };

/** Misiunea așa cum o vede partenerul ei. */
export type PartnerMission = Mission & {
  code: string | null;
  visits: number;
  cost_eur: number;
  max_cost_eur: number | null;
  price_per_visit_eur: number;
};

export type PartnerReport = PartnerMission & {
  points_given: number;
  unverified_visits: number;
  by_hour: { hour: string; visits: number }[];
  with_festival_account: number;
  last_visit_at: string | null;
  /** Doar la misiunile de postat. */
  posts: PostStats | null;
};

export type PostItem = {
  /** Id-ul completării (verificată) sau al postării care așteaptă. */
  id: string;
  user_name: string;
  created_at: string;
  platform: string | null;
  url: string | null;
  author: string | null;
  method: 'link' | 'screenshot' | 'photo';
  status: 'verified' | 'review';
  has_image: boolean;
  note: string | null;
  approved_by_partner: boolean;
};

export type PostStats = {
  verified: number;
  verified_by_link: number;
  verified_by_screenshot: number;
  verified_by_photo: number;
  needs_review: number;
  items: PostItem[];
};
