import { Component, type ReactNode } from 'react';

/** A stale/offline chunk must offer a recovery action, not an empty screen. */
export class PageLoadBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (this.state.failed) return <section role="alert" className="room-loading">
      <p>页面资源未能加载。请检查连接后重新载入页面；已保存的进度仍可继续。</p>
      <button type="button" onClick={() => window.location.reload()}>重新载入页面</button>
    </section>;
    return this.props.children;
  }
}
