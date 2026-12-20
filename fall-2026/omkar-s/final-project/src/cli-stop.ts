// Human stop (audit F2): a person stops a run by creating the file STOP in the state folder,
// e.g. `touch state/STOP` from another terminal. The loop checks it before every step.
import { existsSync } from 'node:fs';
import { join } from 'node:path';

export const STOP_FILENAME = 'STOP';

export function stopRequested(stateDir: string): boolean {
  return existsSync(join(stateDir, STOP_FILENAME));
}
