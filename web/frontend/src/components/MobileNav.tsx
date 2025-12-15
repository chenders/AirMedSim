import { useState, useEffect } from "react";

type TabView = "map" | "analytics" | "scenarios" | "flight-data";

interface MobileNavProps {
  activeTab: TabView;
  onNavigate: (tab: TabView) => void;
}

/**
 * Mobile navigation component with hamburger menu and slide-out drawer
 */
export function MobileNav({ activeTab, onNavigate }: MobileNavProps) {
  const [isOpen, setIsOpen] = useState(false);

  // Close menu on escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") setIsOpen(false);
    };
    document.addEventListener("keydown", handleEscape);
    return () => document.removeEventListener("keydown", handleEscape);
  }, []);

  // Prevent body scroll when menu is open
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  const handleNavigate = (tab: TabView) => {
    onNavigate(tab);
    setIsOpen(false);
  };

  const getTabLabel = (tab: TabView): string => {
    switch (tab) {
      case "map":
        return "Map";
      case "analytics":
        return "Analytics";
      case "scenarios":
        return "What-If";
      case "flight-data":
        return "Flight Data";
    }
  };

  const navItems: { tab: TabView; icon: string; label: string }[] = [
    { tab: "map", icon: "🗺️", label: "Map" },
    { tab: "analytics", icon: "📊", label: "Analytics" },
    { tab: "scenarios", icon: "🔬", label: "What-If Scenarios" },
    { tab: "flight-data", icon: "✈️", label: "Flight Data" },
  ];

  return (
    <>
      {/* Current page indicator and hamburger button */}
      <div className="flex items-center gap-3">
        <span
          className="text-sm text-gray-300"
          data-testid="current-page-label"
        >
          {getTabLabel(activeTab)}
        </span>
        <button
          onClick={() => setIsOpen(true)}
          className="p-2 rounded-lg hover:bg-gray-700 transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center"
          aria-label="Open navigation menu"
          data-testid="mobile-menu-button"
        >
          <svg
            className="w-6 h-6 text-gray-300"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 6h16M4 12h16M4 18h16"
            />
          </svg>
        </button>
      </div>

      {/* Backdrop overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-40 transition-opacity"
          onClick={() => setIsOpen(false)}
          aria-label="Close navigation menu"
          data-testid="mobile-nav-backdrop"
        />
      )}

      {/* Slide-out drawer */}
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mobile-nav-title"
        className={`fixed top-0 right-0 h-full w-72 bg-gray-800 z-50 transform transition-transform duration-300 ease-in-out ${
          isOpen ? "translate-x-0" : "translate-x-full"
        }`}
        data-testid="mobile-nav-drawer"
      >
        {/* Drawer header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <h2
            id="mobile-nav-title"
            className="text-lg font-semibold text-white"
          >
            Navigation
          </h2>
          <button
            onClick={() => setIsOpen(false)}
            className="p-2 rounded-lg hover:bg-gray-700 transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center"
            aria-label="Close navigation menu"
            data-testid="mobile-menu-close"
          >
            <svg
              className="w-6 h-6 text-gray-300"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Navigation items */}
        <nav className="p-4 space-y-2" data-testid="mobile-nav-items">
          {navItems.map(({ tab, icon, label }) => (
            <button
              key={tab}
              onClick={() => handleNavigate(tab)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-left transition-colors min-h-[48px] ${
                activeTab === tab
                  ? "bg-primary-600 text-white"
                  : "text-gray-300 hover:bg-gray-700 hover:text-white"
              }`}
              data-testid={`mobile-nav-${tab}`}
            >
              <span className="text-xl">{icon}</span>
              <span className="font-medium">{label}</span>
            </button>
          ))}
        </nav>
      </div>
    </>
  );
}
