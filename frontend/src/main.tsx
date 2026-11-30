import "@fontsource-variable/inter";
import "leaflet/dist/leaflet.css";
import "./index.css";
import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Console from "./pages/Console";
import Family from "./pages/Family";
import Pendant from "./pages/Pendant";
import Judge from "./pages/Judge";
import Landing from "./pages/Landing";
import Proof from "./pages/Proof";
import Report from "./pages/Report";

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/console" element={<Console />} />
        <Route path="/judge" element={<Judge />} />
        <Route path="/proof" element={<Proof />} />
        <Route path="/report" element={<Report />} />
        <Route path="/pendant/:deviceId" element={<Pendant />} />
        <Route path="/family/:deviceId" element={<Family />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
);
