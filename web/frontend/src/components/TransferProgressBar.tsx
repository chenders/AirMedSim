import type { TransferStage } from "../types";
import { PROGRESS_STAGES, getProgressIndex } from "../constants/transfers";

interface TransferProgressBarProps {
  stage: TransferStage;
  isCompleted: boolean;
}

/**
 * TransferProgressBar displays a visual progress indicator for transfer lifecycle
 * Shows 6 stages as dots connected by lines, with active stage highlighted
 */
export function TransferProgressBar({
  stage,
  isCompleted,
}: TransferProgressBarProps) {
  const currentIndex = getProgressIndex(stage);

  return (
    <div className="w-full">
      {/* Progress bar container */}
      <div className="flex items-center justify-between relative">
        {/* Background line */}
        <div className="absolute left-0 right-0 h-0.5 bg-gray-600 top-1/2 -translate-y-1/2" />

        {/* Progress line (filled portion) */}
        <div
          className="absolute left-0 h-0.5 bg-green-500 top-1/2 -translate-y-1/2 transition-all duration-300"
          style={{
            width: `${(currentIndex / (PROGRESS_STAGES.length - 1)) * 100}%`,
          }}
        />

        {/* Stage dots */}
        {PROGRESS_STAGES.map((stageInfo, index) => {
          const isPast = index < currentIndex;
          const isCurrent = Math.floor(currentIndex) === index;
          const isInTransit = stage === "en_route_to_scene" && index === 1; // Show animation on dispatched dot when en route to scene

          return (
            <div
              key={stageInfo.key}
              className="relative z-10 flex flex-col items-center"
            >
              {/* Dot */}
              <div
                className={`
                  w-3 h-3 rounded-full border-2 transition-all duration-200
                  ${
                    isCompleted
                      ? "bg-green-500 border-green-400"
                      : isPast
                        ? "bg-green-500 border-green-400"
                        : isCurrent
                          ? "bg-yellow-400 border-yellow-300 animate-pulse"
                          : "bg-gray-700 border-gray-500"
                  }
                  ${isInTransit ? "animate-pulse" : ""}
                `}
              />
            </div>
          );
        })}
      </div>

      {/* Stage labels (abbreviated) */}
      <div className="flex items-center justify-between mt-1">
        {PROGRESS_STAGES.map((stageInfo, index) => {
          const isPast = index < currentIndex;
          const isCurrent = Math.floor(currentIndex) === index;

          return (
            <span
              key={`label-${stageInfo.key}`}
              className={`
                text-[9px] font-medium uppercase tracking-tight
                ${
                  isCompleted
                    ? "text-green-400"
                    : isPast
                      ? "text-green-400"
                      : isCurrent
                        ? "text-yellow-400"
                        : "text-gray-500"
                }
              `}
            >
              {stageInfo.shortLabel}
            </span>
          );
        })}
      </div>
    </div>
  );
}
