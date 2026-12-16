import { useEffect, useRef, type Dispatch, type SetStateAction } from 'react';
import type { Job, V5Client } from './client';

const inProgress = new Set<Job['status']>(['pending', 'generating', 'validating']);

/** Reads only: neither a timeout nor a refresh failure retries paid generation. */
export function useGenerationPolling(client: V5Client, job: Job | null,
  setJob: Dispatch<SetStateAction<Job | null>>, refresh: () => Promise<void>, onError: (value: string) => void) {
  const callbacks = useRef({ refresh, onError });
  callbacks.current = { refresh, onError };
  useEffect(() => {
    if (!job || !inProgress.has(job.status)) return;
    let alive = true;
    const stamp = client.epoch;
    const current = () => alive && stamp === client.epoch;
    const timer = window.setTimeout(() => {
      void client.request<{ job: Job }>(`level-generations/${encodeURIComponent(job.job_id)}`).then(response => {
        if (!current()) return;
        setJob(response.data.job);
        if (response.data.job.status === 'ready') {
          // A list read failure does not change the successful generation to "unknown".
          void callbacks.current.refresh().catch(error => {
            if (stamp === client.epoch) callbacks.current.onError((error as Error).message);
          });
        }
      }).catch(error => {
        if (!current()) return;
        setJob(previous => previous ? { ...previous, status: 'unknown' } : null);
        callbacks.current.onError((error as Error).message);
      });
    }, 1500);
    return () => { alive = false; window.clearTimeout(timer); };
  }, [client, job, setJob]);
}
