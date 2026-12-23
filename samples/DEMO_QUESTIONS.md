# Demo questions for `northwind_hr_handbook.pdf`

Fictional HR handbook (6 pages, 34 sections, about 21 chunks). Upload it first. It includes look-alike policies in different sections (for example contractor leave vs employee leave, mental health days vs sick days, volunteer days vs floating holidays, and several dollar thresholds), so retrieval has to pick the right section.

## Main demo flow (8 questions, about 4 minutes)

| # | Ask this | Expected answer | What it shows |
|---|---|---|---|
| 1 | How much paid leave does the primary caregiver get after having a baby? | 16 weeks fully paid (8 weeks for the secondary caregiver) | Meaning-based search: the question never says "parental leave" |
| 2 | What is Form HR-204 used for? | Claiming the $500 home office stipend, with receipts within 60 days | Exact-term lookup: keyword search in hybrid mode |
| 3 | How many unused vacation days can I carry over, and when do they expire? | Up to 5 days, expiring March 31 | Paraphrase ("vacation" vs "PTO") plus a two-part answer |
| 4 | Is there a program for people returning after a career break? | Returnship: paid 16-week program, mentorship, path to a permanent role | Relevant to your own story |
| 5 | How much extra pay do engineers get for being on call? | $300 per week stipend, plus a day of comp time for long overnight pages | Paraphrase ("extra pay" vs "stipend") in a section far from the others |
| 6 | Are contractors eligible for paid time off? | No: contractors get no PTO, sick leave, parental leave, or benefits | Look-alike policy: the answer differs for contractors vs employees |
| 7 | Does Northwind Labs offer pet insurance? | No, it does not currently offer pet insurance or a company car program | A "no" that is stated in the document, not "not found" |
| 8 | What is the policy on stock options? | Should say it could not find this in the documents | Refuses to guess (not in the handbook) |

## Extra questions (for a longer demo or practice)

- How many mental health days do I get? (2 per year, in addition to sick leave, no doctor's note)
- How many paid days can I take to volunteer? (2 paid volunteer days; note the 2 floating holidays are a different benefit)
- How long is the probation period for new hires? (90 days, with a review at day 60)
- How much is the referral bonus and when is it paid? ($2,000, after the new hire completes 90 days)
- How many paid days off do I get if a parent dies? (5 days for immediate family)
- What does it cost to replace a lost office badge? ($25)
- How long are customer support tickets kept? (2 years, then anonymized)
- What is the monthly limit on a company credit card? ($3,000)
- Do I need approval before booking an expensive business trip? (over $500, written pre-approval)
- When do I need a doctor's note for being off sick? (longer than 3 consecutive days)
- What is the yearly budget for courses and certifications? ($1,500, with repayment rules)
- Who do I report a lost laptop to, and how fast? (Security Team, within 24 hours)
- How much notice should a manager give when resigning? (4 weeks; 2 weeks for others)
- When are performance reviews held? (June and December)
- How much does the company match on retirement contributions? (4 percent, immediate vesting)
- What is the office dress code? (not in the handbook; should say not found)

## Tips

- Run question 2 twice in Swagger, once with `mode: "vector"` and once with the default `hybrid_rerank`, and compare the sources returned.
- Questions 7 and 8 look similar but test different things: a fact stated as a "no", and a topic that is genuinely absent.
- Upload the handbook once before recording so the models are already downloaded and answers appear quickly.
- Check every answer against the PDF before recording.
- `hr_handbook_questions.json` (used by `eval.py`) now has 22 questions: the 12 original ones plus 10 that target the new sections.
