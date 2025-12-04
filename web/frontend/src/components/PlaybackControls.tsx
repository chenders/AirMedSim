import { formatTimeHM } from "../utils/formatters";

interface PlaybackControlsProps {
  isPlaying: boolean;
  currentTime: number;
  totalDuration: number;
  speed: number;
  onPlay: () => void;
  onPause: () => void;
  onReset: () => void;
  onSpeedChange: (speed: number) => void;
  onSeek: (time: number) => void;
}

/**
 * PlaybackControls component for simulation playback
 * Provides play/pause/reset, speed control, and timeline scrubbing
 */
export function PlaybackControls({
  isPlaying,
  currentTime,
  totalDuration,
  speed,
  onPlay,
  onPause,
  onReset,
  onSpeedChange,
  onSeek,
}: PlaybackControlsProps) {
  const progressPercent = (currentTime / totalDuration) * 100;

  const handleSeek = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newTime = parseFloat(e.target.value);
    onSeek(newTime);
  };

  const handleSpeedChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newSpeed = parseFloat(e.target.value);
    onSpeedChange(newSpeed);
  };

  return (
    <div
      className="bg-gray-700/50 p-3 rounded-lg border border-gray-600 text-white"
      data-testid="playback-controls"
    >
      {/* Controls row - responsive layout */}
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2 mb-3">
        {/* Play/Pause/Reset buttons - touch-friendly sizing */}
        <div className="flex gap-2">
          {!isPlaying ? (
            <button
              className="w-11 h-11 md:w-9 md:h-9 rounded-full border border-white/30 bg-[rgba(76,175,80,0.3)] text-white text-base md:text-sm cursor-pointer transition-all duration-150 flex items-center justify-center hover:bg-[rgba(76,175,80,0.5)] hover:scale-105 active:scale-95 touch-manipulation"
              onClick={onPlay}
              title="Play simulation"
              data-testid="play-button"
            >
              ▶
            </button>
          ) : (
            <button
              className="w-11 h-11 md:w-9 md:h-9 rounded-full border border-white/30 bg-[rgba(255,152,0,0.3)] text-white text-base md:text-sm cursor-pointer transition-all duration-150 flex items-center justify-center hover:bg-[rgba(255,152,0,0.5)] hover:scale-105 active:scale-95 touch-manipulation"
              onClick={onPause}
              title="Pause simulation"
              data-testid="pause-button"
            >
              ⏸
            </button>
          )}
          <button
            className="w-11 h-11 md:w-9 md:h-9 rounded-full border border-white/30 bg-[rgba(244,67,54,0.3)] text-white text-base md:text-sm cursor-pointer transition-all duration-150 flex items-center justify-center hover:bg-[rgba(244,67,54,0.5)] hover:scale-105 active:scale-95 touch-manipulation"
            onClick={onReset}
            title="Reset to start"
            data-testid="reset-button"
          >
            ⏮
          </button>
        </div>

        {/* Time display */}
        <div className="flex items-center gap-1 text-sm font-medium tabular-nums whitespace-nowrap">
          <span className="text-white">{formatTimeHM(currentTime)}</span>
          <span className="text-white/50">/</span>
          <span className="text-white/70">{formatTimeHM(totalDuration)}</span>
        </div>

        {/* Speed control */}
        <div className="flex items-center gap-1.5">
          <label
            htmlFor="speed-select"
            className="text-xs text-gray-400 hidden sm:inline"
          >
            Speed:
          </label>
          <select
            id="speed-select"
            value={speed}
            onChange={handleSpeedChange}
            data-testid="speed-select"
            className="px-2 py-2 md:py-1 rounded border border-gray-500 bg-gray-600 text-white text-xs font-medium cursor-pointer hover:bg-gray-500 focus:outline-none focus:border-gray-400 [&_option]:bg-gray-600 min-h-[44px] md:min-h-0"
          >
            <option value="1">1 min/s</option>
            <option value="2">2 min/s</option>
            <option value="5">5 min/s</option>
            <option value="10">10 min/s</option>
            <option value="30">30 min/s</option>
            <option value="60">1 hr/s</option>
          </select>
        </div>
      </div>

      {/* Timeline - taller on mobile for better touch targets */}
      <div
        className="relative h-3 md:h-2 bg-white/20 rounded overflow-hidden"
        data-testid="timeline"
      >
        <input
          type="range"
          min="0"
          max={totalDuration}
          step="0.1"
          value={currentTime}
          onChange={handleSeek}
          data-testid="timeline-slider"
          className="absolute left-0 top-1/2 -translate-y-1/2 w-full h-8 md:h-full opacity-0 cursor-pointer z-10 touch-manipulation"
          title={`Seek to ${formatTimeHM(currentTime)}`}
        />
        <div
          className="absolute left-0 top-0 h-full bg-gradient-progress rounded transition-[width] duration-100 ease-linear pointer-events-none"
          style={{ width: `${progressPercent}%` }}
        />
      </div>
    </div>
  );
}
