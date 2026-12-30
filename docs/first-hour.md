# The first hour of a serious incident

One page to print. It does not replace the incident procedure: it is the part about the clock.

1. **Write down the time of the first alert.** You will be asked for it.
2. **First look, 4 hours at most.** What is stopped, who is affected, is it an attack, does it touch another country.
3. **Sure? Write that time too,** and start the clock:
   ```bash
   python -m nis2ready clock "2026-12-31 22:15" --data data/
   ```
   It gives the three times and who can send the first one.
4. **Decide with the limits, not with the mood.** Over one of them, it is notified. The person on call decides, at any hour.
5. **Early warning, before 24 hours.** It can be short: what is known, whether it looks like an attack, whether it reaches other countries.
   What is not known yet is written as not known.
6. **Personal data?** That is another notification, to the data protection authority, with its own 72 hours.
7. **Customers.** If the service they receive is affected, or there is something they have to do, tell them.
8. **Notification, before 72 hours.** Severity, impact and signs of the attack, on half a page.
9. **Put the final report in the calendar,** one month after the notification, and the date for the root cause five days before.

## What to have ready before the day

- The name of the authority or CSIRT for your sector and your country, and its form. Try the account once a quarter.
- Two people on call with permission to decide and to send.
- The phone of each key supplier for a night in August.
- This page, on paper. The file server may be the thing that is encrypted.

## When not to follow it

If a law of your sector has its own times, they come first: finance has DORA, and trust services have 24 hours for the
notification too. Ask whoever gives legal advice to the company.
