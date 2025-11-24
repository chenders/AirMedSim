import { useEffect, useRef } from "react";
import type { SimulationEvent } from "../types";

interface EventsPanelProps {
  events: SimulationEvent[];
  currentTime: number;
}

/**
 * EventsPanel displays a chronological list of simulation events
 * Shows events up to the current simulation time with timestamps
 */
export function EventsPanel({ events, currentTime }: EventsPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const prevCountRef = useRef(0);

  // Filter events up to current time
  const visibleEvents = events
    .filter((e) => e.timestamp <= currentTime)
    .sort((a, b) => b.timestamp - a.timestamp) // Most recent first
    .slice(0, 100); // Limit to 100 most recent events

  // Auto-scroll to top when new events appear
  useEffect(() => {
    if (visibleEvents.length > prevCountRef.current && scrollRef.current) {
      scrollRef.current.scrollTo({ top: 0, behavior: "smooth" });
    }
    prevCountRef.current = visibleEvents.length;
  }, [visibleEvents.length]);

  /**
   * Format timestamp as hours:minutes:seconds
   */
  const formatTime = (hours: number): string => {
    const h = Math.floor(hours);
    const m = Math.floor((hours - h) * 60);
    const s = Math.floor(((hours - h) * 60 - m) * 60);
    return `${h.toString().padStart(2, "0")}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  };

  /**
   * Get icon for event type
   */
  const getEventIcon = (eventType: string): string => {
    switch (eventType) {
      case "transfer_requested":
        return "📞";
      case "ambulance_dispatched":
        return "🚨";
      case "ambulance_arrived_at_scene":
        return "📍";
      case "patient_loaded":
        return "🏥";
      case "ambulance_departed_scene":
        return "🚑";
      case "ambulance_arrived_at_hospital":
        return "🏥";
      case "transfer_completed":
        return "✅";
      case "ambulance_returned":
        return "🔄";
      default:
        return "•";
    }
  };

  /**
   * Get color for event type
   */
  const getEventColor = (eventType: string): string => {
    switch (eventType) {
      case "transfer_requested":
        return "text-blue-400";
      case "ambulance_dispatched":
        return "text-yellow-400";
      case "ambulance_arrived_at_scene":
      case "patient_loaded":
        return "text-green-400";
      case "ambulance_departed_scene":
        return "text-orange-400";
      case "transfer_completed":
        return "text-emerald-400";
      case "ambulance_returned":
        return "text-gray-400";
      default:
        return "text-gray-500";
    }
  };

  /**
   * Format event description
   */
  const getEventDescription = (event: SimulationEvent): string => {
    const type = event.event_type;

    switch (type) {
      case "transfer_requested":
        return `Transfer requested for patient ${event.patient_id || "Unknown"}`;
      case "ambulance_dispatched":
        return `${event.ambulance_id} dispatched to ${event.origin_hospital || "scene"}`;
      case "ambulance_arrived_at_scene":
        return `${event.ambulance_id} arrived at ${event.origin_hospital || "scene"}`;
      case "patient_loaded":
        return `Patient loaded into ${event.ambulance_id}`;
      case "ambulance_departed_scene":
        return `${event.ambulance_id} departed for ${event.destination_hospital || "hospital"}`;
      case "ambulance_arrived_at_hospital":
        return `${event.ambulance_id} arrived at ${event.destination_hospital || "hospital"}`;
      case "transfer_completed":
        return `Transfer completed (Wait: ${event.wait_time?.toFixed(1)}h, Total: ${event.total_time?.toFixed(1)}h)`;
      case "ambulance_returned":
        return `${event.ambulance_id} returned to base`;
      default:
        return type.replace(/_/g, " ");
    }
  };

  if (visibleEvents.length === 0) {
    return (
      <div className="bg-gray-700 rounded-xl p-6 shadow-lg border border-gray-600">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">Events</h3>
        <p className="text-gray-400 text-sm text-center py-8">
          No events yet. Start playback to see simulation events.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-gray-700 rounded-xl p-6 shadow-lg border border-gray-600 flex flex-col h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-100">Events</h3>
        <span className="text-sm text-gray-400">
          {visibleEvents.length}{" "}
          {visibleEvents.length === 100 ? "(latest)" : ""}
        </span>
      </div>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto space-y-2 [&::-webkit-scrollbar]:w-2 [&::-webkit-scrollbar-track]:bg-gray-800 [&::-webkit-scrollbar-track]:rounded [&::-webkit-scrollbar-thumb]:bg-gray-600 [&::-webkit-scrollbar-thumb]:rounded [&::-webkit-scrollbar-thumb:hover]:bg-gray-500"
      >
        {visibleEvents.map((event, index) => {
          const icon = getEventIcon(event.event_type);
          const color = getEventColor(event.event_type);
          const description = getEventDescription(event);

          return (
            <div
              key={`${event.timestamp}-${event.event_type}-${index}`}
              className="flex items-start gap-3 p-3 bg-gray-800 rounded-lg hover:bg-gray-750 transition-colors border border-gray-600"
            >
              <div className="flex-shrink-0 text-2xl leading-none mt-0.5">
                {icon}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-baseline gap-2 mb-1">
                  <span className="text-xs font-mono text-gray-400">
                    {formatTime(event.timestamp)}
                  </span>
                </div>
                <p className={`text-sm font-medium ${color}`}>{description}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
