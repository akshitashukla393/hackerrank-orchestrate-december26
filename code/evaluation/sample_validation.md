# Sample validation: agent vs worked plans

- **generated_utc**: 2026-12-12T15:54:35Z
- **requests**: sample_marketing_requests.csv
- **output evaluated**: sample_out.csv
- **rows**: 37 (missing 0, extra 0)
- **traces**: traces_sample, run 20261212T155434Z, llm_enabled=False
- **evaluator**: deterministic re-derivation from dataset (no model calls)
- **note**: Deterministic (no-LLM) Stage 2 build: proposed tests, creative recommendations and LLM-written rationale are not produced yet; usage_report.md is written in Stage 3/4.

## Headline

- Allocations identical (ad, scope, USD): **37/37**
- Unallocated budget identical: **37/37**
- Decision-metric pairs identical on value, status and meets_limit (pairs both report): **270/270**
- Evaluator verdicts on agent rows: {'PARTIAL': 7, 'PASS': 30}
- Evaluator verdicts on the gold rows themselves (evaluator self-check): {'PARTIAL': 1, 'PASS': 36}

## Mismatch categories

| Category | Count | Meaning |
| --- | ---: | --- |
| citations | 22 | gold cites ids the agent does not |
| llm_stage | 14 | proposed tests / creative recommendations: produced by the LLM stage (not run) |
| cosmetic | 1 | ordering only |
| wording | 1 | free-text list wording differs |

## Gold rows flagged by the evaluator

The evaluator is also run on the worked samples. Any non-PASS verdict there is either an evaluator rule that is stricter than the sample author, or a sample that uses a different convention; each is listed so the rule can be judged.

- **case_01** PARTIAL: [Evidence] funded placements cite their evidence: ad_12@scope_110: ['scope_110']

## Field-by-field results per case

### case_01 — 4 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_12', 'scope_110', 55.0), ('ad_13', 'scope_29', 110.0)] / gold [('ad_12', 'scope_110', 55.0), ('ad_13', 'scope_29', 110.0)] |  |
| unallocated_budget_usd | yes | agent 15.0 / gold 15.0 |  |
| allocation order | NO | agent [('ad_13', 'scope_29'), ('ad_12', 'scope_110')] / gold [('ad_12', 'scope_110'), ('ad_13', 'scope_29')] | same placements and amounts listed in a different order (contract does not define an order) |
| decision metrics (shared pairs) | yes | 4/4 pairs identical on value/status/meets_limit |  |
| comparison ab-test_01 arms | yes | agent ['arm_01', 'arm_02'] / gold ['arm_01', 'arm_02'] |  |
| comparison ab-test_01 varied/held_fixed | yes | token overlap varied=0.75, held_fixed=0.55; agent varied ['video/image attached versus text only'] / gold ['video attached versus text only'] |  |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.85; missing {'video-segment': 1, 'delivery': 1}; agent extra 5 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_02 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_04', 'scope_40', 77.0), ('ad_05', 'scope_54', 77.0)] / gold [('ad_04', 'scope_40', 77.0), ('ad_05', 'scope_54', 77.0)] |  |
| unallocated_budget_usd | yes | agent 17.0 / gold 17.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.96; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_03 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_06', 'scope_76', 73.0)] / gold [('ad_06', 'scope_76', 73.0)] |  |
| unallocated_budget_usd | yes | agent 112.0 / gold 112.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.96; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_04 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_16', 'scope_69', 81.0)] / gold [('ad_16', 'scope_69', 81.0)] |  |
| unallocated_budget_usd | yes | agent 84.0 / gold 84.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.96; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_05 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_21', 'scope_117', 87.0), ('ad_23', 'scope_88', 74.0)] / gold [('ad_21', 'scope_117', 87.0), ('ad_23', 'scope_88', 74.0)] |  |
| unallocated_budget_usd | yes | agent 21.0 / gold 21.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_06 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_27', 'scope_02', 74.0), ('ad_27', 'scope_104', 86.0)] / gold [('ad_27', 'scope_02', 74.0), ('ad_27', 'scope_104', 86.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_07 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_28', 'scope_48', 78.0), ('ad_31', 'scope_92', 65.0)] / gold [('ad_28', 'scope_48', 78.0), ('ad_31', 'scope_92', 65.0)] |  |
| unallocated_budget_usd | yes | agent 57.0 / gold 57.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_08 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_36', 'scope_119', 82.0)] / gold [('ad_36', 'scope_119', 82.0)] |  |
| unallocated_budget_usd | yes | agent 49.0 / gold 49.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_09 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_38', 'scope_118', 98.0), ('ad_40', 'scope_90', 66.0)] / gold [('ad_38', 'scope_118', 98.0), ('ad_40', 'scope_90', 66.0)] |  |
| unallocated_budget_usd | yes | agent 36.0 / gold 36.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.91; missing {'ad': 2}; agent extra 3 | ad/segment citations back copy, creative or test discussion written by the LLM stage |
| rationale present | yes | free text; wording not graded |  |

