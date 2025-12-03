# Mobile-Friendly Implementation Plan

## Overview

The AirMedSim frontend is currently desktop-first with limited mobile support. This plan outlines the changes needed to make the site fully responsive and mobile-friendly.

**Current State:**
- Tailwind CSS with dark mode support
- Fixed-width sidebars (320px, 300-800px) that break on mobile
- Limited use of responsive breakpoints (mainly `md:` and `lg:`)
- Desktop-first layout approach
- Viewport meta tag is correctly configured

**Target Breakpoints:**
- Mobile: < 640px (`sm:`)
- Tablet: 640px - 1023px (`md:`)
- Desktop: 1024px+ (`lg:`)

---

## Phase 1: Foundation & Layout System (Priority: Critical)

### 1.1 Create Mobile Layout Hook
**File:** `web/frontend/src/hooks/useIsMobile.ts` (new)

Create a custom hook to detect mobile viewport:
```typescript
export function useIsMobile(breakpoint: number = 768): boolean
export function useBreakpoint(): 'mobile' | 'tablet' | 'desktop'
```

### 1.2 Update App.tsx Main Layout
**File:** `web/frontend/src/App.tsx`

**Current Issues:**
- Fixed `w-80` (320px) right sidebar
- Header navigation doesn't collapse on mobile
- No mobile menu/hamburger pattern

**Changes:**
- [ ] Add mobile detection with `useIsMobile` hook
- [ ] Convert sidebar to bottom sheet or full-screen overlay on mobile
- [ ] Create hamburger menu for mobile navigation
- [ ] Stack header elements vertically on mobile
- [ ] Make simulation controls collapsible/dismissible on mobile
- [ ] Change layout from `flex-row` to `flex-col` on mobile

**Mobile Layout Strategy:**
```
Desktop:                    Mobile:
┌────────┬────────┐        ┌─────────────┐
│        │        │        │   Header    │
│  Map   │ Panel  │   →    ├─────────────┤
│        │        │        │    Map      │
└────────┴────────┘        ├─────────────┤
                           │Bottom Sheet │
                           └─────────────┘
```

### 1.3 Update ResizablePanel Component
**File:** `web/frontend/src/components/ResizablePanel.tsx`

**Current Issues:**
- Hardcoded min/max widths (300-800px)
- No mobile layout variant
- Drag handle not touch-friendly

**Changes:**
- [ ] Add `isMobile` prop or hook integration
- [ ] Switch to stacked vertical layout on mobile
- [ ] Replace drag resize with expandable panel on mobile
- [ ] Add touch-friendly expand/collapse button
- [ ] Remove drag handle on mobile (use tap to expand)

---

## Phase 2: Header & Navigation (Priority: Critical)

### 2.1 Create Mobile Navigation Component
**File:** `web/frontend/src/components/MobileNav.tsx` (new)

**Features:**
- Hamburger menu button (visible on mobile only)
- Slide-out drawer or bottom sheet for navigation
- Tab navigation for Map/Analytics/Scenarios
- Close button and overlay backdrop

### 2.2 Update Header in App.tsx

**Changes:**
- [ ] Hide tab buttons on mobile, show hamburger menu
- [ ] Truncate or hide title text on small screens
- [ ] Make header sticky on mobile
- [ ] Reduce padding on mobile (`px-4 py-2` → `px-3 py-1.5`)
- [ ] Add CSS: `sm:hidden` for desktop tabs, `hidden sm:flex` for mobile menu

**Responsive Header Pattern:**
```jsx
// Desktop: Full tabs visible
// Mobile: Hamburger + current page title
<header className="...">
  <h1 className="text-lg sm:text-xl truncate">...</h1>

  {/* Desktop tabs */}
  <nav className="hidden md:flex ...">...</nav>

  {/* Mobile hamburger */}
  <button className="md:hidden ...">☰</button>
</header>
```

---

## Phase 3: Map & Simulation Viewer (Priority: High)

### 3.1 Update SimulationViewer.tsx
**File:** `web/frontend/src/components/SimulationViewer.tsx`

**Current Issues:**
- Two-column layout with ResizablePanel
- Right panel (400-800px) doesn't fit mobile
- Metrics dashboard cramped on mobile

**Changes:**
- [ ] Use stacked layout on mobile (map on top, controls below)
- [ ] Make right panel a bottom sheet (expandable from bottom)
- [ ] Add tabs for switching between Transfers/Metrics on mobile
- [ ] Make playback controls fixed at bottom on mobile
- [ ] Full-screen map with floating controls on mobile

