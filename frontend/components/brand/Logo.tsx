// Brand mark: a Najdi eight-point star with a pulse line through it.
export function Logo({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden>
      <defs>
        <linearGradient id="logo-sand" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#c8902e" />
          <stop offset="0.5" stopColor="#8a5a0c" />
          <stop offset="1" stopColor="#5e3d06" />
        </linearGradient>
      </defs>
      <rect x="9" y="9" width="22" height="22" rx="3" fill="none" stroke="url(#logo-sand)" strokeWidth="2" />
      <rect
        x="9"
        y="9"
        width="22"
        height="22"
        rx="3"
        fill="none"
        stroke="url(#logo-sand)"
        strokeWidth="2"
        transform="rotate(45 20 20)"
      />
      <path
        d="M8 21h6l3-6 5 11 3-5h7"
        fill="none"
        stroke="#008571"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
