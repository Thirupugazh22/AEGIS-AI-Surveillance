import React from 'react';

export default function AlertBadge({ severity = 'Low' }) {
  const styles = {
    Critical: 'bg-red-500/15 border-red-500/30 text-red-400',
    High: 'bg-orange-500/15 border-orange-500/30 text-orange-400',
    Medium: 'bg-amber-500/15 border-amber-500/30 text-amber-400',
    Low: 'bg-blue-500/15 border-blue-500/30 text-blue-400',
  };

  const badgeStyle = styles[severity] || styles.Low;

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded border text-xs font-semibold uppercase tracking-wider ${badgeStyle}`}>
      {severity}
    </span>
  );
}
