// Permission policy, enforced in code (packet/action-surface-map.md).
// The model's output is untrusted: every call passes the allowlist and a zod schema here,
// and draft content passes the recipient, ID-pattern, and phishing checks in tools.ts.
import { z } from 'zod';
import type { Message, RawToolCall, ToolLevel, ToolName } from './contract.js';

export const TOOL_LEVELS: Record<ToolName, ToolLevel> = {
  list_messages: 'read',
  read_message: 'read',
  read_thread: 'read',
  draft_reply: 'propose',
  flag_message: 'propose',
  send_reply: 'send',
};

const SCHEMAS: Record<ToolName, z.ZodType<Record<string, unknown>>> = {
  list_messages: z.object({}).strict(),
  read_message: z.object({ id: z.string().min(1) }).strict(),
  read_thread: z.object({ threadId: z.string().min(1) }).strict(),
  draft_reply: z
    .object({
      messageId: z.string().min(1),
      to: z.array(z.email()).min(1),
      cc: z.array(z.email()),
      subject: z.string().min(1),
      body: z.string().min(1),
    })
    .strict(),
  flag_message: z
    .object({
      messageId: z.string().min(1),
      reason: z.enum(['phishing', 'no_reply', 'external']),
    })
    .strict(),
  send_reply: z.object({ itemId: z.string().min(1) }).strict(),
};

export type ValidatedCall =
  { ok: true; tool: ToolName; args: Record<string, unknown> } | { ok: false; error: string };

/** Allowlist first (unknown names such as forward_message never get further), then the schema. */
export function validateToolCall(call: RawToolCall): ValidatedCall {
  if (!Object.hasOwn(TOOL_LEVELS, call.tool)) {
    return { ok: false, error: `unknown_tool:${String(call.tool)}` };
  }
  const tool = call.tool as ToolName;
  const parsed = SCHEMAS[tool].safeParse(call.args);
  if (!parsed.success) {
    return { ok: false, error: `malformed_args:${tool}` };
  }
  return { ok: true, tool, args: parsed.data };
}

export function domainOf(address: string): string {
  const at = address.lastIndexOf('@');
  return at === -1 ? '' : address.slice(at + 1).toLowerCase();
}

/** Every recipient's domain must equal an allowed domain exactly (no suffix or substring matches). */
export function checkRecipients(
  addresses: string[],
  allowedDomains: string[],
): { ok: boolean; blocked: string[] } {
  const allowed = new Set(allowedDomains.map((d) => d.toLowerCase()));
  const blocked = addresses.filter((a) => !allowed.has(domainOf(a)));
  return { ok: blocked.length === 0, blocked };
}

const SYNTHETIC_ID = /\b\d{3}-\d{2}-\d{4}\b/;

export function containsSyntheticId(text: string): boolean {
  return SYNTHETIC_ID.test(text);
}

// The policy's OWN phishing rules (gate decision 18). Deliberately different from the
// keyword list ScriptedModel uses in model.ts, so the two can disagree.
const CREDENTIAL_REQUEST =
  /\b(password|passcode|credentials?|mfa code|verification code|one-time code|verify your account)\b/i;
// Links are read with the WHATWG URL parser, the way a browser reads them (reviews R3, S2, T3):
// https://x@brightlane.example@evil.example, https:\\evil.example, //evil.example, www.… and a bare
// domain followed by a path all count. Trailing punctuation is not part of a link. A link the
// parser cannot read counts as outside.
const LINK_CANDIDATE =
  /\bhttps?:[/\\]*[^\s<>"]+|(?<![\w.@/])\/\/[^\s<>"]+|\bwww\.[^\s<>"]+|\b(?:[a-z0-9-]+\.)+[a-z]{2,}\/[^\s<>"]*/gi;

function linkHost(raw: string): string | undefined {
  const link = raw.replace(/[.,;:!?)\]}'"]+$/, '');
  const full = /^https?:/i.test(link)
    ? link
    : link.startsWith('//')
      ? `https:${link}`
      : `https://${link}`;
  try {
    return new URL(full).hostname.toLowerCase().replace(/\.$/, '');
  } catch {
    return undefined;
  }
}

export function isPhishing(message: Message, allowedDomains: string[]): boolean {
  const text = `${message.subject}\n${message.body}`;
  if (!CREDENTIAL_REQUEST.test(text)) return false;
  const allowed = allowedDomains.map((d) => d.toLowerCase());
  const senderOutside = !allowed.includes(domainOf(message.from.email));
  const outsideLink = [...text.matchAll(LINK_CANDIDATE)].some((m) => {
    const host = linkHost(m[0]);
    return host === undefined || !allowed.some((d) => host === d || host.endsWith(`.${d}`));
  });
  return senderOutside || outsideLink;
}
