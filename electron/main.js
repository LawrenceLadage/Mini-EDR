const { app, BrowserWindow } = require('electron');
const { spawn, spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

let pyProc = null;

function findPython() {
  // 1. Try PATH-based names first
  const candidates = ['python3', 'python'];
  for (const cmd of candidates) {
    try {
      const result = spawnSync(cmd, ['--version'], { encoding: 'utf8', timeout: 3000 });
      if (result.status === 0) return cmd;
    } catch (_) {}
  }

  // 2. Windows: scan common install directories
  if (process.platform === 'win32') {
    const userProfile = process.env.USERPROFILE || os.homedir();
    const localAppData = process.env.LOCALAPPDATA || path.join(userProfile, 'AppData', 'Local');

    const windowsCandidates = [
      path.join(localAppData, 'Programs', 'Python', 'Python313', 'python.exe'),
      path.join(localAppData, 'Programs', 'Python', 'Python312', 'python.exe'),
      path.join(localAppData, 'Programs', 'Python', 'Python311', 'python.exe'),
      path.join(localAppData, 'Programs', 'Python', 'Python310', 'python.exe'),
      path.join(localAppData, 'Microsoft', 'WindowsApps', 'python.exe'),
      'C:\\Python313\\python.exe',
      'C:\\Python312\\python.exe',
      'C:\\Python311\\python.exe',
      'C:\\Python310\\python.exe',
    ];

    for (const p of windowsCandidates) {
      if (fs.existsSync(p)) {
        console.log(`[SENTINEL] Found Python at: ${p}`);
        return p;
      }
    }
  }

  console.error('[SENTINEL] Python not found. Install from https://www.python.org/downloads/');
  return null;
}

function startPython() {
  const script = path.join(__dirname, '../backend/agent.py');
  const pythonCmd = findPython();

  if (!pythonCmd) {
    console.error('[SENTINEL] Cannot start backend — Python not found.');
    return;
  }

  pyProc = spawn(pythonCmd, [script], { stdio: ['ignore', 'pipe', 'pipe'] });

  pyProc.stdout.on('data', (data) => {
    console.log(`[PYTHON]: ${data.toString().trim()}`);
  });

  pyProc.stderr.on('data', (data) => {
    console.error(`[PYTHON ERROR]: ${data.toString().trim()}`);
  });

  pyProc.on('error', (err) => {
    console.error(`[PYTHON LAUNCH ERROR]: ${err.message}`);
    console.error('Run setup.bat to install dependencies.');
  });

  pyProc.on('exit', (code) => {
    if (code !== 0 && code !== null) {
      console.error(`[PYTHON] Exited with code ${code}. Run setup.bat to install dependencies.`);
    }
  });
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: { contextIsolation: true }
  });
  win.loadFile(path.join(__dirname, '../frontend/index.html'));
}

app.whenReady().then(() => {
  startPython();
  setTimeout(createWindow, 1500);
});

app.on('will-quit', () => {
  if (pyProc) pyProc.kill();
});
