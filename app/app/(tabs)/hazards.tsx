import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { WebView } from 'react-native-webview';
import * as Location from 'expo-location';

import { ScreenHeader } from '@/components/ScreenHeader';
import { HaloColors } from '@/constants/Colors';

const HAZARDS_URL = 'https://navegacion-asistida-ia.vercel.app/api/hazards';
const SEARCH_RADIUS_METERS = 1000;
const DEFAULT_COORDS = {
  latitude: -12.0464,
  longitude: -77.0428,
};

type Hazard = {
  id: string;
  lat: number;
  lon: number;
  category: string;
  verified_count: number;
  distance_m: number;
};

type MapHazardPayload = {
  id: string;
  lat: number;
  lon: number;
  label: string;
  distanceText: string;
  verifiedCount: number;
};

const CATEGORY_LABELS: Record<string, string> = {
  cyclist: 'Ciclista',
  stairs: 'Escaleras',
  head_level_obstacle: 'Obstáculo a la altura de la cabeza',
  crosswalk: 'Cruce peatonal',
  construction: 'Obras',
  pothole: 'Hueco',
  step: 'Desnivel',
  pole: 'Poste',
  otro: 'Otro peligro',
};

function categoryLabel(category: string) {
  return CATEGORY_LABELS[category] ?? 'Peligro';
}

function formatDistance(distance: number) {
  if (!Number.isFinite(distance) || distance < 0) {
    return 'Distancia desconocida';
  }
  if (distance < 1000) {
    return `${Math.round(distance)} m`;
  }
  return `${new Intl.NumberFormat('es-PE', { maximumFractionDigits: 1 }).format(distance / 1000)} km`;
}

function isValidCoordinate(lat: unknown, lon: unknown): lat is number {
  return (
    typeof lat === 'number' &&
    typeof lon === 'number' &&
    Number.isFinite(lat) &&
    Number.isFinite(lon) &&
    lat >= -90 &&
    lat <= 90 &&
    lon >= -180 &&
    lon <= 180
  );
}

