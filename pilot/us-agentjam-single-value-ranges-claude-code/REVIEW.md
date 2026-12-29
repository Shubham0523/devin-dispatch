# AgentJam: "9 to 9" was read as every hour

Verdict "verified", and it is right.

The bug came from giving the same 1,553 schedules to the Python and JavaScript kits. After the fix the comparison ran again on 1,605. Of the schedules with such a range, 90 were read differently before and 4 after. Those 4 have other causes. No other schedule changed.

Not done: a check of how the company's hosted network reads them.
