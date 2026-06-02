import React from 'react';

const DashboardPanel = ({ daimons, metrics, painPoints, improvements, helenProfile, events }) => {
  const activeDaimons = Object.values(daimons).filter(d => d.status === 'active' || d.status === 'executing');
  const recentEvents = events.slice(-10).reverse();

  return (
    <div className="dashboard-panel">
      <div className="dashboard-grid">
        {/* System Health */}
        <div className="dash-card">
          <h3>◈ System Health</h3>
          <div className="health-score">
            <span className="score-value">{metrics?.health_score || '—'}</span>
            <span className="score-label">/ 1.0</span>
          </div>
          <div className="health-details">
            <div className="health-item">
              <span className="dot active" />
              <span>{activeDaimons.length} Active Daimons</span>
            </div>
            <div className="health-item">
              <span className="dot warning" />
              <span>{painPoints?.length || 0} Pain Points</span>
            </div>
            <div className="health-item">
              <span className="dot info" />
              <span>{improvements?.length || 0} Improvements</span>
            </div>
          </div>
        </div>

        {/* Helen Profile */}
        <div className="dash-card">
          <h3>✦ Helen's Focus</h3>
          {helenProfile ? (
            <>
              <div className="focus-areas">
                {(helenProfile.current_focus_areas || []).map((area, i) => (
                  <span key={i} className="focus-tag">{area}</span>
                ))}
              </div>
              <div className="profile-stats">
                <span>{helenProfile.total_interactions || 0} interactions</span>
                <span>{Math.round((helenProfile.recommendation_acceptance_rate || 0.5) * 100)}% acceptance</span>
              </div>
            </>
          ) : (
            <p className="muted">Building profile from interactions...</p>
          )}
        </div>

        {/* Daimon Status */}
        <div className="dash-card wide">
          <h3>⟐ Daimon Status</h3>
          <div className="daimon-list">
            {Object.values(daimons).map(d => (
              <div key={d.id} className={`daimon-row status-${d.status}`}>
                <span className="daimon-glyph">{d.glyph}</span>
                <span className="daimon-name" style={{ color: d.color }}>{d.name}</span>
                <span className="daimon-status">{d.status}</span>
                <span className="daimon-activity">{d.activity || 'Ready'}</span>
                {d.eventsHandled > 0 && <span className="daimon-events">{d.eventsHandled} events</span>}
              </div>
            ))}
          </div>
        </div>

        {/* Recent Events */}
        <div className="dash-card">
          <h3>◉ Recent Events</h3>
          <div className="event-list">
            {recentEvents.length === 0 ? (
              <p className="muted">No events yet</p>
            ) : (
              recentEvents.map((evt, i) => (
                <div key={i} className={`event-item event-${evt.type?.replace(/\./g, '-')}`}>
                  <span className="event-type">{evt.type}</span>
                  {evt.daimon && <span className="event-daimon">{evt.daimon}</span>}
                  <span className="event-time">{new Date(evt.timestamp).toLocaleTimeString()}</span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Pain Points */}
        {painPoints?.length > 0 && (
          <div className="dash-card">
            <h3>⚠ Pain Points</h3>
            {painPoints.slice(0, 5).map((pp, i) => (
              <div key={i} className={`pain-point severity-${pp.severity}`}>
                <span className="pp-component">{pp.component}</span>
                <span className="pp-desc">{pp.description}</span>
                <span className="pp-impact">×{pp.frequency}</span>
              </div>
            ))}
          </div>
        )}

        {/* Improvements */}
        {improvements?.length > 0 && (
          <div className="dash-card">
            <h3>✦ Top Improvements</h3>
            {improvements.slice(0, 3).map((imp, i) => (
              <div key={i} className={`improvement-item category-${imp.category}`}>
                <span className="imp-title">{imp.title}</span>
                <span className="imp-effort">{imp.effort_estimate}</span>
                <span className="imp-impact">impact: {imp.impact_score?.toFixed(1)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default DashboardPanel;
