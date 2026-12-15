# Input map

Every outside input and the code that reads it (security rule S2). The security reviewer blocks a
PR that adds an input without a row. Every reader here is fuzzed.

| Input | Source | Reader (file:function) | Checks | Fuzzed by |
| --- | --- | --- | --- | --- |
|  | save file / config / mod / network / import / link cable / clipboard |  | schema, size, ranges, paths |  |
