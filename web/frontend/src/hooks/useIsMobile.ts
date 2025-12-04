import { useState, useEffect } from "react";

/**
 * Breakpoint values in pixels matching Tailwind CSS defaults
 */
export const BREAKPOINTS = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  "2xl": 1536,
} as const;

export type Breakpoint = "mobile" | "tablet" | "desktop";

/**
 * Hook to detect if the viewport is mobile-sized
 * @param breakpoint - Pixel width threshold (default: 768 for md breakpoint)
 * @returns true if viewport width is less than breakpoint
 */
export function useIsMobile(breakpoint: number = BREAKPOINTS.md): boolean {
  const [isMobile, setIsMobile] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.innerWidth < breakpoint;
  });

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < breakpoint);
    };

    // Check on mount
    checkMobile();

    // Use matchMedia for better performance than resize listener
    const mediaQuery = window.matchMedia(`(max-width: ${breakpoint - 1}px)`);

    const handleChange = (e: MediaQueryListEvent) => {
      setIsMobile(e.matches);
    };

    // Modern browsers
    if (mediaQuery.addEventListener) {
      mediaQuery.addEventListener("change", handleChange);
    } else {
      // Fallback for older browsers
      mediaQuery.addListener(handleChange);
    }

    return () => {
      if (mediaQuery.removeEventListener) {
        mediaQuery.removeEventListener("change", handleChange);
      } else {
        mediaQuery.removeListener(handleChange);
      }
    };
  }, [breakpoint]);

  return isMobile;
}

/**
 * Hook to get the current breakpoint category
 * @returns 'mobile' (<640px), 'tablet' (640-1023px), or 'desktop' (>=1024px)
 */
export function useBreakpoint(): Breakpoint {
  const [breakpoint, setBreakpoint] = useState<Breakpoint>(() => {
    if (typeof window === "undefined") return "desktop";
    const width = window.innerWidth;
    if (width < BREAKPOINTS.sm) return "mobile";
    if (width < BREAKPOINTS.lg) return "tablet";
    return "desktop";
  });

  useEffect(() => {
    const smQuery = window.matchMedia(`(max-width: ${BREAKPOINTS.sm - 1}px)`);
    const lgQuery = window.matchMedia(`(max-width: ${BREAKPOINTS.lg - 1}px)`);

    const updateBreakpoint = () => {
      if (smQuery.matches) setBreakpoint("mobile");
      else if (lgQuery.matches) setBreakpoint("tablet");
      else setBreakpoint("desktop");
    };

    // Set initial value
    updateBreakpoint();

    const handleChange = () => updateBreakpoint();

    // Modern browsers
    if (smQuery.addEventListener) {
      smQuery.addEventListener("change", handleChange);
      lgQuery.addEventListener("change", handleChange);
    } else {
      // Fallback for older browsers
      smQuery.addListener(handleChange);
      lgQuery.addListener(handleChange);
    }

    return () => {
      if (smQuery.removeEventListener) {
        smQuery.removeEventListener("change", handleChange);
        lgQuery.removeEventListener("change", handleChange);
      } else {
        smQuery.removeListener(handleChange);
        lgQuery.removeListener(handleChange);
      }
    };
  }, []);

  return breakpoint;
}

/**
 * Hook to check if viewport matches a specific breakpoint or larger
 * @param minBreakpoint - Minimum breakpoint to match ('sm', 'md', 'lg', 'xl', '2xl')
 * @returns true if viewport width is >= the breakpoint
 */
export function useMinBreakpoint(
  minBreakpoint: keyof typeof BREAKPOINTS,
): boolean {
  const [matches, setMatches] = useState(() => {
    if (typeof window === "undefined") return true;
    return window.innerWidth >= BREAKPOINTS[minBreakpoint];
  });

  useEffect(() => {
    const breakpointValue = BREAKPOINTS[minBreakpoint];
    const mediaQuery = window.matchMedia(`(min-width: ${breakpointValue}px)`);

    const handleChange = (e: MediaQueryListEvent | MediaQueryList) => {
      setMatches(e.matches);
    };

    // Check initial value
    handleChange(mediaQuery);

    if (mediaQuery.addEventListener) {
      mediaQuery.addEventListener("change", handleChange);
    } else {
      mediaQuery.addListener(handleChange);
    }

    return () => {
      if (mediaQuery.removeEventListener) {
        mediaQuery.removeEventListener("change", handleChange);
      } else {
        mediaQuery.removeListener(handleChange);
      }
    };
  }, [minBreakpoint]);

  return matches;
}
