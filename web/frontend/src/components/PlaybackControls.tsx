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

  const formatTime = (hours: number): string => {
    const h = Math.floor(hours);
    const m = Math.floor((hours - h) * 60);
    return `${h}h ${m}m`;
  };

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
      className="bg-gray-700 p-6 rounded-xl shadow-lg border border-gray-600 text-white mb-6"
      data-testid="playback-controls"
    >
      <div className="flex items-center justify-between mb-4 gap-4 flex-wrap md:flex-col md:items-stretch">
        <div className="flex gap-2 md:justify-center">
          {!isPlaying ? (
            <button
              className="w-12 h-12 rounded-full border-2 border-white/30 bg-white/10 text-white text-xl cursor-pointer transition-all duration-200 ease-in-out flex items-center justify-center hover:bg-white/20 hover:border-white/60 hover:scale-105 active:scale-95 bg-[rgba(76,175,80,0.3)] border-[rgba(76,175,80,0.6)] hover:bg-[rgba(76,175,80,0.5)] md:w-11 md:h-11 md:text-lg"
              onClick={onPlay}
              title="Play simulation"
              data-testid="play-button"
            >
              ▶
            </button>
          ) : (
            <button
              className="w-12 h-12 rounded-full border-2 border-white/30 bg-white/10 text-white text-xl cursor-pointer transition-all duration-200 ease-in-out flex items-center justify-center hover:bg-white/20 hover:border-white/60 hover:scale-105 active:scale-95 bg-[rgba(255,152,0,0.3)] border-[rgba(255,152,0,0.6)] hover:bg-[rgba(255,152,0,0.5)] md:w-11 md:h-11 md:text-lg"
              onClick={onPause}
              title="Pause simulation"
              data-testid="pause-button"
            >
              ⏸
            </button>
          )}
          <button
            className="w-12 h-12 rounded-full border-2 border-white/30 bg-white/10 text-white text-xl cursor-pointer transition-all duration-200 ease-in-out flex items-center justify-center hover:bg-white/20 hover:border-white/60 hover:scale-105 active:scale-95 bg-[rgba(244,67,54,0.3)] border-[rgba(244,67,54,0.6)] hover:bg-[rgba(244,67,54,0.5)] md:w-11 md:h-11 md:text-lg"
            onClick={onReset}
            title="Reset to start"
            data-testid="reset-button"
          >
            ⏮
          </button>
        </div>

        <div className="flex items-center gap-2 text-xl font-semibold tabular-nums min-w-[180px] md:justify-center md:text-lg">
          <span className="text-white">{formatTime(currentTime)}</span>
          <span className="text-white/60">/</span>
          <span className="text-white/80">{formatTime(totalDuration)}</span>
        </div>

        <div className="flex items-center gap-2 md:justify-center">
          <label htmlFor="speed-select" className="text-sm font-medium">
            Speed:
          </label>
          <select
            id="speed-select"
            value={speed}
            onChange={handleSpeedChange}
            data-testid="speed-select"
            className="px-4 py-2 rounded-md border-2 border-gray-500 bg-gray-600 text-white text-base font-semibold cursor-pointer transition-all duration-200 ease-in-out hover:bg-gray-500 hover:border-gray-400 focus:outline-none focus:border-gray-300 [&_option]:bg-gray-600 [&_option]:text-white"
          >
            <option value="0.5">0.5x</option>
            <option value="1">1x</option>
            <option value="2">2x</option>
            <option value="5">5x</option>
            <option value="10">10x</option>
            <option value="20">20x</option>
          </select>
        </div>
      </div>

      <div
        className="relative h-2 bg-white/20 rounded overflow-hidden"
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
          className="absolute left-0 top-0 w-full h-full opacity-0 cursor-pointer z-10 hover:opacity-50"
          title={`Seek to ${formatTime(currentTime)}`}
        />
        <div
          className="absolute left-0 top-0 h-full bg-gradient-progress rounded transition-[width] duration-100 ease-linear pointer-events-none"
          style={{ width: `${progressPercent}%` }}
        />
      </div>
    </div>
  );
}
