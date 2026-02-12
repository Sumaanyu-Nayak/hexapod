import { useEffect, useRef } from 'react';
import './AltimeterWidget.css';

const AltimeterWidget = ({ altitude, verticalSpeed }) => {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    // Draw scale markers
    ctx.strokeStyle = '#0ff';
    ctx.lineWidth = 2;
    ctx.fillStyle = '#0ff';
    ctx.font = '12px monospace';
    ctx.textAlign = 'left';

    for (let i = 160; i <= 260; i += 10) {
      const y = height * (1 - (i - 160) / 100);
      
      ctx.beginPath();
      ctx.moveTo(width * 0.1, y);
      ctx.lineTo(width * 0.3, y);
      ctx.stroke();

      ctx.fillText(i.toString(), width * 0.35, y + 4);
    }

    // Draw altitude indicator
    const altY = height * (1 - (altitude - 160) / 100);
    
    ctx.fillStyle = 'rgba(0, 255, 255, 0.3)';
    ctx.fillRect(width * 0.05, altY - 15, width * 0.9, 30);
    
    ctx.strokeStyle = '#0ff';
    ctx.strokeRect(width * 0.05, altY - 15, width * 0.9, 30);

    ctx.fillStyle = '#0ff';
    ctx.font = 'bold 18px monospace';
    ctx.textAlign = 'left';
    ctx.fillText(Math.round(altitude).toString(), width * 0.15, altY + 6);

  }, [altitude]);

  return (
    <div className="altimeter-widget">
      <div className="widget-header">ALTIMETER</div>
      <div className="widget-canvas-container">
        <canvas ref={canvasRef} width={300} height={400} />
      </div>
      <div className="widget-footer">
        <div className="widget-unit">UNIT: M</div>
        <div className="widget-value">
          {verticalSpeed >= 0 ? '+' : ''}{Math.round(verticalSpeed).toString().padStart(4, '0')}m/min
        </div>
      </div>
    </div>
  );
};

export default AltimeterWidget;
