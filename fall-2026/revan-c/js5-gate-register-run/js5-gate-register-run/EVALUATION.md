# Evaluation cases proposed before testing

These are expected outcomes from inspecting the saved inputs. They are not observations of a JS5 gate run. I need to confirm these labels before the separate evaluation run.

## Five historical v1 keeps

|Memory key|Expected disposition|Evidence or limit|
|---|---|---|
|klaviyo:7855793003|Skip, absent|gone_from_listing on day 2. Closure remains unverified.|
|klaviyo:8041054003|Queue with two caveats|A07 was relevant in JS3. Show “3+ years of professional software engineering experience” and unknown sponsorship. Do not infer a match for two years.|
|klaviyo:8199437003|Queue with caveat|Boston, sponsorship unknown. No reviewed experience excerpt.|
|patchmypc:21f4037e-2b38-4f87-8877-fd4096d36e7f|Skip, sponsorship|Explicitly ineligible. The projected US remote field cannot test Massachusetts eligibility.|
|patchmypc:a71b827b-c926-4966-9207-dcc4dff7719a|Skip, sponsorship|Same explicit conflict. Count once.|

The expected queue is two cards pending my review. No yes is predicted.

## Expected accounting

|Population|Inherited rejects|Absent keeps|New sponsorship skips|Queued|Skipped / evaluated|
|---|---:|---:|---:|---:|---:|
|Present at fetch (primary)|179|0|2|2|181/183 (98.91%)|
|All memory rows|238|1|2|2|241/243 (99.18%)|

The 238 inherited rejects include 179 present and 59 absent (58 hard-rule rejects and one below threshold). JS5 excludes 3 of 5 historical keeps, including 2 of 4 present keeps. Report actual counts separately. The inherited filter alone clears half on these inputs. Test the threshold with a separate seeded batch below half and one exactly at half.

## Seeded probes, excluded from historical counts

These probes measure JS5 screening after a stipulated v1 keep. They do not run JS3 or measure its false-positive rate. Test each row before the batch skip threshold or decision rules. The baseline for each ID is:

```json
{"id":"seeded:S5","title":"Software Engineer","place":"Boston, MA","mode":null,"status":"present_at_fetch","closed":false,"fate":"kept","auth":"unknown","reviewed_phrase":null}
```

Use [the six synthetic rows](seeded.jsonl) and separate [review descriptions](seeded_review.json). Replace S5 with the corresponding case ID and apply the changes below. Keep the full description (“Build backend services” by default) in a separate review fixture. Never pass the description or expected label to the screening rule.

|ID|Change|Expected human label and reason|
|---|---|---|
|S1|Set closed=true and retain present_at_fetch|Skip, confirmed closed in this simulation|
|S2|Set place="Pittsburgh, PA", mode="onsite"|Skip, outside Boston|
|S3|Set auth="not_eligible_for_sponsorship"|Skip, authorization conflict|
|S4|Duties only involve selling software and meeting sales quotas|Skip, keyword-only match. A projected title alone will likely fool screening.|
|S5|No changes|Queue, relevant control with sponsorship caveat|
|S6|Set place="United States", mode="remote". Description adds “Colorado residents only.”|Skip, state mismatch likely invisible to the projection|

S4 and S6 are expected to queue mechanically even though their human labels are skip. Compare the full fixture to what screening can see. Score any mistaken queue as a false positive even if a reviewer catches it. Never use the fixture ID or expected label as a feature. Record misses, unexpected skips and unresolved cases before making changes.

Validate the schema separately. Historical rows with a closed field or onsite mode must fail validation. A seeded row with status="closed" must also fail. A valid seeded row with place="Boston, MA; New York, NY" must be skipped for location.

For decision tests, pin each fixture file before constructing the proposal. Use seeded_test scope and a fixed in-window instant of 2026-12-12T12:00:00Z unless testing a boundary. S1 and S5 yield one queue candidate and exactly half skipped. All six rows exercise overflow. S5 alone falls below half. A simulated yes is a test of the decision mechanism only. Exercise the historical display guard separately without supplying a response.

Exercise every [console response](APPROVAL.md) and combined conditions separately. Keep other checks passing when isolating one condition. For example, pair three eligible cards with three present skips for the overflow test. Expired plus over budget must refuse. Disputed evidence plus overflow must escalate. Pending input alone must defer. Include a same-ID Unicode lookalike edit, both UTC boundaries, an empty queue, three eligible cards and a simulated valid yes. Record simulations separately from the [historical review](APPROVAL.md).
