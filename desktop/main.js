const { app, BrowserWindow, Menu, shell } = require('electron');
const path = require('path');
const fs = require('fs');

// 单实例：重复启动时聚焦已有窗口
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.setAppUserModelId('com.qingying.player');

  let win = null;

  const statePath = () => path.join(app.getPath('userData'), 'window-state.json');

  function loadState() {
    try {
      return JSON.parse(fs.readFileSync(statePath(), 'utf8')) || {};
    } catch (e) {
      return {};
    }
  }

  function saveState() {
    if (!win) return;
    try {
      const b = win.getNormalBounds ? win.getNormalBounds() : win.getBounds();
      fs.writeFileSync(statePath(), JSON.stringify(b));
    } catch (e) {}
  }

  function createWindow() {
    const st = loadState();

    win = new BrowserWindow({
      width: Math.max(880, st.width || 1120),
      height: Math.max(600, st.height || 760),
      x: typeof st.x === 'number' ? st.x : undefined,
      y: typeof st.y === 'number' ? st.y : undefined,
      minWidth: 880,
      minHeight: 600,
      title: '轻英播放器',
      backgroundColor: '#0a0d12',
      show: false,
      autoHideMenuBar: true,
      icon: path.join(__dirname, 'assets', 'icon.ico'),
      webPreferences: {
        contextIsolation: true,
        nodeIntegration: false,
        sandbox: true,
        spellcheck: false,
        backgroundThrottling: false
      }
    });

    win.setMenuBarVisibility(false);
    win.loadFile(path.join(__dirname, 'app', 'index.html'));

    win.once('ready-to-show', () => win.show());

    // 只允许本地页面，禁止外部跳转
    win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    win.webContents.on('will-navigate', (e) => e.preventDefault());

    win.on('close', saveState);
    win.on('closed', () => { win = null; });
  }

  app.on('second-instance', () => {
    if (win) {
      if (win.isMinimized()) win.restore();
      win.focus();
    }
  });

  app.whenReady().then(() => {
    Menu.setApplicationMenu(null);
    createWindow();
    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) createWindow();
    });
  });

  app.on('window-all-closed', () => {
    app.quit();
  });
}
