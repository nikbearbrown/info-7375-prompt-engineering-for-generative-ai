# Frictional log

Revan C. · 20 December 2026 · Retrospective account

I supplied these recollections while preparing the final submission. Codex edited them for clarity and matched them to repository evidence. The dates refer to the work, reconstructed from the commit history.

## 19–20 December · Which alerts could I actually finish?

I wanted people to choose between email, SMS and other ways to get an alert. I ran out of time to implement multiple channels. I limited the scope to Telegram. I ran the app locally and received a real Telegram alert. I didn’t get that feature into production.

The [contract and tests](docs/final-project/gate-contract.md) came first in `b507447`. The implementation followed in `1a5a53e`. Claude drafted the contract. The [offline approval run](docs/final-project/evidence/offline/approve.txt) shows how the saved alert reaches a preview. It cannot establish delivery to a real account.

## 17–20 December · How should the stablecoin route look?

I wanted someone to see how a dollar becomes a stablecoin and then becomes pesos. I tried maps, graphs and flowcharts. I settled on a view that puts the steps next to the payout comparison, with history available so a sender can see changes over time. I’m still not fully satisfied with how the interface explains that flow.

The [design record](docs/ui-redesign/README.md) shows alternatives considered. The [route view](web/src/components/RouteFocus.tsx) and [payment paths](web/src/components/PaymentPaths.tsx) show the implementation. Relevant commits include `e1f1026`, `79528b0` and `93586b0`.

I accepted implementation help and tests from Claude. I changed the UI after trying alternatives. The question I still want an outside tester to answer is whether they can explain how a dollar turns into pesos after seeing the screen once.

## 20 December · Revising the walkthrough

When I watched the first version, I thought the repeated references to fake clients and scripted tests distracted from what I built. I asked Codex to “focus on what I actually built” and show the chat. After seeing that version, I asked for an explanation of the stablecoin sandwich and a comparison with banks and remittance providers. The [revised script](demo/narration.txt) starts with a $100 transfer. It distinguishes the Wise quote from the Citi and USDC estimates. The [evidence](docs/final-project/evidence/README.md) distinguishes the recorded Claude answer from the scripted repair.
