import { useEffect, useRef } from 'react';
import './AltimeterWidget.css';

const ArtificialHorizonWidget = ({ pitch, roll }) => {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(width, height) / 2;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    ctx.save();
    ctx.translate(centerX, centerY);
    ctx.rotate((roll * Math.PI) / 180);

    const pitchOffset = (pitch * radius) / 30;

    // Draw sky
    ctx.fillStyle = '#3399FF';
    ctx.fillRect(-radius, -radius - pitchOffset, radius * 2, radius);

    // Draw ground
    ctx.fillStyle = '#B85C38';
    ctx.fillRect(-radius, -pitchOffset, radius * 2, radius * 2);

    // Draw horizon line
    ctx.strokeStyle = '#0ff';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(-radius, -pitchOffset);
    ctx.lineTo(radius, -pitchOffset);
    ctx.stroke();

    // Draw pitch markers
    ctx.font = '10px monospace';
    ctx.fillStyle = '#0ff';
    ctx.textAlign = 'center';
    ctx.strokeStyle = '#0ff';
    ctx.lineWidth = 2;

    for (let i = -20; i <= 20; i += 10) {
      if (i === 0) continue;
      const y = -pitchOffset - (i * radius) / 30;

      ctx.beginPath();
      ctx.moveTo(-radius * 0.3, y);
      ctx.lineTo(-radius * 0.1, y);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(radius * 0.1, y);
      ctx.lineTo(radius * 0.3, y);
      ctx.stroke();

      ctx.fillText(Math.abs(i).toString(), -radius * 0.45, y + 4);
      ctx.fillText(Math.abs(i).toString(), radius * 0.45, y + 4);
    }

    ctx.restore();

    // Draw center crosshair
    ctx.strokeStyle = '#0ff';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(centerX - 30, centerY);
    ctx.lineTo(centerX - 10, centerY);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(centerX + 10, centerY);
    ctx.lineTo(centerX + 30, centerY);
    ctx.stroke();

    ctx.fillStyle = '#0ff';
    ctx.beginPath();
    ctx.arc(centerX, centerY, 3, 0, 2 * Math.PI);
    ctx.fill();

  }, [pitch, roll]);

  return (
    <div className="horizon-widget">
      <div className="widget-header">ARTIFICIAL HORIZON</div>
      <div className="widget-canvas-container">
        <canvas ref={canvasRef} width={400} height={400} />
      </div>
      <div className="widget-footer">
        <div className="widget-info">
          PITCH: {Math.round(pitch)}°  ROLL: {Math.round(roll)}°
        </div>
      </div>
    </div>
  );
};

export default ArtificialHorizonWidget;
