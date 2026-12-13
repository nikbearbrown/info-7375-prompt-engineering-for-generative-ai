# CONTROLLED FAILURE — Job-Search Agent 5

**Author:** Lavanya R.

## 1. Prediction (written before the failure is triggered)

**Expected failure:** The liveness check may say a posting is still live just because its page still loads, even if the company has changed an important requirement, such as sponsorship or experience level. The filter and Claude could both miss that change if they judge the same saved version.

**Independent check:** Before acting on a shortlist, I will open the employer’s current posting myself and compare its full text with the saved copy, paying special attention to location, experience, and sponsorship requirements. This check uses the current employer page, not the agent’s filter, Claude’s judgment, or the liveness result. If the posting differs, I will stop and mark the proposal “not yet” until it is reviewed again.

## 2. Triggered

## 3. Caught

## 4. Recovery and review
