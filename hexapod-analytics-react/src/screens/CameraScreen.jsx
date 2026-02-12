import { useState } from 'react';
import axios from 'axios';
import './CameraScreen.css';

const CameraScreen = () => {
  const [ledBrightness, setLedBrightness] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const cameraStreamUrl = 'http://192.168.0.115/stream';

  const handleLedChange = async (value) => {
    setLedBrightness(value);
  };

  const handleLedChangeEnd = async (value) => {
    setIsLoading(true);
    try {
      await axios.get(`http://192.168.0.115/led?value=${Math.round(value)}`, {
        timeout: 3000
      });
    } catch (error) {
      console.error('Error setting LED brightness:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="camera-screen">
      <div className="stream-container">
        <img 
          src={cameraStreamUrl} 
          alt="Camera Stream" 
          className="camera-stream"
          onError={(e) => {
            e.target.style.display = 'none';
            e.target.nextSibling.style.display = 'flex';
          }}
          onLoad={(e) => {
            e.target.style.display = 'block';
            e.target.nextSibling.style.display = 'none';
          }}
        />
        <div className="stream-error">
          <span className="error-icon">📹</span>
          <p>Camera Not Connected</p>
          <small>Check ESP32 at {cameraStreamUrl}</small>
        </div>
      </div>

      <div className="led-controls">
        <div className="led-header">
          <div className="led-title">
            <span className="light-icon">💡</span>
            <span>LED Brightness</span>
          </div>
          <div className="led-value">
            {Math.round(ledBrightness)}
          </div>
        </div>
        <div className="led-slider-container">
          <span className="brightness-icon">🔅</span>
          <input
            type="range"
            min="0"
            max="255"
            value={ledBrightness}
            onChange={(e) => handleLedChange(Number(e.target.value))}
            onMouseUp={(e) => handleLedChangeEnd(Number(e.target.value))}
            onTouchEnd={(e) => handleLedChangeEnd(Number(e.target.value))}
            className="led-slider"
            disabled={isLoading}
          />
          <span className="brightness-icon">🔆</span>
        </div>
      </div>
    </div>
  );
};

export default CameraScreen;
