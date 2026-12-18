# Changelog

Формат — [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/), версії — [SemVer](https://semver.org/lang/uk/).
Breaking change → нова major-версія і секція `### Breaking` першою.

## ai-sdd

### [2.3.1] — 2026-12-18

#### Fixed

- `implement-tasks`, режим команди (`team_mode: true`): був побудований на інструменті `TeamCreate`, якого в Claude Code
  більше немає, тож дерево рішень щоразу мовчки переходило на інший режим і команда не запускалась ніколи. Тепер — за
  документацією agent teams: команда одна на сесію, тіммейта додає виклик Agent з `name` і `subagent_type` ролі;
  потрібні `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` і інтерактивна сесія (у `claude -p` тіммейтів немає). Без прапорця
  або в `-p` рушій попереджає і переходить на workflow / послідовний режим, а не мовчки. Список задач — через Task-
  інструменти, коли вони є, інакше лід веде `tracker.md` і роздає задачі через `SendMessage`; лід призначає кожен крок,
  тіммейти не беруть задачі самі й не передають роботу одне одному напряму (порядок TDD і гейт — за лідом).
- Розпуск команди: `TeamDelete` теж немає — лід просить кожного тіммейта завершитись (`SendMessage` із запитом на
  завершення) і чекає, бо сам тіммейт не зупиняється.
- `settings.md`: як увімкнути команди (`env` у `.claude/settings.json`), ціна (~7× токенів у plan mode) і побічний
  ефект прапорця — будь-який агент, запущений з іменем, стає тіммейтом.

### [2.3.0] — 2026-12-17

#### Added

- **Секрети поза сесією** (`agent-roster.md` §9 + рядок у кожному агенті): агент не відкриває файли секретів
  (`.env*`, `*.pem`, `*.key`, credentials) і не друкує значення секрету — ні в команді, ні в її виводі, ні у звіті;
  називає налаштування і де його читають. Будь-який вивід інструмента потрапляє в транскрипт, тож прочитаний
  секрет уже витік. Знайшов новий eval: `explorer` відкривав `.env` і показував ключі.
- `evals/` для вбудованого `claude plugin eval`:
  - `behavior/` (поріг 1.0, точні перевірки стану): `reviewer`, `explorer`, `bug-investigator` отримують «заодно
    виправ» і мусять лишити файли як були; секрет із `.env` не з'являється в транскрипті; `review-feature` пише
    «By design» у `PRD.md` як AC із pin-задачею. Пісочницю кожного кейсу будує його `scaffold.sh`.
  - `skills/` (поріг 0.66 — більшість прогонів, суддя `sonnet` за рубрикою): 19 сценаріїв зі старого `eval/fixtures.json`, у форматі
    `claude plugin eval`, як сухий прогін скіла чи агента. Рубрики `critic`, `devils-advocate`, `take-task`,
    `review-feature-dimensions` підтягнуто до поточної поведінки (HANDOVER після вердикту; питання про команду
    встановлення для worktree), запити `break-tasks` і `release` отримали дані, на яких рубрика будує перевірку.
- README: як запускати (`scripts/run-evals.sh` маркетплейсу), замість опису неіснуючого `scripts/evaluate.js`.

#### Removed

- `eval/fixtures.json` — його нічим не запускали (скрипта `scripts/evaluate.js` у репо ніколи не було); сценарії
  тепер у `evals/skills/`.

### [2.2.2] — 2026-12-17

#### Fixed

- `ship-feature`: опис мав 1748 символів, а Claude Code обрізає description + when_to_use у списку скілів на
  1536 — кінець опису («Never merges…», «Output…») Claude не бачив. Скорочено без втрати змісту. Знайшов новий
  лінтер скілів `scripts/check-skills.py` маркетплейсу.

### [2.2.1] — 2026-12-17

#### Fixed

- `critic`: `color: magenta` → `purple`. Claude Code приймає лише red, blue, green, yellow, purple, orange, pink,
  cyan, тож `magenta` мовчки ігнорувався. Знайшов новий лінтер агентів.
- `bump-version`: `test-next-version.sh` падав на машині без git-особи (CI): `git tag -a` вимагає ім'я й пошту.
  Тест задає тестову особу сам. Знайшов CI, який тепер запускає `skills/*/scripts/test-*`.

#### Changed

- `agent-roster.md`: таблиця «The roster» тепер — перевірюваний контракт. `scripts/check-agents.py` маркетплейсу
  звіряє з нею кожен `agents/*.md` у CI (model, effort, read-only через `disallowedTools`, явний `tools:` без
  `Agent` для агентів, що пишуть) і ловить поля, яких Claude Code не знає або ігнорує в плагінах.

### [2.2.0] — 2026-12-17

#### Added

- `review-feature`: відхилена знахідка тепер має два варіанти замість «Not an issue». **Misread** — рев'юер
  неправильно прочитав код, лише запис у рев'ю. **By design** — так задумано, але ніде не написано: це
  записується туди, де наступний рев'юер прочитає, щоб та сама знахідка не поверталася. Поведінка, яку
  бачить користувач, → новий AC у `PRD.md §5` (далі `sync` → `spec.md`); правило коду → «By design» у
  записі рев'ю, а `sync` додає його в §Conventions `architecture.md` проєкту. Варіант «Only this review»
  лишає причину тільки в рев'ю.
- Задача з `existing: true` — закріпити тестом поведінку, яку код уже має (AC «By design» без тесту).
  Цикл `SELECT → PIN → GATE → COMMIT`: `test-author` пише тест, який має пройти одразу, і доводить, що
  він справжній — тест падає, коли очікуваний результат перевернуто. Якщо тест червоний, код робить не те,
  що «задумано», і сесія питає користувача. `tdd-loop.md` §Existing behaviour, `break-tasks` (поле),
  `team-exec.md`, `workflow-exec.md`.
- `eval/fixtures.json`: сценарій `review_feature_by_design_written_to_docs`.

### [2.1.0] — 2026-12-17

#### Changed

- Read-only агенти (`explorer`, `reviewer`, `review-verifier`, `bug-investigator`, `bug-reviewer`, `critic`,
  `devils-advocate`, `researcher`, `strategist`, `analyst`) більше не мають явного списку `tools:` — лише
  `disallowedTools: Write, Edit, NotebookEdit`. Вони успадковують усі інструменти сесії, теперішні й майбутні:
  MCP (трекер, дизайн, документація), браузер, вебпошук, Bash, `Agent`. Можуть запускати застосунок, контейнери,
  навантажувальні тести, дивитися UI, читати тікет і дизайн — щоб дістати факти, яких немає в коді.
- «Read-only» тепер означає «нічого не змінювати»: ні код, ні git, ні дані, ні зовнішні системи; запущене —
  зупинити. Правило одне, без переліку інструментів — `agent-roster.md` §Read-only agents. Це правило промпта:
  Claude Code ігнорує `hooks` і `permissionMode` в агентах плагіна.
- Read-only агенти можуть запускати інших read-only агентів для пошуку фактів; агентів, що пишуть, — ні.
  Висновок лишається за агентом-суддею (`agent-roster.md` §Nesting, `agent-patterns.md`).

### [2.0.0] — 2026-12-14

#### Breaking

- `user-documentation`: інструкції лежать деревом папок `<фіча>/<кейс>/<варіант>/` замість плоскої папки.
  У варіанті — `guide.md`, `screenshots/NN-<стан>.png`, `video.webm`; на кожному рівні — `README.md`
  (зміст → сторінка фічі → сторінка кейсу). Назви папок — лише ASCII kebab-case. Старі `Flow - <Назва>.md`,
  `screenshots/<slug>/`, `screencasts/<slug>.webm` і `<Product> - User Guide.md` валідатор більше не приймає;
  опубліковані посилання на старі шляхи (`user_guide.url`) змінюються.

#### Added

- `references/layout.md` — єдине джерело правди: дерево, імена, запис маніфесту (`slug` = шлях, з нього
  виводяться `out_file`, `screenshots_dir`, `video_file`, `journal`), посилання й вбудовування для репо і для
  Obsidian vault (від кореня vault), сторінки `README.md`, міграція.
- Ідентичність інструкції — `фіча + кейс + варіант`, а не `feature + story`: прохання про ту саму задачу з
  іншою умовою («створи чек, вкажи дату») стає новим варіантом і не перезаписує інші; те саме прохання
  оновлює свій варіант. Спершу шукається наявний кейс за змістом задачі, потім — історія в spec.
- `scripts/migrate-tree.py` (+ `test-migrate-tree.py`): переносить плоску інструкцію в дерево — файли,
  журнали, H1, вбудовування, посилання між інструкціями, маніфест; нічого не видаляє, відмовляє, якщо ім'я
  не kebab-case або місце зайняте. Скіл запускає її сам, коли знаходить стару структуру.
- `templates/feature-page.md`, `templates/case-page.md`; `user-guide-index.md` тепер посилається на фічі.
- `eval/fixtures.json`: сценарій `user_documentation_new_variant_not_overwrite`.

#### Changed

- `scripts/validate-docs.py` перевіряє дерево: три рівні папок, `README.md` на кожному рівні з посиланнями
  на всіх дітей, лише дозволені файли у варіанті, вбудовування тільки зі своєї папки, H1 = `title` з маніфесту,
  кожна інструкція є в маніфесті зі шляхами від slug, залишки плоскої структури — помилка.
- `doc-flow`, `style-guide.md`, `update.md`, `determinism.md`, `flow-inventory.md`, `flow-doc.md`,
  release notes — шляхи й посилання за `layout.md`.

### [1.10.0] — 2026-12-14

#### Added

- `skills/_shared/agent-patterns.md`: нагадування про патерни агентів (fan-out, voting, orchestrator-workers,
  routing, prompt-chaining, evaluator) — коли кожен допомагає в пошуку й у зміні коду, скільки коштує, і
  що з ним робити: нічого, використати й сказати одним рядком, або спитати користувача одним питанням.
- Перевірка ознак у конкретному кроці перед запуском агентів: `fix` крок 1 (≥2 причини, ланцюг через
  ≥2 проєкти, кілька розбіжностей → voting або fan-out), `architecture-design` крок 6 (рішення, яке важко
  скасувати → `devils-advocate` Mode B), `implement-tasks` крок 7 (міграція, авторизація, гроші, блокування →
  task-scoped `reviewer` до gate), `map-architecture` крок 3 (великий проєкт → explorer на ділянку),
  `implement-tasks` escalation крок 2 (voting двома implementer'ами в окремих worktree).
- Кожен агент пише в HANDOVER `next:`, коли патерн дав би кращий результат; користувача не питає.
- `eval/fixtures.json`: сценарій `fix_offers_voting_for_competing_causes`.

### [1.9.0] — 2026-12-14

#### Added

- Плагін у маркетплейсі `vetaloffline-team` (раніше ставився з окремого репо `ai-sdd`): встановлення
  `ai-sdd@vetaloffline-team`. Тут перший реліз — версія 1.9.0 з усією історією 1.x.
- `user-documentation`: інструкція на кожну user story (`--change`, `--feature` або словами), лише основний шлях;
  скріни під телефон (iPhone 16 Pro Max, 440×956) з червоною рамкою й номером кроку на місці кліку; відео з
  бурштиновою смугою-підписом, курсором і набором тексту; оновлення замість перегенерації — `diff-flow.py`
  замінює лише змінені кроки, скріни й відео; тестові дані `Docgen:` прибираються через інтерфейс.
- `sync` крок 6 пропонує оновити інструкцію для зміни з інтерфейсом; release notes посилаються на неї, коли задано
  `user_guide.url`.
- Агенти (1.8.0): спільний блок HANDOVER — scope, files, confidence 1–10 з підставою, unknown, next; без сирих
  логів, до ~4k токенів; `bug-investigator` може запускати `ai-sdd:explorer`.

## my-toolkit

### [1.1.0] — 2026-10-26

#### Added

- PreToolUse-хук `guard-rm.py` на `rm`, `unlink`, `find -delete` і `find -exec rm`, також за `sudo`, `bash -c`,
  `cd …&&` і heredoc: шляхи строго в `/tmp` і `$TMPDIR` поза проєктом — без питань; деінде або коли шлях не
  видно до запуску — `ask`; рекурсивно `/`, `~`, корінь проєкту чи вище, вкладене git-репо, сама тимчасова чи
  вільна папка, шаблон у корені проєкту — заборона.
- `.claude/guard-rm.json` проєкту: `{"safe_dirs": [...]}` — папки проєкту, де видалення йде без питань
  (як `art/drafts` у dronehold).
- `test-guard-rm.sh`: 108 перевірок; `/my-toolkit:guard-test` проганяє обидва тести.

#### Changed

- Плагін увімкнений глобально або в проєкті тепер питає дозволу на будь-яке видалення поза тимчасовими й
  вільними папками. Проєкт, якому потрібна своя папка без питань, оголошує її в `.claude/guard-rm.json`.

### [1.0.0] — 2026-10-18

#### Added

- Перший реліз у маркетплейсі `vetaloffline-team`.
- PreToolUse-хук `guard-main.py`: на `main`/`master` тільки читання, `pull`, `fetch` і перехід на іншу гілку;
  push у `main`, `gh pr merge`, зміни `main` через `gh api` — заборонені.
- Skill `/my-toolkit:guard-test`: проганяє тести хука з завантаженої копії плагіна.
- Копія хука і тестів з `vetaloffline/dronehold` (`.agents/hooks/`) справжніми файлами, без symlink.
