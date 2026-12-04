# Error log (lenient scoring)


## v1

- **t02**: WRONG DEADLINE for 'Finish the API documentation': got 'Next Wednesday', expected '2026-11-11'
- **t02**: WRONG DEADLINE for 'Deploy the latest build to the staging server': got 'Friday', expected '2026-11-06'
- **t03**: WRONG DEADLINE for 'Confirm the chief guest': got 'Thursday', expected '2026-11-12'
- **t03**: WRONG DEADLINE for 'Collect the registration fees': got '15 November', expected '2026-11-15'
- **t03**: WRONG DEADLINE for 'Book the sound system': got '20th', expected '2026-11-20'
- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone.': got 'End of this week', expected '2026-11-13'
- **t06**: WRONG DEADLINE for 'Get quotes from two caterers': got 'Monday', expected '2026-11-16'
- **t07**: WRONG DEADLINE for 'Get the event posters printed by tomorrow.': got 'Tomorrow', expected '2026-11-12'
- **t07**: WRONG DEADLINE for 'Call the venue to confirm the booking by Friday.': got 'Friday', expected '2026-11-13'
- **t07**: WRONG DEADLINE for 'Write the report by next Monday.': got 'Next Monday', expected '2026-11-16'
- **t09**: WRONG DEADLINE for 'Order the t-shirts': got 'Monday', expected '2026-11-23'
- **t09**: WRONG DEADLINE for 'Collect the feedback forms': got 'End of the month', expected '2026-11-30'

## v2

- **t03**: MISSED item ['sound'] (expected owner=None, deadline=2026-11-20)

## v3

- **t03**: MISSED item ['sound'] (expected owner=None, deadline=2026-11-20)
- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone': got '2026-11-15', expected '2026-11-13'

## v3_extract_only

- **t03**: MISSED item ['sound'] (expected owner=None, deadline=2026-11-20)

## v4

- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone': got '2026-11-15', expected '2026-11-13'
- **t07**: MISSED item ['poster'] (expected owner=arjun, deadline=2026-11-12)

## v4_extract_only

