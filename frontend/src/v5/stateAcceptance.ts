/** Reject late responses from another run, retired restart, or older revision. */
export function acceptsRunState(
  next: { session_id: string; generation: string; revision: number },
  current: { generation: string; revision: number } | null,
  sessionId: string,
  retiredGenerations: ReadonlySet<string>,
  alive: boolean,
): boolean {
  return alive && next.session_id === sessionId
    && !retiredGenerations.has(next.generation)
    && (!current || next.revision >= current.revision);
}
