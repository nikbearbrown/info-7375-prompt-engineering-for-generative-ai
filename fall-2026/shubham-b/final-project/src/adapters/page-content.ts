/**
 * What counts as a page worth scanning (remediation A3, docs/DECISIONS.md ADR-0014). Pure logic.
 *
 * A blank page, an error page, an empty response or a non-HTML file has no axe violations, so without these
 * checks it reads as a clean scan. Both adapters turn a problem found here into `NAVIGATION_FAILED`.
 *
 * Limit: a "soft 404" that returns 200 with real markup and visible text still passes. Nothing here can tell
 * an error page from a page that says it is one; the screenshots at the human gate are the only check.
 */

export interface PageSnapshot {
  readonly hasBody: boolean;
  /** Length of the visible text of the body (hidden text does not count). */
  readonly textLength: number;
  /** Images, media, frames, links and form controls in the body. */
  readonly contentElements: number;
}

/** Evaluated in the page, after load, to produce a `PageSnapshot`. */
export const SNAPSHOT_SCRIPT = `(() => {
  const b = document.body;
  if (!b) return { hasBody: false, textLength: 0, contentElements: 0 };
  return {
    hasBody: true,
    textLength: (b.innerText || '').trim().length,
    contentElements: b.querySelectorAll('img,svg,canvas,video,audio,picture,object,embed,iframe,input,button,select,textarea,a[href]').length,
  };
})()`;

/** Null when the response can be a page; otherwise why not. `status` is null when the browser gave no response. */
export function responseProblem(status: number | null, contentType: string | null): string | null {
  if (status === null) return 'the browser returned no response for the page';
  if (status >= 400) return `the page answered HTTP ${status}`;
  if (status < 200 || status >= 300 || status === 204 || status === 205) return `the page answered HTTP ${status}, which is not a page body`;
  if (contentType !== null) {
    const type = (contentType.split(';')[0] ?? '').trim().toLowerCase();
    if (type !== 'text/html' && type !== 'application/xhtml+xml') return `the response content type is ${type === '' ? 'empty' : type}, not HTML`;
  }
  return null;
}

/** Null when the loaded page shows something; otherwise why it does not. */
export function contentProblem(snap: PageSnapshot): string | null {
  if (!snap.hasBody) return 'the document has no body';
  if (snap.textLength === 0 && snap.contentElements === 0) return 'the page has no visible content';
  return null;
}
