import React from 'react';
import './AgentStatusBadge.css';

const AgentStatusBadge = ({ status, size = 20 }) => {
  // Define colors for different statuses
  const statusColors = {
    idle: '#9E9E9E',        // Gray
    thinking: '#FFC107',    // Amber
    executing: '#4CAF50',   // Green
    waiting: '#2196F3',     // Blue
    error: '#F44336',       // Red
    completed: '#8BC34A'    // Light Green
  };
  
  const getStatusColor = (agentStatus) => {
    return statusColors[agentStatus.toLowerCase()] || statusColors.idle;
  };
  
  // Define labels for different statuses
  const statusLabels = {
    idle: 'Idle',
    thinking: 'Thinking',
    executing: 'Executing',
    waiting: 'Waiting',
    error: 'Error',
    completed: 'Completed'
  };
  
  const statusLabel = statusLabels[status.toLowerCase()] || status.charAt(0).toUpperCase() + status.slice(1);
  const statusColor = getStatusColor(status);
  
  return (
    <div className="agent-status-badge" style={{
      height: `${size}px`,
      minWidth: `${size}px`,
      backgroundColor: statusColor,
      borderRadius: '4px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      color: 'white',
      fontSize: `${size * 0.3}px`,
      fontWeight: 'bold',
      boxShadow: '0 1px 3px rgba(0,0,0,0.2)',
      border: `2px solid white`,
      padding: '0 6px'
    }}>
      {statusLabel}
    </div>
  );
};

export default AgentStatusBadge;
