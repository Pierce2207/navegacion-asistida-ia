import { Link, Stack } from 'expo-router';
import { StyleSheet } from 'react-native';

import { ThemedText } from '@/components/ThemedText';
import { ThemedView } from '@/components/ThemedView';

export default function NotFoundScreen() {
  return (
    <>
      <Stack.Screen options={{ title: '¡Ups!' }} />
      <ThemedView style={styles.container}>
        <ThemedText type="title">Esta pantalla no existe.</ThemedText>
        <Link
          href="/"
          style={styles.link}
          accessibilityRole="link"
          accessibilityLabel="Volver al inicio"
          accessibilityHint="Regresa a la pantalla de alertas.">
          <ThemedText type="link">Volver al inicio</ThemedText>
        </Link>
      </ThemedView>
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  link: {
    minHeight: 48,
    justifyContent: 'center',
    marginTop: 15,
    paddingVertical: 15,
  },
});
