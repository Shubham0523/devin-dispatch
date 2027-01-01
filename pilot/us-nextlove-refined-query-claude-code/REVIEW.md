# Seam (YC), Claude Code

**Bug:** the route type generator crashed on some valid Zod 4 schemas and then wrote no types for any route.

**Fix:** it handles query params with extra checks, and all kinds of literal values.

- Harness: verified. It could not name the failing tests on the old code, so that was checked by hand: 10 of the 12 new tests fail there.
- Checked again: 28 tests pass on Zod 4. Trying Zod 3 showed a small older bug with path parameters, which was fixed by hand in a third commit.
- Not checked: Node 22 and 24, or the example project.
- PR opened: https://github.com/seamapi/nextlove/pull/217
- Cost: 0.80 USD
