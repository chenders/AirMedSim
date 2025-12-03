/**
 * Van/BLS icon - realistic top-down view (45x45)
 * Smaller van-style vehicle for BLS transport
 */
export const VanIcon = ({ color }: { color: string }) => (
  <svg width="45" height="45" viewBox="0 0 32 32" fill="none">
    {/* Main body - van shape */}
    <rect
      x="2"
      y="10"
      width="22"
      height="12"
      rx="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Cab/front section */}
    <path
      d="M24 12 L28 12 Q30 12, 30 14 L30 18 Q30 20, 28 20 L24 20 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Windshield */}
    <rect
      x="25"
      y="13"
      width="4"
      height="6"
      rx="1"
      fill="#87CEEB"
      opacity="0.8"
    />
    {/* Side windows */}
    <rect
      x="16"
      y="11"
      width="6"
      height="3"
      rx="0.5"
      fill="#87CEEB"
      opacity="0.5"
    />
    <rect
      x="16"
      y="18"
      width="6"
      height="3"
      rx="0.5"
      fill="#87CEEB"
      opacity="0.5"
    />
    {/* Side mirrors */}
    <rect x="26" y="10" width="1.2" height="1.5" fill="#333" rx="0.2" />
    <rect x="26" y="20.5" width="1.2" height="1.5" fill="#333" rx="0.2" />
    {/* Wheels */}
    <ellipse cx="7" cy="9" rx="2.5" ry="1.8" fill="#222" />
    <ellipse cx="7" cy="23" rx="2.5" ry="1.8" fill="#222" />
    <ellipse cx="20" cy="9" rx="2.5" ry="1.8" fill="#222" />
    <ellipse cx="20" cy="23" rx="2.5" ry="1.8" fill="#222" />
    {/* Wheel hubs */}
    <ellipse cx="7" cy="9" rx="1" ry="0.7" fill="#666" />
    <ellipse cx="7" cy="23" rx="1" ry="0.7" fill="#666" />
    <ellipse cx="20" cy="9" rx="1" ry="0.7" fill="#666" />
    <ellipse cx="20" cy="23" rx="1" ry="0.7" fill="#666" />
  </svg>
);
