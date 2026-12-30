# NIS2 Readiness Review

Most NIS2 reviews ask which controls are in place. This one also asks about the clock: 24 hours for the early warning, 72 for
the notification and one month for the final report. It takes the incidents of last year, plays them against those three times,
and answers:

- **Which incidents of last year would have to be notified,** with the limits of the company, and not only the attacks?
- **Would we have been in time?** Where did the hours go: being sure, deciding, or finding somebody who could send it?
- **In which hours of the next weeks is there nobody who can send it?** A weekend has 62 hours between Friday at six and Monday at eight.
- **Which of the ten measures of article 21 can we show today?**
- **How long may each key supplier take to tell us?** Has the management body approved the measures, and been trained?

Python 3.10+, standard library only. It runs with fictional demo data out of the box, and it works with roles, not names.

It sits next to [25-security-controls-evidence](https://github.com/inigogonzalezgarcia/25-security-controls-evidence), the register
of controls and evidence for ISO 27001, NIS2 and GDPR, and [36-major-incident-command-kit](https://github.com/inigogonzalezgarcia/36-major-incident-command-kit),
for running the incident itself. Here the measures get one word each, and the detail stays in that register.

![Report generated from the demo data](docs/report.webp)

## Why

The 24 hours are calendar hours. They run on a Saturday in August:

- the engineer on call knows what it is at 09:40, and may not decide;
- the person who may decide reads it on Monday;
- the account of the authority belongs to somebody who is on holiday, and nobody has ever signed in to try;
- the supplier knew six days before, and its contract says nothing about telling you;
- the update that stopped the plant for a morning is not an attack, so nobody thinks of notifying it.

None of that shows in a list of controls. It shows in the tickets of last year.

## What the directive says, in short

Directive (EU) 2022/2555, in our own words. Read the text before deciding anything.

| Article | What it asks |
|---|---|
| 20 | The management body approves the measures, oversees them and is trained |
| 21(2) | Ten measures, (a) to (j), as a minimum |
| 23(3) | An incident is significant when it causes **or could cause** a serious stop or loss, or considerable harm to others |
| 23(4) | Early warning in 24 hours and notification in 72, from becoming aware; final report one month after the notification |

- **It gives no figures for most sectors.** Regulation (EU) 2024/2690 does for digital providers (DNS, cloud, data centres, managed services and some more). For the rest, the limits in `settings.json` are your own.
- **When does the clock start?** Recital 31 of that regulation: when, after a first assessment, there is reasonable certainty. That assessment has to be prompt. The tool uses the same idea for everybody.
- **National law comes first.** Spain had not published its law in mid-December 2026, and the draft keeps the same three times. Check your country.
- This is a tool for a meeting. It is not legal advice.

## One word for each incident

| Word | When |
|---|---|
| To notify | It passes one of the limits: hours without service, people or money |
| It could have been | It was stopped in time and could have been serious. Somebody has to decide |
| Read together | The same cause twice in six months: each one below the limit, and together over it |
| Below the limits | The rest |

And three for each time: **In time**, **Late** or **Nobody wrote it**. An empty date never counts as in time.

## What it checks

| Area | Code | Finding | Severity |
|---|---|---|---|
| Clock | LATE-24H, LATE-72H | It could not have been sent in time, and where the hours went | RED |
| Clock | LATE-MONTH | The cause came after the final report was due | AMBER |
| Clock | NO-TIME, NO-IMPACT | Nobody wrote when it was sure, who decided or what the impact was | AMBER |
| Clock | SLOW-TO-BE-SURE | More than 12 hours from the first alert to being sure | AMBER |
| Clock | COULD-HAVE, TOGETHER | To look at with somebody who may decide | AMBER |
| Who can send it | NOBODY, NOBODY-THERE | Nobody has the account, or there are 24 hours or more without anybody | RED |
| Who can send it | ONE-PERSON, NOT-TESTED, ON-CALL-BLIND | Only one; the account was never tried; on call and may not send it | AMBER |
| Measures | MISSING | One of the ten is not there | RED |
| Measures | NO-PROOF, OLD-PROOF, STARTED, NO-OWNER | Said and not shown; out of date; not finished; nobody's name | AMBER |
| Suppliers | NO-CLAUSE | A key supplier with nothing in the contract | RED |
| Suppliers | LONG-CLAUSE, TOLD-LATE | More than 24 hours in the contract, or in real life | AMBER |
| Management body | NOT-APPROVED | No date of approval | RED |
| Management body | NOT-TRAINED | No training in the last year | AMBER |

[docs/data-format.md](docs/data-format.md) has every column, every setting and how the times are worked out.

## Outputs

| File | What |
|---|---|
| `report.html` | The incidents against the clock, the hours with nobody, the decisions, the measures, the suppliers and every finding |
| `nis2-pack.md` | One document for the meeting. It starts with the decisions |
| `incidents-review.csv` | Every incident with its word and its three times |
| `nobody-there.csv` | Every stretch of the next weeks in which nobody can send it |
| `measures-review.csv` | The ten measures, to compare with the next review |
| `findings.csv`, `actions.csv` | Every finding with severity, owner and date; the same as actions with a reference and a done column |

## Try it

```bash
git clone https://github.com/inigogonzalezgarcia/88-nis2-readiness-review.git
cd 88-nis2-readiness-review
python -m nis2ready demo
```

Open `output/report.html` and `output/nis2-pack.md`.

### And on the night it happens

```bash
python -m nis2ready clock "2026-12-31 22:15" --data sample_data
```

```
Sure on             Thu 31 Dec 2026 22:15 (Europe/Madrid)
Early warning       before Fri 01 Jan 2027 22:15   is it an attack? does it reach other countries?
Notification        before Sun 03 Jan 2027 22:15   severity, impact and signs of the attack
Final report        before Wed 03 Feb 2027 22:15   cause and measures; sooner if the notification goes sooner
Who can send it     Security manager, from Mon 04 Jan 08:00   TOO LATE: find somebody now
```

[docs/first-hour.md](docs/first-hour.md) is the page to print.

### The demo data

The demo is a made-up company, VanArsdel: 412 people who make packaging machinery in Zaragoza and Vitoria, reviewed on
Wednesday 30 December 2026 at 09:00.

Everything is fictional: the company, the suppliers, the incidents and the figures. The problems are placed on purpose:

- **15 August, a Saturday:** ransomware in Vitoria. Sure at 09:40, and nobody decided until Monday at 08:30: 22 h 50 min late.
- **20 November, a Friday:** a mailbox taken and a false invoice of 118,000 € paid. Nobody decided until Monday, and the impact was in writing after the 72 hours.
- **10 March:** a switch update stopped the plant for 11 hours. It was not an attack, and it passes the limit. The cause came 23 days late.
- **14 October:** a supplier told of the copy of 2,300 records six days after knowing it. In time at 24 hours; the impact was never written down.
- **Two expired certificates,** in September and November: 46,000 and 61,000 €.
- **New Year:** from Thursday at 18:00 to Monday at 08:00 nobody can send anything: 86 hours.

The result: **RED**; 14 incidents and 4 to notify. Two would have made the 24 hours, two the 72, three the month, and none all
three. 6 of 11 measures are in force, with 7 red and 14 amber findings and 6 decisions.

## Use it with your own data

1. Write the empty files:
   ```bash
   python -m nis2ready new data/
   ```
2. Take the major incidents of the last 12 months from the service desk. The dates of `Sure` and `Decided` are usually not in a
   field: look in the notes and in the messages of that day. If they are nowhere, leave them empty. That is a finding too.
3. Write who can send a notification, with its hours and its holidays.
4. Put your own limits in `settings.json`, and who approved them in the minutes.
5. Run it:
   ```bash
   python -m nis2ready review data/
   ```

There is no script here that takes this from a service desk, because these dates are rarely in the same place.

The files say where the company is weak. Keep them inside:

- real files at the top level (`measures*.csv`, `incidents*.csv` and the rest, `settings.json`, `data/`) and the `output/` folder are excluded from Git by `.gitignore`;
- only the fictional files in `sample_data/` are committed.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

GitHub Actions runs them on Python 3.10 and 3.12 on every push, checks that the committed sample data is what the simulator writes, and keeps the demo report and a screenshot as build artifacts.

20 tests: parsing; a company with nothing to do; the nights when the clocks change; one month; the month from the notification; 24 hours to the minute; decided with nobody to send it; what nobody wrote; a cause that is not found; the limits; the same cause twice; the hours with nobody; accounts not tried; one word for each measure; suppliers; the management body; size and scope; the clock of tonight; the demo end to end; and files and errors.

## Limits

- It says when somebody **could** have sent it. It does not say that there was a duty to send it.
- The scope is only size and annex. The cases that count at any size, the sector laws and the groups of companies need a person.
- It has been tested with this fictional data, not with the incidents of a real company.

## Next steps

- Two fields in the ticket of a major incident: **sure at** and **decided at**.
- A test with a stopwatch, on a Friday at seven: from the alert to a draft of the early warning.
- The clause for the suppliers, at each renewal.
- Run the review every quarter, and before every long weekend.

## Background

Built from my work in IT operations:

- applying ISO 27001, NIS2 and NIST CSF: evidence, risk treatment plans, policies and metrics;
- leading the technical response in serious incidents, and the reviews that come after them;
- process owner of incidents, changes and problems;
- contracts and service reviews with suppliers.

Written from scratch with fictional data; no employer incidents, documents or suppliers are used.

## Customisation and contact

Want this adapted to your company? For example:

- the dates taken from your service desk;
- the limits and the first-hour page of your own procedure;
- the hours with nobody read from the on-call calendar;
- a reminder in Teams before each long weekend.

Get in touch:

- Website (contact form): [inigogonzalezgarcia.com](https://inigogonzalezgarcia.com/about.html#contacto)
- LinkedIn: [linkedin.com/in/igonzalez93](https://www.linkedin.com/in/igonzalez93)

## License

MIT
