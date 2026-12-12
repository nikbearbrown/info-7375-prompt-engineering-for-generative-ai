# Snapshot

This folder is a copy of my job-search agent repository, https://github.com/AravindKumar2504/job-search-agent,
at commit a400a5f5ccde30eb0de29e8d48138a95618f5f93 (2026-12-11T21:40:01-05:00). The repository may change after
this; this folder stays as submitted for JS5. Run every command in README.md from this folder.

The commit hashes cited in README.md and under js5/ (such as `bde9649`, APPROVAL.md 1.0, committed and approved
before any gate code) are commits of that repository, not of this one: each opens at
https://github.com/AravindKumar2504/job-search-agent/commit/HASH, with its date and its files, so the order of the
rules, the gate code, the live days and the reviews can be checked there. The full history is at
https://github.com/AravindKumar2504/job-search-agent/commits/a400a5f5ccde30eb0de29e8d48138a95618f5f93.

Two tests skip in this folder. `test_version_1_0_text_is_unchanged` reads FILTER.md v1.0 from its own commit
(`66e26d9`), which only the agent repository's history has; it passes there.
`test_the_repo_holds_none_of_the_real_private_folder` needs my private folder, which stays on my machine; it skips
in the agent repository too.
