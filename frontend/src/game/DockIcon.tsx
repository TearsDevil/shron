const paths = {
  bag: "M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2 M5 9l2-2h10l2 2v10l-2 2H7l-2-2z M5 12h14 M10 12v3h4v-3",
  chronicle: "M7 3h12v14H8a2 2 0 0 0 0 4h11 M5 19V5a2 2 0 0 1 2-2 M9 7h6 M9 11h6",
  expedition: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Z M16 8l-2 6-6 2 2-6 6-2Z",
} as const;

export function DockIcon({ name }: { name: keyof typeof paths }) {
  return (
    <svg className="dock-icon" width="22" height="22" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      <path d={paths[name]} />
    </svg>
  );
}
