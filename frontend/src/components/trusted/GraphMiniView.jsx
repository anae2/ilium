import React from "react";
import "./GraphMiniView.css";

const GraphMiniView = function(props) {
  const { data, options } = props;
  const { width = 200, height = 150, showLabels = true, highlightNodes = [], interactionMode = "view" } = options || {};

  // Extract nodes and edges from data
  const nodes = (data && data.nodes) ? data.nodes : [];
  const edges = (data && data.edges) ? data.edges : [];

  // If no data, show placeholder
  if (nodes.length === 0 && edges.length === 0) {
    return React.createElement("div", { className: "graph-mini-view", style: { width: width, height: height } },
      React.createElement("div", { className: "graph-placeholder" },
        React.createElement("div", { className: "graph-placeholder-icon" }, "📊"),
        React.createElement("div", { className: "graph-placeholder-text" }, "No graph data")
      )
    );
  }

  // Calculate viewbox to fit all nodes with some padding
  const calculateViewBox = function(nodes, width, height) {
    if (nodes.length === 0) return "0 0 " + width + " " + height;
    
    var xCoords = nodes.map(function(node) { return node.x || 0; });
    var yCoords = nodes.map(function(node) { return node.y || 0; });
    
    var minX = Math.min.apply(Math, xCoords);
    var maxX = Math.max.apply(Math, xCoords);
    var minY = Math.min.apply(Math, yCoords);
    var maxY = Math.max.apply(Math, yCoords);
    
    // Add padding
    var padding = 20;
    var viewBoxWidth = (maxX - minX) + 2 * padding;
    var viewBoxHeight = (maxY - minY) + 2 * padding;
    
    // Ensure minimum size
    var finalWidth = Math.max(viewBoxWidth, width);
    var finalHeight = Math.max(viewBoxHeight, height);
    
    return (minX - padding) + " " + (minY - padding) + " " + finalWidth + " " + finalHeight;
  };

  var viewBox = calculateViewBox(nodes, width, height);

  // Determine if we should show the graph or fallback to placeholder
  var shouldShowGraph = (nodes.length > 0) || (edges.length > 0);

  return React.createElement("div", { className: "graph-mini-view-container", style: { width: width, height: height } },
    React.createElement("div", { className: "graph-mini-view-header" },
      React.createElement("h4", null, "Knowledge Graph Preview"),
      React.createElement("small", null, nodes.length + " nodes, " + edges.length + " edges")
    ),
    React.createElement("div", { className: "graph-mini-view-content", style: { 
      width: "100%", 
      height: "100%", 
      position: "relative",
      overflow: "hidden"
    }},
      shouldShowGraph ? React.createElement("svg", { 
        viewBox: viewBox,
        width: "100%", 
        height: "100%", 
        preserveAspectRatio: "xMidYMid meet",
        className: "graph-svg",
        style: { 
          cursor: interactionMode === "pan" ? "grab" : "default",
          userSelect: "none"
        }
      },
        // Draw edges
        edges.map(function(edge, index) {
          return React.createElement("line", { 
            key: "edge-" + index,
            x1: (edge.source && edge.source.x) ? edge.source.x : 0,
            y1: (edge.source && edge.source.y) ? edge.source.y : 0,
            x2: (edge.target && edge.target.x) ? edge.target.x : 0,
            y2: (edge.target && edge.target.y) ? edge.target.y : 0,
            className: "graph-edge",
            stroke: "#999",
            strokeWidth: "1",
            opacity: "0.6",
            markerEnd: "url(#arrowhead)"
          });
        }),
        
        // Draw nodes
        nodes.map(function(node, index) {
          var isHighlighted = highlightNodes.indexOf(node.id) >= 0;
          var typeColor = getTypeColor(node.type);
          var nodeColor = isHighlighted ? "#4CAF50" : (node.color || typeColor);
          
          return React.createElement("g", { key: "node-" + index, className: "graph-node-group" },
            React.createElement("circle", {
              cx: node.x || 0,
              cy: node.y || 0,
              r: node.radius || 8,
              className: "graph-node",
              fill: nodeColor,
              stroke: isHighlighted ? "#fff" : "#333",
              strokeWidth: isHighlighted ? 2 : 1
            }),
            showLabels && node.label ? React.createElement("text", {
              x: node.x || 0,
              y: (node.y || 0) - 15,
              textAnchor: "middle",
              fontSize: "10",
              fill: "#333",
              className: "graph-node-label"
            }, node.label) : null
          );
        }),
        
        // Arrowhead marker for edges
        React.createElement("defs", null,
          React.createElement("marker", { 
            id: "arrowhead", 
            markerWidth: "6", 
            markerHeight: "4", 
            refX: "3", 
            refY: "2", 
            orient: "auto"
          },
            React.createElement("polygon", { points: "0 0, 6 2, 0 4", fill: "#999" })
          )
        )
      ) : React.createElement("div", { className: "graph-placeholder" },
        React.createElement("div", { className: "graph-placeholder-icon" }, "📊"),
        React.createElement("div", { className: "graph-placeholder-text" }, "No graph data")
      )
    )
  );
};

// Helper function to get color based on node type
function getTypeColor(type) {
  const typeColors = {
    'person': '#4CAF50',      // Green
    'organization': '#2196F3', // Blue
    'location': '#FF9800',    // Orange
    'concept': '#9C27B0',     // Purple
    'event': '#F44336',       // Red
    'artifact': '#607D8B',    // Blue Gray
    'default': '#757575'      // Gray
  };
  return typeColors[type.toLowerCase()] || typeColors.default;
};

export default GraphMiniView;