**Mobile Layout:**
```
┌─────────────────┐
│  Map (75vh)     │
│                 │
├─────────────────┤
│ [▶] Timeline    │  ← Fixed playback controls
├─────────────────┤
│ Bottom Sheet    │  ← Expandable: Metrics/Transfers tabs
│ [Metrics|Trans] │
└─────────────────┘
```

### 3.2 Update Map.tsx
**File:** `web/frontend/src/components/Map.tsx`

**Changes:**
- [ ] Adjust default zoom level for mobile (slightly zoomed out)
- [ ] Ensure touch gestures work properly
- [ ] Make info windows mobile-friendly (already max-width: 300px - good)
- [ ] Add floating legend toggle button for mobile
- [ ] Adjust marker sizes for touch targets (min 44px)

### 3.3 Update MapLegend.tsx
**File:** `web/frontend/src/components/MapLegend.tsx`

**Changes:**
- [ ] Make legend collapsible by default on mobile
- [ ] Position at bottom-left on mobile (avoid conflict with controls)
- [ ] Reduce font size and padding on mobile
- [ ] Add backdrop blur for readability

---

## Phase 4: Dashboard & Metrics (Priority: High)

### 4.1 Update MetricsDashboard.tsx
**File:** `web/frontend/src/components/MetricsDashboard.tsx`

**Current:** `grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6`

**Changes:**
- [ ] Change to: `grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6`
- [ ] Stack metrics vertically on mobile (single column)
- [ ] Make sparklines optional/hideable on mobile
- [ ] Increase font size for metric values on mobile
- [ ] Add horizontal scroll for metric cards as alternative

### 4.2 Update TransfersPanel.tsx
**File:** `web/frontend/src/components/TransfersPanel.tsx`

**Changes:**
- [ ] Make transfer cards more compact on mobile
- [ ] Hide secondary information on mobile (show on tap/expand)
- [ ] Add pull-to-refresh gesture
- [ ] Improve scroll performance with virtualization

### 4.3 Update TransferCard.tsx
**File:** `web/frontend/src/components/TransferCard.tsx`

**Changes:**
- [ ] Create mobile-specific compact layout
- [ ] Use accordion pattern for details on mobile
- [ ] Ensure text doesn't overflow
- [ ] Make touch targets at least 44px

---

## Phase 5: Analytics Dashboard (Priority: Medium)

### 5.1 Update AnalyticsDashboard.tsx
**File:** `web/frontend/src/components/AnalyticsDashboard.tsx`

**Changes:**
- [ ] Stack charts vertically on mobile
- [ ] Make charts full-width on mobile
- [ ] Add horizontal scroll for comparison tables
- [ ] Make export buttons floating action buttons on mobile
- [ ] Add loading skeletons for chart loading

**Grid Changes:**
```jsx
// Before
className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6"

// After
className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6"
```

---

## Phase 6: What-If Scenarios (Priority: Medium)

### 6.1 Update ScenariosPage.tsx
**File:** `web/frontend/src/components/ScenariosPage.tsx`

**Changes:**
- [ ] Stack sub-navigation vertically or use tabs on mobile
- [ ] Full-width content on mobile

### 6.2 Update ScenarioBuilder.tsx
**File:** `web/frontend/src/components/ScenarioBuilder.tsx`

**Current:** `grid grid-cols-1 md:grid-cols-2` and `grid-cols-2 md:grid-cols-4`

**Changes:**
- [ ] Ensure single column on mobile for all form sections
- [ ] Make inputs full-width on mobile
- [ ] Group related fields in collapsible sections
- [ ] Add sticky save/run buttons at bottom on mobile

### 6.3 Update ScenarioComparison.tsx
**File:** `web/frontend/src/components/ScenarioComparison.tsx`

**Changes:**
- [ ] Make comparison table horizontally scrollable on mobile
- [ ] Stack comparison charts vertically
- [ ] Add swipe gestures for comparing scenarios
- [ ] Make radar chart responsive

---

## Phase 7: Playback Controls (Priority: High)

### 7.1 Update PlaybackControls.tsx
**File:** `web/frontend/src/components/PlaybackControls.tsx`

**Current:** `flex flex-wrap items-center gap-x-3 gap-y-2`

