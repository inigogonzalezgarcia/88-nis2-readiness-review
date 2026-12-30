# Data format

Three files are required: `measures.csv`, `incidents.csv` and `senders.csv`. `python -m nis2ready new data/` writes them empty,
with the right columns. The names of the columns are forgiving, and any other column is not read.

Dates can be `2026-12-30 09:00` or `30/12/2026 09:00`, always in local time. Use roles, not names of people.

## incidents.csv

One row for each incident of the last 12 months, also the small ones: two small ones with the same cause can be a big one.

| Column | What |
|---|---|
| Id, Title | The ticket and one line |
| Alert | The first sign: an alert, a call, a message from a supplier |
| Sure | When somebody was reasonably certain of what it was, after a first look. **The clock starts here** |
| Decided | When somebody who may decide said that it is notified, or that it is not |
| Assessed | When the severity and the impact were in writing |
| CauseFound, Cause | When the cause was known, and which one. Write the same cause the same way |
| HoursDown, People, Loss | Hours without service, people or customers affected, and money |
| CouldHave | `yes` when it was stopped in time and could have been serious |
| Attack | `yes` when somebody did it on purpose |
| Supplier, SupplierKnew | When it came from a supplier: which one, and when it knew |

An empty date is not «in time». It comes out as «Nobody wrote it».

## senders.csv

Who can send a notification to the authority.

| Column | What |
|---|---|
| Role | A role |
| Hours | `Office` or `Always` |
| Access | `yes` when it has both the permission and the account |
| Tested | The last time it signed in to try |
| AwayFrom, AwayTo | Holidays, both days included. They count for the next weeks and not for the incidents of the past |

## measures.csv

| Column | What |
|---|---|
| Ref | The letter of article 21(2), `a` to `j`. One letter can have several rows |
| Measure | What you do for it |
| Status | `In force`, `Started`, or empty when there is nothing |
| Owner | A role |
| Proof, ProofDate, ValidDays | What shows that it works, its date and how many days it is good for (365 if empty) |

A letter that is not in the file is «Missing».

## suppliers.csv (optional)

`Supplier`, `Service`, `Key` (`yes` for the ones that would stop you), `NoticeHours` (hours it has to tell you of an incident,
empty when the contract says nothing), `Renews` and `Owner`.

## board.csv (optional)

`Member` and `Trained`: a role of the management body and the date of its last training.

## settings.json (optional)

| Setting | Default | What |
|---|---|---|
| `organisation`, `sector` | | For the title and the first line |
| `annex` | `II` | `I`, `II`, or empty when the sector is in neither |
| `employees`, `turnover_m`, `balance_m` | 0 | Of the whole group when there is one. Millions |
| `limit_hours`, `limit_people`, `limit_loss` | 8, 500, 100000 | From here, an incident is «to notify». **They are yours**: write who approved them |
| `repeat_months` | 6 | How close two incidents with the same cause are read together |
| `assess_hours` | 12 | From the first alert to being sure |
| `supplier_hours` | 24 | The longest notice you accept from a key supplier |
| `approved_on` | | When the management body approved the measures |
| `office_start`, `office_end`, `holidays` | 08:00, 18:00 | Office hours are Monday to Friday |
| `look_ahead_days` | 30 | How far it looks for hours with nobody |
| `test_days`, `training_days` | 180, 365 | How long a test of the account and a training count |
| `timezone` | `Europe/Madrid` | For the two nights when the clocks change. On Windows it needs `pip install tzdata`; without it, the hours are plain |
| `review`, `months` | now, 12 | The date of the review and how far back it looks |
| `owners` | | The role behind `it`, `security`, `board` and `buying` |

## How the times are worked out

- **24 hours:** from `Sure` to the first moment after `Decided` with somebody who can send it.
- **72 hours:** the same, and the impact also has to be in writing.
- **One month:** from the day the notification could be sent, or from its last possible moment if that was late, to `CauseFound`.
  For an incident that is still open, the directive asks for a progress report on that date and for the final one a month after it is closed.
