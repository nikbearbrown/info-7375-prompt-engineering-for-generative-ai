# Spotify's Lever board answered with an empty list (found 2026-12-13)

Unplanned, found while reading the L1 records (run 20261213T181649Z).

- L1, 18:16:49 UTC, LIVE FETCH: GET https://api.lever.co/v0/postings/spotify?mode=json answered HTTP 200 with 2 bytes, "[]" (evidence/raw/20261213T181649Z-B-lever-spotify-a1.json, sha256 4f53cda18c2baa0c...). On Dec 7 the same URL listed 110 postings (evidence/raw/20261207T015823Z-B-lever-spotify-a1.json).
- The trace records S2 as "checked" and S3 as new 0, still listed 0, missing 110 (runs/20261213T181649Z/trace-B.jsonl).
- Memory: before L1 (state.v5.json) Spotify had 110 listed and 10 gone. After L1 (state.v7.json): 30 gone and 90 cannot tell. The 20 postings looked up in S5 all answered 404 and became gone; the other 90 became cannot tell, because absence from a list alone proves nothing in the JS4 design.
- 19:38:26 UTC, LIVE FETCH outside the agent (curl): the same URL still answered 200 with 2 bytes (C18, unsupported: the curl output was not saved).
- No step warned that a board which listed 110 postings six days earlier now listed none. The run status was "finished, 1 expected failure" (the planned no-such-board).
- The drill's independent check used the same list (19:33:27 UTC): "in_list false" on an empty list is weak evidence, so the closed verdict rests on the posting URL's 404.
