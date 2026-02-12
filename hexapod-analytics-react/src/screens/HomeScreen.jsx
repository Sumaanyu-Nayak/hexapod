import { useState, useEffect } from 'react';
import AltimeterWidget from '../widgets/AltimeterWidget';
import ArtificialHorizonWidget from '../widgets/ArtificialHorizonWidget';
import CompassWidget from '../widgets/CompassWidget';
import './HomeScreen.css';

const HomeScreen = () => {
  const [altitude, setAltitude] = useState(200);
  const [verticalSpeed, setVerticalSpeed] = useState(0);
  const [pitch, setPitch] = useState(10);
  const [roll, setRoll] = useState(5);
  const [heading, setHeading] = useState(60);
  const latitude = "53° 22' 20\" N";
  const longitude = "2° 14' 49\" W";

  // Simulate some movement (optional - remove in production)
  useEffect(() => {
    const interval = setInterval(() => {
      setAltitude(prev => prev + Math.random() * 2 - 1);
      setVerticalSpeed(Math.random() * 10 - 5);
      setPitch(prev => prev + Math.random() * 0.5 - 0.25);
      setRoll(prev => prev + Math.random() * 0.5 - 0.25);
      setHeading(prev => (prev + 0.5) % 360);
    }, 100);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="home-screen">
      <div className="widgets-container">
        <AltimeterWidget altitude={altitude} verticalSpeed={verticalSpeed} />
        <ArtificialHorizonWidget pitch={pitch} roll={roll} />
        <CompassWidget 
          heading={heading} 
          latitude={latitude} 
          longitude={longitude} 
        />
      </div>
    </div>
  );
};

export default HomeScreen;
