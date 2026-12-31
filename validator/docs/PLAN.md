<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# План первой итерации и дальнейшие шаги

## M0. Границы (выполнено)

- Профиль KELP/JSON-0.1, `kelp_version = "0.1"`.
- Сопоставление `wf1–wf8` с Req1–Req8 и аксиомами anchor.
- Зафиксировать отложенное: A4, A5, полная A8, C4-пересчёт.

## M1. Исполняемый MVP (выполнено в этом изменении)

- [x] пакет `kelp_validator`;
- [x] структурная проверка и индекс;
- [x] `wf1–wf8`;
- [x] CLI `kelp-validate` и `python -m kelp_validator`;
- [x] отчёт `--json` с `coverage`;
- [x] JSON Schema;
- [x] две позитивные фикстуры (scan, telemetry) и негативная;
- [x] unittest-тесты;
- [x] PRD, ADR, SPEC, README.

## M2. Проверка (выполнено)

- [x] запустить `python -m unittest discover -s tests -v` — 38 тестов, OK;
- [x] прогнать CLI на трёх фикстурах: valid_scan/telemetry — 0, invalid_marker — 1;
- [x] проверить, что `WF1..WF8` имеют негативные тесты;
- [x] просмотреть, не изменились ли `anchor.md`, статьи и `formal/` — не изменялись;
- [x] решить вопрос коммита и ветки.

## M3. Полнота профиля

- [ ] A4: журнал версий и неизменяемость;
- [ ] A5: `same`-утверждения;
- [x] A15: каноническая сериализация JCS (ADR-0002, `WF6_CANON`);
- [ ] полная A8 или явная формальная граница;
- [ ] C4-пересчёт токенной стоимости;
- [ ] C5 `fatal => unreadable`;
- [ ] доменные профили и композиция C16.

## M4. Интеграция

- [x] CI для валидатора (Python 3.11+);
- [ ] публикация JSON Schema;
- [ ] связка с Lean: генерация экземпляров и/или проверка `KelpAx`;
- [ ] включение в конвейер Hermes/CI.

## Тест-план MVP

1. Позитивные: scan, telemetry.
2. Негативные по каждому `WF`:
   WF1 coverage/partial, WF2 budget/individual address, WF3 producer/layer,
   WF4 cap/empty basis/grounding delivery, WF5 marker, WF7 failed check,
   WF8 bytes.
3. Структурные: отсутствие версии, неизвестная ссылка.
4. Доменная нейтральность: одинаковый `coverage` у scan и telemetry.
5. Ручная проверка CLI и `--json`.

## Коммит

MVP валидатора закоммичен и смержен в `main` (PR #1).
Статьи, `anchor.md` и Lean A10 находятся в ветке `feature/articles`.
Лицензионные файлы и актуализация документации — ветка `chore/licensing`.
