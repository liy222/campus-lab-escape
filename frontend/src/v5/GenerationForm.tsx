import { themeCoverage } from './visual/registry';

type Props = {
  theme: string; setTheme: (value: string) => void;
  roomCount: number; setRoomCount: (value: number) => void;
  difficulty: string; setDifficulty: (value: string) => void;
  apiKey: string; setApiKey: (value: string) => void;
  busy: boolean; generating: boolean; generate: () => Promise<void>;
};
const campusThemes = ['雨夜天文社', '图书馆档案', '化学实验室', '计算机机房', '校园广播室'];

export default function GenerationForm({ theme, setTheme, roomCount, setRoomCount, difficulty,
  setDifficulty, apiKey, setApiKey, busy, generating, generate }: Props) {
  const coverage = themeCoverage(theme);
  return <form
            onSubmit={event => {
            event.preventDefault();
            void generate();
          }}
          >
            <label className="v5-field">
              <span className="v5-step">01 / 选择主题</span>
              校园主题
              <select value={theme} onChange={event => setTheme(event.target.value)}>
              {campusThemes.map(name => <option key={name} value={name}>{name}</option>)}
            </select>
            </label>
            {coverage.pack && <p className="v5-coverage is-on"><span aria-hidden="true">✦</span> 已支持主题素材「{coverage.pack.display_name}」：{coverage.pack.coverage
              || '使用本主题的场景与代表物件，部分角色沿用通用手绘素材。'}</p>}
            <p className="v5-step">02 / 探索的规模</p>
            <div className="v5-fields">
              <label>房间数量<select
                value={roomCount}
                onChange={event => setRoomCount(Number(event.target.value))}
              >
                <option
                  value={1}
                >1 间</option>
                <option
                  value={2}
                >2 间</option>
                <option
                  value={3}
                >3 间</option>
              </select></label>
              <label>难度<select value={difficulty} onChange={event => setDifficulty(event.target.value)}>
                <option
                  value="easy"
                >简单</option>
                <option
                  value="normal"
                >普通</option>
                <option
                  value="hard"
                >困难</option>
              </select></label>
            </div>
            <p className="v5-difficulty-guide">房间数决定探索规模，难度决定同房间数下的推理复杂度；新生成关卡默认标为“规则难度（待实测）”，不等同于真人实测难度。</p>
            <label className="v5-field">
              <span className="v5-step">03 / 开启创作</span>
              本次生成的模型 API Key
              <input
              type="password"
              maxLength={256}
              autoComplete="off"
              spellCheck={false}
              value={apiKey}
              onChange={event => setApiKey(event.target.value)}
            />
              <small>请使用服务端配置的模型服务对应的密钥。仅当前页面临时使用，提交后清除；不会保存到账户或关卡。点击生成会使用你的 API 额度。</small>
            </label>
            <button className="v5-primary" disabled={busy || generating}>{busy ? '正在提交…' : '生成关卡'} <span
              aria-hidden="true"
            >→</span></button>
          </form>;
}
