# knowno: spec

**User.** Someone who runs a help bot with a fixed list of topics, and wants it to say "I don't know" when a question is about something else.

## Acceptance criteria

1. From a list of topics with example questions, it sorts a new question into a topic or says "I don't know".
2. It needs no examples of outside questions.
3. The owner says what share of good questions should get an answer, and it sets the line for that by itself.
4. It shows the trade: how much more is caught if fewer good questions get an answer.
5. Each reply shows its reason: the score, the nearest example and the words it never saw.
6. Bad lists and strange questions give a clear message or an answer, never a crash.
7. It is measured on real questions kept aside, against word similarity and against the topic sorter's own score.

## Out of scope

Writing the answers. Knowing whether an answer inside a topic is right. Questions with two topics at once. Languages other than the one in the examples.
