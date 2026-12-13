import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';

import { C, S } from '@/constants/theme';
import { FESTIVAL_ACCOUNTS } from '@/lib/i18n';
import { useSession } from '@/lib/session';

import { KangarooAvatar } from './kangaroo';
import { ServerCard } from './server-card';
import { Body, Button, Card, Chip, Label, Row } from './ui';

/** Profil, limbă, comutare fan/partener, server. Folosit pe ambele fețe. */
export function ProfilePanel() {
  const { t, user, lang, setLang, setRole, logout } = useSession();
  const router = useRouter();
  if (!user) return null;
  const account = FESTIVAL_ACCOUNTS.find((a) => a.id === user.festival_account);

  return (
    <View style={{ gap: S.md }}>
      <Card>
        <Row>
          <KangarooAvatar
            config={user.avatar_config}
            imageUrl={user.avatar_image_url}
            size={64}
            label={user.name}
          />
          <View style={{ flex: 1 }}>
            <Text style={{ color: C.text, fontSize: 22, fontWeight: '800' }}>{user.name}</Text>
            <Body style={{ color: C.muted }}>
              {account ? `${account.label} (${t('simulated')})` : t('noAccount')}
            </Body>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={{ color: C.accent, fontSize: 24, fontWeight: '800' }}>{user.points}</Text>
            <Body style={{ color: C.muted, fontSize: 13 }}>{t('points')}</Body>
          </View>
        </Row>
      </Card>

      <Button kind="secondary" title={t('customizeAvatar')} onPress={() => router.push('/avatar')} />

      <Card>
        <Label>{t('language')}</Label>
        <Row>
          <Chip label="Română" selected={lang === 'ro'} onPress={() => setLang('ro')} />
          <Chip label="English" selected={lang === 'en'} onPress={() => setLang('en')} />
        </Row>
      </Card>

      <Card>
        <Label>{t('mode')}</Label>
        <Row>
          <Chip label={t('fan')} selected={user.role === 'fan'} onPress={() => void setRole('fan')} />
          <Chip label={t('partner')} selected={user.role === 'partner'} onPress={() => void setRole('partner')} />
        </Row>
      </Card>

      <ServerCard />

      <Button kind="ghost" title={t('logout')} onPress={logout} />
    </View>
  );
}