### case_10 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_41', 'scope_36', 74.0), ('ad_41', 'scope_42', 103.0)] / gold [('ad_41', 'scope_36', 74.0), ('ad_41', 'scope_42', 103.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_11 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_47', 'scope_17', 78.0), ('ad_48', 'scope_96', 66.0)] / gold [('ad_47', 'scope_17', 78.0), ('ad_48', 'scope_96', 66.0)] |  |
| unallocated_budget_usd | yes | agent 56.0 / gold 56.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.95; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_12 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_53', 'scope_101', 75.0), ('ad_53', 'scope_46', 50.0)] / gold [('ad_53', 'scope_101', 75.0), ('ad_53', 'scope_46', 50.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_13 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [] / gold [] |  |
| unallocated_budget_usd | yes | agent 200.0 / gold 200.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.90; missing {'delivery': 2}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_14 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_59', 'scope_57', 69.0), ('ad_60', 'scope_14', 88.0)] / gold [('ad_59', 'scope_57', 69.0), ('ad_60', 'scope_14', 88.0)] |  |
| unallocated_budget_usd | yes | agent 3.0 / gold 3.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.96; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_15 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_63', 'scope_99', 70.0)] / gold [('ad_63', 'scope_99', 70.0)] |  |
| unallocated_budget_usd | yes | agent 101.0 / gold 101.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.95; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_16 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_69', 'scope_93', 30.0), ('ad_70', 'scope_121', 89.0), ('ad_70', 'scope_93', 45.0)] / gold [('ad_69', 'scope_93', 30.0), ('ad_70', 'scope_121', 89.0), ('ad_70', 'scope_93', 45.0)] |  |
| unallocated_budget_usd | yes | agent 36.0 / gold 36.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_17 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_71', 'scope_63', 59.0), ('ad_73', 'scope_114', 69.0)] / gold [('ad_71', 'scope_63', 59.0), ('ad_73', 'scope_114', 69.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.89; missing {'ad': 2, 'delivery': 1}; agent extra 3 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_18 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_75', 'scope_122', 68.0), ('ad_76', 'scope_12', 78.0)] / gold [('ad_75', 'scope_122', 68.0), ('ad_76', 'scope_12', 78.0)] |  |
| unallocated_budget_usd | yes | agent 54.0 / gold 54.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_19 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_82', 'scope_74', 81.0)] / gold [('ad_82', 'scope_74', 81.0)] |  |
| unallocated_budget_usd | yes | agent 101.0 / gold 101.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.95; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_20 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_87', 'scope_09', 74.0), ('ad_87', 'scope_34', 94.0)] / gold [('ad_87', 'scope_09', 74.0), ('ad_87', 'scope_34', 94.0)] |  |
| unallocated_budget_usd | yes | agent 23.0 / gold 23.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_21 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_92', 'scope_68', 99.0), ('ad_94', 'scope_08', 55.0)] / gold [('ad_92', 'scope_68', 99.0), ('ad_94', 'scope_08', 55.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_22 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_100', 'scope_109', 78.0), ('ad_99', 'scope_23', 78.0)] / gold [('ad_100', 'scope_109', 78.0), ('ad_99', 'scope_23', 78.0)] |  |
| unallocated_budget_usd | yes | agent 44.0 / gold 44.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.91; missing {'delivery': 2}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_23 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_103', 'scope_59', 77.0)] / gold [('ad_103', 'scope_59', 77.0)] |  |
| unallocated_budget_usd | yes | agent 60.0 / gold 60.0 |  |
| decision metrics (shared pairs) | yes | 10/10 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.96; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_24 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_107', 'scope_38', 84.0), ('ad_108', 'scope_66', 93.0)] / gold [('ad_107', 'scope_38', 84.0), ('ad_108', 'scope_66', 93.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.95; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_25 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_113', 'scope_94', 65.0)] / gold [('ad_113', 'scope_94', 65.0)] |  |
| unallocated_budget_usd | yes | agent 106.0 / gold 106.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_26 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_117', 'scope_70', 50.0), ('ad_120', 'scope_113', 87.0), ('ad_120', 'scope_70', 25.0)] / gold [('ad_117', 'scope_70', 50.0), ('ad_120', 'scope_113', 87.0), ('ad_120', 'scope_70', 25.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_27 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_123', 'scope_07', 86.0), ('ad_124', 'scope_26', 84.0)] / gold [('ad_123', 'scope_07', 86.0), ('ad_124', 'scope_26', 84.0)] |  |
| unallocated_budget_usd | yes | agent 27.0 / gold 27.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_28 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_127', 'scope_81', 76.0), ('ad_128', 'scope_22', 78.0)] / gold [('ad_127', 'scope_81', 76.0), ('ad_128', 'scope_22', 78.0)] |  |
| unallocated_budget_usd | yes | agent 23.0 / gold 23.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_29 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_132', 'scope_55', 96.0)] / gold [('ad_132', 'scope_55', 96.0)] |  |
| unallocated_budget_usd | yes | agent 49.0 / gold 49.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.95; missing {'delivery': 1}; agent extra 3 | gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_30 — 3 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_135', 'scope_71', 71.0), ('ad_137', 'scope_27', 81.0)] / gold [('ad_135', 'scope_71', 71.0), ('ad_137', 'scope_27', 81.0)] |  |
| unallocated_budget_usd | yes | agent 36.0 / gold 36.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.91; missing {'ad': 2}; agent extra 3 | ad/segment citations back copy, creative or test discussion written by the LLM stage |
| rationale present | yes | free text; wording not graded |  |

