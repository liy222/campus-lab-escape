import { createRoot } from 'react-dom/client';
import { lazy, Suspense } from 'react';
import { PageLoadBoundary } from './components/PageLoadBoundary';
import './style.css';
// Vite replaces this flag before collecting entry dependencies.
const Page = __V5_BUILD__
  ? lazy(() => import('./v5/Workspace'))
  : lazy(() => import('./App'));
createRoot(document.getElementById('root')!).render(
  <PageLoadBoundary><Suspense fallback={<p role="status">正在打开校园档案…</p>}><Page /></Suspense></PageLoadBoundary>
);
