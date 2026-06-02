import React, { useEffect, useState } from 'react';
import useAgentStore from '../../store/useAgentStore';
import useAGUIEvents from '../hooks/useAGUIEvents';

const DaimonDetailPanel = ({ daimonName, onClose }) => {
  const { daimons } = useAgentStore();
  const { fetchDaimonDetail, fetchDaimonSoul } = useAGUIEvents();
  const [detail, setDetail] = useState(null);
  const [soul, setSoul] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');
  const daimon = daimons[daimonName];

  useEffect(() => {
    fetchDaimonDetail(daimonName).then(setDetail);
    fetchDaimonSoul(daimonName).then(setSoul);
  }, [daimonName]);

  if (!daimon) return null;

  const tabs = ['overview', 'soul', 'skills', 'activity'];

  return (
    <div className="daimon-detail-panel">
      <div className="panel-header" style={{ borderColor: daimon.color }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ fontSize: 28 }}>{daimon.glyph}</span>
          <div>
            <h2 style={{ color: daimon.color, margin: 0 }}>{daimon.name}</h2>
            <span className="daimon-type">{daimon.type}</span>
            <span className={`status-badge status-${daimon.status}`}>{daimon.status}</span>
          </div>
        </div>
        <button onClick={onClose} className="close-btn">×</button>
      </div>

      <div className="panel-tabs">
        {tabs.map(t => (
          <button key={t} className={`tab ${activeTab === t ? 'active' : ''}`} onClick={() => setActiveTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      <div className="panel-content">
        {activeTab === 'overview' && (
          <div className="tab-content">
            <p>{daimon.tooltip}</p>
            <h4>Duties</h4>
            <div className="duties-list">
              {(detail?.duties || daimon.duties || []).map((d, i) => (
                <span key={i} className="duty-tag">{d}</span>
              ))}
            </div>
            <h4>Stats</h4>
            <div className="stats-grid">
              <div className="stat"><label>Events</label><value>{detail?.stats?.eventsHandled || 0}</value></div>
              <div className="stat"><label>Failed</label><value>{detail?.stats?.eventsFailed || 0}</value></div>
              <div className="stat"><label>Last</label><value>{detail?.stats?.lastEventAt ? new Date(detail.stats.lastEventAt).toLocaleTimeString() : '—'}</value></div>
            </div>
          </div>
        )}

        {activeTab === 'soul' && (
          <div className="tab-content">
            <h4>Voice</h4>
            <p className="voice-desc">{detail?.soul?.voice || daimon.soul?.voice || 'Default voice'}</p>
            <h4>Traits</h4>
            <div className="traits-list">
              {(detail?.soul?.traits || []).map((t, i) => <span key={i} className="trait-tag">{t}</span>)}
            </div>
            <h4>Recent Thoughts</h4>
            <div className="thoughts-list">
              {(soul?.thoughts || daimon.soul?.thoughts || []).slice(-10).reverse().map((t, i) => (
                <div key={i} className="thought-item">
                  <span className="thought-type">{t.type}</span>
                  <span className="thought-content">{t.content}</span>
                </div>
              ))}
            </div>
            <h4>Opinions</h4>
            <div className="opinions-list">
              {Object.entries(soul?.opinions || daimon.soul?.opinions || {}).map(([topic, op]) => (
                <div key={topic} className="opinion-item">
                  <span className="opinion-topic">{topic}</span>
                  <span className="opinion-stance">{op.stance}</span>
                  <span className="opinion-confidence">{Math.round((op.confidence || 0) * 100)}%</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'skills' && (
          <div className="tab-content">
            <h4>Skills</h4>
            <div className="skills-list">
              {(daimon.skills || []).map((s, i) => <span key={i} className="skill-tag">{s}</span>)}
            </div>
          </div>
        )}

        {activeTab === 'activity' && (
          <div className="tab-content">
            <h4>Current Activity</h4>
            <p className="current-activity">{daimon.activity || 'Idle'}</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default DaimonDetailPanel;
