import React from 'react';
import { Outlet } from 'react-router-dom';
import { TopNav } from './TopNav';
import { Sidebar } from './Sidebar';
import { AppProvider } from '../context/AppContext';

export function AppLayout() {
  return (
    <AppProvider>
      <div className="flex h-screen w-full flex-col bg-white text-slate-900 font-sans overflow-hidden">
        <TopNav />
        <div className="flex flex-1 overflow-hidden">
          <Sidebar />
          <main className="flex-1 overflow-y-auto bg-white p-4 md:p-6 lg:p-8">
            <Outlet />
          </main>
        </div>
      </div>
    </AppProvider>
  );
}
