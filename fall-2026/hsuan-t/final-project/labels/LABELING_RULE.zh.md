# 標註規則（期末專案）— 中文對照

英文版 [LABELING_RULE.md](LABELING_RULE.md) 才是正式版本；這份是給 Isaac 讀的中文對照，內容相同。

- **規則來源：** Isaac 的決定。JS1 的標註規則（下面第 1–5 步），D7（看必要條件，刷掉要寫理由），D9（技能：數缺少幾個 **Required** 技能，缺 3 個以上就 skip），D12（標 `apply` / `skip`，共 40 筆，其中 20 筆 held-out）。
- **文字：** Claude 在 2026-12-19 依照這些決定寫成。
- **Isaac 在標第一筆之前看過並同意：** 請在英文版寫上日期。
- **2026-12-20（D19，Isaac）：** 保留 [C1]、[C3]。[C2] 改成：沒寫年資就通過，不把職稱換算成年資；只有 profile 禁止的職稱字會刷掉（第 1 步）。
- **2026-12-20（D25，Isaac）：** 第 6 步也算 Required 概念，Aarav 有概念表裡任何一個工具就算有（概念表由 Claude 起草）。第二批照這個標準標。
- **2026-12-20（D23，Isaac）：** target_roles 改由職稱清單（`data/role_catalog.json`，Claude 起草）展開；第 1 步之前由程式整理職稱寫法（`data/title_abbreviations.json`）。
- **2026-12-20（D22，Isaac）：** 第 1 步嚴格照 `target_roles`：職稱要對到其中一個；使用者沒寫的（AI、ML、research、network）就刷掉。
- **2026-12-20（D21，Isaac）：** 第 5 步補回 JS3 FILTER v2 被第一版漏掉的兩條：年資上限低於 2 年 → skip；好幾個數字時看最大的。

## 立場

站在虛構人物 Aarav Patel 的立場判斷（résumé 和 profile 在 `../personas/`）。讀的是整篇 JD 的意思，不是比對字。

## 步驟

照順序看。**第一個不符合的步驟就標 `skip`，不用再往下看。** 六步都過才標 `apply`。

1. **職稱：** 職稱要對到 Aarav 的 target roles 其中一個（profile 的 `target_roles`，完整清單在 `label_cards.md` 最上面；由職稱清單的 software engineering、backend、platform and infrastructure、devops and sre 四個類別展開，D23）。字的順序不拘，不同寫法算一樣：Back-End = Backend、Sr. = Senior、SWE = software engineer。一個都沒對到 → skip，就算工作內容聽起來很接近也一樣（例如 AI、ML、research、network、security engineering）（D22：嚴格，使用者沒寫的就刷掉）。職稱對到了，但 JD 顯示實際工作不是工程（例如業務）→ skip。職稱含有 profile 禁止的字（`exclude_title_words`：senior、staff、principal、lead、manager、director、head、quant、sales、intern、frontend、contract）→ skip（D19）。
2. **地點：** 在美國、美國 remote，或者多個地點裡有一個在美國。沒寫地點，或只寫 Remote 沒寫國家 → 算通過。
3. **簽證：** Aarav 需要 sponsorship。JD 用任何說法表示不 sponsor（「unable to sponsor」、「must be authorized to work without sponsorship」、「US citizens only」、要求 security clearance [C1]）→ skip。沒提到 → 通過。
4. **薪水：** 有寫薪水，而且最高值低於 Aarav 的最低年薪（`min_salary`，75,000 美元）→ skip。沒寫 → 通過。
5. **年資：** 只算 JD 寫出來的年資；沒寫年資 → 通過。不把職稱換算成年資（D19）。
   - **要求太多：** 超過 Aarav 的 2 年加上可以多拉的 2 年（共 4 年），也就是要求 5 年以上 → skip。提到好幾個數字時看最大的（「5+ years, including 3+ years of infra」算 5 年）。範圍取第一個數字（「3–5 years」算 3 年）。（JS3 FILTER v2）
   - **上限太低：** JD 的年資上限低於 Aarav 的 2 年（「no more than 18 months」、「0–1 years」）→ skip。只寫「new grad」不算上限。（JS3 FILTER v2 A，D21）
6. **技能（D9）：** 列出 **Required** 技能，也就是 Requirements、Minimum qualifications、「You have」底下有名字的技術（程式語言、框架、資料庫、雲端平台、工具）；沒有這些段落時，就看內文。數有幾個 **不在** Aarav 的 résumé 上（同一個工具換個名字也算有，例如 Postgres = PostgreSQL、Golang = Go）。**缺 3 個以上 → skip**；缺 0–2 個 → 通過。
   - 「Java、Go 或 Python 其中一種」算一個條件，Aarav 會其中一個就算有。
   - Preferred、Nice to have、Bonus 底下的技能**不算**。
   - **概念（D25）：** 用一般用語寫的 Required 概念（例如「distributed systems」、「machine learning」、「CI/CD」），只要在概念表裡（`data/concept_evidence.json`）就要算。Aarav 有概念表列出的任何一個工具，就算有（distributed systems：有 Kafka 就算）。沒有 → 算缺 1 個，跟缺少的工具一起算。不在概念表裡的一般用語，仍然不算。
   - **不重複計算（D26）：** JD 同時要求了這個概念工具清單裡的某個工具（例如「machine learning frameworks such as PyTorch」），就只算那個工具：一句要求只算缺 1 個。
   - 完全沒有列出有名字的 Required 技能，也沒有概念表裡的概念 → 缺 0 個 → 通過。

## Claude 加的，要你在標註前確認

這三條不是你之前決定過的。請在標第一筆之前決定保留、修改或刪掉。

- **[C1]** 要求 security clearance 算「不 sponsor」（clearance 需要美國公民身分）。
- ~~**[C2]** 職稱有 Senior、Staff、Principal、Lead、Manager，算要求超過 4 年。~~ 已由 Isaac 改掉（D19）：見第 1 步和第 5 步。
- **[C3]** 步驟順序：技能從 JS1 的第 3 步移到第 6 步，因為數 Required 技能最花時間。順序只會改變 skip 時寫哪一步，不會改變 apply 或 skip 的結果。

## 每一筆要寫什麼

寫在 `labels.csv`：

| 欄位 | 填什麼 |
|---|---|
| `label` | `apply` 或 `skip` |
| `step` | 不符合的步驟（1–6）；apply 就填 `-` |
| `missing_required` | 只有第 6 步要填：缺少的 Required 技能，用 `;` 分開 |
| `reason` | 一句話：為什麼，以及讓你這樣判斷的 JD 句子（抄幾個字就好） |
