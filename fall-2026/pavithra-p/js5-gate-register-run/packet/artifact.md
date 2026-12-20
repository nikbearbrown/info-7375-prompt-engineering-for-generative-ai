# artifact

Pavithra Prasad · INFO 7375 · JS5 · packet written 2026-12-13

The released shortlists, each written by release from the approved proposal JSON and read back before it counted:

- [out/shortlist-20261213T181649Z-b1.md](../out/shortlist-20261213T181649Z-b1.md): Figma, Software Engineer - Full Stack (L1, batch 1).
- [out/shortlist-20261213T181649Z-b2.md](../out/shortlist-20261213T181649Z-b2.md): Figma, Support Engineer, AI & Automations (L1, batch 2).
- [out/shortlist-20261213T193140Z-drill-s2-b1.md](../out/shortlist-20261213T193140Z-drill-s2-b1.md): the drill's recovery, Full Stack again, from REPLAY data. Its own header does not say REPLAY; the file is left exactly as released, because its hash is part of the release record.
- [out/shortlist-20261213T221116Z-b1.md](../out/shortlist-20261213T221116Z-b1.md): Figma, Software Engineer - Full Stack (L2, batch 1, after the scope recheck).

Each file names its proposal fingerprint, my decision, and the time of the independent check. Its header says "every posting below was open"; that sentence is written by agent5/release.py. For these Greenhouse postings it means the posting URL and a fresh list agreed. For a Ramp (Ashby) posting it would only mean "still in the board list", and the header does not say so. No Ashby posting was released. The files are left as released, because they are records (audit finding 4). The approved proposals are in proposals/, and `shasum -a 256 proposals/<file>` prints the file's own name.

How to reproduce: the commands are in [README.md](../README.md). A new live run will not reproduce these files, because the boards change; the records in runs/, evidence/raw/ and approvals/ are what this artifact rests on.
