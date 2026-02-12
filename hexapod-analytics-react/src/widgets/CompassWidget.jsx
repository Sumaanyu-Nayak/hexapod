import { useEffect, useRef } from 'react';
import './AltimeterWidget.css';

const CompassWidget = ({ heading, latitude, longitude }) => {
  const canvasRef = useRef(null);

  const getCardinalDirection = (heading) => {
    const directions = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
    const index = Math.floor((heading + 22.5) / 45) % 8;
    return directions[index];
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(width, height) / 2 * 0.8;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    // Draw outer circle
    ctx.fillStyle = '#000';
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
    ctx.fill();

    ctx.strokeStyle = 'rgba(0, 255, 255, 0.5)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
    ctx.stroke();

    ctx.save();
    ctx.translate(centerX, centerY);
    ctx.rotate((-heading * Math.PI) / 180);

    // Draw degree markers
    ctx.font = '10px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    for (let i = 0; i < 360; i += 30) {
      ctx.save();
      ctx.rotate((i * Math.PI) / 180);

      const isCardinal = i % 90 === 0;
      const markerLength = isCardinal ? 15 : 10;

      ctx.strokeStyle = '#0ff';
      ctx.lineWidth = isCardinal ? 2 : 1;
      ctx.beginPath();
      ctx.moveTo(0, -radius);
      ctx.lineTo(0, -radius + markerLength);
      ctx.stroke();

      if (isCardinal) {
        const label = ['N', 'E', 'S', 'W'][i / 90];
        ctx.save();
        ctx.rotate((-i * Math.PI) / 180);
        ctx.fillStyle = '#0ff';
        ctx.font = 'bold 16px monospace';
        ctx.fillText(label, 0, -radius + markerLength + 12);
        ctx.restore();
      } else {
        ctx.save();
        ctx.rotate((-i * Math.PI) / 180);
        ctx.fillStyle = '#0ff';
        ctx.font = '10px monospace';
        ctx.fillText(i.toString(), 0, -radius + markerLength + 8);
        ctx.restore();
      }

      ctx.restore();
    }

    ctx.restore();

    // Draw north pointer
    ctx.fillStyle = '#f00';
    ctx.beginPath();
    ctx.moveTo(centerX, centerY - radius * 0.3);
    ctx.lineTo(centerX - 8, centerY - radius * 0.1);
    ctx.lineTo(centerX, centerY - radius * 0.15);
    ctx.lineTo(centerX + 8, centerY - radius * 0.1);
    ctx.closePath();
    ctx.fill();

    // Draw center dot
    ctx.fillStyle = '#0ff';
    ctx.beginPath();
    ctx.arc(centerX, centerY, 4, 0, 2 * Math.PI);
    ctx.fill();

  }, [heading]);

  return (
    <div className="compass-widget">
      <div className="widget-header">COMPASS</div>
      <div className="widget-canvas-container">
        <canvas ref={canvasRef} width={400} height={400} />
      </div>
      <div className="widget-footer">
        <div className="widget-heading">
          {Math.round(heading)}° {getCardinalDirection(heading)}
        </div>
        <div className="widget-coords">
          {latitude} {longitude}
        </div>
      </div>
    </div>
  );
};

export default CompassWidget;
