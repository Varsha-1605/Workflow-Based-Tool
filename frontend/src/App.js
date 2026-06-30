import React, { useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "sonner";
import WorkflowsPage from "@/pages/WorkflowsPage";
import EditorPage from "@/pages/EditorPage";
import SharedView from "@/pages/SharedView";
import { useThemeStore } from "@/store/themeStore";

function ThemeBootstrap({ children }) {
  const theme = useThemeStore((s) => s.theme);
  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") root.classList.add("dark");
    else root.classList.remove("dark");
  }, [theme]);
  return children;
}

function App() {
  return (
    <ThemeBootstrap>
      <div className="App h-screen w-screen">
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Navigate to="/workflows" replace />} />
            <Route path="/workflows" element={<WorkflowsPage />} />
            <Route path="/workflows/:id" element={<EditorPage />} />
            <Route path="/shared/:token" element={<SharedView />} />
          </Routes>
        </BrowserRouter>
        <Toaster richColors position="bottom-right" />
      </div>
    </ThemeBootstrap>
  );
}

export default App;
