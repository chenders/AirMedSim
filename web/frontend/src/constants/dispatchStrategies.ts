/**
 * Dispatch strategy options for simulation scenarios
 */

import type { DispatchStrategy } from "../types";

export interface DispatchStrategyOption {
  value: DispatchStrategy;
  label: string;
  description: string;
}

export const DISPATCH_STRATEGIES: DispatchStrategyOption[] = [
  {
    value: "closest_available",
    label: "Closest Available",
    description: "Dispatch the nearest available ambulance to each request",
  },
  {
    value: "priority_weighted",
    label: "Priority Weighted",
    description: "Prioritize critical cases with dedicated resources",
  },
  {
    value: "load_balancing",
    label: "Load Balancing",
    description: "Distribute load evenly across available resources",
  },
];
