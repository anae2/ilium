import React from "react";
import "./ConversationThread.css";

const ConversationThread = function(props) {
  const { messages, options } = props;
  const { showTimestamps = true, showSender = true, maxMessages = 50, groupBySender = false } = options || {};

  // Sort messages by timestamp (oldest first) and limit
  const sortedMessages = [...messages]
    .sort(function(a, b) {
      const timeA = a.timestamp ? new Date(a.timestamp).getTime() : 0;
      const timeB = b.timestamp ? new Date(b.timestamp).getTime() : 0;
      return timeA - timeB; // Ascending (oldest first)
    })
    .slice(0, maxMessages);

  if (sortedMessages.length === 0) {
    return React.createElement("div", { className: "conversation-thread empty" },
      React.createElement("div", { className: "conversation-thread-content" },
        React.createElement("p", null, "No messages to display")
      )
    );
  }

  const formatDate = function(timestamp) {
    if (!timestamp) return "Unknown";
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], {hour: "2-digit", minute:"2-digit"});
  };

  return React.createElement("div", { className: "conversation-thread" },
    React.createElement("div", { className: "conversation-thread-header" },
      React.createElement("h3", null, "Conversation Thread"),
      React.createElement("p", { className: "conversation-thread-subtitle" },
        "Showing ", sortedMessages.length, " message", sortedMessages.length !== 1 ? "s" : ""
      )
    ),
    React.createElement("div", { className: "conversation-thread-content" },
      React.createElement("div", { className: "messages" },
        sortedMessages.map(function(message, index) {
          const { content, sender, timestamp } = message;
          return React.createElement("div", { 
            key: index, 
            className: "message message-" + (sender || "unknown") 
          },
            showSender && sender && React.createElement("div", { className: "message-sender" },
              React.createElement("strong", null, sender),
              showTimestamps && React.createElement("span", { className: "message-time" },
                " ", formatDate(timestamp)
              )
            ),
            React.createElement("div", { className: "message-content" },
              React.createElement("p", null, content)
            ),
            !showSender && showTimestamps && React.createElement("div", { className: "message-time-only" },
              React.createElement("small", null, formatDate(timestamp))
            )
          );
        })
      )
    )
  );
};

export default ConversationThread;
