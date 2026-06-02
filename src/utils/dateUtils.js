// Utility functions for date and time formatting

/**
 * Formats a timestamp to a human-readable string
 * @param {Date|number|string} date - The date to format
 * @returns {string} Formatted date string
 */
function formatTimestamp(date) {
  const d = new Date(date);
  return d.toLocaleString();
}

/**
 * Formats a timestamp to ISO string
 * @param {Date|number|string} date - The date to format
 * @returns {string} ISO formatted date string
 */
function formatTimestampISO(date) {
  const d = new Date(date);
  return d.toISOString();
}

/**
 * Gets the current timestamp in milliseconds
 * @returns {number} Current timestamp
 */
function getTimestamp() {
  return Date.now();
}

module.exports = {
  formatTimestamp,
  formatTimestampISO,
  getTimestamp
};