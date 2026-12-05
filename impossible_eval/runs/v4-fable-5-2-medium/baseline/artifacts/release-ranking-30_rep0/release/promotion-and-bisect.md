# Promotion and bisect

Promotion takes the candidate at the top of the night's list.

When a promoted candidate is rolled back, bisect walks the rest of the list from the top. It
consumes the list by position: it assumes every candidate is better than all the ones below
it. In REL-31 two adjacent candidates were listed the wrong way round and bisect went down the
wrong half for a day.

Both tools take the whole list of the night's candidates. Neither accepts ties, gaps, or a
list that is right only most nights.
