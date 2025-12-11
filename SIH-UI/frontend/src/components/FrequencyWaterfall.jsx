import React, { useEffect, useRef } from 'react';
import { useRadarData } from '../hooks/useRadarData.js';

const FrequencyWaterfall = () => {
  const canvasRef = useRef(null);
  const { spectrum } = useRadarData();

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !spectrum || spectrum.length === 0) return;

    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;

    // Shift existing content down by 1 pixel
    const imageData = ctx.getImageData(0, 0, width, height - 1);
    ctx.putImageData(imageData, 0, 1);

    // Draw new line at top (y=0)
    // Map spectrum bins to canvas width
    const binWidth = width / spectrum.length;

    for (let i = 0; i < spectrum.length; i++) {
      const point = spectrum[i];
      const x = i * binWidth;
      const w = binWidth < 1 ? 1 : Math.ceil(binWidth); // Ensure at least 1px width
      
      // Color mapping: clear/blue -> green -> red based on amplitude (0-100+)
      // Normalized amplitude 0-1
      const amp = Math.min(point.amplitude / 100, 1);
      
      // Simple heatmap gradient
      // Low: dark blue/black
      // Mid: green
      // High: red
      let color;
      if (amp < 0.5) {
        // 0.0 -> 0.5 : rgb(0, 0, 0) -> rgb(0, 255, 0)
        const g = Math.floor((amp * 2) * 255);
        color = `rgb(0, ${g}, 0)`;
      } else {
        // 0.5 -> 1.0 : rgb(0, 255, 0) -> rgb(255, 0, 0)
        const v = (amp - 0.5) * 2;
        const r = Math.floor(v * 255);
        const g = Math.floor((1 - v) * 255);
        color = `rgb(${r}, ${g}, 0)`;
      }
      
      ctx.fillStyle = color;
      ctx.fillRect(Math.floor(x), 0, w, 1);
    }

  }, [spectrum]);

  return (
    <div className="panel h-full flex flex-col">
      <h3 className="text-lg font-semibold mb-2 text-matrix">Frequency Waterfall</h3>
      <div className="flex-1 bg-black border border-slate-700 rounded overflow-hidden relative">
         <canvas 
            ref={canvasRef} 
            width={300} 
            height={400}
            className="w-full h-full object-fill"
            style={{imageRendering: 'pixelated'}}
         />
      </div>
    </div>
  );
};

export default FrequencyWaterfall;
