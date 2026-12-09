// Cleanup is limited to ChildProcess objects created by the caller.
function hasExited(child) {
  return child.exitCode !== null || child.signalCode !== null;
}

function signalAndWait(child, signal, timeoutMs) {
  return new Promise(resolve => {
    const finish = stopped => {
      clearTimeout(timer);
      child.off('exit', onExit);
      child.off('error', onError);
      resolve(stopped);
    };
    const onExit = () => finish(true);
    const onError = () => finish(hasExited(child));
    const timer = setTimeout(() => finish(hasExited(child)), timeoutMs);
    child.once('exit', onExit);
    child.once('error', onError);
    try {
      if (hasExited(child)) finish(true);
      else if (!child.kill(signal)) finish(hasExited(child));
    } catch {
      finish(hasExited(child));
    }
  });
}

export async function stopOwnedProcess(child, timeoutMs = 5000) {
  if (!child?.pid || hasExited(child)) return 0;
  if (await signalAndWait(child, 'SIGTERM', timeoutMs)) return 0;
  return await signalAndWait(child, 'SIGKILL', timeoutMs) ? 0 : 1;
}
