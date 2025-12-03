/**
 * Helicopter icon - realistic top-down view (60x60)
 * Designed to point RIGHT (East) - nose on right, tail on left
 */
export const HelicopterIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 32 32" fill="none">
    {/* Main rotor disc (translucent) - centered over fuselage */}
    <ellipse
      cx="20"
      cy="16"
      rx="10"
      ry="10"
      fill={color}
      opacity="0.2"
      stroke={color}
      strokeWidth="0.5"
    />
    {/* Rotor blades */}
    <line x1="10" y1="16" x2="30" y2="16" stroke={color} strokeWidth="1.5" />
    <line x1="20" y1="6" x2="20" y2="26" stroke={color} strokeWidth="1.5" />
    {/* Fuselage - teardrop shape pointing right (nose on right) */}
    <path
      d="M26 16 Q26 12, 20 12 L14 14 Q12 16, 14 18 L20 20 Q26 20, 26 16 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Tail boom - extends to the left */}
    <rect
      x="4"
      y="15"
      width="10"
      height="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Tail fin - on the left */}
    <path
      d="M5 15 L2 12 L2 20 L5 17 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Tail rotor - on the left */}
    <ellipse cx="3" cy="16" rx="1" ry="3" fill={color} opacity="0.6" />
    {/* Cockpit glass - on the right (front) */}
    <ellipse cx="22" cy="16" rx="2.5" ry="2" fill="#87CEEB" opacity="0.7" />
    {/* Landing skids */}
    <rect x="16" y="11" width="8" height="0.8" fill="#333" rx="0.4" />
    <rect x="16" y="20.2" width="8" height="0.8" fill="#333" rx="0.4" />
  </svg>
);
