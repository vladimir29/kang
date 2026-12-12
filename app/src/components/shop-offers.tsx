import { useState } from 'react';
import { Platform, StyleSheet, Text, View } from 'react-native';

import { C, R, S } from '@/constants/theme';
import {
  OFFERS,
  OFFER_CATEGORIES,
  offerCode,
  type Offer,
  type OfferCategory,
} from '@/lib/offers';
import { useSession } from '@/lib/session';

import { Body, Button, Card, Chip, Label, Pill, Row } from './ui';

type OfferFilter = OfferCategory | 'all';

/** Vitrina de oferte a partenerilor. Date statice, doar în UI: nu se cheltuie puncte. */
export function ShopOffers() {
  const { t } = useSession();
  const [filter, setFilter] = useState<OfferFilter>('all');
  const [shownCode, setShownCode] = useState<string | null>(null);

  const offers = filter === 'all' ? OFFERS : OFFERS.filter((offer) => offer.category === filter);

  return (
    <View style={{ gap: S.md }}>
      <Body style={{ color: C.muted }}>{t('shopPartnersHint')}</Body>

      <Row>
        {OFFER_CATEGORIES.map((category) => (
          <Chip
            key={category.id}
            label={t(category.label)}
            selected={filter === category.id}
            onPress={() => setFilter(category.id)}
          />
        ))}
      </Row>

      <View style={{ gap: S.sm }}>
        {offers.map((offer) => (
          <OfferCard
            key={offer.id}
            offer={offer}
            showCode={shownCode === offer.id}
            onShowCode={() => setShownCode(offer.id)}
          />
        ))}
      </View>
    </View>
  );
}

function OfferCard({
  offer,
  showCode,
  onShowCode,
}: {
  offer: Offer;
  showCode: boolean;
  onShowCode: () => void;
}) {
  const { t, lang } = useSession();

  return (
    <Card>
      <Row style={{ gap: S.md, flexWrap: 'nowrap' }}>
        <View style={styles.emojiCircle}>
          <Text style={styles.emoji}>{offer.emoji}</Text>
        </View>
        <View style={{ flex: 1, gap: 2 }}>
          <Label>{offer.partner}</Label>
          <Text style={{ color: C.text, fontSize: 16, fontWeight: '700' }}>
            {offer.title[lang]}
          </Text>
          <Body style={{ color: C.muted, fontSize: 14 }}>{offer.description[lang]}</Body>
        </View>
      </Row>

      <Row style={{ justifyContent: 'space-between' }}>
        <Pill text={`${offer.points} ${t('points')}`} />
        <Body style={{ color: C.muted, fontSize: 13 }}>
          {t('offerStock').replace('{n}', String(offer.stock))}
        </Body>
      </Row>

      <Body style={{ color: C.muted, fontSize: 13 }}>
        {t('offerValidUntil').replace('{date}', offer.validUntil[lang])}
      </Body>

      {showCode ? (
        <View style={styles.codeBox}>
          <Label>{t('offerCodeLabel')}</Label>
          <Text selectable style={styles.code}>
            {offerCode(offer)}
          </Text>
          <Body style={{ color: C.muted, fontSize: 13 }}>{t('offerCodeHint')}</Body>
        </View>
      ) : (
        <Button title={t('offerGetCode')} onPress={onShowCode} />
      )}
    </Card>
  );
}

const styles = StyleSheet.create({
  emojiCircle: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: C.cardHi,
    borderWidth: 1,
    borderColor: C.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emoji: { fontSize: 24 },
  codeBox: {
    backgroundColor: C.bg,
    borderColor: C.accent,
    borderWidth: 1,
    borderRadius: R.sm,
    padding: S.md,
    gap: S.xs,
  },
  code: {
    color: C.accent,
    fontSize: 20,
    fontWeight: '800',
    letterSpacing: 2,
    fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace',
  },
});
