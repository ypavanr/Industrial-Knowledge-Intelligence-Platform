import React from 'react';
import { cn } from '../../utils/classnames';

export function Badge({ className, variant = 'default', ...props }) {
  const variants = {
    default: 'border-transparent bg-slate-800 text-slate-100',
    primary: 'border-transparent bg-blue-900/50 text-blue-300',
    success: 'border-transparent bg-emerald-900/50 text-emerald-300',
    warning: 'border-transparent bg-amber-900/50 text-amber-300',
    destructive: 'border-transparent bg-red-900/50 text-red-300',
    outline: 'text-slate-300 border-slate-700',
  };

  return (
    <div
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2',
        variants[variant],
        className
      )}
      {...props}
    />
  );
}
