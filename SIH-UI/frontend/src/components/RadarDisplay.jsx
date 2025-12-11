import React, { useEffect, useRef } from 'react';
import { useRadarData } from '../hooks/useRadarData.js';

const RADIUS = 180;

const drawBackground = (ctx, center) => {
  ctx.save();
  ctx.clearRect(0, 0, 380, 380);
  ctx.translate(center, center);
  ctx.strokeStyle = 'rgba(0,255,0,0.3)';
  ctx.lineWidth = 1;
  for (let r = 50; r <= RADIUS; r += 50) {
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.stroke();
  }
  // axis markers
  const axes = [0, 90, 180, 270];
  axes.forEach((deg) => {
    const rad = (deg * Math.PI) / 180;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(Math.cos(rad) * RADIUS, Math.sin(rad) * RADIUS);
    ctx.stroke();
  });
  ctx.restore();
};

const RadarDisplay = () => {
  const canvasRef = useRef(null);
  const sweepRef = useRef(0);
  const { targets } = useRadarData();

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const center = canvas.width / 2;

    let anim;
    const render = () => {
      sweepRef.current = (sweepRef.current + 2) % 360;
      drawBackground(ctx, center);

      // sweep
      ctx.save();
      ctx.translate(center, center);
      const grad = ctx.createRadialGradient(0, 0, 0, 0, 0, RADIUS);
      grad.addColorStop(0, 'rgba(0,255,0,0.4)');
      grad.addColorStop(1, 'rgba(0,255,0,0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      const sweepRad = (sweepRef.current * Math.PI) / 180;
      ctx.moveTo(0, 0);
      ctx.arc(0, 0, RADIUS, sweepRad - 0.1, sweepRad + 0.1);
      ctx.closePath();
      ctx.fill();

      // targets
      targets.forEach((t) => {
        const rad = (t.angle * Math.PI) / 180;
        const dist = (t.distance / 300) * RADIUS;
        ctx.fillStyle = '#00ff00';
        ctx.beginPath();
        ctx.arc(Math.cos(rad) * dist, Math.sin(rad) * dist, 5, 0, Math.PI * 2);
        ctx.fill();
      });

      ctx.restore();
      anim = requestAnimationFrame(render);
    };

    render();
    return () => cancelAnimationFrame(anim);
  }, [targets]);

  return (
    <div className="panel relative h-full flex items-center justify-center">
      <div className="absolute inset-0 opacity-10 bg-[radial-gradient(circle_at_center,#00ff0044,transparent_60%)] pointer-events-none" />
      <canvas
        ref={canvasRef}
        width={380}
        height={380}
        className="mx-auto border border-slate-700 bg-slate-950 max-w-full"
      />
    </div>
  );
};

export default RadarDisplay;

