# Template — CHANGELOG.md

A new file is written as below (in the language the first run chose). The `since` line under the
intro is the baseline: the next run starts from it, and `release` moves it. The `left out` line closes
`[Unreleased]` once a run has left something out as noise; `release` removes it.

```md
# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/2.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!-- ai-sdd: changelog since <sha40 | start> -->

## [Unreleased]

### Added

- Receipts can be split with a family member (PROJ-415, !14, !15) <!-- change: 2026-11-20-feature-split --> <!-- merged: 4ecc0ec97585,ca973b6fd5de -->

### Fixed

- The total no longer changes after a receipt is saved twice (BL-0087, !16) <!-- merged: 3277d499f790 -->

<!-- ai-sdd: left out 2026-12-12-feature-review-bot,684de7c7e411,ace70d4c56f9 -->
```

## Writing an item

| Rule | Bad | Good |
|---|---|---|
| The reader's words, not the code's | `add SplitReceiptService` | `Receipts can be split with a family member` |
| What changed for them | `refactor stats query` | `Statistics open faster for large accounts` |
| One line per thing noticed | three lines for a feature and its two fixes | one line |
| Breaking first, with what to do | `remove /v0 endpoints` | `**Breaking:** The old export link no longer works — use Export in Settings` |
| Task numbers only in the closing parentheses; no paths, no hashes | `Fixed BL-0087 in ReceiptItemService.php` | `Two edits of one receipt at once no longer save a wrong total (BL-0087, !16)` |
| No prefix, no trailing period | `fix: wrong total.` | `Wrong total after …` |

A type heading with no items is not written. The numbers come right after the text; the markers stay at
the end of the line, after one space; an item built from a change carries both `change:` and `merged:`. One change can give
several lines; each carries its `change:` marker. The file ends with a newline.
