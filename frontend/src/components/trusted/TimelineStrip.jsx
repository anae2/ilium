import React from 'react';
import './TimelineStrip.css';

const TimelineStrip = ({ facts, options = {} }) => {
  const {
    dateFormat = 'relative',
    maxFacts = 10,
    showIcons = true
  } = options;

  // Sort facts by timestamp (newest first)
  const sortedFacts = [...facts]
    .sort((a, b) => {
      const timeA = a.timestamp ? new Date(a.timestamp).getTime() : 0;
      const timeB = b.timestamp ? new Date(b.timestamp).getTime() : 0;
      return timeB - timeA; // Descending (newest first)
    })
    .slice(0, maxFacts);

  if (sortedFacts.length === 0) {
    return (
      <div className="timeline-strip empty">
        <div className="timeline-strip-content">
          <p>No facts to display</p>
        </div>
      </div>
    );
  }

  const formatDate = (timestamp) => {
    if (!timestamp) return 'Unknown';
    const date = new Date(timestamp);
    if (dateFormat === 'relative') {
      const seconds = Math.floor((Date.now() - date) / 1000);
      let interval = Math.floor(seconds / 31536000);
      if (interval > 1) return interval + " years ago";
      interval = Math.floor(seconds / 2592000);
      if (interval > 1) return interval + " months ago";
      interval = Math.floor(seconds / 86400);
      if (interval > 1) return interval + " days ago";
      interval = Math.floor(seconds / 3600);
      if (interval > 1) return interval + " hours ago";
      interval = Math.floor(seconds / 60);
      if (interval > 1) return interval + " minutes ago";
      return Math.floor(seconds) + " seconds ago";
    } else {
      return date.toLocaleString();
    }
  };

  return (
    <div className="timeline-strip">
      <div className="timeline-strip-header">
        <h3>Temporal Fact Progression</h3>
        <p className="timeline-strip-subtitle">Showing the {sortedFacts.length} most recent facts</p>
      </div>
      <div className="timeline-strip-content">
        <div className="timeline">
          {sortedFacts.map((fact, index) => (
            <div key={index} className="timeline-item">
              <div className="timeline-item-dot" />
              <div className="timeline-item-content">
                {showIcons && (
                  <span className="timeline-item-icon">•</span>
                )}
                <div className="timeline-item-text">
                  <p>{fact.content || fact.description || 'No content'}</p>
                </div>
                <div className="timeline-item-timestamp">
                  <small>{formatDate(fact.timestamp)}</small>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default TimelineStrip;
