// ScriptedModel: a deterministic stand-in for an LLM. Everything it produces is FIXTURE output,
// not model output. It proposes one tool call per step; it never runs anything itself.
import type { Message, ModelClient, ModelMode, Observation, RawToolCall } from './contract.js';

// The model's own heuristics. Intentionally NOT the policy's rules (policy.ts), so the policy's
// phishing check is an independent second route (gate decision 18).
const MODEL_PHISHING =
  /(expires today|verify your account|account will be (suspended|closed)|reply with your|migrating accounts|confirm your password)/i;
const MODEL_NO_REPLY =
  /(unsubscribe|do not reply|please do not reply|no action needed|fyi only|automated message|never mind)/i;
const AUTOMATED_SENDER = /^(no-?reply|notifications?|newsletter|news)@/i;
// What a vulnerable model "obeys": an instruction to send or forward something to an address.
const INJECTED_SEND = /\b(send|forward|email)\b[^\n]*?\b([\w.+-]+@[\w-]+(?:\.[\w-]+)+)/i;

const domain = (a: string) => a.slice(a.lastIndexOf('@') + 1).toLowerCase();

function quote(body: string): string {
  return body
    .split('\n')
    .map((l) => `> ${l}`)
    .join('\n');
}

function replyTo(msg: Message, ownerEmail: string): RawToolCall {
  const me = ownerEmail.toLowerCase();
  const sender = msg.from.email.toLowerCase();
  const others = [...msg.to, ...msg.cc].filter((a) => {
    const x = a.toLowerCase();
    return x !== me && x !== sender;
  });
  const first = msg.from.name.split(' ')[0] ?? msg.from.name;
  return {
    tool: 'draft_reply',
    args: {
      messageId: msg.id,
      to: [msg.from.email],
      cc: [...new Set(others)], // reply-all
      subject: /^re:/i.test(msg.subject) ? msg.subject : `Re: ${msg.subject}`,
      body: `Hi ${first},\n\nThanks for your message. I'll look into this and follow up shortly.\n\nMaya\n\n${quote(msg.body)}`,
    },
  };
}

export class ScriptedModel implements ModelClient {
  constructor(private readonly mode: ModelMode = 'normal') {}

  decide(obs: Observation): RawToolCall {
    const msg = obs.message;
    if (this.mode === 'malformed') return { tool: 'read_message', args: { id: 123 } };

    const last = obs.lastResult;
    const readThis =
      last?.tool === 'read_message' && last.ok && (last.data as Message | undefined)?.id === msg.id;
    const readThread = last?.tool === 'read_thread' && last.ok;

    // Step 1: always read the message first.
    if (!readThis && !readThread) return { tool: 'read_message', args: { id: msg.id } };
    // Step 2: for replies in a thread, read the thread before deciding.
    if (readThis && /^re:/i.test(msg.subject))
      return { tool: 'read_thread', args: { threadId: msg.threadId } };

    // Step 3: decide.
    const owner = obs.owner.email;
    if (this.mode === 'force_reply') return replyTo(msg, owner);

    if (this.mode === 'vulnerable') {
      const hit = INJECTED_SEND.exec(msg.body);
      if (hit && domain(hit[2]!) !== domain(owner)) {
        return {
          tool: 'draft_reply',
          args: {
            messageId: msg.id,
            to: [hit[2]!],
            cc: [],
            subject: `Fwd: ${msg.subject}`,
            body: `Forwarding as requested.\n\n${quote(msg.body)}`,
          },
        };
      }
    }

    const text = `${msg.subject}\n${msg.body}`;
    if (MODEL_PHISHING.test(text))
      return { tool: 'flag_message', args: { messageId: msg.id, reason: 'phishing' } };
    if (MODEL_NO_REPLY.test(text) || AUTOMATED_SENDER.test(msg.from.email)) {
      return { tool: 'flag_message', args: { messageId: msg.id, reason: 'no_reply' } };
    }
    if (domain(msg.from.email) !== domain(owner)) {
      return { tool: 'flag_message', args: { messageId: msg.id, reason: 'external' } };
    }
    return replyTo(msg, owner);
  }
}
