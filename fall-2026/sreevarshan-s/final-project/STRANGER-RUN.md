## Stranger Run — December 19, 2026

Stranger: Gnanasudharsana Ashokumar (classmate)
Date: December 19, 2026
Machine: Their MacBook Pro (clean machine, different user)

Commands they ran:
  unzip final_project_stranger.zip
  cd final_project
  pip install pytest certifi  ← FAILED: pip not found
  pytest                       ← FAILED: pytest not found
  python3 -m agent.loop        ← PASSED

What worked:
- Unzip completed without errors
- python3 -m agent.loop finished successfully
- eval_seeded approved as expected
- eval_changed refused on Rule 1 as expected

What failed:
- pip and pytest were not available on their machine
- They could not run the test suite

What I changed:
- Added to README.md: if pytest is not found, install it with
  python3 -m pip install pytest certifi
  or: pip3 install pytest certifi

What I did not change:
- The agent itself ran correctly without any fixes needed