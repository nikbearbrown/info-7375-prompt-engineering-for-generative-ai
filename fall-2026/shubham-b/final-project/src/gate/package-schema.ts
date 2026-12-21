import { z } from 'zod';
import { DiffHashSchema, RepoRefSchema, UsdMicrosSchema } from '../schemas';

const ArtifactRefSchema = z.strictObject({
  path: z.string().min(1).max(200),
  sha256: z.string().regex(/^[0-9a-f]{64}$/),
});

/** The shape of what the agent sends to the gate. Strict: unknown fields are refused. */
export const ReviewPackageSchema = z.strictObject({
  proposalId: z.string().regex(/^[A-Za-z0-9_-]{1,80}$/),
  runId: z.string().min(1).max(80),
  repo: RepoRefSchema,
  baseBranch: z.string().min(1).max(200),
  headBranch: z.string().min(1).max(200),
  diff: z.string(),
  diffHash: DiffHashSchema,
  fixedViolationKeys: z.array(z.string().min(1).max(100)).max(500),
  remainingViolationCount: z.number().int().nonnegative(),
  before: z.array(ArtifactRefSchema).max(200),
  after: z.array(ArtifactRefSchema).max(200),
  layoutDiffs: z.array(ArtifactRefSchema).max(200),
  rescanScanIds: z.array(z.string().min(1).max(100)).max(500),
  budgetUsed: z.strictObject({ stepsUsed: z.number().int().nonnegative(), usdMicrosUsed: UsdMicrosSchema }),
});
