// Vitrina de oferte a partenerilor: date statice, doar în UI.
// Nimic de aici nu ajunge la server și nicio ofertă nu scade puncte.

import type { StringKey } from './i18n';

export type OfferCategory = 'voucher' | 'discount' | 'gift' | 'other';

export type Offer = {
  id: string;
  category: OfferCategory;
  partner: string;
  title: { ro: string; en: string };
  description: { ro: string; en: string };
  points: number;
  stock: number;
  validUntil: { ro: string; en: string };
  codePrefix: string;
  emoji: string;
};

/** Filtrele din vitrină, în ordinea în care apar pe ecran. */
export const OFFER_CATEGORIES: { id: OfferCategory | 'all'; label: StringKey }[] = [
  { id: 'all', label: 'offerAll' },
  { id: 'voucher', label: 'offerVoucher' },
  { id: 'discount', label: 'offerDiscount' },
  { id: 'gift', label: 'offerGift' },
  { id: 'other', label: 'offerOther' },
];

/** Ofertele partenerilor de la festival. Prețurile sunt în puncte, dar sunt doar demonstrative. */
export const OFFERS: Offer[] = [
  {
    id: 'doza-cafea',
    category: 'voucher',
    partner: 'Doza Cafe',
    title: { ro: 'Cafea de specialitate gratis', en: 'Free specialty coffee' },
    description: {
      ro: 'Un espresso sau un flat white, la alegere, la standul din festival.',
      en: 'An espresso or a flat white, your pick, at the festival stand.',
    },
    points: 60,
    stock: 80,
    validUntil: { ro: '20 dec. 2026', en: 'Dec 20, 2026' },
    codePrefix: 'CAFE',
    emoji: '☕',
  },
  {
    id: 'doza-limonada',
    category: 'voucher',
    partner: 'Doza Cafe',
    title: { ro: 'Limonadă cu soc gratis', en: 'Free elderflower lemonade' },
    description: {
      ro: 'Limonadă de casă cu soc și mentă, servită la stand.',
      en: 'Homemade lemonade with elderflower and mint, served at the stand.',
    },
    points: 40,
    stock: 100,
    validUntil: { ro: '20 dec. 2026', en: 'Dec 20, 2026' },
    codePrefix: 'LIMO',
    emoji: '🍋',
  },
  {
    id: 'burger-lab',
    category: 'discount',
    partner: 'Burger Lab',
    title: { ro: '20% reducere la orice burger', en: '20% off any burger' },
    description: {
      ro: 'Reducerea se aplică la meniul de festival, în limita stocului zilei.',
      en: 'The discount applies to the festival menu, while the daily stock lasts.',
    },
    points: 80,
    stock: 60,
    validUntil: { ro: '21 dec. 2026', en: 'Dec 21, 2026' },
    codePrefix: 'BURG',
    emoji: '🍔',
  },
  {
    id: 'vinyl-corner',
    category: 'discount',
    partner: 'Vinyl Corner',
    title: { ro: '10% reducere la viniluri', en: '10% off vinyl records' },
    description: {
      ro: 'Pe toate discurile second-hand din cutiile de la stand.',
      en: 'On every second-hand record in the crates at the stand.',
    },
    points: 90,
    stock: 30,
    validUntil: { ro: '22 dec. 2026', en: 'Dec 22, 2026' },
    codePrefix: 'VINYL',
    emoji: '💿',
  },
  {
    id: 'studio-9-tote',
    category: 'gift',
    partner: 'Studio 9',
    title: { ro: 'Tote bag serigrafiat', en: 'Screen-printed tote bag' },
    description: {
      ro: 'Bumbac gros, cu desenul festivalului imprimat manual la stand.',
      en: 'Heavy cotton with the festival drawing, printed by hand at the stand.',
    },
    points: 180,
    stock: 25,
    validUntil: { ro: '21 dec. 2026', en: 'Dec 21, 2026' },
    codePrefix: 'BAG',
    emoji: '👜',
  },
  {
    id: 'studio-9-stickere',
    category: 'gift',
    partner: 'Studio 9',
    title: { ro: 'Sticker pack cu cangurul', en: 'Kangaroo sticker pack' },
    description: {
      ro: 'Șapte stickere rezistente la apă, printre care cangurul festivalului.',
      en: 'Seven water-resistant stickers, including the festival kangaroo.',
    },
    points: 50,
    stock: 100,
    validUntil: { ro: '22 dec. 2026', en: 'Dec 22, 2026' },
    codePrefix: 'STICK',
    emoji: '🦘',
  },
  {
    id: 'nibiru-afterparty',
    category: 'voucher',
    partner: 'NIBIRU Bar',
    title: { ro: 'Intrare la afterparty', en: 'Afterparty entry' },
    description: {
      ro: 'Intrare la afterparty-ul de închidere, cu un shot din partea casei.',
      en: 'Entry to the closing afterparty, with a shot on the house.',
    },
    points: 300,
    stock: 50,
    validUntil: { ro: '21 dec. 2026', en: 'Dec 21, 2026' },
    codePrefix: 'AFTER',
    emoji: '🎟️',
  },
  {
    id: 'gradina-serigrafie',
    category: 'other',
    partner: 'Grădina Urbană',
    title: { ro: 'Workshop de serigrafie', en: 'Screen-printing workshop' },
    description: {
      ro: 'Două ore cu echipa Studio 9: îți printezi propriul tricou.',
      en: 'Two hours with the Studio 9 team: print your own T-shirt.',
    },
    points: 220,
    stock: 12,
    validUntil: { ro: '19 dec. 2026', en: 'Dec 19, 2026' },
    codePrefix: 'SERI',
    emoji: '🎨',
  },
  {
    id: 'paper-moon',
    category: 'discount',
    partner: 'Paper Moon',
    title: { ro: '15% reducere la cărți de muzică', en: '15% off music books' },
    description: {
      ro: 'Biografii, eseuri și albume de fotografie, la librăria din colț.',
      en: 'Biographies, essays and photo books, at the corner bookshop.',
    },
    points: 70,
    stock: 40,
    validUntil: { ro: '23 dec. 2026', en: 'Dec 23, 2026' },
    codePrefix: 'BOOK',
    emoji: '📚',
  },
  {
    id: 'gradina-ceai',
    category: 'voucher',
    partner: 'Grădina Urbană',
    title: { ro: 'Ceai cald și loc la foc', en: 'Hot tea and a seat by the fire' },
    description: {
      ro: 'Un ceai de plante și un loc la focul din curte, cât vrei să stai.',
      en: 'An herbal tea and a seat by the courtyard fire, for as long as you like.',
    },
    points: 45,
    stock: 90,
    validUntil: { ro: '20 dec. 2026', en: 'Dec 20, 2026' },
    codePrefix: 'TEA',
    emoji: '🍵',
  },
];

/** Hash FNV-1a pe 32 de biți: același cod pentru aceeași ofertă, pe orice telefon. */
function hashId(id: string): number {
  let hash = 2166136261;
  for (let i = 0; i < id.length; i++) {
    hash ^= id.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

/** Codul demonstrativ al unei oferte, ex. „CAFE-3F7A-91C2”. */
export function offerCode(offer: Offer): string {
  const hash = hashId(offer.id);
  const first = (hash & 0xffff).toString(16).toUpperCase().padStart(4, '0');
  const second = ((hash >>> 16) & 0xffff).toString(16).toUpperCase().padStart(4, '0');
  return `${offer.codePrefix}-${first}-${second}`;
}
