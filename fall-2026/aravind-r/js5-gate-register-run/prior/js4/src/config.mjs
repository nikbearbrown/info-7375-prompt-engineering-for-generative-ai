// load_config (plan.json step 1): reads budget.json (through the policy's read-only loader),
// config/permissions.json and config/boards.json. It writes none of them.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { loadBudget } from './policy.mjs';

export function loadConfig(root) {
  return {
    budget: loadBudget(join(root, 'budget.json')),
    permissions: JSON.parse(readFileSync(join(root, 'config', 'permissions.json'), 'utf8')),
    boards: JSON.parse(readFileSync(join(root, 'config', 'boards.json'), 'utf8')),
  };
}
