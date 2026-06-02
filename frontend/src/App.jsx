import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { ReactFlowProvider } from 'reactflow';
import WorkflowCanvas from './components/workflow/WorkflowCanvas';
import NotificationCenter from './components/NotificationCenter';
import DaimonDetailPanel from './components/DaimonDetailPanel';
import useAgentStore from './store/useAgentStore';
import useAGUIEvents from './hooks/useAGUIEvents';
import './App.css';

const PANELS = {
  dashboard: { label: 'Dashboard', icon: '◈' },
  workflow: { label: 'Workflow', icon: '⟐' },
  metrics: { label: 'Metrics', icon: '◉' },
  recommendations: { label: 'Recommendations', icon: '✦' },
};

export default function App() {
  const [spec, setSpec] = useState(null);
  const { daimons, syncDaimons, activePanel, setActivePanel, selectedDaimon, setSelectedDaimon } = useAgentStore();
  const { events, connectionStatus, daimons: liveDaimons, refreshDaimons } = useAGUIEvents();

  useEffect(() => {
    axios.get('/ui_spec/TaskSidebar.json').then(r => setSpec(r.data)).catch(() => {});
  }, []);

  useEffect(() => { refreshDaimons(); }, []);

  useEffect(() => {
    if (liveDaimons?.length > 0) syncDaimons(liveDaimons);
  }, [liveDaimons, syncDaimons]);

  // Map events to Daimon status
  useEffect(() => {
    for (const evt of events.slice(-20)) {
      if (!evt.daimon) continue;
      const d = useAgentStore.getState().daimons[evt.daimon];
      if (!d) continue;
      if (evt.type === 'duty.dispatched') {
        useAgentStore.getState().setDaimonStatus(evt.daimon, 'executing');
        useAgentStore.getState().updateDaimonActivity(evt.daimon, `Handling: ${evt.eventType}`);
      }
      if (evt.type === 'daimon.activated') useAgentStore.getState().setDaimonStatus(evt.daimon, 'active');
      if (evt.type === 'daimon.deactivated') useAgentStore.getState().setDaimonStatus(evt.daimon, 'inactive');
      if (evt.type === 'daimon.error') {
        useAgentStore.getState().setDaimonStatus(evt.daimon, 'error');
        useAgentStore.getState().updateDaimonActivity(evt.daimon, `Error: ${evt.error || 'unknown'}`);
      }
      if (evt.type === 'daimon.soul_entry') {
        useAgentStore.getState().addDaimonSoulEntry(evt.daimon, evt.data);
      }
    }
  }, [events]);

  const statusColor = { connected: '#4CAF50', disconnected: '#F44336', error: '#FF9800' }[connectionStatus] || '#757575';

  const renderPanel = () => {
    if (selectedDaimon) return <DaimonDetailPanel daimonName={selectedDaimon} onClose={() => setSelectedDaimon(null)} />;
    if (activePanel === 'workflow') {
      return (
        <ReactFlowProvider>
          <WorkflowCanvas />
        </ReactFlowProvider>
      );
    }
    // Default dashboard
    return (
      <div className="dashboard-panel">
        <div className="dashboard-grid">
          <div className="dash-card">
            <h3>◈ System Health</h3>
            <div className="health-score">
              <span style={{ fontSize: 28, fontWeight: 700, color: Object.values(daimons).some(d => d.status === 'active') ? '#4CAF50' : '#8b949e' }}>
                {Object.values(daimons).filter(d => d.status === 'active' || d.status === 'executing').length}/{Object.keys(daimons).length}
              </span>
            </div>
            <p style={{ fontSize: 12, color: '#8b949e' }}>Daimons Active</p>
          </div>
          <div className="dash-card">
            <h3>⟐ Daimons</h3>
            {Object.values(daimons).map(d => (
              <div key={d.id} className="daimon-row" style={{ padding: 8, borderRadius: 6, background: '#21262d', marginBottom: 6 }}>
                <span style={{ fontSize: 16 }}>{d.glyph}</span>
                <span style={{ color: d.color, fontWeight: 600, marginLeft: 8 }}>{d.name}</span>
                <span className={`status-dot status-${d.status}`} style={{ marginLeft: 'auto' }} />
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="App">
      <header className="App-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <h1 style={{ margin: 0, fontSize: 20 }}>Ilium — Daimon System</h1>
          <span style={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: statusColor, display: 'inline-block' }} />
          <span style={{ fontSize: 12, color: '#888' }}>
            {connectionStatus === 'connected' ? 'Event Bus Connected' : connectionStatus}
          </span>
        </div>

        {/* Navigation Tabs */}
        <nav style={{ display: 'flex', gap: 4, marginTop: 8 }}>
          {Object.entries(PANELS).map(([key, { label, icon }]) => (
            <button
              key={key}
              onClick={() => { setActivePanel(key); setSelectedDaimon(null); }}
              className={`nav-tab ${activePanel === key ? 'active' : ''}`}
            >
              <span style={{ marginRight: 4 }}>{icon}</span> {label}
            </button>
          ))}
        </nav>

        {/* Daimon Status Bar */}
        <div style={{ display: 'flex', gap: 12, marginTop: 8, flexWrap: 'wrap' }}>
          {Object.values(daimons).map(d => (
            <button
              key={d.id}
              onClick={() => setSelectedDaimon(selectedDaimon === d.id ? null : d.id)}
              className={`daimon-chip ${selectedDaimon === d.id ? 'selected' : ''}`}
              style={{
                borderColor: d.color,
                backgroundColor: d.status === 'active' || d.status === 'executing' ? d.color + '22' : 'transparent',
              }}
            >
              <span style={{ fontSize: 14 }}>{d.glyph}</span>
              <span style={{ color: d.color, fontWeight: 600, fontSize: 12 }}>{d.name}</span>
              <span className={`status-dot status-${d.status}`} style={{
                width: 6, height: 6, borderRadius: '50%',
                backgroundColor: d.status === 'active' ? '#4CAF50' : d.status === 'executing' ? '#FF9800' : d.status === 'error' ? '#F44336' : '#666',
              }} />
            </button>
          ))}
        </div>
      </header>

      <main className="App-main">
        <div className="main-content">
          {renderPanel()}
          <NotificationCenter />
        </div>
      </main>
    </div>
  );
}

