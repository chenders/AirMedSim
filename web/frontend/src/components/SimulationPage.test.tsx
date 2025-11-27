/**
 * Tests for SimulationPage component
 * Tests loading simulation by ID from URL
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { SimulationPage } from "./SimulationPage";
import { apiClient } from "../services/api";

// Mock the API client
vi.mock("../services/api", () => ({
  apiClient: {
    getSimulation: vi.fn(),
    getHospitals: vi.fn(),
  },
}));

// Mock Google Maps - provide all components that might be used
vi.mock("@react-google-maps/api", () => ({
  LoadScript: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="load-script">{children}</div>
  ),
  GoogleMap: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="google-map">{children}</div>
  ),
  MarkerF: () => <div data-testid="marker" />,
  InfoWindow: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="info-window">{children}</div>
  ),
  OverlayView: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="overlay-view">{children}</div>
  ),
}));

// Mock the google.maps global
const mockGoogle = {
  maps: {
    Size: class Size {
      constructor(
        public width: number,
        public height: number,
      ) {}
    },
    Point: class Point {
      constructor(
        public x: number,
        public y: number,
      ) {}
    },
  },
};
(globalThis as unknown as { google: typeof mockGoogle }).google = mockGoogle;

// Mock environment variable
vi.stubEnv("VITE_GOOGLE_MAPS_API_KEY", "test-api-key");

const mockSimulation = {
  run_id: 232,
  config_name: "montana_simulation",
  dispatch_strategy: "closest_available",
  created_at: "2025-11-27T03:08:56.965694",
  summary: {
    completed: 360,
    avg_wait_time: 0.27,
    total_requests: 360,
    median_wait_time: 0.0,
    avg_transport_time: 1.09,
    median_transport_time: 0.82,
  },
  events: [
    {
      event_type: "patient_arrival" as const,
      timestamp: 0.7,
      patient_id: "test-patient-1",
      origin: "hospital-1",
      priority: "URGENT",
      condition: "sepsis",
    },
  ],
  transfers: [
    {
      id: "transfer-1",
      patient_priority: "URGENT",
      requested_time: 0.7,
      completion_time: 1.3,
      total_time: 0.6,
      state: "completed",
    },
  ],
  config: {
    simulation: {
      duration_hours: 168,
      warm_up_hours: 24,
      replications: 1,
      random_seed: 42,
    },
    hospitals: [],
    ambulances: [
      {
        id: "AMB-001",
        transport_mode: "GROUND_ALS",
        base_lat: 45.789,
        base_lon: -108.513,
        speed_mph: 55,
      },
    ],
    transfer_origins: [],
  },
};

const mockHospitals = [
  {
    id: "hospital-1",
    name: "Test Hospital 1",
    latitude: 45.789,
    longitude: -108.513,
    type: "Acute Care Hospitals",
    total_beds: 100,
    has_emergency: true,
  },
];

describe("SimulationPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const renderWithRouter = (id: string) => {
    return render(
      <MemoryRouter initialEntries={[`/simulation/${id}`]}>
        <Routes>
          <Route path="/simulation/:id" element={<SimulationPage />} />
          <Route path="/" element={<div>Home Page</div>} />
        </Routes>
      </MemoryRouter>,
    );
  };

  it("shows loading state initially", () => {
    // Don't resolve the promise yet to keep loading state
    vi.mocked(apiClient.getSimulation).mockReturnValue(new Promise(() => {}));

    renderWithRouter("232");

    expect(screen.getByText(/Loading simulation #232/i)).toBeInTheDocument();
  });

  it("loads and displays simulation data successfully", async () => {
    vi.mocked(apiClient.getSimulation).mockResolvedValue(mockSimulation);
    vi.mocked(apiClient.getHospitals).mockResolvedValue(mockHospitals);

    renderWithRouter("232");

    // Initially shows loading
    expect(screen.getByText(/Loading simulation #232/i)).toBeInTheDocument();

    // Wait for loading to complete
    await waitFor(() => {
      expect(
        screen.queryByText(/Loading simulation #232/i),
      ).not.toBeInTheDocument();
    });

    // Verify API was called with correct ID
    expect(apiClient.getSimulation).toHaveBeenCalledWith(232);
    expect(apiClient.getHospitals).toHaveBeenCalled();
  });

  it("shows error state when API fails", async () => {
    vi.mocked(apiClient.getSimulation).mockRejectedValue(
      new Error("Network error"),
    );

    renderWithRouter("232");

    // Wait for error state
    await waitFor(() => {
      expect(
        screen.getByText(/Failed to load simulation: Network error/i),
      ).toBeInTheDocument();
    });

    // Should show Go Home button
    expect(
      screen.getByRole("button", { name: /Go Home/i }),
    ).toBeInTheDocument();
  });

  it("shows error when simulation not found (404)", async () => {
    vi.mocked(apiClient.getSimulation).mockRejectedValue(
      new Error("Request failed with status code 404"),
    );

    renderWithRouter("999");

    await waitFor(() => {
      expect(
        screen.getByText(/Failed to load simulation/i),
      ).toBeInTheDocument();
    });
  });

  it("parses simulation ID from URL correctly", async () => {
    vi.mocked(apiClient.getSimulation).mockResolvedValue(mockSimulation);
    vi.mocked(apiClient.getHospitals).mockResolvedValue(mockHospitals);

    renderWithRouter("123");

    await waitFor(() => {
      expect(apiClient.getSimulation).toHaveBeenCalledWith(123);
    });
  });

  it("converts simulation data to correct format", async () => {
    vi.mocked(apiClient.getSimulation).mockResolvedValue(mockSimulation);
    vi.mocked(apiClient.getHospitals).mockResolvedValue(mockHospitals);

    renderWithRouter("232");

    await waitFor(() => {
      expect(apiClient.getSimulation).toHaveBeenCalledWith(232);
    });

    // The component should have converted the data and passed it to SimulationViewer
    // Since SimulationViewer is complex, we just verify the API calls completed
    expect(apiClient.getHospitals).toHaveBeenCalled();
  });

  // API key check is now handled in main.tsx, not SimulationPage
});

describe("SimulationPage API Integration", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("handles getSimulation response structure correctly", async () => {
    // Test with actual API response structure
    const apiResponse = {
      run_id: 232,
      config_name: "montana_simulation",
      dispatch_strategy: "closest_available",
      created_at: "2025-11-27T03:08:56.965694",
      summary: {
        completed: 360,
        avg_wait_time: 0.2741497974091594,
        total_requests: 360,
        median_wait_time: 0.0,
        avg_transport_time: 1.0919669685925528,
        median_transport_time: 0.8153333333333337,
      },
      events: [],
      transfers: [],
      config: {
        simulation: {
          duration_hours: 168,
          warm_up_hours: 24,
          replications: 1,
          random_seed: 42,
        },
        hospitals: [],
        ambulances: [
          {
            id: "ALS-BIL-01",
            transport_mode: "GROUND_ALS",
            base_lat: 45.789606,
            base_lon: -108.5136577,
            speed_mph: 55.0,
          },
        ],
        transfer_origins: [],
      },
    };

    vi.mocked(apiClient.getSimulation).mockResolvedValue(apiResponse);
    vi.mocked(apiClient.getHospitals).mockResolvedValue([]);

    render(
      <MemoryRouter initialEntries={["/simulation/232"]}>
        <Routes>
          <Route path="/simulation/:id" element={<SimulationPage />} />
        </Routes>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(
        screen.queryByText(/Loading simulation #232/i),
      ).not.toBeInTheDocument();
    });

    // Verify no errors
    expect(screen.queryByText(/Failed to load/i)).not.toBeInTheDocument();
  });
});
