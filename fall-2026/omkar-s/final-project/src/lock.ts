// One command at a time may change state/ (independent review R4; supersedes audit F12's "no lock").
// The lock is state/LOCK holding the owner's process id. A lock whose process no longer exists
// (e.g. after Ctrl-C) is stale and is cleared automatically.
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

export const LOCK_FILENAME = 'LOCK';

function alive(pid: number): boolean {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return (e as NodeJS.ErrnoException).code === 'EPERM';
  }
}

export function acquireLock(stateDir: string): { ok: true } | { ok: false; holder: number } {
  mkdirSync(stateDir, { recursive: true });
  const path = join(stateDir, LOCK_FILENAME);
  const me = String(process.pid);
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      writeFileSync(path, me, { flag: 'wx' });
      process.on('exit', () => {
        try {
          if (readFileSync(path, 'utf8') === me) rmSync(path);
        } catch {
          // already gone
        }
      });
      return { ok: true };
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code !== 'EEXIST') throw e;
      const holder = Number(readFileSync(path, 'utf8').trim());
      if (alive(holder)) return { ok: false, holder };
      rmSync(path, { force: true }); // stale: its process is gone
    }
  }
  return { ok: false, holder: Number.NaN };
}
