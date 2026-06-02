import React, { useEffect, useState } from 'react';
import useAgentStore from '../../store/useAgentStore';
import './AgentStatusPanel.css';

const AgentStatusPanel = ({ agentId }) => {
  const { agents } = useAgentStore((state) => state);
  const [agentData, setAgentData] = useState(null);
  const [logs, setLogs] = useState([]);
  const [metrics, setMetrics] = useState({});

  useEffect(() => {
    // Subscribe to agent updates
    const agent = agents[agentId];
    if (agent) {
      setAgentData(agent);
      
      // Initialize some basic logs and metrics
      setLogs([
        { timestamp: new Date().toISOString(), message: `Agent ${agentId} initialized`, type: 'info' },
        { timestamp: new Date(Date.now() - 10000).toISOString(), message: `Waiting for task assignment`, type: 'info' }
      ]);
      
      setMetrics({
        tasksCompleted: Math.floor(Math.random() * 10),
        averageResponseTime: `${Math.floor(Math.random() * 500) + 100}ms`,
        successRate: `${Math.floor(Math.random() * 20) + 80}%`,
        tokensUsed: Math.floor(Math.random() * 10000)
      });
    }
  }, [agents, agentId]);

  if (!agentData) {
    return (
      <div className="agent-status-panel">
        <div className="panel-header">
          <h3>Agent Status Panel</h3>
          <p>Select an agent from the workflow canvas to view details</p>
        </div>
      </div>
    );
  }

  const { label, type, status, activity, tooltip } = agentData;

  // Define colors for different agent types
  const typeColors = {
    'coding': '#4CAF50',
    'research': '#2196F3',
    'quality': '#FF9800',
    'architecture': '#9C27B0',
    'orchestration': '#F44336',
    'memory': '#607D8B',
    'default': '#757575'
  };

  const getTypeColor = (agentType) => {
    return typeColors[agentType.toLowerCase()] || typeColors.default;
  };

  const typeColor = getTypeColor(type);

  return (
    <div className="agent-status-panel">
      <div className="panel-header" style={{ borderBottom: `2px solid ${typeColor}` }}>
        <h3>{label} ({agentId})</h3>
        <div className="agent-type-badge" style={{ backgroundColor: typeColor }}>
          {type}
        </div>
      </div>
      
      <div className="panel-content">
        <div className="agent-overview">
          <div className="overview-item">
            <span className="label">Status:</span>
            <span className="value">{status.charAt(0).toUpperCase() + status.slice(1)}</span>
          </div>
          <div className="overview-item">
            <span className="label">Current Activity:</span>
            <span className="value">{activity}</span>
          </div>
          <div className="overview-item">
            <span className="label">Tooltip:</span>
            <span className="value">{tooltip}</span>
          </div>
        </div>
        
        <div className="section">
          <h4>Activity Log</h4>
          <div className="log-container">
            {logs.map((log, index) => (
              <div key={index} className={`log-entry log-${log.type}`}>
                <div className="log-time">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </div>
                <div className="log-message">
                  {log.message}
                </div>
              </div>
            ))}
          </div>
        </div>
        
        <div className="section">
          <h4>Performance Metrics</h4>
          <div className="metrics-grid">
            <div className="metric-card">
              <div className="metric-label">Tasks Completed</div>
              <div className="metric-value">{metrics.tasksCompleted}</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Avg Response Time</div>
              <div className="metric-value">{metrics.averageResponseTime}</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Success Rate</div>
              <div className="metric-value">{metrics.successRate}</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Tokens Used</div>
              <div className="metric-value">{metrics.tokensUsed}</div>
            </div>
          </div>
        </div>
        
        <div className="section">
          <h4>Agent Controls</h4>
          <div className="control-buttons">
            <button className="btn-control" onClick={() => console.log(`Ping agent ${agentId}`)}>
              Ping Agent
            </button>
            <button className="btn-control" onClick={() => console.log(`Get detailed logs for ${agentId}`)}>
              Get Logs
            </button>
            <button className="btn-control" onClick={() => console.log(`Reset agent ${agentId}`)}>
              Reset Agent
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentStatusPanel;
