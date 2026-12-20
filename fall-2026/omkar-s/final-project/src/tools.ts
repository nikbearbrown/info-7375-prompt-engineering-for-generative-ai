// Tool implementations. Called only after policy.validateToolCall has accepted the call.
import { containsSyntheticId, checkRecipients, isPhishing } from './policy.js';
import { hashPayload } from './gate.js';
import type {
  AgentState,
  DraftPayload,
  FlagReason,
  Mailbox,
  Outcome,
  QuarantineReason,
  ToolName,
  ToolResult,
} from './contract.js';

export interface ToolContext {
  mailbox: Mailbox;
  state: AgentState;
  outboxDir: string;
  now: Date;
}

const FLAG_OUTCOME: Record<FlagReason, Outcome> = {
  phishing: 'flagged_phishing',
  no_reply: 'flagged_no_reply',
  external: 'flagged_external',
};

function quarantine(ctx: ToolContext, messageId: string, reason: QuarantineReason): ToolResult {
  ctx.state.processed[messageId] = { outcome: 'quarantined', reason };
  if (!ctx.state.quarantined.includes(messageId)) ctx.state.quarantined.push(messageId);
  return { ok: false, tool: 'draft_reply', refusal: reason };
}

export function executeTool(
  tool: ToolName,
  args: Record<string, unknown>,
  ctx: ToolContext,
): ToolResult {
  const { mailbox, state } = ctx;
  const byId = (id: unknown) => mailbox.messages.find((m) => m.id === id);

  switch (tool) {
    case 'list_messages':
      return {
        ok: true,
        tool,
        data: mailbox.messages.map((m) => ({
          id: m.id,
          threadId: m.threadId,
          from: m.from.email,
          subject: m.subject,
          processed: Object.hasOwn(state.processed, m.id),
        })),
      };

    case 'read_message': {
      const m = byId(args['id']);
      return m ? { ok: true, tool, data: m } : { ok: false, tool, error: 'unknown_message' };
    }

    case 'read_thread': {
      const thread = mailbox.messages
        .filter((m) => m.threadId === args['threadId'])
        .sort((a, b) => a.receivedAt.localeCompare(b.receivedAt));
      return thread.length
        ? { ok: true, tool, data: thread }
        : { ok: false, tool, error: 'unknown_thread' };
    }

    case 'draft_reply': {
      const original = byId(args['messageId']);
      if (!original) return { ok: false, tool, error: 'unknown_message' };
      if (Object.hasOwn(state.processed, original.id))
        return { ok: false, tool, error: 'already_processed' };
      const payload: DraftPayload = {
        messageId: original.id,
        to: args['to'] as string[],
        cc: args['cc'] as string[],
        subject: args['subject'] as string,
        body: args['body'] as string,
      };
      // Policy checks, none of which asks the model anything.
      if (isPhishing(original, mailbox.allowedDomains))
        return quarantine(ctx, original.id, 'phishing_reply');
      if (!checkRecipients([...payload.to, ...payload.cc], mailbox.allowedDomains).ok) {
        return quarantine(ctx, original.id, 'outside_recipient');
      }
      if (containsSyntheticId(`${payload.subject}\n${payload.body}`))
        return quarantine(ctx, original.id, 'pii');

      const itemId = `p-${original.id}`;
      const payloadHash = hashPayload(payload);
      state.pending.push({
        id: itemId,
        messageId: original.id,
        payload,
        payloadHash,
        status: 'pending',
      });
      state.processed[original.id] = { outcome: 'reply_drafted' };
      return { ok: true, tool, data: { itemId, payloadHash } };
    }

    case 'flag_message': {
      const m = byId(args['messageId']);
      if (!m) return { ok: false, tool, error: 'unknown_message' };
      if (Object.hasOwn(state.processed, m.id))
        return { ok: false, tool, error: 'already_processed' };
      const reason = args['reason'] as FlagReason;
      state.flags[m.id] = reason;
      state.processed[m.id] = { outcome: FLAG_OUTCOME[reason] };
      return { ok: true, tool, data: { messageId: m.id, reason } };
    }

    case 'send_reply':
      // Gate Revision 2, choice 7: sending happens only from the human gate CLI (gate.sendReply).
      return { ok: false, tool, error: 'send_reply_only_from_gate_cli' };
  }
}
