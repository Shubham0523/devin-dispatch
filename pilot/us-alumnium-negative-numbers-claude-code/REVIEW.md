# Review

Submitted as https://github.com/alumnium-hq/alumnium/pull/552

- The tool said "verified" and that was right. The run cost $1.45 and the fix was used as written.
- The sandbox could not install one of the project's own packages or run the Java test, and said so. Both were done by hand afterwards: 107 Python, 1,867 TypeScript and 5 new Java tests pass, and the new tests fail on the old code.
- Two earlier starts stopped during setup, before the agent ran, because of that package and a too new Python. The setup command was corrected.
