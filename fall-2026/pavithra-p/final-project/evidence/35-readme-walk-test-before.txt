# README walk test run before the A36 change. 2026-12-19 19:16 EST.
# Found by walking the README from a clean copy of 59d9e34d: after step 4, 'python3 scripts/export_attempts.py' printed 26 PROBLEM lines for the new run and exited 1.
# Command: python3 -m unittest tests.test_readme_walk -v

test_a_run_folder_newer_than_the_export_is_skipped_and_named (tests.test_readme_walk.ExportCheckSkipsRunsMadeAfterTheExport.test_a_run_folder_newer_than_the_export_is_skipped_and_named) ... FAIL

======================================================================
FAIL: test_a_run_folder_newer_than_the_export_is_skipped_and_named (tests.test_readme_walk.ExportCheckSkipsRunsMadeAfterTheExport.test_a_run_folder_newer_than_the_export_is_skipped_and_named)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<project>/tests/test_readme_walk.py", line 35, in test_a_run_folder_newer_than_the_export_is_skipped_and_named
    self.assertEqual(code, 0, printed.getvalue())
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1 != 0 : PROBLEM: failure-planted-new X05 run 1: status DECLINED in the export, READY saved
re-derived 2 saved evaluation rows from evidence/attempts/; 1 problem(s)


----------------------------------------------------------------------
Ran 1 test in 0.047s

FAILED (failures=1)
