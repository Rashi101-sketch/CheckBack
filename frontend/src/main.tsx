import "@fontsource-variable/inter";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/instrument-serif/400-italic.css";
import "leaflet/dist/leaflet.css";
import "./index.css";
import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { applyStoredTheme } from "./lib/theme";
import Architecture from "./pages/Architecture";
import Console from "./pages/Console";
import Deck from "./pages/Deck";
import Family from "./pages/Family";
import Pendant from "./pages/Pendant";
import Lab from "./pages/Lab";
import Landing from "./pages/Landing";
import Proof from "./pages/Proof";
import Report from "./pages/Report";
import Story from "./pages/Story";

applyStoredTheme(); // light by default

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/console" element={<Console />} />
        <Route path="/architecture" element={<Architecture />} />
        <Route path="/pitch" element={<Deck />} />
        <Route path="/judge" element={<Story />} />
        <Route path="/story" element={<Story />} />
        <Route path="/proof" element={<Proof />} />
        <Route path="/lab" element={<Lab />} />
        <Route path="/report" element={<Report />} />
        <Route path="/pendant/:deviceId" element={<Pendant />} />
        <Route path="/family/:deviceId" element={<Family />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
);