### case_31 — all compared fields match

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_139', 'scope_61', 72.0), ('ad_139', 'scope_82', 79.0)] / gold [('ad_139', 'scope_61', 72.0), ('ad_139', 'scope_82', 79.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 8/8 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | yes | recall 1.00; missing {}; agent extra 3 |  |
| rationale present | yes | free text; wording not graded |  |

### case_32 — 4 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_102', 'scope_123', 40.0)] / gold [('ad_102', 'scope_123', 40.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 2/2 pairs identical on value/status/meets_limit |  |
| comparison ab-test_32 arms | yes | agent ['arm_01', 'arm_02'] / gold ['arm_01', 'arm_02'] |  |
| comparison ab-test_32 varied/held_fixed | NO | token overlap varied=0.33, held_fixed=0.67; agent varied ['media attachment: cup composition', 'media attachment: featured flavor'] / gold ['flavor', 'composition'] | partial wording overlap; agent derives 'varied' from the served ad diff |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.73; missing {'ad': 2, 'delivery': 1}; agent extra 1 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_33 — 3 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_85', 'scope_124', 50.0)] / gold [('ad_85', 'scope_124', 50.0)] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 1/1 pairs identical on value/status/meets_limit |  |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.62; missing {'delivery': 1, 'ad': 2}; agent extra 1 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_34 — 3 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [] / gold [] |  |
| unallocated_budget_usd | yes | agent 0.0 / gold 0.0 |  |
| decision metrics (shared pairs) | yes | 1/1 pairs identical on value/status/meets_limit |  |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.50; missing {'video-segment': 3, 'ad': 1}; agent extra 1 | ad/segment citations back copy, creative or test discussion written by the LLM stage |
| rationale present | yes | free text; wording not graded |  |

### case_35 — 1 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_76', 'scope_126', 50.0)] / gold [('ad_76', 'scope_126', 50.0)] |  |
| unallocated_budget_usd | yes | agent 20.0 / gold 20.0 |  |
| decision metrics (shared pairs) | yes | 2/2 pairs identical on value/status/meets_limit |  |
| evidence_refs recall of gold ids | NO | recall 0.75; missing {'delivery': 1, 'ad': 2}; agent extra 1 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_636 — 3 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_139', 'scope_327', 90.0)] / gold [('ad_139', 'scope_327', 90.0)] |  |
| unallocated_budget_usd | yes | agent 60.0 / gold 60.0 |  |
| decision metrics (shared pairs) | yes | 2/2 pairs identical on value/status/meets_limit |  |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.80; missing {'delivery': 1, 'ad': 1}; agent extra 1 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

### case_637 — 3 mismatch(es)

| Field | Match | Detail | Explanation |
| --- | --- | --- | --- |
| allocations | yes | agent [('ad_139', 'scope_328', 120.0)] / gold [('ad_139', 'scope_328', 120.0)] |  |
| unallocated_budget_usd | yes | agent 30.0 / gold 30.0 |  |
| decision metrics (shared pairs) | yes | 2/2 pairs identical on value/status/meets_limit |  |
| proposed tests | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| creative recommendations | NO | agent 0 / gold 1 | requires request interpretation / writing (LLM stage not run in this deterministic build) |
| evidence_refs recall of gold ids | NO | recall 0.80; missing {'delivery': 1, 'ad': 1}; agent extra 1 | ad/segment citations back copy, creative or test discussion written by the LLM stage; gold also cites deliveries of unfunded pairs for context; agent cites deliveries of funded pairs only |
| rationale present | yes | free text; wording not graded |  |

