/**
 * Ground ambulance icon - realistic top-down view (50x50)
 * Box-style ALS ambulance with medical cross and emergency lights
 */
export const AmbulanceIcon = ({ color }: { color: string }) => (
  <svg width="50" height="50" viewBox="0 0 32 32" fill="none">
    {/* Main body - box ambulance shape */}
    <rect
      x="2"
      y="9"
      width="24"
      height="14"
      rx="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Cab section - slightly narrower */}
    <path
      d="M26 11 L30 11 Q31 11, 31 12 L31 20 Q31 21, 30 21 L26 21 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Windshield */}
    <rect
      x="27"
      y="12"
      width="3"
      height="8"
      rx="1"
      fill="#87CEEB"
      opacity="0.8"
    />
    {/* Emergency lights on roof */}
    <rect x="20" y="14" width="4" height="1.5" fill="#FF0000" rx="0.5" />
    <rect x="20" y="16.5" width="4" height="1.5" fill="#0066FF" rx="0.5" />
    {/* Medical cross on roof */}
    <rect x="8" y="14.5" width="8" height="3" fill="white" />
    <rect x="10.5" y="12" width="3" height="8" fill="white" />
    {/* Side mirrors */}
    <rect x="28" y="9" width="1.5" height="2" fill="#333" rx="0.3" />
    <rect x="28" y="21" width="1.5" height="2" fill="#333" rx="0.3" />
    {/* Wheels */}
    <ellipse cx="7" cy="8" rx="3" ry="2" fill="#222" />
    <ellipse cx="7" cy="24" rx="3" ry="2" fill="#222" />
    <ellipse cx="22" cy="8" rx="3" ry="2" fill="#222" />
    <ellipse cx="22" cy="24" rx="3" ry="2" fill="#222" />
    {/* Wheel hubs */}
    <ellipse cx="7" cy="8" rx="1.2" ry="0.8" fill="#666" />
    <ellipse cx="7" cy="24" rx="1.2" ry="0.8" fill="#666" />
    <ellipse cx="22" cy="8" rx="1.2" ry="0.8" fill="#666" />
    <ellipse cx="22" cy="24" rx="1.2" ry="0.8" fill="#666" />
  </svg>
);
