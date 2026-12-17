import React from 'react';

export default function ConfidenceBar({ value = 0, label = 'Confidence', showPercentage = true }) {
  // Value can be 0..1 or 0..100
  const normalizedValue = value <= 1 ? Math.round(value * 100) : Math.round(value);

  const getColor = (pct) => {
    if (pct >= 85) return 'bg-red-500 text-red-400';
    if (pct >= 70) return 'bg-amber-500 text-amber-400';
    return 'bg-blue-500 text-blue-400';
  };

  const colorClass = getColor(normalizedValue);

  return (
    <div className="w-full">
      <div className="flex justify-between items-center text-xs mb-1">
        <span className="text-slate-400">{label}</span>
        {showPercentage && (
          <span className={`font-mono font-semibold ${colorClass.split(' ')[1]}`}>
            {normalizedValue}%
          </span>
        )}
      </div>
      <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
        <div
          className={`h-1.5 rounded-full transition-all duration-500 ${colorClass.split(' ')[0]}`}
          style={{ width: `${Math.min(Math.max(normalizedValue, 0), 100)}%` }}
        />
      </div>
    </div>
  );
}
