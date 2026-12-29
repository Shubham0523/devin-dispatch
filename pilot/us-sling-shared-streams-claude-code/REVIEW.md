# Sling: a replication also ran another one's streams

Verdict "verified", and it is right. The new tests fail on the old code because both `Replication` objects shared one default dictionary.

Also checked with Sling's real program on CSV files: running only the second replication wrote both outputs on the old code, and only its own on the new.

Not done: a run on a real database.
