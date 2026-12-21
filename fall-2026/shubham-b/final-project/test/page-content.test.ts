/**
 * What counts as a page worth scanning (remediation A3, docs/DECISIONS.md ADR-0014).
 *
 * A blank page, an error page, an empty response or a non-HTML file has zero axe violations. Without these
 * checks that reads as "clean", and a run can stop `clean_rescan` before any model call.
 * Pure logic: the browser tests that serve real blank pages are in test/adapters/browser-pages.test.ts.
 */
import { describe, expect, it } from 'vitest';
import { contentProblem, responseProblem } from '../src/adapters/page-content';

describe('responseProblem: is this response a page at all', () => {
  it.each([
    [200, 'text/html'],
    [200, 'text/html; charset=utf-8'],
    [200, 'TEXT/HTML'],
    [200, 'application/xhtml+xml'],
    [200, null], // no header: the browser sniffs, and the content check still applies
    [201, 'text/html'],
  ])('accepts status %s with content type %s', (status, type) => {
    expect(responseProblem(status, type)).toBeNull();
  });

  it('refuses a missing response (goto can return null)', () => {
    expect(responseProblem(null, 'text/html')).toMatch(/no response/i);
  });

  it.each([404, 410, 500, 503, 401, 403])('refuses HTTP %s and names the status', (status) => {
    expect(responseProblem(status, 'text/html')).toMatch(new RegExp(`HTTP ${status}`));
  });

  it.each([204, 205, 301, 302, 304, 100])('refuses a final status of %s, which is not a page body', (status) => {
    expect(responseProblem(status, 'text/html')).not.toBeNull();
  });

  it.each(['application/json', 'text/plain', 'image/png', 'application/pdf', 'text/css', 'application/octet-stream'])('refuses the content type %s', (type) => {
    expect(responseProblem(200, type)).toMatch(/content type/i);
  });
});

describe('contentProblem: does the loaded page show anything', () => {
  it('refuses a document with no body', () => {
    expect(contentProblem({ hasBody: false, textLength: 0, contentElements: 0 })).toMatch(/no body|no visible content/i);
  });

  it('refuses a body with no visible text and nothing a person could see or use', () => {
    expect(contentProblem({ hasBody: true, textLength: 0, contentElements: 0 })).toMatch(/no visible content/i);
  });

  it('accepts a page with visible text', () => {
    expect(contentProblem({ hasBody: true, textLength: 12, contentElements: 0 })).toBeNull();
  });

  it('accepts a page that is only an image, a control or a link', () => {
    expect(contentProblem({ hasBody: true, textLength: 0, contentElements: 1 })).toBeNull();
  });
});
