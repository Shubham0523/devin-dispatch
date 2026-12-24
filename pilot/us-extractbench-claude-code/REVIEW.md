# Changed after the run

The agent's fix still rounded numbers longer than 28 digits (`Decimal.normalize()`), while its changelog note said every digit is kept. The key now writes the number out in full, with a test for a 30-digit ID.
