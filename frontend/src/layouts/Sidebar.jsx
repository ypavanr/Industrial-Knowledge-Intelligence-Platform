import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Network, MessageSquare, Wrench, ShieldAlert, Lightbulb, FolderKanban, Settings } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import { cn } from '../utils/classnames';

const navItems = [
  { path: '/', label: 'Overview', icon: LayoutDashboard },
  { path: '/knowledge', label: 'Knowledge Graph', icon: Network },
  { path: '/copilot', label: 'Expert Copilot', icon: MessageSquare },
  { path: '/maintenance', label: 'Maintenance & RCA', icon: Wrench },
  { path: '/compliance', label: 'Compliance', icon: ShieldAlert },
  { path: '/insights', label: 'Lessons Learned', icon: Lightbulb },
  { path: '/library', label: 'Document Library', icon: FolderKanban },
];

export function Sidebar() {
  const { isSidebarOpen } = useAppContext();

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-20 mt-16 flex w-64 flex-col border-r border-slate-800 bg-slate-950 transition-transform duration-300 ease-in-out md:static md:mt-0 md:translate-x-0",
        isSidebarOpen ? "translate-x-0" : "-translate-x-full"
      )}
    >
      <div className="flex-1 overflow-y-auto py-4">
        <nav className="space-y-1 px-2">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                cn(
                  "group flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-slate-800 text-blue-400"
                    : "text-slate-400 hover:bg-slate-800/50 hover:text-slate-100"
                )
              }
            >
              <item.icon
                className={cn("mr-3 h-5 w-5 flex-shrink-0")}
                aria-hidden="true"
              />
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="border-t border-slate-800 p-4">
        <a href="#" className="group flex items-center rounded-md px-3 py-2 text-sm font-medium text-slate-400 hover:bg-slate-800/50 hover:text-slate-100">
          <Settings className="mr-3 h-5 w-5 flex-shrink-0" />
          Settings
        </a>
      </div>
    </aside>
  );
}
