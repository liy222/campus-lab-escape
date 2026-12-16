import type { Dispatch, SetStateAction } from 'react';
import type { ActionArguments, CircuitPuzzle, SequencePuzzle, Tool } from '../api';
import type { GeneratedObject, GeneratedState, SceneObject } from './visual/types';
import ObjectCloseup from './ObjectCloseup';
import CircuitBoard from './CircuitBoard';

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
  return <>
          <p className="v5-kicker">{object.kind === 'item' ? '可携带物品' : '物件特写'}</p>
          <h2>{object.name}</h2>
          {object.completed && <p className="v5-done">✓ 已完成</p>}
          {sceneObject && <ObjectCloseup
            key={`${sceneObject.object_id}:${sceneObject.key}:${sceneObject.src}:${sceneObject.closeup}`}
            object={sceneObject}
          />}
          <p className="v5-object-text">{object.description}</p>
          {state.clues.filter(clue => clue.object_id === object.object_id).map(clue => <article
            className="v5-clue"
            key={clue.clue_id}
          >
            <h3>
              {clue.title}
            </h3>
            <p>
              {clue.text}
            </p>
          </article>)}
          <div className="v5-object-actions">
            {object.actions.filter(entry => ![
              'submit_code', 'submit_login', 'submit_circuit', 'rotate_circuit', 'submit_sequence', 'inspect',
            ].includes(entry.tool)).map((entry, index) => <button
              key={index}
              disabled={disabled}
              onClick={() => action(entry.tool, entry.arguments)}
            >
              {entry.label}
            </button>)}
            {state.inventory.map(entry => <button
              key={entry.item_id}
              disabled={disabled}
              onClick={() => action('use_item', {
              item_id: entry.item_id,
              target_id: object.target_id || object.object_id
            })}
            >使用 {entry.name}</button>)}
          </div>
          {object.mechanism === 'code' && !object.completed && !object.actions.some(entry => entry.tool === 'submit_code') && <p className="v5-sequence-locked">
            请先收集齐相关资料后再输入密码。
          </p>}
          {object.actions.some(entry => entry.tool === 'submit_code') && <form
            className="v5-code"
            onSubmit={event => {
            event.preventDefault();
            const entry = object.actions.find(candidate => candidate.tool === 'submit_code')!;
            action('submit_code', {
              ...entry.arguments,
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
          {object.actions.some(entry => entry.tool === 'submit_login') && <form
            className="v5-login"
            onSubmit={event => {
            event.preventDefault();
            action('submit_login', {
              ...object.actions.find(candidate => candidate.tool === 'submit_login')!.arguments,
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
            <button disabled={disabled}>提交终端登录</button>
          </form>}
          {circuit && <div className="v5-puzzle-workbench">
            <CircuitBoard
              board={circuit}
              disabled={disabled || !object.actions.some(entry => entry.tool === 'submit_circuit')}
              rotate={id => action('rotate_circuit', {
              target_id: circuit.target_id,
              module_id: id
            })}
            />
            <button
              disabled={disabled || circuit.status === 'completed' || !object.actions.some(entry => entry.tool === 'submit_circuit')}
              onClick={() => action('submit_circuit', {
              target_id: circuit.target_id
            })}
            >
              {circuit.status === 'completed' ? '线路已接通' : pending ? '正在检查…' : '检查线路'}
            </button>
          </div>}
          {object.mechanism === 'sequence' && !seq && !object.completed && <p className="v5-sequence-locked">
            请先收集齐相关资料后再填写四设备顺序。
          </p>}
          {seq && <section className="v5-sequence">
            <h3>四设备顺序</h3>
            <p>根据已发现线索选择次序，草稿不会保存。</p>
            <ol className="v5-sequence-draft">
              {sequence.map((id, index) => <li key={index}>
                {seq.devices.find(device => device.device_id === id)?.label || id}
              </li>)}
            </ol>
            <div className="v5-sequence-buttons">
              {seq.devices.map(device => <button
                key={device.device_id}
                disabled={disabled || sequence.length >= seq.length
                  || seq.status === 'completed'
                  || !object.actions.some(entry => entry.tool === 'submit_sequence')}
                onClick={() => setSequence(list => [...list, device.device_id])}
              >{device.symbol} {device.label}</button>)}
            </div>
            <div className="v5-sequence-actions">
              <button disabled={disabled} onClick={() => setSequence([])}>清除草稿</button>
              <button
                disabled={disabled || sequence.length !== seq.length
                  || seq.status === 'completed'
                  || !object.actions.some(entry => entry.tool === 'submit_sequence')}
                onClick={() => action('submit_sequence', {
                target_id: seq.target_id,
                device_ids: sequence
              })}
              >
                {seq.status === 'completed' ? '顺序已确认' : '提交顺序'}
              </button>
            </div>
          </section>}
        </>;
}
