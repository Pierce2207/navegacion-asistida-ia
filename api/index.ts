require('dotenv').config();
const fs = require('fs');
const path = require('path')
const admin = require("firebase-admin");
const express = require('express')
const cors = require("cors");
const { createClient } = require('@supabase/supabase-js');

const app = express()

app.use(express.json());
app.use(cors());

// Initialize Supabase
const supabaseUrl = process.env.SUPABASE_URL;
const supabaseKey = process.env.SUPABASE_ANON_KEY;

if (!supabaseUrl || !supabaseKey) {
  throw new Error("Supabase URL and Key must be set in environment variables");
}

const supabase = createClient(supabaseUrl, supabaseKey)

// Firebase credentials: prefer FIREBASE_SERVICE_ACCOUNT (the service account JSON,
// pasted as a single-line env var - this is what Vercel deployments use, since a
// gitignored file never makes it into the deployment). Falls back to a local
// serviceAccountKey.json file for local dev if someone still has one on disk.
// If neither is present, Firebase stays disabled and only /notifications (the one
// route that needs it) returns an error - everything else (settings, alerts) still works.
let firebaseAvailable = false;
try {
  let serviceAccount;
  if (process.env.FIREBASE_SERVICE_ACCOUNT) {
    serviceAccount = JSON.parse(process.env.FIREBASE_SERVICE_ACCOUNT);
  } else {
    const serviceAccountPath = path.join(__dirname, "../serviceAccountKey.json");
    if (fs.existsSync(serviceAccountPath)) {
      serviceAccount = require(serviceAccountPath);
    }
  }

  if (serviceAccount) {
    admin.initializeApp({
      credential: admin.credential.cert(serviceAccount),
    });
    firebaseAvailable = true;
  } else {
    console.warn("Firebase not configured (no FIREBASE_SERVICE_ACCOUNT env var or serviceAccountKey.json) - /notifications will be disabled, everything else still works.");
  }
} catch (err) {
  console.error("Failed to initialize Firebase:", err);
}

