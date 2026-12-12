import { C } from '@/constants/theme';

import type { Mission } from './api';
import { DICTS } from './i18n';
import type { Lang, StringKey } from './i18n';

/** Eticheta de stare a unei misiuni, cu culoarea ei. null = deschisă și nefăcută. */
export function missionBadge(m: Mission): { key: StringKey; color: string } | null {
  if (m.done) return { key: 'done', color: C.ok };
  if (m.state === 'upcoming') return { key: 'stateUpcoming', color: C.muted };
  if (m.state === 'ended') return { key: 'stateEnded', color: C.muted };
  if (m.state === 'full') return { key: 'stateFull', color: C.danger };
  return null;
}

export function formatWhen(iso: string, lang: Lang): string {
  return new Date(iso).toLocaleString(lang === 'ro' ? 'ro-RO' : 'en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export type TimeLeft = { key: 'shareDaysLeft' | 'shareExpiresToday'; days: number; text: string };

/** Cât mai e valabilă misiunea de postare: „mai ai n zile” sau „expiră azi”; null dacă a expirat. */
export function timeLeft(endsAt: string | null, lang: Lang): TimeLeft | null {
  if (!endsAt) return null;
  const ms = new Date(endsAt).getTime() - Date.now();
  if (!Number.isFinite(ms) || ms <= 0) return null;
  const days = Math.ceil(ms / 86_400_000);
  const key = days <= 1 ? 'shareExpiresToday' : 'shareDaysLeft';
  return { key, days, text: DICTS[lang][key].replace('{n}', String(days)) };
}

/** Mesajul pentru un cod de refuz al serverului; codurile necunoscute cad pe mesajul general. */
export function errorKey(code: string): StringKey {
  const known: Record<string, StringKey> = {
    already_done: 'err_already_done',
    unknown_code: 'err_unknown_code',
    wrong_code: 'err_wrong_code',
    not_started: 'err_not_started',
    ended: 'err_ended',
    cap_reached: 'err_cap_reached',
    mission_not_found: 'err_mission_not_found',
    user_not_found: 'err_user_not_found',
    type_not_available: 'err_type_not_available',
    not_partner: 'err_not_partner',
    partner_name_missing: 'err_partner_name_missing',
    bad_interval: 'err_bad_interval',
    all_lit: 'err_all_lit',
    too_far: 'err_too_far',
    location_required: 'err_location_required',
    cannot_add_self: 'err_cannot_add_self',
    already_friends: 'err_already_friends',
    already_requested: 'err_already_requested',
    request_not_found: 'err_request_not_found',
    friend_not_found: 'err_friend_not_found',
    not_friend_code: 'err_not_friend_code',
    no_qr: 'err_no_qr',
    image_scan_failed: 'err_image_scan_failed',
    already_in_group: 'err_already_in_group',
    group_full: 'err_group_full',
    group_not_found: 'err_group_not_found',
    group_closed: 'err_group_closed',
    not_group_owner: 'err_not_group_owner',
    owner_cannot_leave: 'err_owner_cannot_leave',
    not_in_group: 'err_not_in_group',
    item_not_found: 'err_item_not_found',
    item_free: 'err_item_free',
    already_owned: 'err_already_owned',
    not_enough_points: 'err_not_enough_points',
    item_not_owned: 'err_item_not_owned',
    bad_category: 'err_bad_category',
    wrong_answer: 'err_wrong_answer',
    no_more_tries: 'err_no_more_tries',
    confirm_required: 'err_wrong_answer',
    post_proof_required: 'err_post_proof_required',
    post_check_required: 'err_post_proof_required',
    post_link_not_supported: 'err_post_link_not_supported',
    post_wrong_platform: 'err_post_wrong_platform',
    post_missing_tags: 'err_post_missing_tags',
    post_tags_not_visible: 'err_post_tags_not_visible',
    post_unreadable: 'err_post_unreadable',
    post_link_required: 'err_post_link_required',
    post_not_a_post: 'err_post_not_a_post',
    post_bad_image: 'err_post_bad_image',
    post_already_used: 'err_post_already_used',
    post_not_found: 'err_post_not_found',
    post_pending: 'err_post_pending',
    photo_required: 'err_photo_required',
    photo_not_matching: 'err_photo_not_matching',
    photo_not_allowed: 'err_photo_not_allowed',
    clip_not_found: 'err_clip_not_found',
    not_your_clip: 'err_not_your_clip',
  };
  return known[code] ?? 'err_unknown';
}

const PLATFORM_NAMES: Record<string, string> = {
  instagram: 'Instagram',
  tiktok: 'TikTok',
  x: 'X',
  facebook: 'Facebook',
  threads: 'Threads',
  youtube: 'YouTube',
  bluesky: 'Bluesky',
};

/** „x” -> „X”, „tiktok” -> „TikTok”: numele rețelei așa cum îl știe lumea. */
export function platformName(id: string): string {
  return PLATFORM_NAMES[id] ?? id;
}

export function formatEur(amount: number, lang: Lang): string {
  return amount.toLocaleString(lang === 'ro' ? 'ro-RO' : 'en-GB', { style: 'currency', currency: 'EUR' });
}
