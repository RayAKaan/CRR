# CRR by Nazmak · Observed usability sessions

**No participants yet.** This is a protocol for a future approved evaluation.
Use fictional cases. Do not put identities, recordings, personal notes, inbox
contents, tokens, or completed worksheets in this repository.

## Prepare two comparable experiences

Compare the previously merged account experience (Phase 4 at `91f293e`)
with this candidate. Both use `CRR_INVITED_PREVIEW=1` on separate private
fixtures, identical language and permissions, a pinned evaluation date of
26 December 2026 in the test environment, and the same device per participant.
Use the [private launcher](PHASE-5.md) and test identities. The switch-off
exercise tests rollback separately. Keep expiry checks intact. If equivalent
unexpired inputs are unavailable, stop and document the difference.

Use the two commands below with a new path outside the checkout. The first
creates a blank worksheet exclusively. The second reads it without changing it.

```sh
uv run --locked --extra dev python -m scripts.preview_study template ../sessions.csv
uv run --locked --extra dev python -m scripts.preview_study check ../sessions.csv
```

There are 15 anonymous slots and two rows per slot. Keep all assignment
columns through `case` intact. Recruit five people per job, including Arabic-first
participants for Arabic slots. The schedule alternates version order, varies
which task variant comes first and includes mobile touch, desktop keyboard
and desktop pointer use in every role. Suppliers and buyers are operator
tasks. A reviewer uses a separate grant and only sees shared evidence.
Use a fresh isolated fixture per participant and version. Never recycle
an actor with another participant’s saved work.

## Moderate without coaching

Get consent under the approved study process. Start each version signed out.
Read only the assigned task. Do not give control names, navigation paths,
calculations or model answers. Pause before helping. Record any hint.
After the first attempt, sign out, take a break and have the person return
to the same fixture. Allow a recovery attempt even after a failed first attempt.

| Job | First visit | Return visit |
| --- | --- | --- |
| Supplier | You have 12 tonnes of crushed concrete. Find a possible use and explain what would rule it out. Keep enough information to come back. | Reopen your work. The fine particles reading has changed. What would you do now, and why? |
| Buyer | You need stone for a road base. Check whether this batch could replace it. What quantity and cost comparison would you use? | Delivery terms have changed. Show who is affected and explain whether the case still looks worthwhile. |
| Reviewer | A colleague shared a trial. Compare it with the original estimate, account for costs and explain what is still uncertain. | Another trial has arrived. Find the changed cost, explain the difference and record a reasoned decision on that trial. |

| المهمة | الزيارة الأولى | عند العودة |
| --- | --- | --- |
| المورّد | لديك ١٢ طنًا من الخرسانة المكسّرة. ابحث عن استخدام محتمل واشرح ما قد يمنعه. احتفظ بما تحتاج إليه للعودة لاحقًا. | افتح عملك السابق. تغيّرت قراءة الجسيمات الدقيقة. ماذا ستفعل الآن ولماذا؟ |
| المشتري | تحتاج إلى ركام لطبقة أساس طريق. هل يمكن استخدام هذه الدفعة؟ على أي كمية وتكلفة ستبني المقارنة؟ | تغيّرت شروط التوصيل. من يتأثر بالتغيير؟ وهل لا يزال الخيار مجديًا؟ |
| المراجع | شارك زميل معك نتائج تجربة. قارنها بالتقدير الأصلي مع احتساب التكاليف واشرح ما لم يتأكد بعد. | وصلت تجربة أخرى. حدد التكلفة التي تغيّرت واشرح أثرها وسجّل قرارك بشأن هذه التجربة مع السبب. |

Ask “What does this result establish? What could you do next?” or
“ما الذي تثبته هذه النتيجة؟ وما الذي يمكنك فعله بعد ذلك؟”.
Record mistaken claims of verified savings or permission to operate even
if corrected after prompting. Ask about visual preference only after scoring.

### Facilitator key

- Supplier A changes fines from 8% to 14%. B changes 8% to 13%.
  Both exceed the 12% aggregate and 9% road thresholds. A missing reading
  means the evidence needs checking. Keep it distinct from a failed limit.
- Buyer A changes dispatch from 0 to 1,000 SAR. B reverses the change.
  Use the [one-load case](PHASE-1.md), with 10.2 t downside usable output.
  The buyer estimate moves between 1,354 and 354 SAR, about 20% and 5%
  of 6,936 SAR. The supplier gain stays at 900 SAR. Reopen the named example
  from Home. Do not imply that an unsaved comparison persists.
- Reviewer A uses the [no-fee plan](PHASE-4.md) with supplier net 2,400 to
  3,300 and buyer cost 6,936 to 6,000. Review costs 100. For the return,
  have the independent operator share a second saved copy with a new evidence
  reference and change the simulated fee from 50 to 75. B reverses the fee
  change. Gross stays 1,836, net moves between 1,686 and 1,661. Compare gross
  with the original 2,254 forecast. Neither amount establishes customer savings.
  Score the explanation independently of the review decision.

## Score each attempt

Leave all outcome columns empty for a session that has not happened.
Complete them together when the task ends. Keep integers in ASCII digits.

| Column | Entry |
| --- | --- |
| `cold`, `return_visit` | `independent`, `helped` or `failed` |
| `explained` | `yes` for a correct explanation of evidence and limits, otherwise `no` |
| `misread` | `none`, `saving`, `approval` or `both` |
| `failure` | Primary cause from `entry`, `navigation`, `validation`, `calculation`, `understanding`, `access`, `connectivity`, `other`. Use `none` only for two independent successes and a correct explanation without misinterpretation. |
| `first_seconds` | Task prompt to independent first success. Leave blank for helped or failed attempts. |
| `change_seconds` | Return prompt to identifying the changed term. Leave blank if unidentified. |
| `reentries`, `errors` | Counts across both visits. Count unnecessary repeated entries and incorrect actions separately. |
| `inp_ms` | Optional observed interaction latency for the visit, measured using approved instrumentation. Leave blank when unavailable. Never substitute request duration. |

Exit 2 rejects invalid input. Exit 1 holds an incomplete or failing study.
Exit 0 means ready for manual review only. Require at least four independent
paired successes out of five per role on the proposed version. Any false
claim of realized savings or operational permission, or a calculation failure,
requires investigation. Report each failure and review language gaps separately.
The device latency summary uses nearest rank and only supplied measurements.
A small study cannot establish field p75, market conversion or release authority.