app.get("/settings", async (req, res) => {
  try {
    await rememberCompanionToken(); // la placa consulta /settings seguido: buen momento para guardar
    const deviceId = req.query.device_id;
  
    if (!deviceId) {
      return res.status(400).json({ error: 'device_id is required' });
    }

    // Fetch settings from Supabase
    const { data, error } = await supabase
      .from('user_settings')
      .select('*')
      .eq('unique_device_id', deviceId)
      .single();

    if (error && error.code !== 'PGRST116') {
      console.error('Error fetching settings:', error);
      return res.status(500).json({ error: 'Failed to fetch settings' });
    }

    // If no settings found, return defaults
    if (!data) {
      const defaultSettings = {
        unique_device_id: deviceId,
        language: 'es',
        volume: 90,
        speech_mode: 'verbose',
        alert_types_enabled: ['all'],
        danger_sensitivity: 'medium',
        notify_companion: true,
        location_sharing_enabled: true,
        auto_distress_timeout: 10,
        emergency_contacts: [],
        button_press_behavior: 'send_alert',
        device_name: '',
        wake_word: 'Visión',
        fetch_interval: 300,
        vibration_enabled: true,
        haptic_pattern: 'pulse',
        high_contrast_mode: false,
        demo_mode: false,
        last_updated: new Date().toISOString(),
      };

      return res.json(defaultSettings);
    }

    // Return the fetched settings
    return res.json(data);

  } catch (error) {
    console.error('API Error:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

const settingsValidators = {
  device_name: v => typeof v === 'string',
  wake_word: v => typeof v === 'string',
  language: v => typeof v === 'string',
  speech_mode: v => typeof v === 'string',
  danger_sensitivity: v => typeof v === 'string',
  button_press_behavior: v => typeof v === 'string',
  haptic_pattern: v => typeof v === 'string',
  home_location: v => v === null || typeof v === 'string',
  volume: v => typeof v === 'number' && v >= 0 && v <= 100,
  auto_distress_timeout: v => typeof v === 'number' && v >= 0,
  fetch_interval: v => typeof v === 'number' && v >= 0,
  notify_companion: v => typeof v === 'boolean',
  location_sharing_enabled: v => typeof v === 'boolean',
  vibration_enabled: v => typeof v === 'boolean',
  high_contrast_mode: v => typeof v === 'boolean',
  demo_mode: v => typeof v === 'boolean',  // GPS simulado en la placa (Plaza San Martin)
  alert_types_enabled: v => Array.isArray(v) && v.every(t => typeof t === 'string'),
  emergency_contacts: v => Array.isArray(v),
};

app.post("/settings", async (req, res) => {
  try {
    // unique_device_id and last_updated are server-managed, ignore echoes from GET
    const { device_id, unique_device_id, last_updated, ...settings } = req.body;

    if (!device_id) {
      return res.status(400).json({ error: 'device_id is required' });
    }

    for (const [field, value] of Object.entries(settings)) {
      const validator = settingsValidators[field];
      if (!validator) {
        return res.status(400).json({ error: `Unknown field: ${field}` });
      }
      if (!validator(value)) {
        return res.status(400).json({ error: `Invalid value for field: ${field}` });
      }
    }

    // Update settings in Supabase
    const { error } = await supabase
      .from('user_settings')
      .upsert({
        unique_device_id: device_id,
        ...settings,
        last_updated: new Date().toISOString(),
      }, {
        onConflict: 'unique_device_id',
      });

    if (error) {
      console.error('Error updating settings:', error);
      return res.status(500).json({ error: 'Failed to update settings' });
    }

    return res.json({ success: true });

  } catch (error) {
    console.error('API Error:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

// Varios celulares: la app (APK actual) siempre guarda su token en la fila 'companion_app',
// asi que cada celular que la abre pisa al anterior. Para no perderlos, copiamos ese token a una
// fila propia 'push:<final del token>' cada vez que pasamos por aqui. Las versiones nuevas de la
// app ya crean esa fila ellas mismas al abrirse.
async function rememberCompanionToken() {
  try {
    const { data } = await supabase
      .from('tokens')
      .select('fcm_token')
      .eq('unique_device_id', 'companion_app')
      .maybeSingle();
    const token = data && data.fcm_token;
    if (!token) return;
    await supabase
      .from('tokens')
      .upsert({ unique_device_id: 'push:' + token.slice(-40), fcm_token: token },
              { onConflict: 'unique_device_id', ignoreDuplicates: true });
  } catch (err) {
    console.error('rememberCompanionToken:', err);
  }
}

// Partial Push Notification
async function sendPartialNotification(token, data) {
  const title = String(data.title || "Alerta de Murdock");
  const body = String(data.message || "");
  return admin.messaging().send({
    token,
    // "notification" hace que Android muestre la alerta aunque la app este cerrada o en
    // segundo plano (sin depender de que el codigo JS de la app este corriendo).
    // Con la app abierta, Android no la muestra y la app la dibuja con notifee (onMessage).
    notification: { title, body },
    android: {
      priority: "high", // entrega inmediata aunque el celular este en reposo (Doze)
      notification: {
        channelId: "messages", // canal "Alertas de emergencia" que crea la app (importancia alta)
        sound: "default",
        defaultVibrateTimings: true,
        visibility: "public",
      },
    },
    data: {
      type: "partial_notification",
      notifee: JSON.stringify({
        body: data,
        android: {
          channelId: "default",
        },
      }),
    },
  });
}

// Declare a notification route
app.post("/notifications", async (req, res) => {
  try {
    const data = req.body;
    console.log(data);

    if (!firebaseAvailable) {
      // Still persist the alert so nothing is lost, just skip the push notification.
      const { error: insertError } = await supabase
        .from('alerts')
        .insert({
          device_id: data.device_id || 'companion_app',
          type: alertTypes.includes(data.alert_type) ? data.alert_type : 'help',
          message: data.message,
          location: data.location,
          priority: alertPriorities.includes(data.severity) ? data.severity : 'medium',
          status: 'active',
          timestamp: new Date().toISOString(),
        });
      return res.status(503).json({
        error: "Push notifications not configured (missing FIREBASE_SERVICE_ACCOUNT)",
        alert_saved: !insertError,
      });
    }

    // Persist before delivery so an alert is never lost to a missing token
    // Firmware payload maps to alerts columns: alert_type -> type, severity -> priority
    const { error: insertError } = await supabase
      .from('alerts')
      .insert({
        device_id: data.device_id || 'companion_app',
        type: alertTypes.includes(data.alert_type) ? data.alert_type : 'help',
        message: data.message,
        location: data.location,
        priority: alertPriorities.includes(data.severity) ? data.severity : 'medium',
        status: 'active',
        timestamp: new Date().toISOString(),
      });

    if (insertError) {
      console.error('Error saving alert to Supabase:', insertError);
    }

    await rememberCompanionToken();
    const { data: rows, error } = await supabase.from('tokens').select('unique_device_id, fcm_token');
    const tokens = [...new Set((rows || []).map((r) => r.fcm_token).filter(Boolean))];
    if (error || tokens.length === 0) {
      console.error('Error fetching tokens from Supabase:', error);
      return res.status(404).json({ error: "FCM token not found", alert_saved: !insertError });
    }

    // Enviar a todos los celulares registrados; borrar los tokens que Firebase ya no acepta
    // (app desinstalada o token renovado) para no seguir intentando con ellos.
    const results = await Promise.allSettled(tokens.map((t) => sendPartialNotification(t, data)));
    const deadTokens = tokens.filter((t, i) => {
      const r = results[i];
      const code = r.status === 'rejected' && r.reason && r.reason.code;
      return code === 'messaging/registration-token-not-registered' ||
             code === 'messaging/invalid-registration-token';
    });
    if (deadTokens.length) {
      await supabase.from('tokens').delete().in('fcm_token', deadTokens);
    }
    const sent = results.filter((r) => r.status === 'fulfilled').length;
    res.json({ status: sent > 0 ? "OK" : "FAILED", sent, total: tokens.length, removed: deadTokens.length, alert_saved: !insertError });
  } catch (error) {
    console.error('Error sending notification:', error);
    res.status(500).json({ error: "Internal server error" });
  }
});

const alertStatuses = ['active', 'acknowledged', 'resolved'];
const alertTypes = ['help', 'fall', 'sos', 'emergency'];
const alertPriorities = ['low', 'medium', 'high', 'critical'];

app.get("/alerts", async (req, res) => {
  try {
    const { device_id, status } = req.query;
    const limit = Math.min(parseInt(req.query.limit, 10) || 50, 200);

    if (status && !alertStatuses.includes(status)) {
      return res.status(400).json({ error: `status must be one of: ${alertStatuses.join(', ')}` });
    }

    let query = supabase
      .from('alerts')
      .select('*')
      .order('created_at', { ascending: false })
      .limit(limit);

    if (device_id) query = query.eq('device_id', device_id);
    if (status) query = query.eq('status', status);

    const { data, error } = await query;

    if (error) {
      console.error('Error fetching alerts:', error);
      return res.status(500).json({ error: 'Failed to fetch alerts' });
    }

    return res.json(data);

  } catch (error) {
    console.error('API Error:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

app.patch("/alerts/:id", async (req, res) => {
  try {
    const { status } = req.body;

    if (!alertStatuses.includes(status)) {
      return res.status(400).json({ error: `status must be one of: ${alertStatuses.join(', ')}` });
    }

    const { data, error } = await supabase
      .from('alerts')
      .update({ status })
      .eq('id', req.params.id)
      .select()
      .single();

    if (error && error.code !== 'PGRST116') {
      console.error('Error updating alert:', error);
      return res.status(500).json({ error: 'Failed to update alert' });
    }

    if (!data) {
      return res.status(404).json({ error: 'Alert not found' });
    }

    return res.json(data);

  } catch (error) {
    console.error('API Error:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
});

app.get("/", async (req, res) => {
  res.send("OK");
});

const port = 4321
app.listen(port, () => {
  console.log(`listening on port ${port}`)
})

module.exports = app;
