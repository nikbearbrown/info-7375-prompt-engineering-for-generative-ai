/**
 * A conservative lint of the NEW text of an edit (remediation P2, docs/DECISIONS.md ADR-0018). Pure logic.
 *
 * It refuses text that adds a script element, an inline event-handler attribute or a `javascript:` URL.
 * That is all it does. It is defense in depth: it narrows what a hostile page or a confused model can write
 * through an otherwise allowed edit, and it does NOT establish that an edit is safe or correct. Misleading
 * alt text, an added link, changed wording or a harmful style all pass it. A person reading the exact diff
 * at the gate is the control for those, and approval stays mandatory.
 *
 * It errs towards refusing. A replacement that happens to contain, for example, an attribute named
 * `online=` is refused too, and the fix has to be made by a person.
 */

const safeChar = (code: number): string => (code >= 0 && code <= 0x10ffff ? String.fromCodePoint(code) : '');

/** The character references an HTML parser decodes in an attribute: numeric ones, and the named ones that hide a scheme. */
function decodeReferences(text: string): string {
  return text
    .replace(/&#x([0-9a-f]+);?/gi, (_m, hex: string) => safeChar(parseInt(hex, 16)))
    .replace(/&#(\d+);?/g, (_m, dec: string) => safeChar(parseInt(dec, 10)))
    .replace(/&(tab|newline|colon);/gi, (_m, name: string) => ({ tab: '\t', newline: '\n', colon: ':' })[name.toLowerCase() as 'tab' | 'newline' | 'colon']);
}

/** Null when the new text is acceptable; otherwise a short reason. The text itself is never echoed. */
export function contentLintProblem(replacement: string): string | null {
  const text = decodeReferences(replacement);
  if (/<\s*\/?\s*script\b/i.test(text)) return 'it adds a script element';
  if (/[\s"'`/]on[a-z]{2,}\s*=/i.test(text)) return 'it adds an inline event-handler attribute';
  // Browsers ignore tabs, newlines and other control characters inside a URL scheme, so squeeze them out.
  const squeezed = text.replace(/[\u0000-\u0020\u007f-\u009f]+/g, '').toLowerCase();
  if (/(?:=|url\()["'`]?javascript:/.test(squeezed)) return 'it adds a javascript: URL';
  return null;
}
