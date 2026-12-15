# Chonkie bug hunt (Claude Code), Chonkie, YC X25

**Bug:** `MarkdownChef.extract_chunks` (`src/chonkie/chef/markdown.py`) walks the code-block/table/image spans in
order and sets `current_index = index[1]`. An image *inside* a fenced code block ends before the block does, so the
cursor steps backwards and the rest of the code block is emitted again as a prose chunk: duplicated text in RAG
chunks. Any README that shows `![alt](src)` inside a code sample hits it.
**Fix:** `current_index = max(current_index, index[1])` (1 line).

- Harness: **verified** (no new failures) and **proven**:
  `tests/chef/test_markdown_chef.py::TestMarkdownChef::test_image_inside_code_block_does_not_leak_code_into_chunks`
  fails on the base and passes with the fix. Mutation check: 1 of 1 deliberate break caught.
- Human review: correct, minimal and new (`dupes`: no open PR or issue mentions `MarkdownChef`; main unchanged).
  Good PR candidate. The agent also noticed `extract_images` compares a string to a list of image objects
  (`while key in images`), so duplicate-alias suffixing never runs. Left alone: worth an issue.
- Cost $0.29. Self-report correct.
