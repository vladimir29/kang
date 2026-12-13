import type { AvatarConfig } from './api';
import type { Lang } from './i18n';

/**
 * Feed-ul demonstrativ: aceiași trei prieteni și aceleași postări pentru orice profil.
 * Pe lângă cele șapte postări ale prietenilor sunt două postări anonime, fără nicio
 * legătură către un prieten. Nu vine nimic de la server și nu se încarcă niciun clip —
 * doar comentariile și locul gol unde va apărea clipul.
 */

export type FeedFriend = {
  id: string;
  name: string;
  /** Cangurul desenat local, ca la profil. */
  avatar: AvatarConfig;
};

export type FeedPost = {
  id: string;
  /** Prietenul care a scris; `null` înseamnă postare anonimă. */
  friendId: string | null;
  /** Comentariul, în ambele limbi. */
  text: Record<Lang, string>;
  /** Cât de veche e postarea, ca text scurt. */
  when: Record<Lang, string>;
};

export const FEED_FRIENDS: FeedFriend[] = [
  {
    id: 'ana',
    name: 'Ana',
    avatar: {
      fur: 'berry',
      expression: 'laugh',
      outfit: 'tee',
      shoes: 'sneak_white',
      hat: 'flowers',
      glasses: null,
      accessory: null,
    },
  },
  {
    id: 'mihai',
    name: 'Mihai',
    avatar: {
      fur: 'night',
      expression: 'cool',
      outfit: 'hoodie',
      shoes: 'sneak_neon',
      hat: 'cap',
      glasses: 'sunglasses',
      accessory: null,
    },
  },
  {
    id: 'daria',
    name: 'Daria',
    avatar: {
      fur: 'mint',
      expression: 'wink',
      outfit: 'overalls',
      shoes: 'sneak_violet',
      hat: null,
      glasses: 'nerd',
      accessory: 'scarf',
    },
  },
];

export const FEED_POSTS: FeedPost[] = [
  {
    id: 'ana-1',
    friendId: 'ana',
    text: {
      ro: 'Am ascultat „Circles” de trei ori pe drum spre festival. Parcă piesa știe exact încotro merg.',
      en: 'I listened to “Circles” three times on the way to the festival. It’s like the song knows exactly where I’m going.',
    },
    when: { ro: 'acum 2 h', en: '2 h ago' },
  },
  {
    id: 'mihai-1',
    friendId: 'mihai',
    text: {
      ro: 'Am stat douăzeci de minute la coadă la standul de vinyluri, dar am plecat cu un disc și cu o poveste bună.',
      en: 'I queued twenty minutes at the vinyl stand, but left with a record and a good story.',
    },
    when: { ro: 'acum 4 h', en: '4 h ago' },
  },
  {
    id: 'anon-1',
    friendId: null,
    text: {
      ro: 'Sunt la festival, în mijlocul mulțimii, și totuși mă simt singur. „Circles” e singura care pare să știe asta fără să-i spun nimic.',
      en: 'I’m at the festival, in the middle of the crowd, and still I feel alone. “Circles” is the only one that seems to know it without me saying a word.',
    },
    when: { ro: 'acum 3 h', en: '3 h ago' },
  },
  {
    id: 'daria-1',
    friendId: 'daria',
    text: {
      ro: 'Refrenul din „Circles” mi-a rămas în cap de dimineață. Nu mă plâng, dau vina pe Josh Woodward.',
      en: 'The chorus of “Circles” has been stuck in my head since morning. Not complaining, I blame Josh Woodward.',
    },
    when: { ro: 'ieri', en: 'yesterday' },
  },
  {
    id: 'ana-2',
    friendId: 'ana',
    text: {
      ro: 'Cea mai bună limonadă e la standul de lângă scena mare. Am zis. Nu mai zic nimic.',
      en: 'The best lemonade is at the stand next to the main stage. That’s all I’m saying.',
    },
    when: { ro: 'acum 30 min', en: '30 min ago' },
  },
  {
    id: 'mihai-2',
    friendId: 'mihai',
    text: {
      ro: 'Cine mai merge azi pe la harta orașului? Vreau să prind toate punctele aprinse până la apus.',
      en: 'Anyone else heading to the city map today? I want to see all the points lit before sunset.',
    },
    when: { ro: 'acum 1 h', en: '1 h ago' },
  },
  {
    id: 'daria-2',
    friendId: 'daria',
    text: {
      ro: 'Am scanat codul, am primit punctele și am plecat să aprind încă un punct pe hartă. Seria continuă.',
      en: 'Scanned the code, got the points, and went off to light another point on the map. The streak continues.',
    },
    when: { ro: 'azi dimineață', en: 'this morning' },
  },
  {
    id: 'anon-2',
    friendId: null,
    text: {
      ro: 'Toți mă întreabă dacă mă distrez. Zâmbesc și zic da. Nimeni nu întreabă ce e sub zâmbet. Doar muzica mai are răbdare cu mine.',
      en: 'Everyone asks if I’m having fun. I smile and say yes. Nobody asks what’s under the smile. Only the music still has patience with me.',
    },
    when: { ro: 'acum 45 min', en: '45 min ago' },
  },
  {
    id: 'ana-3',
    friendId: 'ana',
    text: {
      ro: 'Aseară orașul părea desenat cu lumină. Fiecare punct aprins avea ceva de spus.',
      en: 'Last night the city looked drawn with light. Every lit point had something to say.',
    },
    when: { ro: 'acum 5 h', en: '5 h ago' },
  },
];
