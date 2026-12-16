export default function Icon({
  kind
}: {
  kind: string;
}) {
  const paths: Record<string, React.ReactNode> = {
    clue: <>
      <path d="M5 3h10l4 4v14H5V3ZM14 3v5h5M8 12h8M8 16h6" />
    </>,
    container: <>
      <rect
        x="4"
        y="3"
        width="16"
        height="18"
        rx="2"
      />
      <path
        d="M4 12h16M12 3v18M9 8v1M15 8v1M9 16v1M15 16v1"
      />
    </>,
    door: <path d="M5 21V3h14v18M3 21h18M9 6h7v15M13 13h.01" />,
    device: <>
      <rect
        x="3"
        y="4"
        width="18"
        height="13"
        rx="2"
      />
      <path d="M8 21h8M12 17v4M7 9h10M7 12h5" />
    </>,
    item: <>
      <rect
        x="3"
        y="5"
        width="18"
        height="14"
        rx="2"
      />
      <path d="M3 9h18M7 14h4M16 14h1" />
    </>,
    bag: <path d="M7 7V5a5 5 0 0 1 10 0v2M5 7h14l2 14H3L5 7ZM8 12h8" />,
    spark: <path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2Z" />
  };
  return <svg
    width="24"
    height="24"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.5"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    {paths[kind] || paths.clue}
  </svg>;
}
