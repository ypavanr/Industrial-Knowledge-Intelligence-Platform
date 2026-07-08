import React from 'react';
import { Search, Bell, UserCircle, Menu } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { Button } from '../components/ui/Button';

export function TopNav() {
  const { role, setRole, roles, toggleSidebar } = useAppContext();

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-slate-800 bg-slate-950 px-4 shadow-sm">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={toggleSidebar} className="md:hidden">
          <Menu className="h-5 w-5" />
        </Button>
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-blue-600 text-white font-bold font-mono">UA</div>
          <span className="hidden text-lg font-semibold md:block tracking-tight">UnifiedAsset</span>
        </div>
      </div>

      <div className="flex flex-1 items-center justify-center px-6">
        <div className="relative w-full max-w-md hidden md:block">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search across documents, equipment, procedures... (Cmd+K)"
            className="h-9 w-full rounded-md border border-slate-700 bg-slate-900 pl-9 pr-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
      </div>

      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="relative">
          <Bell className="h-5 w-5 text-slate-300" />
          <span className="absolute right-2 top-2 flex h-2 w-2 rounded-full bg-orange-500"></span>
        </Button>
        
        <div className="relative flex items-center gap-2 border-l border-slate-800 pl-4">
          <select 
            value={role}
            onChange={(e) => setRole(e.target.value)}
            className="h-8 max-w-[150px] truncate rounded bg-slate-900 px-2 text-xs text-slate-300 border border-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            {roles.map(r => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
          <UserCircle className="h-6 w-6 text-slate-400" />
        </div>
      </div>
    </header>
  );
}
