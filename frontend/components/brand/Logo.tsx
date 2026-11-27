// Brand mark: a Najdi eight-point star with a pulse line through it.
export function Logo({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden>
      <defs>
        <linearGradient id="logo-sand" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#f5deb0" />
          <stop offset="0.5" stopColor="#e8b04b" />
          <stop offset="1" stopColor="#b9822b" />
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
        stroke="#2dd4bf"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
