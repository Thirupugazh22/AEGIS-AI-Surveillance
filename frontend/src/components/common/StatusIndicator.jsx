import React from 'react';

export default function StatusIndicator({ status = 'NORMAL', pulse = true, size = 'sm' }) {
  const normalized = status.toUpperCase();

  const styles = {
    NORMAL: {
      dot: 'bg-emerald-500',
      ping: 'bg-emerald-400',
      text: 'text-emerald-400',
      bg: 'bg-emerald-500/10 border-emerald-500/20'
    },
    ONLINE: {
      dot: 'bg-emerald-500',
      ping: 'bg-emerald-400',
      text: 'text-emerald-400',
      bg: 'bg-emerald-500/10 border-emerald-500/20'
    },
    WARNING: {
      dot: 'bg-amber-500',
      ping: 'bg-amber-400',
      text: 'text-amber-400',
      bg: 'bg-amber-500/10 border-amber-500/20'
    },
    CRITICAL: {
      dot: 'bg-red-500',
      ping: 'bg-red-400',
      text: 'text-red-400',
      bg: 'bg-red-500/10 border-red-500/20'
    },
    OFFLINE: {
      dot: 'bg-slate-500',
      ping: 'bg-slate-400',
      text: 'text-slate-400',
      bg: 'bg-slate-500/10 border-slate-500/20'
    },
    INFO: {
      dot: 'bg-blue-500',
      ping: 'bg-blue-400',
      text: 'text-blue-400',
      bg: 'bg-blue-500/10 border-blue-500/20'
    }
  };

  const activeStyle = styles[normalized] || styles.INFO;

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${activeStyle.bg} ${activeStyle.text}`}>
      <span className="relative flex h-2 w-2">
        {pulse && normalized !== 'OFFLINE' && (
          <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${activeStyle.ping}`} />
        )}
        <span className={`relative inline-flex rounded-full h-2 w-2 ${activeStyle.dot}`} />
      </span>
      {normalized}
    </span>
  );
}
