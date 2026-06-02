#!/bin/bash
# Development script for Ilium - Default way to use opencode with Ilium

echo "🚀 Starting Ilium in Development Mode..."
echo "========================================"

# Change to the Ilium directory
cd "$(dirname "$0")"

# Start Ilium development
npm run dev

# Keep the script running until interrupted
wait