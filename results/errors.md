# Error log (strict scoring)


## v1

- **t01**: WRONG OWNER for 'Book Seminar Hall 2': got None, expected 'rohan'
- **t01**: WRONG DEADLINE for 'Book Seminar Hall 2': got '2026-11-04 (Wednesday)', expected '2026-11-04'
- **t01**: WRONG OWNER for 'Share a draft of the workshop poster': got None, expected 'meera'
- **t01**: WRONG DEADLINE for 'Share a draft of the workshop poster': got '2026-11-06 (Friday)', expected '2026-11-06'
- **t01**: WRONG OWNER for 'Email the sponsor list to the faculty advisor': got None, expected 'aisha'
- **t02**: WRONG OWNER for 'Fix the login page mobile error bug': got None, expected 'karan'
- **t02**: WRONG DEADLINE for 'Fix the login page mobile error bug': got None, expected '2026-11-06'
- **t02**: WRONG OWNER for 'Finish the API documentation': got None, expected 'priya'
- **t02**: WRONG DEADLINE for 'Finish the API documentation': got None, expected '2026-11-11'
- **t02**: WRONG OWNER for 'Deploy the latest build to the staging server': got None, expected 'sam'
- **t02**: WRONG DEADLINE for 'Deploy the latest build to the staging server': got None, expected '2026-11-06'
- **t03**: WRONG OWNER for 'Confirm the chief guest': got None, expected 'neha'
- **t03**: WRONG DEADLINE for 'Confirm the chief guest': got 'Thursday', expected '2026-11-12'
- **t03**: WRONG OWNER for 'Collect the registration fees': got None, expected 'dev'
- **t03**: WRONG DEADLINE for 'Collect the registration fees': got '15 November', expected '2026-11-15'
- **t03**: WRONG DEADLINE for 'Book the sound system': got '20th', expected '2026-11-20'
- **t04**: WRONG OWNER for 'Update the syllabus document for the new elective.': got None, expected 'ritu'
- **t04**: WRONG OWNER for 'Send the lab schedule to everyone.': got None, expected 'verma'
- **t04**: WRONG DEADLINE for 'Send the lab schedule to everyone.': got 'End of this week', expected '2026-11-13'
- **t04**: WRONG OWNER for 'Circulate the minutes of this meeting.': got None, expected 'ananya'
- **t05**: WRONG OWNER for 'Prepare the budget sheet': got None, expected 'imran'
- **t05**: WRONG DEADLINE for 'Prepare the budget sheet': got None, expected '2026-11-17'
- **t05**: WRONG OWNER for 'Handle the social media calendar': got None, expected 'tara'
- **t05**: WRONG DEADLINE for 'Handle the social media calendar': got None, expected '2026-11-19'
- **t05**: WRONG OWNER for 'Send the final report': got None, expected 'lena'
- **t05**: WRONG DEADLINE for 'Send the final report': got None, expected '2026-11-20'
- **t06**: WRONG OWNER for 'Submit the mess complaint letter to the warden': got None, expected 'farhan'
- **t06**: WRONG OWNER for 'Get quotes from two caterers': got None, expected 'isha'
- **t06**: WRONG DEADLINE for 'Get quotes from two caterers': got 'Monday', expected '2026-11-16'
- **t07**: WRONG OWNER for 'Get the event posters printed by tomorrow.': got None, expected 'arjun'
- **t07**: WRONG DEADLINE for 'Get the event posters printed by tomorrow.': got 'Tomorrow', expected '2026-11-12'
- **t07**: WRONG OWNER for 'Call the venue to confirm the booking by Friday.': got None, expected 'simran'
- **t07**: WRONG DEADLINE for 'Call the venue to confirm the booking by Friday.': got 'Friday', expected '2026-11-13'
- **t07**: WRONG OWNER for 'Write the report by next Monday.': got None, expected 'pooja'
- **t07**: WRONG DEADLINE for 'Write the report by next Monday.': got 'Next Monday', expected '2026-11-16'
- **t08**: WRONG OWNER for 'Book the lab for the demo': got None, expected 'maya'
- **t08**: WRONG DEADLINE for 'Book the lab for the demo': got 'Today (2026-11-16)', expected '2026-11-16'
- **t08**: WRONG OWNER for 'Send the permission form to the TA': got None, expected 'maya'
- **t08**: WRONG DEADLINE for 'Send the permission form to the TA': got 'Tomorrow (2026-11-17)', expected '2026-11-17'
- **t08**: WRONG OWNER for 'Finish the slides': got None, expected 'jon'
- **t08**: WRONG DEADLINE for 'Finish the slides': got 'Thursday (2026-11-19)', expected '2026-11-19'
- **t08**: WRONG OWNER for 'Test the demo': got None, expected 'zoe'
- **t08**: WRONG DEADLINE for 'Test the demo': got 'Wednesday (2026-11-18)', expected '2026-11-18'
- **t08**: WRONG OWNER for 'Send the build to Zoe': got None, expected 'jon'
- **t08**: WRONG DEADLINE for 'Send the build to Zoe': got 'Tuesday (2026-11-17)', expected '2026-11-17'
- **t09**: WRONG OWNER for 'Reserve the auditorium': got None, expected 'kabir'
- **t09**: WRONG OWNER for 'Update the website with the schedule': got None, expected 'dhruv'
- **t09**: WRONG OWNER for 'Order the t-shirts': got None, expected 'ishita'
- **t09**: WRONG DEADLINE for 'Order the t-shirts': got 'Monday', expected '2026-11-23'
- **t09**: WRONG OWNER for 'Send the invites': got None, expected 'anika'
- **t09**: WRONG OWNER for 'Collect the feedback forms': got None, expected 'veer'
- **t09**: WRONG DEADLINE for 'Collect the feedback forms': got 'End of the month', expected '2026-11-30'
- **t09**: WRONG OWNER for 'Look into catering options': got None, expected 'sana'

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

