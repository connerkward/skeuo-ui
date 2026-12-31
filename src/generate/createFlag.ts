// Conner Ward via Claude Code 2026
/** "Create your own skin" is off until the release (Conner, 2026-12-30). false hides every way in and makes the paid
 *  server calls behind it (/api/generate, /api/cutout, /api/extract) answer 503. true brings all of it back.
 *  Local development keeps its own handlers (server/devApiPlugin.ts) and is not affected. */
export const CREATE_ENABLED = false;