function buildLeafletHtml(userColor: string, hazardColor: string) {
  return `<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <link
    rel="stylesheet"
    href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
    integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="
    crossorigin=""
  />
  <style>
    html, body, #map {
      height: 100%;
      width: 100%;
      margin: 0;
      padding: 0;
      background: #e5e7eb;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    .leaflet-bottom {
      bottom: 96px !important;
    }
    .leaflet-control-attribution {
      font-size: 11px;
      background: rgba(255, 255, 255, 0.9) !important;
      padding: 2px 6px !important;
      border-radius: 4px 0 0 0;
    }
    .user-dot {
      width: 16px;
      height: 16px;
      border-radius: 50%;
      background: ${userColor};
      border: 3px solid #ffffff;
      box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.25);
    }
    .hazard-pin {
      width: 24px;
      height: 24px;
      border-radius: 50% 50% 50% 0;
      background: ${hazardColor};
      transform: rotate(-45deg);
      border: 2px solid #ffffff;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .hazard-pin::after {
      content: "";
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #ffffff;
    }
    .popup-title {
      font-weight: 700;
      font-size: 14px;
      margin-bottom: 4px;
      color: #111827;
    }
    .popup-meta {
      font-size: 13px;
      color: #374151;
      line-height: 1.35;
    }
  </style>
</head>
<body>
  <div id="map" role="region" aria-label="Mapa de OpenStreetMap con peligros cercanos"></div>
  <script
    src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
    integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="
    crossorigin=""
  ></script>
  <script>
    var map = L.map('map', {
      zoomControl: true,
      attributionControl: true
    }).setView([${DEFAULT_COORDS.latitude}, ${DEFAULT_COORDS.longitude}], 15);

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    var userMarker = null;
    var userCircle = null;
    var hazardsLayer = L.layerGroup().addTo(map);

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    }

    var userIcon = L.divIcon({
      className: '',
      html: '<div class="user-dot"></div>',
      iconSize: [22, 22],
      iconAnchor: [11, 11]
    });

    var hazardIcon = L.divIcon({
      className: '',
      html: '<div class="hazard-pin"></div>',
      iconSize: [24, 24],
      iconAnchor: [12, 24],
      popupAnchor: [0, -24]
    });

    window.updateMapData = function(payload) {
      if (!payload || typeof L === 'undefined') return;

      if (payload.user && typeof payload.user.lat === 'number' && typeof payload.user.lon === 'number') {
        var latLng = [payload.user.lat, payload.user.lon];
        map.setView(latLng, 16);

        if (!userMarker) {
          userMarker = L.marker(latLng, { icon: userIcon, title: 'Tu ubicación actual' })
            .addTo(map)
            .bindPopup('<div class="popup-title">Tu ubicación actual</div>');
        } else {
          userMarker.setLatLng(latLng);
        }

        if (!userCircle) {
          userCircle = L.circle(latLng, {
            radius: ${SEARCH_RADIUS_METERS},
            color: '${userColor}',
            weight: 1,
            fillColor: '${userColor}',
            fillOpacity: 0.06
          }).addTo(map);
        } else {
          userCircle.setLatLng(latLng);
        }
      }

      hazardsLayer.clearLayers();
      var items = Array.isArray(payload.hazards) ? payload.hazards : [];
      items.forEach(function(item) {
        if (typeof item.lat !== 'number' || typeof item.lon !== 'number') return;
        var reportesText = item.verifiedCount === 1
          ? '1 reporte verificado.'
          : item.verifiedCount + ' reportes verificados.';
        var popupHtml =
          '<div class="popup-title">' + escapeHtml(item.label) + '</div>' +
          '<div class="popup-meta">A ' + escapeHtml(item.distanceText) + '.<br/>' + escapeHtml(reportesText) + '</div>';

        L.marker([item.lat, item.lon], {
          icon: hazardIcon,
          title: item.label,
          alt: item.label + ', a ' + item.distanceText
        })
          .bindPopup(popupHtml)
          .addTo(hazardsLayer);
      });
    };
  </script>
</body>
</html>`;
}

