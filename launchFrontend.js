// launchFrontend.js
// ---------------------------------------------------------------
// Simple front‑end launcher for the Ilium UI
// ---------------------------------------------------------------
const { spawn } = require('child_process');
const path = require('path');

const frontendDir = path.join(__dirname, 'frontend');

// Run `npm install` the first time (no‑op on subsequent runs)
const npmInstall = spawn('npm', ['install'], {
  cwd: frontendDir,
  stdio: 'inherit',
  shell: true,
});

npmInstall.on('close', (code) => {
  if (code !== 0) {
    console.error('[frontend] npm install failed.');
    process.exit(code);
  }

  // After packages are installed, start the dev server
  console.log('[frontend] Starting React dev server (http://localhost:3000)...');
  const devServer = spawn('npm', ['start'], {
    cwd: frontendDir,
    stdio: 'inherit',
    shell: true,
  });

  // Forward termination signals so the dev server shuts down cleanly
  const shutdown = () => {
    console.log('\n[frontend] Shutting down...');
    devServer.kill('SIGINT');
    process.exit(0);
  };
  process.on('SIGINT', shutdown);
  process.on('SIGTERM', shutdown);
});
