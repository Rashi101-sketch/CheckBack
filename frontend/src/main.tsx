import "@fontsource-variable/inter";
import "leaflet/dist/leaflet.css";
import "./index.css";
import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Console from "./pages/Console";
import Family from "./pages/Family";
import Pendant from "./pages/Pendant";
import Placeholder from "./pages/Placeholder";

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/console" replace />} />
        <Route path="/console" element={<Console />} />
        <Route path="/judge" element={<Placeholder title="Judge mode" />} />
        <Route path="/proof" element={<Placeholder title="Same outage, three ways" />} />
        <Route path="/report" element={<Placeholder title="Outage report" />} />
        <Route path="/pendant/:deviceId" element={<Pendant />} />
        <Route path="/family/:deviceId" element={<Family />} />
        <Route path="*" element={<Navigate to="/console" replace />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
);
