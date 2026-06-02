import React from 'react';

const MetricsPanel = ({ metrics, painPoints, improvements }) => {
  const healthScore = metrics?.health_score;
  const healthLabel = healthScore >= 0.8 ? 'Healthy' : healthScore >= 0.5 ? 'Degraded' : 'Critical';
  const healthColor = healthScore >= 0.8 ? '#4CAF50' : healthScore >= 0.5 ? '#FF9800' : '#F44336';

  return (
    <div className="metrics-panel">
      <h2>System Metrics</h2>

      <div className="metrics-grid">
        {/* Health Score */}
        <div className="metric-card health">
          <h3>Health Score</h3>
          <div className="health-gauge" style={{ borderColor: healthColor }}>
            <span style={{ color: healthColor }}>{healthScore !== undefined ? healthScore.toFixed(2) : '—'}</span>
          </div>
          <span className="health-label" style={{ color: healthColor }}>{healthLabel}</span>
        </div>

        {/* Metric Summary */}
        {metrics && Object.entries(metrics).filter(([k]) => k !== 'health_score').map(([key, vals]) => (
          <div key={key} className="metric-card">
            <h4>{key.replace(/_/g, ' ')}</h4>
            <div className="metric-values">
              {typeof vals === 'object' ? (
                <>
                  {vals.avg !== undefined && <span><label>avg</label> {typeof vals.avg === 'number' ? vals.avg.toFixed(1) : vals.avg}</span>}
                  {vals.count !== undefined && <span><label>count</label> {vals.count}</span>}
                  {vals.max !== undefined && <span><label>max</label> {typeof vals.max === 'number' ? vals.max.toFixed(1) : vals.max}</span>}
                  {vals.min !== undefined && <span><label>min</label> {typeof vals.min === 'number' ? vals.min.toFixed(1) : vals.min}</span>}
                </>
              ) : (
                <span>{String(vals)}</span>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Pain Points */}
      {painPoints?.length > 0 && (
        <div className="metrics-section">
          <h3>Pain Points ({painPoints.length})</h3>
          {painPoints.map((pp, i) => (
            <div key={i} className={`pain-point-card severity-${pp.severity}`}>
              <div className="pp-header">
                <span className="pp-component">{pp.component}</span>
                <span className="pp-severity">{pp.severity}</span>
                <span className="pp-frequency">×{pp.frequency}</span>
              </div>
              <p className="pp-desc">{pp.description}</p>
            </div>
          ))}
        </div>
      )}

      {/* Improvements */}
      {improvements?.length > 0 && (
        <div className="metrics-section">
          <h3>Improvement Opportunities ({improvements.length})</h3>
          {improvements.map((imp, i) => (
            <div key={i} className={`improvement-card category-${imp.category}`}>
              <div className="imp-header">
                <span className="imp-title">{imp.title}</span>
                <span className="imp-effort">{imp.effort_estimate}</span>
              </div>
              <p className="imp-desc">{imp.description}</p>
              {imp.recommended_pathway?.length > 0 && (
                <details>
                  <summary>Recommended Pathway ({imp.recommended_pathway.length} steps)</summary>
                  <ol>
                    {imp.recommended_pathway.map((step, j) => <li key={j}>{step}</li>)}
                  </ol>
                </details>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default MetricsPanel;
