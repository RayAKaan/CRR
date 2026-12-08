# Archived Laya and Kev benchmark check

Checked 2026-12-08. Source was the user-provided results archive crr_laya_kev_research_v2_results.zip, 5,476,822 bytes, SHA-256 a1087c38646445d203b08510b911f95e71fe3b42d4d895254fc8ab861b761628. Read data and report directly from the ZIP without extracting or executing models, code or network clients. No archive or private raw records are committed.

Joined every archived locked-test prediction for each completed model with the dataset by example ID. Each had 495 unique examples from eight tasks, and ground truths and tasks matched. Recomputed per-task accuracy and F1 over the archive's declared task label vocabulary (zero for unsupported true/predicted labels, as reported), then took the unweighted mean of eight task scores. Compared all 64 task-level accuracy/F1 values to the archived classification metrics within 1e-10. All 495 examples are marked not reviewed. This is a check of reported results against saved outputs, not a new inference run or an independent dataset validity test.

| Model | Status | Mean locked task accuracy | Mean locked task macro F1 |
|---|---|---:|---:|
| Laya Classic English | Complete | 0.652898 | 0.411186 |
| Laya Classic Multilingual | Complete | 0.558360 | 0.325176 |
| Laya Vega 0.8B | Complete | 0.271252 | 0.151905 |
| Laya Vega 4B | Complete | 0.463067 | 0.287648 |
| Kev 0.8B and 4B | Failed before scoring | — | — |
| Kev 9B and 27B | Skipped memory gates | — | — |

English Classic led reported averages across completed candidates. On compatibility its accuracy is 0.25 and task macro F1 is 0.1818. Multilingual did better there in these synthetic examples. English Classic evidence triage has reported F1 0.2965. These are reasons to prioritize low-risk reviewed drafts and maintain abstention; the comparison is not Arabic validation. The benchmark used rule-derived template fixtures and template/style OOD. Documented Kev failures were launcher-interface failures and resource skips, not measured accuracy deficits. Archive manifests and prediction schemas show experimental usage. They do not establish production SDK semantics, artifact provenance/licensing, Arabic capability or service conditions. Require independent verification before adoption, as in [Jev assessment](JEV.md).
