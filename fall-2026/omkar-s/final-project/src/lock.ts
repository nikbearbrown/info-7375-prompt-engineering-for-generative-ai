// One command at a time may change state/ (independent review R4; supersedes audit F12's "no lock").
// The lock is state/LOCK holding the owner's process id. It is created in one atomic step (a hard
// link to a file that already holds the pid), so no other command can ever read it half-written.
// A lock left by a process that no longer exists is NOT taken over automatically (second review
// S3: two commands could both take it over); the command says so and a person removes it.
import { linkSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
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

export type LockResult = { ok: true } | { ok: false; holder: number; stale: boolean };

export function acquireLock(stateDir: string): LockResult {
  mkdirSync(stateDir, { recursive: true });
  const path = join(stateDir, LOCK_FILENAME);
  const me = String(process.pid);
  const tmp = `${path}.${me}.tmp`;
  writeFileSync(tmp, me);
  try {
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        try {
          linkSync(tmp, path);
        } catch (e) {
          // Third review T7: a filesystem without hard links (e.g. FAT32). Fall back to an
          // exclusive create; the pid is written right after, a very short window.
          const code = (e as NodeJS.ErrnoException).code;
          if (code !== 'ENOTSUP' && code !== 'EPERM' && code !== 'ENOSYS') throw e;
          writeFileSync(path, me, { flag: 'wx' });
        }
      } catch (e) {
        if ((e as NodeJS.ErrnoException).code !== 'EEXIST') throw e;
        let text: string;
        try {
          text = readFileSync(path, 'utf8');
        } catch (e2) {
          if ((e2 as NodeJS.ErrnoException).code === 'ENOENT') continue; // released just now
          throw e2;
        }
        const holder = Number(text.trim());
        return { ok: false, holder, stale: !alive(holder) };
      }
      const release = () => {
        try {
          if (readFileSync(path, 'utf8') === me) rmSync(path);
        } catch {
          // already gone
        }
      };
      process.on('exit', release);
      // Ctrl-C or a kill request still ends the command at once, but through 'exit', so the lock
      // is released. Only a hard kill or a crash of Node itself can leave a stale lock.
      // Deep pass V7: closing the terminal window (SIGHUP) too.
      process.once('SIGINT', () => process.exit(130));
      process.once('SIGTERM', () => process.exit(143));
      process.once('SIGHUP', () => process.exit(129));
      return { ok: true };
    }
    return { ok: false, holder: Number.NaN, stale: false };
  } finally {
    rmSync(tmp, { force: true });
  }
}