export default function HazardsScreen() {
  const webViewRef = useRef<WebView>(null);
  const [webViewReady, setWebViewReady] = useState(false);
  const [location, setLocation] = useState<Location.LocationObjectCoords | null>(null);
  const [hazards, setHazards] = useState<Hazard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const mapHtml = useMemo(
    () => buildLeafletHtml(HaloColors.blue, HaloColors.red),
    []
  );

  const syncMapWithState = useCallback(() => {
    if (!webViewReady || !webViewRef.current) return;

    const validHazards: MapHazardPayload[] = hazards
      .filter((hazard) => isValidCoordinate(hazard.lat, hazard.lon))
      .map((hazard) => ({
        id: String(hazard.id),
        lat: hazard.lat,
        lon: hazard.lon,
        label: categoryLabel(hazard.category),
        distanceText: formatDistance(hazard.distance_m),
        verifiedCount: Number(hazard.verified_count ?? 0),
      }));

    const payload = {
      user:
        location && isValidCoordinate(location.latitude, location.longitude)
          ? { lat: location.latitude, lon: location.longitude }
          : null,
      hazards: validHazards,
    };

    const script = `window.updateMapData && window.updateMapData(${JSON.stringify(payload)}); true;`;
    webViewRef.current.injectJavaScript(script);
  }, [hazards, location, webViewReady]);

  useEffect(() => {
    syncMapWithState();
  }, [syncMapWithState]);

  const loadNearbyHazards = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const permission = await Location.requestForegroundPermissionsAsync();
      if (permission.status !== 'granted') {
        setError('Activa el permiso de ubicación para ver los peligros cercanos.');
        return;
      }

      const position = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Balanced,
      });
      setLocation(position.coords);

      const url = new URL(HAZARDS_URL);
      url.searchParams.set('lat', String(position.coords.latitude));
      url.searchParams.set('lon', String(position.coords.longitude));
      url.searchParams.set('radius', String(SEARCH_RADIUS_METERS));

      const response = await fetch(url.toString());
      if (!response.ok) {
        throw new Error('No se pudieron consultar los peligros cercanos. Inténtalo de nuevo.');
      }

      const data: unknown = await response.json();
      if (!Array.isArray(data)) {
        throw new Error('La respuesta de peligros no tiene un formato válido.');
      }

      const sanitized = (data as Hazard[]).filter((item) =>
        isValidCoordinate(item?.lat, item?.lon)
      );
      setHazards(sanitized);
    } catch {
      setError('No se pudo obtener la ubicación o consultar los peligros cercanos. Inténtalo de nuevo.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadNearbyHazards();
  }, [loadNearbyHazards]);

  return (
    <View style={styles.container}>
      <ScreenHeader
        title="Peligros cercanos"
        subtitle={`Peligros verificados en un radio de ${SEARCH_RADIUS_METERS} m`}
      />
      <View style={styles.mapContainer}>
        <WebView
          ref={webViewRef}
          source={{ html: mapHtml }}
          style={styles.map}
          originWhitelist={['*']}
          javaScriptEnabled
          domStorageEnabled
          mixedContentMode="compatibility"
          overScrollMode="never"
          onLoadEnd={() => setWebViewReady(true)}
          accessibilityLabel="Mapa de OpenStreetMap con tu ubicación y peligros cercanos"
          accessibilityHint="Explora el mapa o toca los marcadores para consultar la ubicación de los peligros verificados."
        />
        <View style={styles.mapStatus} accessibilityRole="text">
          {loading ? (
            <View style={styles.statusContent}>
              <ActivityIndicator color={HaloColors.blue} />
              <Text style={styles.statusText}>Buscando peligros cercanos…</Text>
            </View>
          ) : error ? (
            <View style={styles.errorContent} accessibilityRole="alert">
              <Text style={styles.errorText}>{error}</Text>
              <Pressable
                style={styles.retryButton}
                onPress={() => void loadNearbyHazards()}
                accessibilityRole="button"
                accessibilityLabel="Volver a buscar peligros"
                accessibilityHint="Solicita la ubicación y actualiza los peligros cercanos.">
                <Text style={styles.retryText}>Reintentar</Text>
              </Pressable>
            </View>
          ) : (
            <View style={styles.statusContent}>
              <Text style={styles.statusText}>
                {hazards.length === 0
                  ? 'No hay peligros verificados cerca de ti.'
                  : `${hazards.length} ${hazards.length === 1 ? 'peligro verificado' : 'peligros verificados'}`}
              </Text>
              <Pressable
                style={styles.refreshButton}
                onPress={() => void loadNearbyHazards()}
                accessibilityRole="button"
                accessibilityLabel="Actualizar peligros cercanos"
                accessibilityHint="Vuelve a consultar la ubicación y los peligros en un radio de un kilómetro.">
                <Text style={styles.refreshText}>Actualizar</Text>
              </Pressable>
            </View>
          )}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: HaloColors.background,
  },
  mapContainer: {
    flex: 1,
    position: 'relative',
  },
  map: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'transparent',
  },
  mapStatus: {
    position: 'absolute',
    left: 16,
    right: 16,
    bottom: 20,
    backgroundColor: HaloColors.card,
    borderRadius: 8,
    padding: 14,
    elevation: 3,
  },
  statusContent: {
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  statusText: {
    flex: 1,
    color: HaloColors.textPrimary,
    fontSize: 15,
  },
  errorContent: {
    gap: 8,
  },
  errorText: {
    color: HaloColors.red,
    fontSize: 14,
  },
  retryButton: {
    minHeight: 48,
    justifyContent: 'center',
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
  },
  retryText: {
    color: HaloColors.blue,
    fontSize: 15,
    fontWeight: 'bold',
  },
  refreshButton: {
    minHeight: 48,
    justifyContent: 'center',
    paddingHorizontal: 8,
  },
  refreshText: {
    color: HaloColors.blue,
    fontSize: 15,
    fontWeight: 'bold',
  },
});
