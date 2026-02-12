import { useEffect, useRef, useState } from 'react';
import './LidarScreen.css';

const LidarScreen = () => {
  const canvasRef = useRef(null);
  const [scale, setScale] = useState(20);
  const [offsetX, setOffsetX] = useState(0);
  const [offsetY, setOffsetY] = useState(0);
  const [robotPos, setRobotPos] = useState({ x: 0, y: 0, theta: 0 });
  const [lidarPoints, setLidarPoints] = useState([]);
  const [trajectory, setTrajectory] = useState([{ x: 0, y: 0 }]);
  const [isPaused, setIsPaused] = useState(false);
  const [showGrid, setShowGrid] = useState(true);
  const [showTrajectory, setShowTrajectory] = useState(true);
  const [pointCount, setPointCount] = useState(360);

  // Simulate LIDAR scan data
  useEffect(() => {
    if (isPaused) return;

    const interval = setInterval(() => {
      // Simulate robot movement
      setRobotPos(prev => ({
        x: prev.x + Math.sin(prev.theta) * 0.05,
        y: prev.y + Math.cos(prev.theta) * 0.05,
        theta: prev.theta + 0.02
      }));

      // Generate simulated LIDAR points (360-degree scan)
      const points = [];
      const numPoints = pointCount;
      
      for (let i = 0; i < numPoints; i++) {
        const angle = (i / numPoints) * Math.PI * 2;
        const baseDistance = 3 + Math.random() * 2;
        
        // Create some "walls" in the environment
        let distance = baseDistance;
        if (Math.abs(Math.sin(angle * 3)) > 0.8) {
          distance = 2 + Math.random() * 0.5;
        }
        if (Math.abs(Math.cos(angle * 2)) > 0.9) {
          distance = 4 + Math.random() * 0.5;
        }
        
        points.push({
          angle: angle + robotPos.theta,
          distance: distance,
          intensity: Math.random() * 100
        });
      }
      
      setLidarPoints(points);

      // Update trajectory (keep last 200 points)
      setTrajectory(prev => {
        const newTrajectory = [...prev, { x: robotPos.x, y: robotPos.y }];
        return newTrajectory.slice(-200);
      });
    }, 50);

    return () => clearInterval(interval);
  }, [isPaused, robotPos.theta, pointCount]);

  // Draw on canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    const centerX = width / 2 + offsetX;
    const centerY = height / 2 + offsetY;

    // Clear canvas
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, width, height);

    // Draw grid
    if (showGrid) {
      ctx.strokeStyle = 'rgba(0, 255, 255, 0.1)';
      ctx.lineWidth = 1;
      
      const gridSize = 1 * scale; // 1 meter grid
      for (let x = centerX % gridSize; x < width; x += gridSize) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = centerY % gridSize; y < height; y += gridSize) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }
      
      // Draw axes
      ctx.strokeStyle = 'rgba(0, 255, 255, 0.3)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(centerX, 0);
      ctx.lineTo(centerX, height);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, centerY);
      ctx.lineTo(width, centerY);
      ctx.stroke();
    }

    // Draw trajectory
    if (showTrajectory && trajectory.length > 1) {
      ctx.strokeStyle = 'rgba(255, 165, 0, 0.5)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      trajectory.forEach((point, i) => {
        const x = centerX + point.x * scale;
        const y = centerY - point.y * scale;
        if (i === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      });
      ctx.stroke();
    }

    // Draw LIDAR points
    lidarPoints.forEach(point => {
      const x = centerX + (robotPos.x + Math.cos(point.angle) * point.distance) * scale;
      const y = centerY - (robotPos.y + Math.sin(point.angle) * point.distance) * scale;
      
      const alpha = point.intensity / 100;
      ctx.fillStyle = `rgba(0, 255, 255, ${alpha * 0.8})`;
      ctx.fillRect(x - 1, y - 1, 2, 2);
    });

    // Draw robot
    const robotX = centerX + robotPos.x * scale;
    const robotY = centerY - robotPos.y * scale;
    
    // Robot body
    ctx.fillStyle = '#f00';
    ctx.beginPath();
    ctx.arc(robotX, robotY, 6, 0, Math.PI * 2);
    ctx.fill();
    
    // Robot direction indicator
    ctx.strokeStyle = '#f00';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(robotX, robotY);
    ctx.lineTo(
      robotX + Math.sin(robotPos.theta) * 15,
      robotY - Math.cos(robotPos.theta) * 15
    );
    ctx.stroke();

    // Draw info text
    ctx.fillStyle = '#0ff';
    ctx.font = '12px monospace';
    ctx.fillText(`Points: ${lidarPoints.length}`, 10, 20);
    ctx.fillText(`Position: (${robotPos.x.toFixed(2)}, ${robotPos.y.toFixed(2)})`, 10, 40);
    ctx.fillText(`Heading: ${(robotPos.theta * 180 / Math.PI % 360).toFixed(1)}°`, 10, 60);
    ctx.fillText(`Scale: ${scale.toFixed(0)}x`, 10, 80);

  }, [lidarPoints, robotPos, trajectory, scale, offsetX, offsetY, showGrid, showTrajectory]);

  const handleReset = () => {
    setScale(20);
    setOffsetX(0);
    setOffsetY(0);
    setRobotPos({ x: 0, y: 0, theta: 0 });
    setTrajectory([{ x: 0, y: 0 }]);
  };

  return (
    <div className="lidar-screen">
      <div className="lidar-canvas-container">
        <canvas ref={canvasRef} width={1200} height={700} />
      </div>
      
      <div className="lidar-controls">
        <div className="control-group">
          <button 
            className={`control-btn ${isPaused ? '' : 'active'}`}
            onClick={() => setIsPaused(!isPaused)}
          >
            {isPaused ? '▶️ Resume' : '⏸️ Pause'}
          </button>
          <button className="control-btn" onClick={handleReset}>
            🔄 Reset
          </button>
        </div>

        <div className="control-group">
          <label>
            <input 
              type="checkbox" 
              checked={showGrid} 
              onChange={(e) => setShowGrid(e.target.checked)}
            />
            <span>Grid</span>
          </label>
          <label>
            <input 
              type="checkbox" 
              checked={showTrajectory} 
              onChange={(e) => setShowTrajectory(e.target.checked)}
            />
            <span>Trajectory</span>
          </label>
        </div>

        <div className="control-group">
          <span className="control-label">Zoom:</span>
          <button className="control-btn-small" onClick={() => setScale(s => Math.max(5, s - 5))}>−</button>
          <span className="control-value">{scale}x</span>
          <button className="control-btn-small" onClick={() => setScale(s => Math.min(50, s + 5))}>+</button>
        </div>

        <div className="control-group">
          <span className="control-label">Points:</span>
          <button className="control-btn-small" onClick={() => setPointCount(p => Math.max(36, p - 36))}>−</button>
          <span className="control-value">{pointCount}</span>
          <button className="control-btn-small" onClick={() => setPointCount(p => Math.min(720, p + 36))}>+</button>
        </div>

        <div className="control-group">
          <span className="control-label">Pan:</span>
          <button className="control-btn-small" onClick={() => setOffsetY(o => o - 20)}>↑</button>
          <button className="control-btn-small" onClick={() => setOffsetY(o => o + 20)}>↓</button>
          <button className="control-btn-small" onClick={() => setOffsetX(o => o - 20)}>←</button>
          <button className="control-btn-small" onClick={() => setOffsetX(o => o + 20)}>→</button>
        </div>
      </div>
    </div>
  );
};

export default LidarScreen;
