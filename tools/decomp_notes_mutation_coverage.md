# Native mutation coverage (2026-12-29)

`python3 tools/run_mutation_tests.py` copies `src/input` into the Hermes scratch
directory, applies one exact mutation to each temporary copy, compiles the
relevant native test with strict warnings, and runs it. Repository sources are
not modified.

Final result: 6 mutations, 6 killed, 0 survived, 0 build failures.

| Mutation | Native test result |
| --- | --- |
| keyboard wraparound 31 -> 30 | killed by `test_keyboard_wraparound_resets_counter` |
| reverse callback order | killed by `test_two_callbacks_forward_both` |
| clear suppressed record at `down_counter` | killed by `test_suppressed_keyboard_event_preserves_records` |
| remove extended-key adjustment | killed by `test_extended_key_adjustment_is_applied` |
| mouse record stride 8 -> 4 | killed by `test_helper_record_indices` |
| ignore message-6 focus change | killed by `test_message_6_focus_order` |

The first suppression mutant cleared record 0 while the assertion inspected
record 2; the mutant was corrected to clear the record at `down_counter`, and
all six were rerun. The published `decomp/mutation_coverage.json` contains only
mutation name, status, and exit code; assertion text and scratch paths remain
console-only. These are native regression checks, not proof of gameplay input
consumption.
