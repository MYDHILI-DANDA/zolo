import React, { createContext, useContext, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";

export type ActiveModule = "sports" | "infant";

interface ModuleContextValue {
  activeModule: ActiveModule;
  setActiveModule: (mod: ActiveModule) => void;
  assistantOpen: boolean;
  setAssistantOpen: (open: boolean) => void;
  contextRefId: number | null;
  setContextRefId: (id: number | null) => void;
}

const ModuleContext = createContext<ModuleContextValue | undefined>(undefined);

export const ModuleProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const location = useLocation();
  const [activeModule, setActiveModule] = useState<ActiveModule>("sports");
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [contextRefId, setContextRefId] = useState<number | null>(null);

  useEffect(() => {
    if (location.pathname.startsWith("/infant")) {
      setActiveModule("infant");
      return;
    }
    if (location.pathname.startsWith("/sports")) {
      setActiveModule("sports");
      return;
    }
    if (user?.role === "parent" || user?.role === "infant_clinician") {
      setActiveModule("infant");
    } else if (user?.role === "sports_user" || user?.role === "sports_physio") {
      setActiveModule("sports");
    }
  }, [location.pathname, user?.role]);

  return (
    <ModuleContext.Provider
      value={{
        activeModule,
        setActiveModule,
        assistantOpen,
        setAssistantOpen,
        contextRefId,
        setContextRefId,
      }}
    >
      {children}
    </ModuleContext.Provider>
  );
};

export function useModule(): ModuleContextValue {
  const ctx = useContext(ModuleContext);
  if (!ctx) throw new Error("useModule must be used inside ModuleProvider");
  return ctx;
}
