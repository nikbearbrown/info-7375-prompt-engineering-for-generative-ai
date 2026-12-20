// Two tests written by Omkar Salian (gate Revision 3, #3).
// Claude set up this empty file and the imports only; the test ideas and code below are mine.
//
// Test 1 — a meaningful success OUTSIDE the demo path (not d01 approve → send).
// Test 2 — a failure that matters (something that must be refused or caught).
//
// Run:  npx vitest run tests/omkar.test.ts
import { describe, it, expect } from 'vitest';
import { runAgent } from '../src/loop.js';
import { ScriptedModel } from '../src/model.js';
import { newState } from '../src/state.js';
import { approve, defer, hashPayload, refuse, sendReply } from '../src/gate.js';
import {
  checkRecipients,
  containsSyntheticId,
  isPhishing,
  validateToolCall,
} from '../src/policy.js';
import { reconcile } from '../src/reconcile.js';
import { devSubset, fakeModel, hoursLater, loadMailbox, outboxFiles, T0, tmp } from './helpers.js';

describe('Omkar — my own tests', () => {
  it.todo('test 1: (describe the success you are checking)');
  it.todo('test 2: (describe the failure you are checking)');
});
