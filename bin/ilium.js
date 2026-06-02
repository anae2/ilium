#!/usr/bin/env node

// Ilium CLI entry point
const { IliumCLI } = require('../src/cli');

// Create and run CLI
const cli = new IliumCLI();

// Handle shutdown signals
process.on('SIGINT', async () => {
  await cli.shutdown();
});

process.on('SIGTERM', async () => {
  await cli.shutdown();
});

// Run CLI
const ilium = new IliumCLI();
const args = process.argv.slice(2);
const command = args[0] || 'start'; // Default to 'start' if no command provided

(async () => {
  try {
    switch (command) {
      case 'start':
        await ilium.start();
        // Keep process running for start command
        break;
        
      case 'stop':
        await ilium.stop();
        break;
        
      case 'status':
        await ilium.status();
        break;
        
      case 'tasks':
        await ilium.tasks();
        break;
        
      case 'metrics':
        await ilium.metrics();
        break;
        
  case 'ui':
         if (!args[1]) {
           console.log('Error: UI command required');
           console.log('Usage: ilium ui "<command>"');
           process.exit(1);
         }
         
         const uiCommand = args.slice(1).join(' ');
         
         await ilium.initialize();
         // Publish UI command to MCP topic
         await ilium.connectorManager.publishUICommand(uiCommand);
         await ilium.connectorManager.disconnect();
         break;
         
       case 'add-task':
         if (!args[1]) {
           console.log('Error: Task description required');
           console.log('Usage: ilium add-task "<description>" [--type TYPE] [--priority PRIORITY]');
           process.exit(1);
         }
         
         const description = args[1];
         let type = 'feature';
         let priority = 'medium';
         
         // Parse options
         for (let i = 2; i < args.length; i++) {
           if (args[i] === '--type' && args[i + 1]) {
             type = args[i + 1];
             i++;
           } else if (args[i] === '--priority' && args[i + 1]) {
             priority = args[i + 1];
             i++;
           }
         }
         
         await ilium.addTask(description, type, priority);
         break;
         
       case 'help':
       default:
         ilium.help();
         break;
    }
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
})();