import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { LoadScript } from "@react-google-maps/api";
import "./index.css";
import App from "./App.tsx";
import { SimulationPage } from "./components/SimulationPage.tsx";
import { FlightDataPage } from "./components/flight-data/FlightDataPage.tsx";

const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || "";

function AppWithMaps() {
  if (!apiKey) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-900">
        <div className="p-8 text-center bg-yellow-50 border border-yellow-400 rounded-lg m-8 max-w-md">
          <p className="my-2 text-yellow-800">
            Error: Google Maps API key not configured.
          </p>
          <p className="my-2 text-yellow-800">
            Please add VITE_GOOGLE_MAPS_API_KEY to your .env file.
          </p>
        </div>
      </div>
    );
  }

  return (
    <LoadScript googleMapsApiKey={apiKey}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Navigate to="/map" replace />} />
          <Route path="/map" element={<App />} />
          <Route path="/analytics" element={<App />} />
          <Route path="/analytics/:runId" element={<App />} />
          <Route path="/scenarios" element={<App />} />
          <Route path="/flight-data" element={<FlightDataPage />} />
          <Route path="/flight-data/:tab" element={<FlightDataPage />} />
          <Route path="/simulation/:id" element={<SimulationPage />} />
        </Routes>
      </BrowserRouter>
    </LoadScript>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppWithMaps />
  </StrictMode>,
);
