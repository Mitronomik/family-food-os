# Текущая задача · 28 декабря 2026

**Управляющая цель:** BETA_READY. **Этап:** PC1 — автоматическая персонализация. [PC0–PC8](../docs/family-food/master-roadmap-addendum-2026-12-24-product-core-completion.md).

PC0 принят: [#426 MERGED](https://github.com/Mitronomik/family-food-os/pull/426), live main `16e2c845c59c398126b7edfa0137b5b3b6cb5599`, exact HEAD `47cecd1a45cd8b016c2b1ec9417cb55cd691a66b`, 24/24 workflows SUCCESS, дерево совпало. Не повторять PC0.

Текущее bounded поручение: [PC1 Implementation Contract Gate](../docs/family-food/pc1-member-reference-targets-contract.md) — единственная docs-only поставка до runtime, обязательная из-за идентичности участника, версионных JSON-снимков, квитанций и общей транзакции. Проверить и принять контракт; затем один runtime PR для двух синтетических взрослых с автоматическими индивидуальными ориентирами в существующем семейном сервисе, без обязательных ручных КБЖУ. Сохранить канонический HouseholdMember, принятую методику, AMDR-диапазоны, явный fallback, историю, квитанции и scoped UoW. No migration proposed; при опровержении предположения вернуться к контракту. [Воспроизводимый replay-тест](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-8143220444) обязателен. Полный browser/API/DB acceptance на runtime, AI_ENABLED=false; порции и структура PC2.

Сохранить строгий контур, release gates, локальную БД и [действующие решения](handoff.md#действующие-решения-и-открытые-обязательства). Не расширять делегацию или область медицинской применимости. До принятия Gate runtime не начинать. [Готовность](product-readiness.md).