**Changes:**
- [ ] Create compact mobile layout
- [ ] Make timeline scrubber full-width on mobile
- [ ] Stack controls: timeline on top, buttons below
- [ ] Increase button sizes for touch (44px minimum)
- [ ] Add haptic feedback for play/pause (if available)

**Mobile Layout:**
```
┌─────────────────────────┐
│ ════════════════════════│  ← Timeline (full width)
├─────────────────────────┤
│ [◀◀][▶][▶▶]  1x  00:00  │  ← Centered controls
└─────────────────────────┘
```

---

## Phase 8: Touch & Interaction Improvements (Priority: Medium)

### 8.1 Global Touch Improvements

**Changes:**
- [ ] Add `touch-action: manipulation` to prevent double-tap zoom
- [ ] Ensure all interactive elements have min 44x44px touch targets
- [ ] Add `:active` states for touch feedback
- [ ] Disable text selection on interactive elements

**CSS to add in index.css:**
```css
/* Touch improvements */
button, a, [role="button"] {
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
}

/* Minimum touch target */
.touch-target {
  min-width: 44px;
  min-height: 44px;
}
```

### 8.2 Swipe Gestures (Optional Enhancement)

Consider adding:
- Swipe left/right to switch tabs
- Swipe down to dismiss bottom sheets
- Pull-to-refresh on transfer list

---

## Phase 9: Performance Optimizations (Priority: Low)

### 9.1 Mobile Performance

**Changes:**
- [ ] Reduce animation complexity on mobile (prefers-reduced-motion)
- [ ] Lazy load charts and heavy components
- [ ] Virtualize long lists (transfers, events)
- [ ] Optimize map marker rendering for mobile

### 9.2 CSS Performance

**Add to index.css:**
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## Implementation Order

### Sprint 1: Foundation (1-2 days)
1. Create `useIsMobile` hook
2. Update App.tsx layout for mobile
3. Create MobileNav component
4. Update ResizablePanel for mobile

### Sprint 2: Core Views (2-3 days)
5. Update SimulationViewer for mobile
6. Update PlaybackControls
7. Update MetricsDashboard
8. Update Map and MapLegend

### Sprint 3: Secondary Views (1-2 days)
9. Update TransfersPanel and TransferCard
10. Update AnalyticsDashboard
11. Update ScenarioBuilder and ScenarioComparison

### Sprint 4: Polish (1 day)
12. Touch improvements
13. Performance optimizations
14. Testing on real devices

---

## Testing Checklist

### Devices to Test
- [ ] iPhone SE (375px) - smallest common mobile
- [ ] iPhone 14/15 (390px) - modern iPhone
- [ ] Samsung Galaxy (360-412px) - Android
- [ ] iPad Mini (768px) - small tablet
- [ ] iPad (1024px) - tablet/small desktop

### Key Flows to Test
- [ ] Load simulation and view playback
- [ ] Navigate between Map/Analytics/Scenarios
- [ ] Interact with map (zoom, pan, tap markers)
- [ ] View and filter transfers
- [ ] Create and run scenarios
- [ ] Export reports

### Accessibility
- [ ] Screen reader compatibility
- [ ] Touch target sizes (44px minimum)
- [ ] Color contrast in dark mode
- [ ] Keyboard navigation still works

---

## Files Changed Summary

| File | Priority | Effort |
|------|----------|--------|
| `src/hooks/useIsMobile.ts` (new) | Critical | Small |
| `src/components/MobileNav.tsx` (new) | Critical | Medium |
| `src/App.tsx` | Critical | Large |
| `src/components/ResizablePanel.tsx` | Critical | Medium |
| `src/components/SimulationViewer.tsx` | High | Large |
| `src/components/PlaybackControls.tsx` | High | Medium |
| `src/components/MetricsDashboard.tsx` | High | Small |
| `src/components/Map.tsx` | High | Small |
| `src/components/MapLegend.tsx` | Medium | Small |
| `src/components/TransfersPanel.tsx` | Medium | Medium |
| `src/components/TransferCard.tsx` | Medium | Small |
| `src/components/AnalyticsDashboard.tsx` | Medium | Medium |
| `src/components/ScenarioBuilder.tsx` | Medium | Medium |
| `src/components/ScenarioComparison.tsx` | Medium | Medium |
| `src/index.css` | Low | Small |

**Estimated Total Effort:** 5-8 days for full implementation
