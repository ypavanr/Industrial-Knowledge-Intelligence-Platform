import React, { createContext, useContext, useState } from 'react';

const AppContext = createContext();

export const AppProvider = ({ children }) => {
  const [role, setRole] = useState('Plant Manager'); // Default role
  const [isSidebarOpen, setSidebarOpen] = useState(true);

  const roles = [
    'Plant Manager',
    'Maintenance Technician',
    'Compliance Officer',
    'Engineer'
  ];

  const toggleSidebar = () => setSidebarOpen(prev => !prev);

  return (
    <AppContext.Provider value={{ role, setRole, roles, isSidebarOpen, toggleSidebar }}>
      {children}
    </AppContext.Provider>
  );
};

export const useAppContext = () => useContext(AppContext);
