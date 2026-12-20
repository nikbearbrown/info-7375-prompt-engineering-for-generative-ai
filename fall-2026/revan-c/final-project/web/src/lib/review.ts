import type { ChatMessage } from "./types";

// Hints only. Always show the complete reviewed messages, including possible ambiguities.
const country = /\b(?:Argentina|Brazil|Dominican Republic|Guatemala|Indonesia|India|Mexico|Nigeria|Philippines|Turkey|Türkiye|Canada|Germany|Spain|China|United Kingdom|UK)\b/gi;
const amount = /(?:\$\s*|\bUSD\s*)\d(?:[\d,]*\d)?(?:\.\d+)?|\d(?:[\d,]*\d)?(?:\.\d+)?\s*(?:USD|dollars?)\b/gi;
const method = /\b(?:cash pick[ -]?up|cash|bank (?:deposit|transfer|account)|mobile (?:money|wallet)|wallet|home delivery|debit card|credit card|ACH|UPI|GCash)\b/gi;

export function reviewFields(messages: ChatMessage[]) {
  const questions = messages.filter(m => m.role === "user").map(m => m.content).reverse();
  function field(pattern: RegExp) {
    for (const [i, q] of questions.entries()) {
      const matches = q.match(pattern);
      if (!matches && pattern === amount) {
        const changed = q.trim().match(/^(?:(?:okay|ok|actually|yeah|around)[, ]+)*(?:(?:let['’]?s do|make (?:it|that)|send|change (?:it )?to|what about)\s+)?(\d+(?:,\d{3})*(?:\.\d+)?)(?=\s*(?:$|[!?.,]|then\b|instead\b|to\b|please\b))/i);
        if (changed) return "$" + changed[1] + (i ? " (earlier question)" : "");
      }
      if (matches) return [...new Set(matches)].map(v => v[0]!.toUpperCase() + v.slice(1)).join(", ")
        + (i ? " (earlier question)" : "");
    }
    return "Not specified";
  }
  return { amount: field(amount), country: field(country), method: field(method) };
}
