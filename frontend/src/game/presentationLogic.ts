export function circuitPorts(shape: 'I' | 'L', rotation: number): string[] {
  const base = shape === 'I' ? ['N', 'S'] : ['N', 'E'];
  const clockwise = ['N', 'E', 'S', 'W'];
  return base.map(side => clockwise[(clockwise.indexOf(side) + rotation) % 4]);
}
export function durationLabel(totalSeconds: number): string {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  return `${Math.floor(seconds / 3600)}:${String(Math.floor(seconds / 60) % 60).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}
export const saveRoomLabel: Record<string, string> = {
  R1: '第一房间',
  R2: '第二房间',
  R3: '第三房间',
  EXIT: '出口'
};
export function saveTimeLabel(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('zh-CN', {
    hour12: false
  });
}
