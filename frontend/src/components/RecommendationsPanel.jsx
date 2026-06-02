import React from 'react';

const RecommendationsPanel = ({ recommendations, helenProfile }) => {
  const projects = recommendations?.projects || [];
  const research = recommendations?.research || [];

  return (
    <div className="recommendations-panel">
      <h2>Recommendations</h2>

      {/* Helen's Focus */}
      {helenProfile?.current_focus_areas?.length > 0 && (
        <div className="rec-section">
          <h3>Current Focus</h3>
          <div className="focus-tags">
            {helenProfile.current_focus_areas.map((area, i) => (
              <span key={i} className="focus-tag">{area}</span>
            ))}
          </div>
        </div>
      )}

      {/* Project Recommendations */}
      <div className="rec-section">
        <h3>Recommended Projects ({projects.length})</h3>
        {projects.length === 0 ? (
          <p className="muted">No project recommendations at this time.</p>
        ) : (
          projects.map((proj, i) => (
            <div key={i} className={`rec-card priority-${proj.priority > 0.7 ? 'high' : proj.priority > 0.4 ? 'medium' : 'low'}`}>
              <div className="rec-header">
                <span className="rec-title">{proj.title}</span>
                <span className="rec-score">{proj.priority?.toFixed(2)}</span>
              </div>
              <p className="rec-desc">{proj.description}</p>
              <div className="rec-meta">
                <span className="rec-effort">{proj.effort}</span>
                <span className="rec-impact">impact: {proj.impact?.toFixed(1)}</span>
              </div>
              {proj.recommended_daimons?.length > 0 && (
                <div className="rec-daimons">
                  {proj.recommended_daimons.map((d, j) => <span key={j} className="daimon-tag">{d}</span>)}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* Research Recommendations */}
      <div className="rec-section">
        <h3>Recommended Research ({research.length})</h3>
        {research.length === 0 ? (
          <p className="muted">No research recommendations at this time.</p>
        ) : (
          research.map((res, i) => (
            <div key={i} className="rec-card">
              <div className="rec-header">
                <span className="rec-title">{res.title}</span>
                <span className="rec-depth">{res.depth}</span>
              </div>
              <p className="rec-desc">{res.description}</p>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default RecommendationsPanel;
