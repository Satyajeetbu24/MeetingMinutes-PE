# Error log (lenient scoring)


## v1

- **t01**: WRONG DEADLINE for 'Book Seminar Hall 2': got 'by Wednesday', expected '2026-11-04'
- **t01**: WRONG DEADLINE for 'Share a draft of the poster': got 'by Friday', expected '2026-11-06'
- **t01**: WRONG DEADLINE for 'Email the sponsor list to the faculty advisor': got 'by 10 November', expected '2026-11-10'
- **t02**: WRONG DEADLINE for 'Finish the API documentation.': got 'Next Wednesday', expected '2026-11-11'
- **t02**: WRONG DEADLINE for 'Deploy the latest build to the staging server.': got 'Friday', expected '2026-11-06'
- **t03**: WRONG DEADLINE for 'Confirm the chief guest': got 'Thursday', expected '2026-11-12'
- **t03**: WRONG DEADLINE for 'Collect the registration fees': got '15 November', expected '2026-11-15'
- **t03**: WRONG DEADLINE for 'Book the sound system': got '20th', expected '2026-11-20'
- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone.': got 'End of this week', expected '2026-11-13'
- **t06**: WRONG DEADLINE for 'Get quotes from two caterers': got 'Monday', expected '2026-11-16'
- **t07**: WRONG DEADLINE for 'Print the posters': got 'Tomorrow', expected '2026-11-12'
- **t07**: WRONG DEADLINE for 'Call and confirm the venue': got 'Friday', expected '2026-11-13'
- **t07**: WRONG DEADLINE for 'Write the report': got 'Next Monday', expected '2026-11-16'
- **t09**: WRONG DEADLINE for 'Order the t-shirts': got 'Monday', expected '2026-11-23'
- **t09**: WRONG DEADLINE for 'Collect the feedback forms': got 'End of the month', expected '2026-11-30'

## v2

- **t03**: MISSED item ['sound'] (expected owner=None, deadline=2026-11-20)
- **t08**: WRONG DEADLINE for 'Finish the slides': got '2026-11-20', expected '2026-11-19'

## v3

- **t03**: MISSED item ['sound'] (expected owner=None, deadline=2026-11-20)
- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone': got '2026-11-15', expected '2026-11-13'

## v3_extract_only

- **t03**: MISSED item ['sound'] (expected owner=None, deadline=2026-11-20)

## v4

- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone': got '2026-11-15', expected '2026-11-13'
- **t07**: MISSED item ['poster'] (expected owner=arjun, deadline=2026-11-12)

## v4_extract_only

