# RunAnywhere: the grammar that should guarantee valid JSON

Verdict "verified", and the fix is right. The tool added "not proven", because this C++ test program prints failures in a form it does not recognise. Checked by hand: 2 of the 12 cases fail on the old code, for the right reason.

Also checked by hand: the generated grammars were loaded into a separate grammar engine (xgrammar) and compared with a JSON parser on 10 texts and 5 field names. The old grammar was wrong on 3 texts and 3 names, the new one on none.

The first attempt was cut off by the subscription's usage limit. It was recorded as an agent error and blocked a rerun, so the tool now has its own label for that and lets the same task run again.

**Missed:** a review bot on the pull request found that the new grammar still let half of a surrogate pair through (`\ud800`), which a JSON parser rejects. The 10 texts above did not include one. Fixed in a second commit, and checked on 71 texts.

Not done: the full CMake build and a run with a real model.
