# Evaluation report

- **generated_utc**: 2026-12-12T19:47:56Z
- **requests**: marketing_requests.csv
- **output evaluated**: output.csv
- **rows**: 500 (missing 0, extra 0)
- **traces**: traces, run 20261212T193954Z, llm_enabled=True
- **evaluator**: deterministic re-derivation from dataset (no model calls)

## Summary

| Verdict | Cases |
| --- | ---: |
| PASS | 473 |
| PARTIAL | 27 |
| FAIL | 0 |

| Category | pass | warn | fail | info |
| --- | ---: | ---: | ---: | ---: |
| Format | 500 | 0 | 0 | 0 |
| Evidence | 3500 | 0 | 0 | 0 |
| Reasoning | 2473 | 27 | 0 | 19 |
| Decision | 1500 | 0 | 0 | 0 |

### Most frequent issues

| Status | Check | Cases |
| --- | --- | ---: |
| warn | request deliverables covered | 27 |

## Verdict per case

Checks: Evidence (sources exist, cutoff, case scope, trace retrieval), Reasoning (metrics recomputed, comparisons, creative references), Decision (eligibility, caps, budget, objective).

| case_id | Verdict | pass/warn/fail | Reason | Relevant trace steps |
| --- | --- | --- | --- | --- |
| case_36 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_37 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_38 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_41 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_43 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_44 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_46 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_47 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_48 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_49 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_50 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_52 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_54 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_55 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_57 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_58 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_59 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_60 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_61 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_62 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_63 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_64 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_65 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_67 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_68 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_70 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_71 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_72 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_73 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_74 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_75 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_76 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_77 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_78 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_80 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_81 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_82 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_83 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_85 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_86 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_87 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_88 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_89 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_90 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_91 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_93 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_94 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_99 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_100 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_101 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_102 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_103 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_106 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_107 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_109 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_111 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_112 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_113 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_114 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_115 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_116 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_117 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_118 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_119 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_121 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_122 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_123 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_124 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_126 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_127 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_128 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_129 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_131 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_132 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_133 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_134 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_135 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_138 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_139 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_140 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_141 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_142 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_143 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_145 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_147 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_148 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_149 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_150 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_151 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_152 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_153 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_155 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_156 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_157 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_158 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_160 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_161 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_162 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_164 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_165 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_166 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_168 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_169 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_170 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_171 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_172 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_173 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_175 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_176 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_177 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_178 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_179 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_180 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_182 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_183 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_184 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_188 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_189 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_190 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_191 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_192 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_193 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_195 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_196 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_197 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_198 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_199 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_200 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_201 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_202 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_205 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_207 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_208 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_209 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_210 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_211 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_212 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_213 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_214 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_215 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_216 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_217 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_218 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_219 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_221 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_222 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_224 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_225 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_226 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_227 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_228 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_229 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_231 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_232 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_233 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_234 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_235 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_236 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_237 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_238 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_240 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_241 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_242 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_243 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_244 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_245 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_246 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_247 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_249 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_250 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_251 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_253 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_254 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_255 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_256 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_257 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_258 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_260 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_261 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_263 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_264 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_265 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_266 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_267 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_268 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_270 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_272 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_273 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_274 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_275 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_276 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_277 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_281 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_282 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_283 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_285 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_287 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_288 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_289 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_290 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_291 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_293 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_294 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_295 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_296 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_297 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_298 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_299 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_300 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_302 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_303 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_304 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_305 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_306 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_307 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_308 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_309 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_311 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_312 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_313 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_314 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_315 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_316 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_317 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_318 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_319 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_320 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_322 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_323 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_325 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_326 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_327 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_328 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_329 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_330 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_331 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_332 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_333 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_334 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_335 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_336 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_337 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_339 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_340 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_342 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_343 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_346 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_347 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_348 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_349 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_350 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_351 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_352 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_353 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_354 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_355 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_358 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_359 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_360 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_361 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_362 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_364 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_365 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_366 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_367 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_370 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_371 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_372 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_374 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_375 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_376 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_377 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_378 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_379 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_380 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_382 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_383 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_384 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_385 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_386 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_387 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_388 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_389 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_390 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_391 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_392 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_393 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_394 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_395 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_396 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_397 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_398 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_399 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_400 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_401 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_402 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_404 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_406 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_407 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_408 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_409 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_411 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_412 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_413 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_414 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_415 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_416 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_417 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_418 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_419 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_421 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_422 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_423 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_424 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_425 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_426 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_427 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_429 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_430 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_431 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_432 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_433 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_434 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_435 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_436 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_437 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_438 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_440 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_441 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_442 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_443 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_444 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_446 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_447 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_448 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_449 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_450 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_451 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_452 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_453 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_454 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_455 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_456 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_457 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_458 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_459 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_460 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_461 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_462 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_463 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_464 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_465 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_466 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_467 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_468 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_469 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_470 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_471 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_472 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_473 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_474 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_477 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_479 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_480 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_481 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_482 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_483 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_484 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_485 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_486 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_487 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_488 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_490 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_491 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_492 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_494 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_495 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_497 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_498 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_499 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_500 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_501 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_502 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_503 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_505 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_507 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_510 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_512 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_513 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_514 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_515 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_516 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_517 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_518 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_519 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_520 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_521 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_522 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_523 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_525 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_526 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_528 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_529 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_531 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_532 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_533 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_534 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_535 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_536 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_537 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_538 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_539 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_541 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_542 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_543 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_544 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_545 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_546 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_547 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_548 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_550 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_551 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_552 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_553 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_554 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_555 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_556 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_557 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_559 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_561 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_562 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_565 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_567 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_568 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_569 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_570 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_571 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_572 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_573 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_574 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_575 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_576 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_577 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_578 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_579 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_580 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_581 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_582 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_584 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_585 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_586 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_587 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_588 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_589 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_590 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_591 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_592 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_593 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_595 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_596 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_597 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_598 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given; question asks for a creative edit/reference but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_599 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_600 | PARTIAL | 15/1/0 | [Reasoning] request deliverables covered: question asks for a proposed test but none is given | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_601 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_602 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_603 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_604 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_605 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_606 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_607 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_608 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_609 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_610 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_611 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_612 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_613 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_614 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_617 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_618 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_619 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_620 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_621 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_622 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_624 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_pair_evidence |
| case_625 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_626 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_627 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_628 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_629 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_631 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_632 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_634 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_635 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_ab_tests, 8:get_video_segments |
| case_638 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_639 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_640 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_641 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_642 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
| case_643 | PASS | 16/0/0 | All 16 checks passed. | 2:get_brief, 3:get_case_scopes, 5:get_pair_evidence, 6:get_pair_evidence, 7:get_pair_evidence, 8:get_ab_tests |
