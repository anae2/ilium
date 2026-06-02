import React, { useEffect, useState, useCallback } from 'react';
import ReactFlow, {
  useNodesState, useEdgesState, addEdge, Background, Controls, MiniMap,
} from 'reactflow';
import 'reactflow/dist/style.css';
import AgentNode from './AgentNode';
import useAgentStore from '../../store/useAgentStore';
import useAGUIEvents from '../../hooks/useAGUIEvents';
import './WorkflowCanvas.css';

const nodeTypes = { agent: AgentNode };

const WorkflowCanvas = () => {
  const { daimons } = useAgentStore();
  const { events } = useAGUIEvents();
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  useEffect(() => {
    const daimonList = Object.values(daimons);
    setNodes(daimonList.map((d, i) => ({
      id: d.id,
      type: 'agent',
      position: { x: 100 + (i % 3) * 250, y: 80 + Math.floor(i / 3) * 180 },
      data: { label: d.name, type: d.type, status: d.status, activity: d.activity || 'Ready', tooltip: d.tooltip, color: d.color, glyph: d.glyph },
    })));
  }, [daimons, setNodes]);

  useEffect(() => {
    for (const evt of events.slice(-20)) {
      if (!evt.daimon) continue;
      const statusMap = { 'duty.dispatched': 'executing', 'daimon.activated': 'active', 'daimon.deactivated': 'inactive', 'daimon.error': 'error' };
      const newStatus = statusMap[evt.type];
      if (!newStatus) continue;
      setNodes(nds => nds.map(n => n.id === evt.daimon ? {
        ...n,
        data: { ...n.data, status: newStatus, activity: evt.type === 'duty.dispatched' ? `Handling: ${evt.eventType}` : n.data.activity },
      } : n));
    }
  }, [events, setNodes]);

  const onConnect = useCallback((connection) => {
    setEdges(eds => addEdge({ ...connection, id: `edge-${Date.now()}`, label: 'delegation', animated: true }, eds));
  }, [setEdges]);

  return (
    <div className="workflow-canvas-container">
      <div className="workflow-toolbar">
        <h3>Agent Workflow Canvas</h3>
        <p>Click a Daimon to view details. Drag to connect.</p>
      </div>
      <div style={{ flex: 1, minHeight: 400 }}>
        <ReactFlow
          nodes={nodes} edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          nodeTypes={nodeTypes}
          fitView
          minZoom={0.3} maxZoom={2}
          className="workflow-canvas"
          proOptions={{ hideAttribution: true }}
        >
          <Background color="#21262d" gap={20} />
          <Controls />
          <MiniMap nodeColor={n => n.data?.color || '#757575'} maskColor="rgba(0,0,0,0.7)" />
        </ReactFlow>
      </div>
    </div>
  );
};

export default WorkflowCanvas;
