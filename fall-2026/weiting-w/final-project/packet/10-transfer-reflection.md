# 10 — Transfer reflection

## What I will hand to an agent more readily
I will be more comfortable asking an agent to implement code and write tests once I have defined a clear contract. In this project, Claude helped me create deliberately broken versions of the checker to see whether my evaluation could catch their mistakes. It also saved me time by running the checker on real Unity projects and comparing the results. I would use an agent again to check review findings one by one against the implementation.

## What I will keep practicing myself
I want to keep practicing how to decide whether a result is actually correct, especially when it depends on how Unity works. During G1, I noticed that the code comments would give Claude the correct answers, even though none of my tests caught this problem. My Unity experience also helped me judge difficult cases, such as whether `Use` should be renamed to `Interact` and whether `Boss` had a justified replacement. The `input-01` case taught me that if both the checker and the expected result are based on the same misunderstanding, a passing test can still be misleading. I need to keep checking the actual behavior of Unity APIs instead of relying only on test results.

## The driver's seat
- **What AI did:** AI helped write the Python code, create tests, draft documentation, and run the evaluation.
- **What I did:** I defined the scope, wrote my own held-out cases, made decisions at G1 and G2, selected real Unity projects, approved the hard-case expectations, and decided which review findings to address.
- **Why that part stays mine:** I chose to let Claude select the next step without giving it the authority to stop the overall run or modify the Unity project on its own. A wrong replacement could introduce a runtime bug, so I wanted to review the findings and decide on any change myself. This limits the agent's autonomy, but I prefer that trade-off because I am responsible for the project and its behavior.

## Decision: ship / narrow / defer / stop
**Narrow.** I would use the tool for Unity projects that define their own shaders and use the reference patterns covered by the scanner. The tests on two real projects reported no false errors after the fixes, and the checker detected all 56 of the 56 deliberately introduced errors, and gave the right fix for 37 of them. However, the scanner does not reliably cover shader properties defined in `Packages/` or animator state names used with `Animator.StringToHash`. Those are real patterns in Unity development, so I would not treat the tool as a complete validator for every Unity project. I would use it as a human-reviewed checker within its documented scope.
