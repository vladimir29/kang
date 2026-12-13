import Ionicons from '@expo/vector-icons/Ionicons';
import { Tabs } from 'expo-router/js-tabs';
import type { ColorValue } from 'react-native';

import { C } from '@/constants/theme';
import { useSession } from '@/lib/session';

type IconName = React.ComponentProps<typeof Ionicons>['name'];
const icon = (name: IconName) =>
  function TabIcon({ color, size }: { color: ColorValue; size: number }) {
    return <Ionicons name={name} color={color as string} size={size} />;
  };

export default function FanTabs() {
  const { t } = useSession();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: C.accent,
        tabBarInactiveTintColor: C.muted,
        tabBarStyle: { backgroundColor: C.card, borderTopColor: C.border },
        sceneStyle: { backgroundColor: C.bg },
      }}>
      <Tabs.Screen name="missions" options={{ title: t('tabMissions'), tabBarIcon: icon('flash') }} />
      <Tabs.Screen name="feed" options={{ title: t('tabFeed'), tabBarIcon: icon('play-circle') }} />
      <Tabs.Screen name="map" options={{ title: t('tabMap'), tabBarIcon: icon('map') }} />
      <Tabs.Screen name="friends" options={{ title: t('tabFriends'), tabBarIcon: icon('people') }} />
      <Tabs.Screen name="profile" options={{ title: t('tabProfile'), tabBarIcon: icon('person-circle') }} />
    </Tabs>
  );
}
