import React from 'react';
import './EntityCard.css';

const EntityCard = ({ entity }) => {
  if (!entity) {
    return (
      <div className="entity-card empty">
        <div className="entity-card-content">
          <p>No entity data available</p>
        </div>
      </div>
    );
  }

  const { 
    id, 
    name, 
    type, 
    summary, 
    facts = [], 
    created_at, 
    updated_at 
  } = entity;

  // Format dates
  const formatDate = (timestamp) => {
    if (!timestamp) return 'Unknown';
    return new Date(timestamp * 1000).toLocaleString();
  };

  // Determine card color based on entity type
  const typeColors = {
    'person': '#4CAF50',      // Green
    'organization': '#2196F3', // Blue
    'location': '#FF9800',    // Orange
    'concept': '#9C27B0',     // Purple
    'event': '#F44336',       // Red
    'artifact': '#607D8B',    // Blue Gray
    'default': '#757575'      // Gray
  };

  const getTypeColor = (entityType) => {
    return typeColors[entityType.toLowerCase()] || typeColors.default;
  };

  const typeColor = getTypeColor(type);

  return (
    <div className="entity-card" style={{ borderLeft: `4px solid ${typeColor}` }}>
      <div className="entity-card-header">
        <h3 className="entity-card-title">{name || 'Unnamed Entity'}</h3>
        <div className="entity-card-type" style={{ backgroundColor: typeColor }}>
          {type || 'unknown'}
        </div>
      </div>
      
      <div className="entity-card-body">
        {summary && (
          <div className="entity-card-summary">
            <p>{summary}</p>
          </div>
        )}
        
        {facts.length > 0 && (
          <div className="entity-card-facts">
            <h4>Key Facts:</p>
            <ul className="entity-facts-list">
              {facts.map((fact, index) => (
                <li key={index} className="entity-fact-item">
                  <span className="fact-bullet">•</span>
                  <span className="fact-text">{fact}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        
        <div className="entity-card-meta">
          <div className="meta-item">
            <span className="meta-label">ID:</span>
            <span className="meta-value">{id || 'N/A'}</span>
          </div>
          <div className="meta-item">
            <span className="meta-label">Created:</span>
            <span className="meta-value">{formatDate(created_at)}</span>
          </div>
          <div className="meta-item">
            <span className="meta-label">Updated:</span>
            <span className="meta-value">{formatDate(updated_at)}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EntityCard;