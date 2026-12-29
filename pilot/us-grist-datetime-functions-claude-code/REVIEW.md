# Review

One more case was fixed by hand: YEARFRAC with basis -1 and two datetimes in different years raised the same kind of error. The tool says not proven, because the tests are doctests in the source file. With the old code the three functions' doctests fail. On 20,000 random calls to each function, no result that worked before changed.
