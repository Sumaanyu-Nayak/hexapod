import { useState } from 'react';
import HomeScreen from './screens/HomeScreen';
import CameraScreen from './screens/CameraScreen';
import MapScreen from './screens/MapScreen';
import LidarScreen from './screens/LidarScreen';
import SettingsScreen from './screens/SettingsScreen';
import NavigationBar from './components/NavigationBar';
import './App.css';

function App() {
  const [selectedIndex, setSelectedIndex] = useState(0);

  const screens = [
    <HomeScreen key="home" />,
    <CameraScreen key="camera" />,
    <MapScreen key="map" />,
    <LidarScreen key="lidar" />,
    <SettingsScreen key="settings" />
  ];

  return (
    <div className="app">
      <div className="app-content">
        {screens[selectedIndex]}
      </div>
      <NavigationBar selectedIndex={selectedIndex} onSelect={setSelectedIndex} />
    </div>
  );
}

export default App;
