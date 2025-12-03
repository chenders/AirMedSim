/**
 * Fixed-wing aircraft icon - clean airplane silhouette (60x60)
 * Designed to look like a classic airplane from above, pointing RIGHT
 */
export const FixedWingIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 32 32" fill="none">
    {/* Single path for clean airplane silhouette - pointing right */}
    <path
      d={`
        M 30 16
        L 26 14.5
        L 20 14.5
        L 18 6
        L 16 6
        L 17 14.5
        L 6 14.5
        L 4 11
        L 2 11
        L 3 14.5
        L 1 14.5
        L 1 17.5
        L 3 17.5
        L 2 21
        L 4 21
        L 6 17.5
        L 17 17.5
        L 16 26
        L 18 26
        L 20 17.5
        L 26 17.5
        L 30 16
        Z
      `}
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
      strokeLinejoin="round"
    />
  </svg>
);
