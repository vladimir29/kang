import Ionicons from '@expo/vector-icons/Ionicons';
import { StyleSheet, Text, View } from 'react-native';

import { KangarooAvatar } from '@/components/kangaroo';
import { Body, Card, Row, Screen, Title } from '@/components/ui';
import { C, R, S } from '@/constants/theme';
import { FEED_FRIENDS, FEED_POSTS } from '@/lib/feed-demo';
import { useSession } from '@/lib/session';

const FRIENDS = new Map(FEED_FRIENDS.map((friend) => [friend.id, friend]));

/** Feed demonstrativ: comentariile prietenilor și două postări anonime, cu locul clipului încă gol. */
export default function Feed() {
  const { t, lang } = useSession();

  return (
    <Screen>
      <Title>{t('tabFeed')}</Title>
      <Body style={{ color: C.muted }}>{t('feedHint')}</Body>

      {FEED_POSTS.map((post) => {
        const friend = post.friendId ? FRIENDS.get(post.friendId) : null;
        if (post.friendId && !friend) return null;
        return (
          <Card key={post.id}>
            <Row style={{ flexWrap: 'nowrap' }}>
              {friend ? (
                <KangarooAvatar config={friend.avatar} size={36} label={friend.name} />
              ) : (
                <View style={styles.anonAvatar} accessible accessibilityLabel={t('feedAnonymous')}>
                  <Ionicons name="person-outline" size={20} color={C.muted} />
                </View>
              )}
              <View style={{ flex: 1 }}>
                <Text style={styles.name}>{friend ? friend.name : t('feedAnonymous')}</Text>
                <Text style={styles.when}>{post.when[lang]}</Text>
              </View>
            </Row>
            <Text style={styles.comment}>{post.text[lang]}</Text>
            <View style={styles.clip} accessible accessibilityLabel={t('feedEmptyClip')}>
              <Ionicons name="play-circle-outline" size={34} color={C.muted} />
              <Text style={styles.clipText}>{t('feedEmptyClip')}</Text>
            </View>
          </Card>
        );
      })}
    </Screen>
  );
}

const styles = StyleSheet.create({
  name: { color: C.text, fontSize: 16, fontWeight: '800' },
  when: { color: C.muted, fontSize: 12 },
  // autor anonim: un cerc neutru, fără nume sau avatar real
  anonAvatar: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: C.cardHi,
    borderWidth: 1,
    borderColor: C.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  comment: { color: C.text, fontSize: 16, lineHeight: 23 },
  // locul clipului: deocamdată doar un chenar gol, fără video sau imagine
  clip: {
    height: 170,
    borderRadius: R.md,
    borderWidth: 1.5,
    borderStyle: 'dashed',
    borderColor: C.border,
    backgroundColor: '#000',
    alignItems: 'center',
    justifyContent: 'center',
    gap: S.xs,
  },
  clipText: { color: C.muted, fontSize: 13 },
});
