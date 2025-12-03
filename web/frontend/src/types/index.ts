/**
 * TypeScript type definitions for AirMedSim web visualization
 *
 * Types are organized by domain and re-exported here for backwards compatibility.
 */

// Hospital types
export type { Hospital } from "./hospital";

// Ambulance types
export type {
  ServiceType,
  FlightPhase,
  VehicleType,
  AmbulanceStatus,
  Ambulance,
} from "./ambulance";

// Simulation types
export type {
  SimulationEvent,
  SimulationResults,
  SimulationConfig,
  SavedSimulation,
} from "./simulation";

// Animation types
export type {
  Position,
  AmbulanceState,
  AnimationState,
  TimeSeriesDataPoint,
  SimulationMetrics,
} from "./animation";

// Transfer types
export type {
  TransferStage,
  AircraftTelemetry,
  TransferState,
} from "./transfer";

// Analytics types
export type {
  CostParameters,
  CostBreakdown,
  CostAnalysisResult,
  PolicyComparison,
  AnalyticsKPIs,
  AnalyticsSummaryRun,
} from "./analytics";

// Scenario types
export type {
  DispatchStrategy,
  ScenarioConfig,
  ScenarioListItem,
  ScenarioComparisonResult,
  ScenarioRunRequest,
} from "./scenario";
