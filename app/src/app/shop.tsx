import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, Text, View } from 'react-native';

import { KangarooAvatar } from '@/components/kangaroo';
import { ShopOffers } from '@/components/shop-offers';
import {
  BackHeader,
  Body,
  Button,
  Card,
  Chip,
  Label,
  Pill,
  Row,
  Screen,
} from '@/components/ui';
import { C, S } from '@/constants/theme';
import {
  api,
  errorCode,
  type AvatarCategory,
  type AvatarItem,
  type AvatarState,
} from '@/lib/api';
import { AVATAR_CATEGORIES } from '@/lib/avatar';
import type { StringKey } from '@/lib/i18n';
import { errorKey } from '@/lib/missions';
import { useSession } from '@/lib/session';

/** Cele două părți ale magazinului: lucruri pentru cangur și ofertele partenerilor. */
type ShopSection = 'kangaroo' | 'partners';

export default function ShopScreen() {
  const { t, lang, user, serverUrl, refreshUser } = useSession();
  const router = useRouter();
  const params = useLocalSearchParams<{ category?: string; section?: string }>();
  const [section, setSection] = useState<ShopSection>(() =>
    params.section === 'partners' ? 'partners' : 'kangaroo',
  );
  const [state, setState] = useState<AvatarState | null>(null);
  const [tab, setTab] = useState<AvatarCategory>(() =>
    AVATAR_CATEGORIES.some((category) => category.id === params.category)
      ? (params.category as AvatarCategory)
      : 'outfit',
  );
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<StringKey | null>(null);
  const userId = user?.id;
  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/profile'));

  const load = useCallback(async () => {
    if (!userId) return;
    try {
      setState(await api<AvatarState>(serverUrl, `/api/avatar/${userId}`));
      setError(null);
    } catch {
      setError('errorServer');
    }
  }, [serverUrl, userId]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  async function buy(item: AvatarItem) {
    if (!userId) return;
    setBusy(item.id);
    setError(null);
    try {
      setState(
        await api<AvatarState>(serverUrl, `/api/avatar/${userId}/buy`, {
          method: 'POST',
          body: { item_id: item.id },
        }),
      );
      void refreshUser();
    } catch (e) {
      setError(errorKey(errorCode(e)));
    } finally {
      setBusy(null);
    }
  }

  async function wear(item: AvatarItem) {
    if (!userId) return;
    setBusy(item.id);
    setError(null);
    try {
      setState(
        await api<AvatarState>(serverUrl, `/api/avatar/${userId}/equip`, {
          method: 'POST',
          body: { category: item.category, item_id: item.id },
        }),
      );
      void refreshUser();
    } catch (e) {
      setError(errorKey(errorCode(e)));
    } finally {
      setBusy(null);
    }
  }

  const items = state?.items.filter((item) => item.category === tab) ?? [];
  const points = state?.points ?? user?.points ?? 0;

  return (
    <Screen>
      <BackHeader title={t('shopTitle')} label={t('back')} onBack={goBack} />

      <Row>
        <Chip
          label={t('shopSectionKangaroo')}
          selected={section === 'kangaroo'}
          onPress={() => setSection('kangaroo')}
        />
        <Chip
          label={t('shopSectionPartners')}
          selected={section === 'partners'}
          onPress={() => setSection('partners')}
        />
      </Row>

      {section === 'partners' ? (
        <ShopOffers />
      ) : (
        <>
          <Row style={{ justifyContent: 'space-between' }}>
            <Body style={{ color: C.muted }}>{t('shopHint')}</Body>
            <Pill text={`${points} ${t('points')}`} />
          </Row>

          {error ? <Body style={{ color: C.danger }}>{t(error)}</Body> : null}
          {!state ? <ActivityIndicator color={C.accent} /> : null}

          {state ? (
            <>
              <Row>
                {AVATAR_CATEGORIES.map((category) => (
                  <Chip
                    key={category.id}
                    label={t(category.label)}
                    selected={tab === category.id}
                    onPress={() => setTab(category.id)}
                  />
                ))}
              </Row>

              <View style={{ gap: S.sm }}>
                {items.map((item) => {
                  const affordable = points >= item.price;
                  return (
                    <Card key={item.id}>
                      <Row style={{ gap: S.md }}>
                        <KangarooAvatar
                          config={{ ...state.config, [item.category]: item.id }}
                          size={64}
                        />
                        <View style={{ flex: 1, gap: 2 }}>
                          <Text style={{ color: C.text, fontSize: 16, fontWeight: '700' }}>
                            {item.name[lang]}
                          </Text>
                          <Text
                            style={{
                              color: item.owned ? C.ok : affordable ? C.accent : C.muted,
                              fontWeight: '700',
                            }}>
                            {item.price === 0
                              ? t('itemFree')
                              : item.owned
                                ? t('itemOwned')
                                : `${item.price} ${t('points')}`}
                          </Text>
                          {item.equipped ? <Label>{t('itemEquipped')}</Label> : null}
                        </View>
                        {item.owned ? (
                          <Button
                            kind={item.equipped ? 'ghost' : 'secondary'}
                            title={item.equipped ? t('itemEquipped') : t('equip')}
                            disabled={item.equipped}
                            loading={busy === item.id}
                            onPress={() => void wear(item)}
                          />
                        ) : (
                          <Button
                            title={t('buy')}
                            loading={busy === item.id}
                            onPress={() => void buy(item)}
                          />
                        )}
                      </Row>
                    </Card>
                  );
                })}
              </View>

              <Button
                kind="secondary"
                title={t('customizeAvatar')}
                onPress={() => router.push('/avatar')}
              />
            </>
          ) : null}
        </>
      )}
    </Screen>
  );
}
