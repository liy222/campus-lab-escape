import type { CircuitPuzzle } from '../api';
import { circuitPorts } from '../game/presentationLogic';
export default function CircuitBoard({
  circuit,
  disabled,
  onRotate
}: {
  circuit: CircuitPuzzle;
  disabled: boolean;
  onRotate: (moduleId: string) => void;
}) {
  const sourceId = circuit.source.module_id;
  const sinkId = circuit.sink.module_id;
  const sideLabel: Record<string, string> = {
    N: '上侧',
    E: '右侧',
    S: '下侧',
    W: '左侧'
  };
  return <div
    className={`circuit-board ${circuit.status === 'completed' ? 'is-complete' : ''}`}
    role="group"
    aria-label="三乘三线路模块"
  >
    {Array.from({
      length: circuit.rows * circuit.columns
    }, (_, index) => {
      const row = Math.floor(index / circuit.columns);
      const column = index % circuit.columns;
      const module = circuit.modules.find(item => item.row === row && item.column === column);
      if (!module) return <div
      key={`empty-${row}-${column}`}
      className="circuit-cell circuit-cell-empty"
      aria-hidden="true"
    />;
      const ports = circuitPorts(module.shape, module.rotation);
      const portPoint: Record<string, [number, number]> = {
        N: [50, 7],
        E: [93, 50],
        S: [50, 93],
        W: [7, 50]
      };
      const isSource = module.module_id === sourceId;
      const isSink = module.module_id === sinkId;
      return <button
      key={module.module_id}
      type="button"
      className={`circuit-cell ${isSource ? 'circuit-cell-source' : ''} ${isSink ? 'circuit-cell-sink' : ''}`}
      data-module-id={module.module_id}
      data-source={isSource || undefined}
      data-sink={isSink || undefined}
      disabled={disabled || circuit.status === 'completed'}
      onClick={() => onRotate(module.module_id)}
      aria-label={`旋转线路模块 ${module.module_id} 顺时针90度`}
    >
      <svg viewBox="0 0 100 100" aria-hidden="true" focusable="false">
        <circle
          className="circuit-junction"
          cx="50"
          cy="50"
          r="8"
        />
        {ports.map(side => {
            const [x, y] = portPoint[side];
            return <g key={side}>
          <path className="circuit-wire" d={`M50 50 L${x} ${y}`} />
          <circle
            className="circuit-port"
            cx={x}
            cy={y}
            r="5"
          />
        </g>;
          })}
      </svg>
      <span className="circuit-module-id">{module.module_id}</span>
      {isSource && <span
        className={`circuit-terminal-label terminal-${circuit.source.side.toLowerCase()}`}
      >{sideLabel[circuit.source.side]}电源</span>}
      {isSink && <span
        className={`circuit-terminal-label terminal-${circuit.sink.side.toLowerCase()}`}
      >{sideLabel[circuit.sink.side]}主系统</span>}
    </button>;
    })}
  </div>;
}
