import type { Dispatch, SetStateAction } from 'react';
import type { ActionArguments, CircuitPuzzle, SequencePuzzle, Tool } from '../api';
import type { GeneratedObject, GeneratedState, SceneObject } from './visual/types';
import ObjectCloseup from './ObjectCloseup';
import CircuitBoard from './CircuitBoard';
import { generatedText, sequenceDeviceLabel } from './generatedPresentation';

type Credentials = { username: string; password: string };
type Props = {
  object: GeneratedObject;
  state: GeneratedState;
  sceneObject?: SceneObject;
  disabled: boolean;
  pending: boolean;
  code: string;
  setCode: Dispatch<SetStateAction<string>>;
  credentials: Credentials;
  setCredentials: Dispatch<SetStateAction<Credentials>>;
  circuit?: CircuitPuzzle | null;
  seq?: SequencePuzzle | null;
  sequence: string[];
  setSequence: Dispatch<SetStateAction<string[]>>;
  action: (tool: Tool, args: ActionArguments) => void;
};

/** Object descriptions and puzzle drafts; accepted actions remain with the run controller. */
export default function GeneratedObjectPanel({ object, state, sceneObject, disabled, pending,
  code, setCode, credentials, setCredentials, circuit, seq, sequence, setSequence, action }: Props) {
  const actions = object.completed ? [] : object.actions;
  const codeAction = actions.find(entry => entry.tool === 'submit_code');
  const loginAction = actions.find(entry => entry.tool === 'submit_login');
  const circuitAction = actions.find(entry => entry.tool === 'submit_circuit');
  const sequenceAction = actions.find(entry => entry.tool === 'submit_sequence');
  const loginReady = Boolean(credentials.username.trim() && credentials.password.trim());
  return <>
    <p className="v5-kicker">{object.kind === 'item' ? '可携带物品' : '物件特写'}</p>
    <h2>{object.name}</h2>
    {object.completed && <p className="v5-done">✓ 已完成</p>}
    <div className={circuit || seq ? 'v5-instrument-layout' : undefined}>
      <div className="v5-object-info">
        {sceneObject && <ObjectCloseup
          key={`${sceneObject.object_id}:${sceneObject.key}:${sceneObject.src}:${sceneObject.closeup}`}
          object={sceneObject}
        />}
        <p className="v5-object-text">{generatedText(object.description, state.clues)}</p>
        {state.clues.filter(clue => clue.object_id === object.object_id).map(clue => <article
          className="v5-clue"
          key={clue.clue_id}
        >
          <h3>
            {generatedText('资料 ' + clue.clue_id, state.clues)}
          </h3>
          <p>
            {generatedText(clue.text)}
          </p>
        </article>)}
      </div>
      <div>
        <div className="v5-object-actions">
          {actions.filter(entry => ![
            'submit_code', 'submit_login', 'submit_circuit', 'rotate_circuit', 'submit_sequence', 'inspect',
          ].includes(entry.tool)).map((entry, index) => <button
            key={index}
            disabled={disabled}
            onClick={() => action(entry.tool, entry.arguments)}
          >
            {entry.tool === 'use_item'
              ? `使用 ${state.inventory.find(item => item.item_id === entry.arguments.item_id)?.name || '物品'}`
              : entry.label}
          </button>)}
        </div>
        {object.mechanism === 'item' && !object.completed && !actions.some(entry => entry.tool === 'use_item') && <p className="v5-sequence-locked">
          暂时没有可用的物品操作。请寻找随身物品，并检查前置装置是否已完成。
        </p>}
        {object.mechanism === 'code' && !object.completed && !codeAction && <p className="v5-sequence-locked">
          请先收集齐相关资料，并检查前置装置是否已完成，再输入密码。
        </p>}
        {codeAction && <form
          className="v5-code"
          onSubmit={event => {
          event.preventDefault();
          if (disabled || !code.trim()) return;
          action('submit_code', {
            ...codeAction.arguments,
            code
          });
        }}
        >
          <label>输入你的推理<input
            autoComplete="off"
            maxLength={32}
            value={code}
            onChange={event => setCode(event.target.value)}
          /></label>
          <button disabled={disabled || !code.trim()}>提交密码</button>
        </form>}
        {loginAction && <form
          className="v5-login"
          onSubmit={event => {
          event.preventDefault();
          if (disabled || !loginReady) return;
          action('submit_login', {
            ...loginAction.arguments,
            ...credentials
          });
        }}
        >
          <label>终端用户名<input
            value={credentials.username}
            onChange={event => setCredentials({
              ...credentials,
              username: event.target.value
            })}
          /></label>
          <label>终端密码<input
            type="password"
            value={credentials.password}
            onChange={event => setCredentials({
              ...credentials,
              password: event.target.value
            })}
          /></label>
          {!loginReady && <p className="v5-empty">请填写终端用户名和密码后再提交。</p>}
          <button disabled={disabled || !loginReady}>提交终端登录</button>
        </form>}
        {circuit && <div className="v5-puzzle-workbench">
          <CircuitBoard
            board={circuit}
            disabled={disabled || circuit.status === 'completed' || !circuitAction}
            rotate={id => action('rotate_circuit', {
            target_id: circuit.target_id,
            module_id: id
          })}
          />
          <button
            disabled={disabled || circuit.status === 'completed' || !circuitAction}
            onClick={() => {
              if (!disabled && circuit.status !== 'completed' && circuitAction) action('submit_circuit', circuitAction.arguments);
            }}
          >
            {circuit.status === 'completed' ? '线路已接通' : pending ? '正在检查…' : '检查线路'}
          </button>
        </div>}
        {object.mechanism === 'circuit' && !object.completed && !circuitAction && <p className="v5-sequence-locked">
          请先检查前置装置是否已完成，再操作线路。
        </p>}
        {object.mechanism === 'sequence' && !sequenceAction && !object.completed && <p className="v5-sequence-locked">
          请先收集齐相关资料，并检查前置装置是否已完成，再填写四设备顺序。
        </p>}
        {seq && <section className="v5-sequence">
          <h3>四设备顺序</h3>
          <p>根据已发现线索选择次序，草稿不会保存。</p>
          <ol className="v5-sequence-draft">
            {sequence.map((id, index) => <li key={index}>
              {generatedText(seq.devices.find(device => device.device_id === id)?.label || id)}
            </li>)}
          </ol>
          <div className="v5-sequence-buttons">
            {seq.devices.map(device => <button
              key={device.device_id}
              data-device-id={device.device_id}
              disabled={disabled || sequence.length >= seq.length
                || seq.status === 'completed'
                || !sequenceAction}
              onClick={() => setSequence(list => [...list, device.device_id])}
            >{sequenceDeviceLabel(device)}</button>)}
          </div>
          <div className="v5-sequence-actions">
            <button disabled={disabled || !sequence.length} onClick={() => setSequence([])}>清除草稿</button>
            <button
              disabled={disabled || sequence.length !== seq.length
                || seq.status === 'completed'
                || !sequenceAction}
              onClick={() => {
                if (!disabled && seq.status !== 'completed' && sequenceAction && sequence.length === seq.length) action('submit_sequence', {
                  ...sequenceAction.arguments,
                  device_ids: sequence
                });
              }}
            >
              {seq.status === 'completed' ? '顺序已确认' : '提交顺序'}
            </button>
          </div>
        </section>}
      </div>
    </div>
  </>;
}
