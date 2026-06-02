import { useEffect, useState, useCallback, useRef } from 'react';
import axios from 'axios';

/**
 * Hook: Connect to the Daimon Event Bus (WebSocket) + REST API.
 *
 * Handles:
 * - Daimon lifecycle events (initialized, activated, deactivated, error)
 * - Duty dispatch events
 * - Soul updates (thoughts, opinions, growth)
 * - Monitoring data (metrics, pain-points, improvements)
 * - Recommendations (projects, research)
 * - Helen profile updates
 * - Connection management with auto-reconnect
 */

const useAGUIEvents = (wsUrl = 'ws://localhost:3001', apiUrl = 'http://localhost:3001') => {
  const [events, setEvents] = useState([]);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [error, setError] = useState(null);
  const [daimons, setDaimons] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [painPoints, setPainPoints] = useState([]);
  const [improvements, setImprovements] = useState([]);
  const [recommendations, setRecommendations] = useState(null);
  const [helenProfile, setHelenProfile] = useState(null);
  const wsRef = useRef(null);
  const reconnectRef = useRef(null);
  const pollRef = useRef(null);

  // ── WebSocket Connection ───────────────────────────────────────────
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('[AGUI] Connected to Event Bus');
        setConnectionStatus('connected');
        setError(null);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (!data.timestamp) data.timestamp = new Date().toISOString();

          switch (data.type) {
            case 'connection.ack':
              if (data.daimons) setDaimons(data.daimons);
              break;
            case 'daimons.list':
              setDaimons(data.daimons);
              break;
            case 'daimon.soul_entry':
              // Soul thought/opinion update — forward to store
              break;
            case 'memory.stored':
            case 'memory.recalled':
              // Memory events — update relevant Daimon soul
              break;
            case 'monitoring.report':
              if (data.report) {
                setMetrics(data.report.metrics_summary);
                setPainPoints(data.report.pain_points || []);
                setImprovements(data.report.improvements || []);
              }
              break;
            default:
              break;
          }

          setEvents((prev) => [...prev, data].slice(-500));
        } catch (e) {
          console.error('[AGUI] Parse error:', e);
        }
      };

      ws.onerror = () => {
        setConnectionStatus('error');
        setError('WebSocket error');
      };

      ws.onclose = (e) => {
        setConnectionStatus('disconnected');
        wsRef.current = null;
        reconnectRef.current = setTimeout(connect, 3000);
      };
    } catch (err) {
      setError(`Connection failed: ${err.message}`);
      setConnectionStatus('error');
    }
  }, [wsUrl]);

  // ── REST API Fetches ───────────────────────────────────────────────
  const fetchDaimons = useCallback(async () => {
    try {
      const res = await axios.get(`${apiUrl}/daimons`);
      setDaimons(res.data);
    } catch (e) { /* silent */ }
  }, [apiUrl]);

  const fetchDaimonDetail = useCallback(async (name) => {
    try {
      const res = await axios.get(`${apiUrl}/daimons/${name}`);
      return res.data;
    } catch (e) { return null; }
  }, [apiUrl]);

  const fetchDaimonSoul = useCallback(async (name) => {
    try {
      const res = await axios.get(`${apiUrl}/daimons/${name}/soul`);
      return res.data;
    } catch (e) { return null; }
  }, [apiUrl]);

  const fetchStatus = useCallback(async () => {
    try {
      const res = await axios.get(`${apiUrl}/status`);
      if (res.data?.daimons) setDaimons(res.data.daimons);
    } catch (e) { /* silent */ }
  }, [apiUrl]);

  const fetchMetrics = useCallback(async () => {
    try {
      const res = await axios.get(`${apiUrl}/api/monitoring/report`);
      if (res.data) {
        setMetrics(res.data.metrics_summary);
        setPainPoints(res.data.pain_points || []);
        setImprovements(res.data.improvements || []);
      }
    } catch (e) { /* silent */ }
  }, [apiUrl]);

  const fetchRecommendations = useCallback(async () => {
    try {
      const res = await axios.get(`${apiUrl}/api/recommendations`);
      setRecommendations(res.data);
    } catch (e) { /* silent */ }
  }, [apiUrl]);

  const fetchHelenProfile = useCallback(async () => {
    try {
      const res = await axios.get(`${apiUrl}/api/helen_profile`);
      setHelenProfile(res.data);
    } catch (e) { /* silent */ }
  }, [apiUrl]);

  // ── Publish Event ──────────────────────────────────────────────────
  const publishEvent = useCallback(async (eventData) => {
    try {
      const res = await axios.post(`${apiUrl}/events/publish`, eventData);
      return res.data;
    } catch (e) {
      console.error('[AGUI] Publish error:', e);
      throw e;
    }
  }, [apiUrl]);

  // ── Daimon Control ─────────────────────────────────────────────────
  const activateDaimon = useCallback(async (name) => {
    try {
      const res = await axios.post(`${apiUrl}/daimons/${name}/activate`);
      await fetchDaimons();
      return res.data;
    } catch (e) { return null; }
  }, [apiUrl, fetchDaimons]);

  const deactivateDaimon = useCallback(async (name) => {
    try {
      const res = await axios.post(`${apiUrl}/daimons/${name}/deactivate`);
      await fetchDaimons();
      return res.data;
    } catch (e) { return null; }
  }, [apiUrl, fetchDaimons]);

  // ── Language Module ────────────────────────────────────────────────
  const styleText = useCallback(async (text, daimon, mode = 'helen_dialogue') => {
    try {
      const res = await axios.post(`${apiUrl}/api/language/style`, { text, daimon, mode });
      return res.data?.styled || text;
    } catch (e) { return text; }
  }, [apiUrl]);

  const translateText = useCallback(async (text, target, source = 'en') => {
    try {
      const res = await axios.post(`${apiUrl}/api/language/translate`, { text, target, source });
      return res.data?.translated || text;
    } catch (e) { return text; }
  }, [apiUrl]);

  const generateReport = useCallback(async (data, format = 'academic', daimon = 'thoth') => {
    try {
      const res = await axios.post(`${apiUrl}/api/language/report`, { data, format, daimon });
      return res.data?.report || '';
    } catch (e) { return ''; }
  }, [apiUrl]);

  // ── Lifecycle ──────────────────────────────────────────────────────
  useEffect(() => {
    connect();
    fetchDaimons();
    fetchStatus();

    // Poll for data that doesn't come through WebSocket
    pollRef.current = setInterval(() => {
      fetchMetrics();
      fetchRecommendations();
      fetchHelenProfile();
    }, 30000); // every 30s

    return () => {
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
      if (pollRef.current) clearInterval(pollRef.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect, fetchDaimons, fetchStatus, fetchMetrics, fetchRecommendations, fetchHelenProfile]);

  return {
    events, connectionStatus, error, daimons, metrics, painPoints, improvements,
    recommendations, helenProfile,
    publishEvent, fetchDaimons, fetchDaimonDetail, fetchDaimonSoul, fetchStatus,
    fetchMetrics, fetchRecommendations, fetchHelenProfile,
    activateDaimon, deactivateDaimon,
    styleText, translateText, generateReport,
  };
};

export default useAGUIEvents;
