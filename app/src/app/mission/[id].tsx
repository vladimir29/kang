import Ionicons from '@expo/vector-icons/Ionicons';
import * as ImagePicker from 'expo-image-picker';
import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, Image, StyleSheet, Text, TextInput, View } from 'react-native';

import { ServerPage } from '@/components/server-page';
import { BackHeader, Body, Button, Card, Chip, Label, Pill, Row, Screen } from '@/components/ui';
import { C, R, S } from '@/constants/theme';
import { api, errorCode, type CompletionResult, type Group, type Mission } from '@/lib/api';
import type { StringKey } from '@/lib/i18n';
import { errorKey, formatWhen, missionBadge, platformName, timeLeft } from '@/lib/missions';
import { useSession } from '@/lib/session';

type Load = { mission: Mission | null; error: string | null };

export default function MissionDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { t, lang, user, serverUrl, refreshUser } = useSession();
  const router = useRouter();
  const [{ mission, error }, setLoad] = useState<Load>({ mission: null, error: null });
  const [group, setGroup] = useState<Group | null>(null);
  const [answer, setAnswer] = useState('');
  const [choice, setChoice] = useState<number | null>(null);
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState<string | null>(null);
  const [won, setWon] = useState<number | null>(null);
  const [postUrl, setPostUrl] = useState('');
  const [shot, setShot] = useState<string | null>(null);
  const [postStatus, setPostStatus] = useState<'verified' | 'review' | null>(null);
  const userId = user?.id;

  useFocusEffect(
    useCallback(() => {
      let cancelled = false;
      api<Mission>(serverUrl, `/api/missions/${id}?user_id=${userId ?? ''}`).then(
        (m) => !cancelled && setLoad({ mission: m, error: null }),
        (e) => !cancelled && setLoad({ mission: null, error: errorCode(e) }),
      );
      if (userId) {
        api<Group[]>(serverUrl, `/api/groups?user_id=${userId}`).then(
          (groups) =>
            !cancelled &&
            setGroup(groups.find((g) => g.mission.id === id && g.status === 'open') ?? null),
          () => {},
        );
      }
      return () => {
        cancelled = true;
      };
    }, [serverUrl, id, userId]),
  );

  const badge = mission ? missionBadge(mission) : null;

  /** Misiunile „text”, „choice” și „confirm”: dovada pleacă pe calea generală; serverul o verifică. */
  async function sendProof(proof: Record<string, unknown>) {
    if (!user || !mission) return;
    setSending(true);
    setSendError(null);
    try {
      const res = await api<CompletionResult>(serverUrl, `/api/missions/${mission.id}/complete`, {
        method: 'POST',
        body: { user_id: user.id, proof },
      });
      setLoad({ mission: res.mission, error: null });
      setWon(res.points_awarded);
      void refreshUser();
    } catch (e) {
      const code = errorCode(e);
      setSendError(code === 'unknown' ? 'errorServer' : errorKey(code));
    } finally {
      setSending(false);
    }
  }

  /** Alege o imagine (captură sau poză) din galerie ori, cu `camera`, o face pe loc. */
  async function pickShot(camera = false) {
    try {
      const options = { mediaTypes: ['images' as const], quality: 0.6, base64: true };
      if (camera) {
        const perm = await ImagePicker.requestCameraPermissionsAsync();
        if (!perm.granted) return setSendError('err_photo_required');
      }
      const picked = camera
        ? await ImagePicker.launchCameraAsync(options)
        : await ImagePicker.launchImageLibraryAsync(options);
      if (!picked.canceled && picked.assets[0].base64) {
        setShot(picked.assets[0].base64);
        setSendError(null);
      }
    } catch {
      setSendError('err_post_bad_image');
    }
  }

  /** Misiunea de postat: serverul citește linkul sau captura (poate dura), apoi dă punctele ca la orice misiune. */
  async function sendPost() {
    if (!user || !mission) return;
    setSending(true);
    setSendError(null);
    try {
      const res = await api<CompletionResult>(serverUrl, `/api/missions/${mission.id}/post`, {
        method: 'POST',
        body: { user_id: user.id, url: postUrl.trim() || null, image_b64: shot },
        timeoutMs: 60000,
      });
      setLoad({ mission: res.mission, error: null });
      if (!res.pending) setWon(res.points_awarded);
      setPostStatus(res.pending ? 'review' : 'verified');
      void refreshUser();
    } catch (e) {
      const code = errorCode(e);
      setSendError(code === 'unknown' ? 'errorServer' : errorKey(code));
    } finally {
      setSending(false);
    }
  }

  const post = mission?.task?.post;
  const photo = mission?.proof === 'photo';
  // Misiunea de postare: clipul aprobat și comentariul din care s-a făcut, plus cât mai e valabilă.
  const share = mission?.extra && 'clip_id' in mission.extra ? mission.extra : null;
  const shareLeft = share ? timeLeft(share.expires_at, lang) : null;

  return (
    <Screen>
      <BackHeader title={mission?.title[lang] ?? ''} label={t('back')} onBack={() => router.back()} />

      {error ? <Body style={{ color: C.danger }}>{t(error === 'unknown' ? 'errorServer' : errorKey(error))}</Body> : null}
      {!mission && !error ? <ActivityIndicator color={C.accent} /> : null}

      {mission ? (
        <>
          <Card>
            <Row style={{ justifyContent: 'space-between' }}>
              <Pill text={`+${mission.points} ${t('points')}`} />
              {badge ? <Text style={{ color: badge.color, fontWeight: '700' }}>{t(badge.key)}</Text> : null}
            </Row>
            <Body>{mission.description[lang]}</Body>
            {mission.partner_name ? (
              <Body style={{ color: C.muted, fontSize: 14 }}>
                {t('offeredBy')} {mission.partner_name}
              </Body>
            ) : null}
          </Card>

          {share ? (
            <>
              <Card>
                <Label>{t('shareYourComment')}</Label>
                {share.comment_author ? (
                  <Body style={{ color: C.muted, fontSize: 14 }}>{share.comment_author}</Body>
                ) : null}
                <Text selectable style={styles.comment}>
                  {share.comment_text}
                </Text>
              </Card>
              <Card>
                <Label>{t('shareYourClip')}</Label>
                <View style={styles.clipBox}>
                  {share.clip_id ? (
                    <ServerPage url={`${serverUrl}/clip/${share.clip_id}`} />
                  ) : (
                    // misiunile demo n-au clip: locul rămâne gol, dar prietenos
                    <View style={styles.clipEmpty}>
                      <Ionicons name="play-circle-outline" size={48} color={C.muted} />
                      <Text style={styles.clipEmptyText}>{t('shareClipSoon')}</Text>
                    </View>
                  )}
                </View>
                {shareLeft ? (
                  <Body style={{ color: C.accent2, fontWeight: '700' }}>{shareLeft.text}</Body>
                ) : null}
              </Card>
            </>
          ) : null}

          <Card>
            <Label>{t('howItWorks')}</Label>
            {mission.proof === 'qr' ? <Body>{t('proofQr')}</Body> : null}
            {mission.proof === 'location' ? <Body>{t('proofLocation')}</Body> : null}
            {mission.proof === 'text' ? <Body>{t('proofText')}</Body> : null}
            {mission.proof === 'choice' ? <Body>{t('proofChoice')}</Body> : null}
            {mission.proof === 'confirm' ? <Body>{share ? t('shareProofHint') : t('proofConfirm')}</Body> : null}
            {mission.proof === 'post' ? <Body>{t('proofPost')}</Body> : null}
            {mission.proof === 'comment' ? <Body>{t('proofComment')}</Body> : null}
            {photo ? <Body>{t('proofPhoto')}</Body> : null}
            {mission.remaining !== null ? (
              <Body style={{ color: C.muted }}>
                {mission.remaining} {t('placesLeft')}
              </Body>
            ) : null}
            {mission.starts_at ? (
              <Body style={{ color: C.muted }}>
                {t('startsAt')}: {formatWhen(mission.starts_at, lang)}
              </Body>
            ) : null}
            {mission.ends_at ? (
              <Body style={{ color: C.muted }}>
                {t('endsAt')}: {formatWhen(mission.ends_at, lang)}
              </Body>
            ) : null}
          </Card>

          {group ? (
            <Card>
              <Label>{t('groupMission')}</Label>
              <Row style={{ justifyContent: 'space-between', flexWrap: 'nowrap' }}>
                <Text style={{ color: C.text, fontWeight: '700', flex: 1 }}>{group.name}</Text>
                <Pill text={`+${group.bonus_points}`} />
              </Row>
              <Body style={{ color: C.muted, fontSize: 13 }}>
                {t('groupProgress')
                  .replace('{done}', String(group.done_count))
                  .replace('{total}', String(group.total_members))}
              </Body>
              <Button
                kind="secondary"
                title={t('groupOpen')}
                onPress={() => router.push({ pathname: '/group/[id]', params: { id: group.id } })}
              />
            </Card>
          ) : mission && !mission.done && mission.state === 'open' ? (
            <Card>
              <Label>{t('groupMission')}</Label>
              <Body style={{ color: C.muted }}>{t('groupMissionHint')}</Body>
              {mission.group_bonus_points > 0 ? (
                <Body style={{ color: C.accent, fontWeight: '700' }}>
                  {t('groupBonusPreview').replace('{n}', String(mission.group_bonus_points))}
                </Body>
              ) : null}
              <Button
                kind="secondary"
                title={t('createGroup')}
                onPress={() =>
                  router.push({ pathname: '/group-new', params: { missionId: mission.id } })
                }
              />
            </Card>
          ) : null}

          {mission.proof === 'qr' && !badge ? (
            <Button
              title={t('scanStandCode')}
              onPress={() =>
                router.push({ pathname: '/scan', params: { missionId: mission.id, title: mission.title[lang] } })
              }
            />
          ) : null}
          {mission.proof === 'location' ? <Button title={t('openMap')} onPress={() => router.push('/map')} /> : null}
          {mission.proof === 'comment' ? <Button title={t('openStory')} onPress={() => router.push('/story')} /> : null}

          {won !== null ? (
            <Body style={{ color: C.ok, fontWeight: '800', fontSize: 18 }}>
              +{won} {t('points')}
            </Body>
          ) : null}
          {postStatus ? (
            <Body style={{ color: postStatus === 'verified' ? C.ok : C.muted }}>
              {t(
                postStatus === 'verified'
                  ? photo ? 'photoVerified' : 'postVerified'
                  : photo ? 'photoInReview' : 'postInReview',
              )}
            </Body>
          ) : null}
          {photo ? (
            <Card>
              <Label>{t('photoMustShow')}</Label>
              <Body style={{ fontWeight: '700' }}>{mission.task?.photo?.criteria?.[lang]}</Body>
              {!badge && postStatus !== 'review' ? (
                <>
                  <Row>
                    <Button kind="secondary" title={t('photoTake')} onPress={() => void pickShot(true)} />
                    <Button kind="secondary" title={t('photoPick')} onPress={() => void pickShot()} />
                  </Row>
                  {shot ? (
                    <Image source={{ uri: `data:image/jpeg;base64,${shot}` }} style={styles.preview} resizeMode="cover" />
                  ) : null}
                  <Body style={{ color: C.muted, fontSize: 13 }}>{sending ? t('photoChecking') : t('photoPrivacy')}</Body>
                  {sendError ? <Body style={{ color: C.danger }}>{t(sendError as StringKey)}</Body> : null}
                  <Button title={t('photoSubmit')} loading={sending} disabled={!shot} onPress={() => void sendPost()} />
                </>
              ) : null}
            </Card>
          ) : null}
          {mission.proof === 'post' && post ? (
            <Card>
              <Label>{t('postMustContain')}</Label>
              <Row>
                {[...post.hashtags, ...post.handles].map((tag) => (
                  <Pill key={tag} text={tag} />
                ))}
              </Row>
              <Body style={{ color: C.muted, fontSize: 14 }}>
                {t('postPlatforms')}: {post.platforms.length ? post.platforms.map(platformName).join(', ') : t('postAnyPlatform')}
              </Body>
              {post.caption ? (
                <>
                  <Label>{t('postCaption')}</Label>
                  <Text selectable style={styles.caption}>
                    {post.caption[lang]}
                  </Text>
                </>
              ) : null}
              {!badge && postStatus !== 'review' ? (
                <>
                  <TextInput
                    value={postUrl}
                    onChangeText={setPostUrl}
                    placeholder={t('postLinkPlaceholder')}
                    placeholderTextColor={C.muted}
                    autoCapitalize="none"
                    autoCorrect={false}
                    keyboardType="url"
                    maxLength={500}
                    style={styles.input}
                  />
                  <Button
                    kind="secondary"
                    title={shot ? t('postShotChosen') : t('postPickShot')}
                    onPress={() => void pickShot()}
                  />
                  <Body style={{ color: C.muted, fontSize: 13 }}>{sending ? t('postChecking') : t('postHintMeta')}</Body>
                  {sendError ? <Body style={{ color: C.danger }}>{t(sendError as StringKey)}</Body> : null}
                  <Button title={t('postSubmit')} loading={sending} onPress={() => void sendPost()} />
                </>
              ) : null}
            </Card>
          ) : null}
          {share && !badge ? (
            <Card>
              {!shareLeft ? <Body style={{ color: C.muted }}>{t('shareExpired')}</Body> : null}
              {sendError ? <Body style={{ color: C.danger }}>{t(sendError as StringKey)}</Body> : null}
              <Button
                title={t('sharePosted')}
                loading={sending}
                disabled={!shareLeft}
                onPress={() => void sendProof({ confirm: true })}
              />
            </Card>
          ) : null}
          {!badge && (mission.proof === 'text' || mission.proof === 'choice' || (mission.proof === 'confirm' && !share)) ? (
            <Card>
              {mission.task?.question ? <Body style={{ fontWeight: '700' }}>{mission.task.question[lang]}</Body> : null}
              {mission.proof === 'text' ? (
                <TextInput
                  value={answer}
                  onChangeText={setAnswer}
                  placeholder={t('answerPlaceholder')}
                  placeholderTextColor={C.muted}
                  autoCapitalize="none"
                  autoCorrect={false}
                  maxLength={100}
                  style={styles.input}
                />
              ) : null}
              {mission.proof === 'choice' ? (
                <Row>
                  {(mission.task?.options ?? []).map((option, i) => (
                    <Chip key={i} label={option[lang]} selected={choice === i} onPress={() => setChoice(i)} />
                  ))}
                </Row>
              ) : null}
              {sendError ? <Body style={{ color: C.danger }}>{t(sendError as StringKey)}</Body> : null}
              <Button
                title={mission.proof === 'confirm' ? t('confirmDone') : t('submitAnswer')}
                loading={sending}
                onPress={() =>
                  void sendProof(
                    mission.proof === 'text'
                      ? { text: answer }
                      : mission.proof === 'choice'
                        ? { choice }
                        : { confirm: true },
                  )
                }
              />
            </Card>
          ) : null}
        </>
      ) : null}
    </Screen>
  );
}

const styles = StyleSheet.create({
  preview: { width: '100%', height: 220, borderRadius: R.sm, backgroundColor: C.bg },
  // clipul misiunii de postare: 9:16, fără derulare înăuntru
  clipBox: { height: 400, borderRadius: R.md, overflow: 'hidden', backgroundColor: '#000' },
  clipEmpty: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: S.sm, paddingHorizontal: S.lg },
  clipEmptyText: { color: C.muted, fontSize: 15, textAlign: 'center' },
  comment: {
    backgroundColor: C.bg,
    borderRadius: R.sm,
    color: C.text,
    fontSize: 16,
    lineHeight: 22,
    padding: S.md,
  },
  caption: {
    backgroundColor: C.bg,
    borderRadius: R.sm,
    color: C.text,
    fontSize: 16,
    lineHeight: 22,
    padding: S.md,
  },
  input: {
    backgroundColor: C.bg,
    borderColor: C.border,
    borderWidth: 1,
    borderRadius: R.sm,
    color: C.text,
    paddingHorizontal: S.md,
    paddingVertical: 12,
    fontSize: 16,
  },
});
