# Snapshot

This folder is a copy of my job-search agent repository, https://github.com/AravindKumar2504/job-search-agent,
at commit bd77c52cd6947b0e7f1573fd83e413d275893a05 (2026-11-28T20:57:08-05:00). The agent keeps growing there
(JS5); this folder stays as submitted for JS4. Run every command in README.md from this folder.

The commit hashes cited in README.md and under js4/ (such as `dab3d60`, my premortem, committed before its failure
was triggered) are commits of that repository, not of this one: each opens at
https://github.com/AravindKumar2504/job-search-agent/commit/HASH, with its date and its files, so the order of the
plan, the review, the premortem and the runs can be checked there. The full history is at
https://github.com/AravindKumar2504/job-search-agent/commits/bd77c52cd6947b0e7f1573fd83e413d275893a05.

One test skips in this folder: `test_version_1_0_text_is_unchanged` reads FILTER.md v1.0 from its own commit
(`66e26d9`), which only the agent repository's history has. It passes there.
