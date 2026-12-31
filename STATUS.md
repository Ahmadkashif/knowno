# Status: done

- **Tests:** `21 passed` (`uv run pytest`)
- **Demo:** `uv run knowno demo`, a few seconds, offline

| Criterion | Evidence |
|---|---|
| 1. A topic or "I don't know" | `test_real_questions`, `test_bank_words_alone_do_not_fool_it`, `test_command_line` |
| 2. No outside examples needed | `Bot` takes only topics and their examples. `test_a_topic_of_copies_does_not_vanish_from_a_round` |
| 3. The line follows the share asked for | `test_keeping_more_catches_less`, `test_near_copies_stay_on_one_side`, second table in the README |
| 4. The trade | `test_keeping_more_catches_less`, slider on the demo page |
| 5. Reasons | `test_each_reply_has_its_reason` |
| 6. Bad input | `test_strange_questions_get_an_answer`, `test_bad_lists`, `test_no_questions` |
| 7. Measured on questions kept aside | `study/test.json`, README |

## Known gaps

- The lead over the topic sorter's own score is small, and for 150 topics it may be chance.
- The line is stricter than asked: 93.5% kept for the big bot, 92.5% for small bots and 89% for the demo's bank bot, instead of 95%.
- Not tried on real customer questions, or in other languages.
