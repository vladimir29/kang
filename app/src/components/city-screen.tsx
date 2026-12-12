import Ionicons from '@expo/vector-icons/Ionicons';
import * as Location from 'expo-location';
import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';

import { CityMap } from '@/components/city-map';
import { Body, Button, Card, Row, Screen, Title } from '@/components/ui';
import { C, R } from '@/constants/theme';
import { api, errorCode, type City, type CompletionResult } from '@/lib/api';
import type { StringKey } from '@/lib/i18n';
import { errorKey } from '@/lib/missions';
import { useSession } from '@/lib/session';

const REFRESH_MS = 5000;
const LOCATION_WAIT_MS = 8000;

function after<T>(ms: number, value: T): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(value), ms));
}

/**
 * Locația, citită o singură dată. Fără permisiune sau fără semnal întoarce null:
 * serverul hotărăște dacă punctul se poate aprinde și așa (modul de probă).
 */
async function readLocationOnce(): Promise<{ lat: number; lng: number } | null> {
  try {
    const permission = await Location.requestForegroundPermissionsAsync();
    if (!permission.granted) return null;
    const position =
      (await Promise.race([
        Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced }),
        after(LOCATION_WAIT_MS, null),
      ])) ?? (await Location.getLastKnownPositionAsync());
    return position ? { lat: position.coords.latitude, lng: position.coords.longitude } : null;
  } catch {
    return null;
  }
}

/**
 * Harta orașului, pe fața fanului: fiecare om are un singur punct, pe care îl vede singur pe hartă.
 * Restul punctelor (și forma) le vede partenerul care deține misiunea; fanii le văd abia după unire.
 */
export function CityScreen() {
  const { t, lang, user, serverUrl, setPoints, refreshUser } = useSession();
  const [city, setCity] = useState<City | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ key: StringKey; error?: boolean } | null>(null);
  const [bonus, setBonus] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);
  const userId = user?.id;

  useFocusEffect(
    useCallback(() => {
      if (!userId) return;
      let cancelled = false;
      const load = () =>
        api<City>(serverUrl, `/api/city?user_id=${userId}`).then(
          (c) => {
            if (cancelled) return;
            setCity(c);
            setFailed(false);
          },
          () => !cancelled && setFailed(true),
        );
      void load();
      void refreshUser(); // punctele se pot schimba când echipa stinge harta
      const timer = setInterval(load, REFRESH_MS);
      return () => {
        cancelled = true;
        clearInterval(timer);
      };
    }, [serverUrl, userId, refreshUser]),
  );

  if (!user) return null;

  async function light() {
    if (!user || !city) return;
    setBusy(true);
    setNote(null);
    // cel mult câteva secunde de așteptat după locație, apoi mergem mai departe și fără ea
    const here = await Promise.race([readLocationOnce(), after(LOCATION_WAIT_MS + 4000, null)]);
    try {
      const res = await api<CompletionResult>(serverUrl, `/api/missions/${city.mission_id}/complete`, {
        method: 'POST',
        body: { user_id: user.id, proof: here ?? {} },
        timeoutMs: 10000,
      });
      setPoints(res.total_points);
      setBonus(res.group_bonus.reduce((sum, item) => sum + item.bonus_points, 0));
      setCity({
        ...city,
        mine: res.proof.point ?? null,
        lit: res.mission.extra && 'lit' in res.mission.extra ? res.mission.extra.lit : city.lit,
        my_point: city.my_point ? { ...city.my_point, lit: true } : city.my_point,
      });
      setRefreshKey((k) => k + 1);
      setNote({
        key: !res.proof.demo ? 'cityLitNear' : res.proof.had_location ? 'cityDemoFar' : 'cityDemoNoLocation',
      });
    } catch (e) {
      const code = errorCode(e);
      setNote({ key: code === 'unknown' ? 'errorServer' : errorKey(code), error: true });
    } finally {
      setBusy(false);
    }
  }

  // punctul fanului e aprins de altcineva doar când nu mai e niciun punct stins de primit
  const allLit = city !== null && (city.my_point === null ? city.lit >= city.total : city.my_point.lit);
  const mine = city?.my_point ?? null;
  const placeName = mine ? (mine.name ?? t('cityPointFallback').replace('{n}', String(mine.i))) : null;
  const mapUrl = `${serverUrl.replace(/\/+$/, '')}/city/map?mode=embed&lang=${lang}&user_id=${user.id}`;

  return (
    <Screen scroll={false}>
      <Row style={{ justifyContent: 'space-between', flexWrap: 'nowrap' }}>
        <View style={{ flex: 1 }}>
          <Title>{city ? city.title[lang] : t('cityTitle')}</Title>
        </View>
        <View style={{ alignItems: 'flex-end' }}>
          <Text style={{ color: C.accent, fontSize: 24, fontWeight: '900' }}>{user.points}</Text>
          <Body style={{ color: C.muted, fontSize: 12 }}>{t('points')}</Body>
        </View>
      </Row>

      <View style={{ flex: 1, borderRadius: R.md, borderWidth: 1, borderColor: C.border, overflow: 'hidden' }}>
        <CityMap url={mapUrl} refreshKey={refreshKey} />
      </View>

      <Card>
        {failed && !city ? <Body style={{ color: C.danger }}>{t('errorServer')}</Body> : null}

        {placeName ? (
          <Row style={{ flexWrap: 'nowrap' }}>
            <Ionicons name="location" size={20} color={C.accent2} />
            <Body style={{ flex: 1, fontWeight: '700' }}>
              {t('cityYourPoint')}: {placeName}
            </Body>
          </Row>
        ) : null}

        {city && city.mine !== null ? (
          <Row style={{ flexWrap: 'nowrap' }}>
            <Ionicons name="checkmark-circle" size={22} color={C.ok} />
            <Body style={{ flex: 1 }}>{t('cityMine')}</Body>
          </Row>
        ) : null}

        {city && city.mine === null && allLit ? <Body>{t('cityAllLit')}</Body> : null}

        {city && city.mine === null && !allLit ? (
          <>
            <Button
              title={busy ? t('readingLocation') : `${t('lightMyPoint')} · +${city.reward}`}
              loading={busy}
              onPress={() => void light()}
            />
            {note ? null : <Body style={{ color: C.muted, fontSize: 13 }}>{t('locationOnce')}</Body>}
          </>
        ) : null}

        {city ? (
          <Body style={{ color: C.muted, fontSize: 13 }}>
            {t('cityAllProgress').replace('{lit}', String(city.lit)).replace('{total}', String(city.total))}
          </Body>
        ) : null}

        {note ? <Body style={{ color: note.error ? C.danger : C.muted, fontSize: 14 }}>{t(note.key)}</Body> : null}
        {bonus > 0 ? (
          <Body style={{ color: C.accent, fontWeight: '700' }}>
            {t('groupBonusEarned')} +{bonus}
          </Body>
        ) : null}
      </Card>
    </Screen>
  );
}
