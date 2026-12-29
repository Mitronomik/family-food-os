# Текущая задача · 29 декабря 2026

**Управляющая цель:** BETA_READY. **Этап:** PC2 — состав приёмов, индивидуальные порции, расписание и баланс. [PC0–PC8](../docs/family-food/master-roadmap-addendum-2026-12-24-product-core-completion.md).

PC1 принят: [#428 MERGED](https://github.com/Mitronomik/family-food-os/pull/428), live main `94dabb6656f0f7bf7cc3796f5963cfd132c0a6fb`, exact HEAD `bc64c0d9be1cd6ceae85da33b7cc76fb82abb9e8`, 27/27 workflows SUCCESS, дерево совпало. Mobile/desktop Chromium, 45 PASS/1 skip/1 warning в Family week. Не повторять PC1.

Текущее bounded поручение: [PC2 Implementation Contract Gate](../docs/family-food/pc2-joint-planner-contract.md) — один обязательный контракт для смены формата событий/расписания, количеств, снимков и квитанций. [Фактический baseline и код эксперимента](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-8176769550): реальные HTTP/SQLite, 862 карточки, 365 с числовыми полями (не квалифицированные порции); на синтетических предложениях улучшены отклонения без записи, выявлен разрыв 21/14 принятого расписания vs 21/21 фактических назначений. Synthetic factors NOT production authority. После независимой приёмки и явного решения владельца о предлагаемом локальном режиме предложений — PC2-A, существующий Planner, канонические расписания и конечный совместный поиск, no migration proposed. Не начинать high-coupling runtime до принятого Gate. PC2-B только по конкретному оставшемуся scope.

Сохранить v1/v2 историю, квитанции, исключения, локальные данные, [действующие решения](handoff.md#действующие-решения-и-открытые-обязательства), все release gates. AI_ENABLED=false; PC3–PC8 не начинать преждевременно. [Готовность](product-readiness.md).
