const { app, BrowserWindow } = require('electron');
const path = require('path');

function createWindow(){
  const w = new BrowserWindow({
    width: 980, height: 760,
    webPreferences: { contextIsolation: false, nodeIntegration: false }
  });
  w.loadFile(path.join(__dirname, 'index.html'));
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => { if(process.platform !== 'darwin') app.quit(); });