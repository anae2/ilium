import React, { useMemo } from 'react';
import useAgentStore from '../store/useAgentStore';

const NotificationCenter = () => {
  const { events, connectionStatus } = useAgentStore();

  const notifications = useMemo(() => {
    const result = [];
    for (let i = events.length - 1; i >= 0 && result.length < 8; i--) {
      const evt = events[i];
      if (['daimon.error', 'daimon.activated', 'duty.dispatched', 'memory.stored', 'daimon.soul_entry'].includes(evt.type)) {
        result.unshift({ ...evt, id: `${evt.type}-${evt.timestamp}-${i}` });
      }
    }
    return result;
  }, [events]);

  const statusColor = { connected: '#4CAF50', disconnected: '#F44336', error: '#FF9800' }[connectionStatus] || '#757575';

  return (
    <div className="notification-center">
      <div className="notification-header">
        <h3>Events</h3>
        <div className="connection-status">
          <span style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: statusColor, display: 'inline-block' }} />
          <span style={{ fontSize: 11, color: '#8b949e' }}>{connectionStatus}</span>
        </div>
      </div>
      <div className="notification-list">
        {notifications.length === 0 ? (
          <div className="notification-empty">No events yet</div>
        ) : (
          notifications.map(n => (
            <div key={n.id} className="notification">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 11, color: '#58a6ff', fontFamily: 'monospace' }}>{n.type}</span>
                <span style={{ fontSize: 10, color: '#484f58' }}>
                  {n.timestamp ? new Date(n.timestamp).toLocaleTimeString() : ''}
                </span>
              </div>
              {n.daimon && <span style={{ fontSize: 11, color: '#d29922' }}>{n.daimon}</span>}
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default NotificationCenter;
