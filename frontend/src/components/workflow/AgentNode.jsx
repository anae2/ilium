import React from 'react';
import './AgentNode.css';

const AgentNode = ({ data, selected }) => {
  const { label, type, status, activity, tooltip, color, glyph } = data;

  const typeIcons = {
    research: '🔍', development: '🔨', system: '⚙️', philosophy: '⚖️',
    daimon_mgmt: '𓃢', coding: '💻', quality: '✅', default: '⚙️',
  };
  const agentIcon = typeIcons[type] || typeIcons.default;
  const nodeColor = color || '#757575';

  return (
    <div
      className={`agent-node ${selected ? 'selected' : ''}`}
      style={{
        border: selected ? `2px solid ${nodeColor}` : '1px solid #30363d',
        borderRadius: '8px',
        backgroundColor: '#161b22',
        boxShadow: selected ? `0 0 0 2px ${nodeColor}44` : '0 2px 4px rgba(0,0,0,0.3)',
        width: 200,
        cursor: 'pointer',
      }}
    >
      <div className="agent-node-header" style={{
        backgroundColor: nodeColor,
        color: '#fff',
        padding: '8px 12px',
        borderTopLeftRadius: '6px',
        borderTopRightRadius: '6px',
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
      }}>
        <span style={{ fontSize: '18px' }}>{glyph || agentIcon}</span>
        <div>
          <div style={{ fontWeight: 600, fontSize: 13 }}>{label}</div>
          <div style={{ fontSize: 11, opacity: 0.8 }}>{type}</div>
        </div>
      </div>

      <div style={{ padding: '10px 12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
          <span className={`status-dot status-${status}`} style={{
            width: 8, height: 8, borderRadius: '50%', display: 'inline-block',
            backgroundColor: status === 'active' ? '#4CAF50' : status === 'executing' ? '#FF9800' : status === 'error' ? '#F44336' : '#666',
          }} />
          <span style={{ fontSize: 12, color: '#8b949e', textTransform: 'capitalize' }}>{status}</span>
        </div>
        <div style={{ fontSize: 11, color: '#8b949e', minHeight: 16 }}>
          {activity || 'Ready'}
        </div>
        {tooltip && (
          <div style={{ marginTop: 4, fontSize: 10, color: '#484f58', fontStyle: 'italic' }}>
            {tooltip}
          </div>
        )}
      </div>

      <div className="agent-handle agent-handle-target" data-handlepos="left" />
      <div className="agent-handle agent-handle-source" data-handlepos="right" />
    </div>
  );
};

export default AgentNode;
