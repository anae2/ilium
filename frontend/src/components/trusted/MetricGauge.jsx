import React from "react";
import "./MetricGauge.css";

const MetricGauge = function(props) {
  const { value, options } = props;
  const { 
    label = "Metric",
    minValue = 0,
    maxValue = 100,
    formatValue = function(v) { return v; },
    showLabel = true,
    showValue = true,
    showTrack = true,
    thresholdValues = {}, // {warning: number, critical: number}
    thresholdColors = {}, // {warning: string, critical: string}
    size = 150
  } = options || {};

  // Calculate percentage
  var range = maxValue - minValue;
  var percentage = range === 0 ? 0 : ((value - minValue) / range) * 100;
  var clampedPercentage = Math.max(0, Math.min(100, percentage));

  // Determine color based on thresholds
  var getGaugeColor = function() {
    if (thresholdValues.critical !== undefined && value >= thresholdValues.critical) {
      return thresholdColors.critical || "#F44336"; // Red
    }
    if (thresholdValues.warning !== undefined && value >= thresholdValues.warning) {
      return thresholdColors.warning || "#FFC107"; // Amber
    }
    return "#4CAF50"; // Green (default)
  };

  var gaugeColor = getGaugeColor();
  var formattedValue = formatValue(value);

  return React.createElement("div", { className: "metric-gauge", style: { width: size, height: size * 1.2 } },
    showLabel ? React.createElement("div", { className: "metric-gauge-label" },
      React.createElement("h3", null, label)
    ) : null,
    React.createElement("div", { className: "metric-gauge-container" },
      showTrack ? React.createElement("div", { className: "metric-gauge-track" },
        React.createElement("div", { className: "metric-gauge-fill", style: { 
          width: clampedPercentage + "%",
          backgroundColor: gaugeColor,
          transition: "width 0.3s ease"
        } })
      ) : null,
      React.createElement("div", { className: "metric-gauge-overlay" },
        showValue ? React.createElement("div", { className: "metric-gauge-value" },
          React.createElement("div", { className: "metric-gauge-value-number" }, formattedValue),
          React.createElement("div", { className: "metric-gauge-value-unit" },
            value !== null && value !== undefined ? "" : "N/A"
          )
        ) : null
      )
    )
  );
};

export default MetricGauge;
