## 23 декабря 2026 · [Даты расхода и исключения](../docs/family-food/family-week.md)

Для #425 сверить два независимых ревью, полный CI и Chromium с 23.12 по 05.01. При проверке использовать временную SQLite. Прошлый расход уточняется через фактическую дату в «Дома». Повтор старой квитанции сохраняет прежний результат.

## 23 декабря 2026 · [Редакции семейной недели](../docs/family-food/family-week.md)

При проверке #425 использовать тест обновления деклараций винегрета МР-2019 на временной SQLite. Старая неделя хранит прежние редакции до явной замены блюда. Схема 0048 сохранена.

## 23 декабря 2026 · [Исправления семейной недели](../docs/family-food/family-week.md)

При проверке #425 использовать отдельную БД. Для прежней открытой недели сверять старые неоднозначные остатки отдельно. Не перезаписывать сохранённые версии.

## 23 декабря 2026 · [Семейная неделя](../docs/family-food/family-week.md)

Запускать через FamilyFoodOS.command с исходными архивами на устройстве. После замены сборки сохранить локальную БД. Сверка включает 856 прямых соответствий, 176 повторов и 7 записей с фрагментами. Не переносить частные файлы в Git.

## 22 декабря 2026 · Реализация семейной недели

Для запуска [семейной недели](../docs/family-food/family-week.md) используйте сборку FamilyFoodOS из актуальной проверки Family week в PR #425. Команда `bash FamilyFoodOS.command` запускает отдельную локальную БД. Основной рабочий каталог владельца не обновлялся. Непроверенные частные архивы и покрытие FoodOS v8 остаются открытыми. Сверяйте архивы локально. Не выкладывайте рабочие базы и частные источники в GitHub.

## 22 декабря 2026 · [Семейная неделя](../docs/family-food/family-week.md)

Работать на актуальной базе #424, не менять старый checkout. Проверять корпус по исходным идентификаторам и рабочим вариантам отдельно. Не возвращаться к исследовательским этапам вместо доставки семейной недели.

## 22 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, исходные карты завтрака

[Условие владельца](../docs/family-food/m1-primary-methods.md) требует источников. Не ждать пробной готовки или дополнительного мнения. Использовать [сверенные факты и контракт](../docs/family-food/m1-breakfast-pilot.md), сохранить условия подготовки яиц и разогрева противня. Из 51 версии прошла по составу 21. Для D3 искать применимые данные для двух партий v1 отдельно.

## 22 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, раздача готовых блюд

[Выписка и расчёт](../docs/family-food/m1-school-serving.md) дали одну пару активных карт с делением выходов на двоих. Проверить по оригиналу с. 206 и 247, а также прежние четыре дополнения и с. 66. Для 54-1к и 54-1о нужны применимость исходной партии, роли и индивидуальные порции. Не переносить решение на вязкую 54-2к. Для томатного пюре отделить свежие томаты от ветви с водой. Нет выпуска для взрослых.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, первичные источники

[Результаты сверки](../docs/family-food/m1-primary-methods.md) относятся к справочным декларациям. До переноса в программу сверить исходный PDF, особенно 54-13з и 54-24к. Для 54-10р, 11р и 17р установлена концентрация по §1.4. Состав и исключения остаются отдельным вопросом. Сохранить очередь первого обеда и независимых действий D3.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1 и D3, методики

[Области и лист решения](../docs/family-food/m1-methods.md) готовы к независимой предметной проверке. Для пюре проверить область применения всех четырёх форм. У 54-6р и 7р разобрать 64 и 65 г и высоту заливки. Завтрак с продуктом потребует расширения области выбора. D3 начинать с 54-2к v1, у 54-24к v1 отдельно согласовать числовое указание и полный процесс. Не использовать CSV как разрешение.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, оценка общего обеда

Для шага C доступна [пакетная проверка](../docs/family-food/m1-canonical-results.md). Начать с МР 1.16 v1 и вариантов горячего. Отдельно проверить основание для подходящего гарнира. По 54-21м v2 все пять канонических требований заданы. Товар, порции и партия остаются отдельными проверками. Не назначать из школьного выхода.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, канонические продукты

Применять [правило для базовых продуктов](../docs/family-food/m1-canonical-food.md) только в пределах проверенных форм и версий. Сохранить исходную проверку #413 и независимые проверки #414–418. Дальше проверить роли и раздачу двум взрослым.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, порции и партия

Для [замеров 54-21м v2](../docs/family-food/m1-batch-review.md) нужны отдельные массы закладок и снятий, выдачи мяса и бульона, два обоснованных порционных ориентира. Проверять одну партию и одну версию. Не получать ориентиры из школьного выхода. При поступлении ответов изготовителей проверить [полный комплект](../docs/family-food/m1-product-review.md), вложенный состав и актуальность. Ответы и заполненные листы не публиковать.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, состав 54-21м v2

Для [54-21м v2](../docs/family-food/m1-supplier-fragments.md#проверка-исключений-по-пяти-продуктам-после-416) нужны ответы по обработке лука и зелени, составу замороженного филе, смеси Meira 101730 и изготовителю и кондиционированию ViViDi. Проверить редакцию, форму и вложенные компоненты по документам. Сопоставить два независимо полученных комплекта по [#415](../docs/family-food/m1-product-review.md). Нельзя подменять SALT_IODIZED обычной солью. Порции и партия остаются отдельными проверками.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, сведения изготовителей

[Заново извлечь сведения](../docs/family-food/m1-supplier-fragments.md) перед использованием. Нужна спецификация целой свежей луковицы от самого хозяйства. Для воды не переносить свойства бутилированной формы в профиль водопроводной, для соли отдельно проверить сорт, добавки и точную редакцию. При получении полного комплекта применить [правило #415](../docs/family-food/m1-product-review.md). Порции и замеры общей партии проверять отдельно.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, формы продуктов

[Проверить комплект](../docs/family-food/m1-product-review.md) из карты 54-21м v2 и пяти спецификаций изготовителей. Для лука нужен явный состав, для соли требуется сверить йодид и добавку. Сопоставить две независимо полученные редакции одного комплекта и все вложенные составляющие. При изменении или отзыве остановить допуск. Сверить раздельные замеры мяса и бульона, не переносить взрослые справочные единицы группы на конкретных участников.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · M1, исходные обеды

[Воспроизвести сверку](../docs/family-food/m1-school-lunch-source-audit.md) на закреплённом архиве. Сохранить разницу между выходом 80 г и подачей 60 г. Для M1 нужны подтверждённые формы пяти входов, независимое заключение и решение об источнике, порциях, партии и совместимости. Не переносить школьные порции на взрослых или допуск 303/III на 54-21м.

## 21 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320) · Общий обед M1

Для [проверки состава M1](../docs/family-food/m1-shared-lunch-membership.md) повторить тест на неделе после обновления версий. Сопоставить предметные решения со строками конкретных версий. Не считать группы продуктов, печатные порции или пустую очередь правом назначения.

## 20 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7894038427) · Версии DC4

[Повторить на синтетической копии](../docs/family-food/dc4-version-reference.md). Не смешивать альтернативные источники с готовыми порциями. Не переносить v2 каш на D3 v1. Проверить 11 оставшихся строк клетчатки, мякоть №303/III и условия 54-21м v2. M1–M3 по 0, D3 доступно 0/2.

## 18 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7849875620) · Согласование источников

Повторить [сверку источников](../docs/family-food/source-agreement.md) на закреплённых входах. Отличать условия брутто от фактических покупок и от сохранности нутриентов. Подтверждение фактов не требует отдельного приготовления. Для M1 ещё нужна проверка применимости к участникам и партии. M1–M3 по 0, D3 доступно 0/2.

## 18 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7848405246) · Масса до подготовки

Сверять условия [вариантов брутто](../docs/family-food/preparation-reference.md) по фактической форме, не суммировать альтернативы. Для №303/III отдельно проверить выход мякоти. Не переносить новые справочные массы на покупки или другие карты. M1, M2, M3 по 0, D3 доступно 0/2. Нужны предметные решения и действующие полномочия.

## 18 декабря 2026 · [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7840412280) · M1 и D3

По [листу замеров](../docs/family-food/m1-d3-measurements.md) проверять конкретную версию, форму и фактическую партию. Для D3 сохранить v1 обоих событий и одну строку воды в 54-24к. Не повторять диагностику без новых данных. Следующий шаг зависит от заключений по составу, порциям и технологии и проверки действующего допуска.

## 17 декабря 2026 · #320 · M1 и D3

Повторить [пакетную сверку](../docs/family-food/dc4-source-losses.md) при изменении версий. На рассмотрение передать исправление B1 в щах, противоречия по массам и правки шагов. Не менять старые версии, не вычитать потери §1.5 повторно. Для совместного выбора нужны независимые заключения. Для D3 нужны применимость полных процессов и действующий допуск двух действий.

## 17 декабря 2026 · продолжение #320

Замена объекта экспертизы D3 разрешена. Использовать [новую пару и точные редакции](../docs/family-food/school2022-porridge-process-review.md). Согласовать весь шаг 1 пшённой каши с учётом единственной строки воды и уточнения шага 3. Не подменять экспертное подтверждение техническим сравнением. Для M1 сохраняются [вопросы по составу и порциям](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7810340521).

## 17 декабря 2026 · M1 · [состояние продукта](product-readiness.md)

#405 уже в main. Проверять [закладки](../docs/family-food/fic-ingredient-inputs.md) только до обработки. Для пригодного обеда нужен отдельный контроль двух взрослых. Не считать трёхчленную DC4 доказательством для двух участников. Проверить непустые сохранённые исключения у обоих, применение независимых решений #400, взрослую раздачу и применимость нутриентов. Сохранить отдельный маршрут D3 и техническую неделю без изменения критериев Gate 2.

## 17 декабря 2026 · #320 · [Закладка молока и говядины](../docs/family-food/fic-milk-beef-input-contract.md)

Передавать в disposable_dc4_copy только подготовленную синтетическую неделю. Сверку выполнять внутри блока на временной копии. После выхода копия удаляется. До публикации ожидаются 55 строк, после неё 91. Слияние #405 требует решения владельца после ревью.

## 17 декабря 2026 · #320 · [Масло и лук](../docs/family-food/fic-ingredient-inputs.md)

Проверять поле `ingredient_inputs` в оценке обеда и пакетном расчёте. При следующем этапе нужны отдельные доказательства для обработки, потерь и съеденной доли. Смена текущего профиля, запись недели и выдача семье в задачу не входят.

## 16 декабря 2026 · #320 · [Справочные КБЖУ](../docs/family-food/declared-macros-and-foodos-v8.md)

Проверять через Recipe Nutrition и внутреннюю оценку обеда на DC4 после трёх публикаций. Справочный результат доступен без архива. Для независимого пересчёта нужны подтверждённые формы и технологии. По семи исключениям нужны уточнения источника. Продолжение не разрешает изменять определения V2 или выдачу семьям.

## 16 декабря 2026 · #320 · [КБЖУ и FoodOS v8](../docs/family-food/declared-macros-and-foodos-v8.md)

После слияния проверить новый main и реализовать дополнительное чтение с проверкой 51 версии и 312 строк. Отдельно подтвердить восстановление v8. Не переносить справочные Б и У в канонический вектор.

## 16 декабря 2026 · #320 · Внутренний выбор готового продукта

[Внутренний выбор](../docs/family-food/ready-product-selection-contract.md#как-применять-внутренний-выбор) требует текущего выпуска независимого держателя. Тестовые документы не применять к меню. У 51 блюда нет полных КБЖУ. До появления нового основания не повторять тот же аудит. Не менять классы обедов или фикстуру PR10.

## 16 декабря 2026 · #320 · [Готовый компонент обеда](../docs/family-food/ready-product-selection-contract.md)

Использовать существующие чтение расписания, исключений, CompositionCalculator и независимую проверку редакции. На контрольной копии 36 из 58 входов с пятью полями, ни один из этих 36 не проходит рыночный критерий стандартного меню. Отдельно проверять подтверждение подачи и применимость к человеку.

## 16 декабря 2026 · #320 · Вклад компонентов в питание участника

Использовать готовые итоги [контракта #397](../docs/family-food/composed-mealplan-nutrition-contract.md) без повторного суммирования компонентов. Расчёт относится к закреплённым назначениям. Для стандартного меню у девяти проверенных кандидатов остаются ограничения рынка, точной формы, ролей и порций. Полные КБЖУ 0 из 51. Отдельные основания допуска, D3 и Gate 2 остаются открытыми.

## 16 декабря 2026 · #320 · Контракт чтения питания составной недели

[Контроль #327](../backend/app/tests/test_real_shopping_v2.py) даёт 12 обычных и четыре компонентных назначения. Использовать нейтральные проекции по точным версиям, не менять исходную фикстуру. Это отдельная проверка от [квалификации меню](../docs/family-food/master-roadmap-addendum-2026-12-15-daily-balance.md). Условия допуска готовых продуктов и D3 остаются открытыми.

## 16 декабря 2026 · #320 · От продукта к суточному балансу

Начать с [границ и порядка](../docs/family-food/master-roadmap-addendum-2026-12-15-daily-balance.md). Не повторять общий аудит. В PR10_FF на двух одноразовых базах проверены обе связи событий с сохранёнными первыми шагами 54-20к и 54-2к. [Расхождение четвёртого шага](../docs/family-food/pr10-core-candidate-a-immutable-correction-decision-2026-11-03.md), контекст генерации и предметная проверка D3 остаются открытыми. Исполняемых допусков 0. Не менять A/B. #320, прежний E и Gate 2 открыты.

## 15 декабря 2026 · #320 · Проверка активности при вставке MealPlan

Сверить итог поставки с #320. Контрольные тесты — `test_cook_recipe_activity.py` и `test_pair_writers.py`. Пюре остаётся неактивным. В [предметном листе](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7741095770) учитывать [повторную сверку источников и Pantry](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7743977860). Требуются оригинал 303/III, независимые выводы о составе и съедобных частях, партиях и четырёх порциях, права и принятие точного выпуска. Реальный Preview удержан. Для записи обеда и Shopping далее потребуется отдельный контракт с проверкой закупочной формы. Не засчитывать брутто за нетто. #320, E и Gate 2 открыты.

## 15 декабря 2026 · #320 · Защита прямой записи COOK_RECIPE

Сначала [контракт](../docs/family-food/cook-recipe-activity-contract.md), затем защита общей вставки для новых ревизий. Предметное заключение для этого исправления не требуется. Сохранить три независимых контроля #391. Удержан только реальный Preview и зависящие шаги. Для [единого листа](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7741095770) нужны независимые основания состава, съедобных частей, четырёх порций, партий и прав, затем принятие точного пакета владельцем. После Preview потребуется отдельный допуск записи. #320, E и Gate 2 открыты.

## 15 декабря 2026 · #320 · Изолированный Preview двух версий

[Единый лист недостающих подтверждений](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7741095770) охватывает исходные и вложенные ингредиенты, части птицы, четыре индивидуальные порции, масштаб двух партий, права и держателя выпуска с отзывом. Без подлинного комплекта и независимого текущего пина не выполнять реальный подбор. Проверить технический результат через `test_pair_preview.py` и `test_pair_writers.py`. [Ранее выявленный прямой COOK_RECIPE](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7742137140) сохраняет неактивную версию без полномочий Preview. Этот отдельный блокер будущей записи требует собственного решения. Не исправлять его в Preview и не запускать Shopping для этой пары.

## 15 декабря 2026 · #320 · Проверка ролей второго класса обеда

Для [проверки P2](../docs/family-food/chicken-potato-lunch-contract-2026-12-15.md) на исходной базе `08cb8a2e` обнаружен прежний обход. В отдельных одноразовых БД прямой COOK_RECIPE сохраняет CONFIRMED для неактивного пюре 54-11г@1 под HOLD, как и для активной курицы. Полная неделя из семи событий с двумя участниками добавила 26 строк в каждом контроле. Это блокирует будущие запись, Shopping и пользовательское применение. В Preview не исправлять writer. Сравнить с реализацией без источника, при действующем тестовом допуске и после отзыва, отдельно проверить отказ по доменным правилам и защиту SQLite. Реальные назначения требуют [предметного пакета](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7741095770).

## 15 декабря 2026 · #320 · Отварная курица 303/III и пюре 54-11г

Сверить HEAD, CI, независимые заключения и решение владельца по [проекту допуска](../docs/family-food/chicken-potato-lunch-contract-2026-12-15.md). Только после его принятия и проверки main начать тестовую реализацию второго класса внутри preview. Отдельно нужны проверенные состав, права, применимость взрослых порций, партии и закупочных форм. Не активировать пюре и не переносить искусственные разрешения из тестов. До фактического подбора удержать запись и покупки этого обеда.

## 15 декабря 2026 · #320 · Составной обед после #389

[Сравнение и единый вопрос владельцу](../docs/family-food/adult-lunch-readiness-2026-12-14.md#после-389) собраны на `f2efe73c`. Следующий шаг зависит от решения о классе и поставщике и предметных оснований по двум версиям. Подготовить ограниченный контракт до реализации. Доказательство состава 303/III относится только к курице. Пюре остаётся неактивным. Технический опыт #386 не заменяет покупки по выбранному обеду.

## 14 декабря 2026 · #320 · [Предварительный подбор одного обеда](../docs/family-food/single-lunch-preview-contract-2026-12-14.md)

Проверить слияние контракта и актуальную базу перед реализацией. Следующий инженерный шаг — внутренний расчёт одного обеда на существующем селекторе. Проверить разное присутствие участников, индивидуальные ограничения, отказ до селектора и неизменность БД. Искусственные разрешения допустимы только в тестах. Не подключать поставщика реальных решений без отдельного допуска и не менять запись недели или Shopping.

## 14 декабря 2026 · #320 · [Покрытие расписания после #386](../docs/family-food/lunch-admission-coverage-2026-12-14.md)

После замечаний P3 к [#387](https://github.com/Mitronomik/family-food-os/pull/387) сверить CI и ревью актуального коммита. На будущее остаётся диагностика ошибок конкретного события до селектора. База поставки — `d74936787738ae095a6841699193614bf54e1129`. Источник решений для одного события пока только предложен. Для новой записи нужны варианты и архивные основания всех событий принятого расписания. Не выдавать искусственные разрешения за подтверждение меню. До подключения источника получить отдельное решение владельца, сохранить корпус и критерии #320, E и Gate 2.

## 14 декабря 2026 · #320 · [Обед двух взрослых](../docs/family-food/adult-lunch-readiness-2026-12-14.md)

Выполнена диагностическая часть на базе `befb6e860ef16a3e4fc608fad05f721d952cc36c`. Перед продолжением сверить CI, независимое ревью и актуальный main. Сервис оценки видит 51 версию, но не получает квалифицированных структур. Не выдавать контрольную раздачу за автоматический выбор. Для следующего шага сверить основания одного опубликованного обеда и способ их проверки через InitialWeekAuthority. Новые полномочия требуют отдельного решения. Не менять корпус и не переходить к неделе.

## 14 декабря 2026 · #380 · Сверка корпуса завершена

В рамках [поручения владельца](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7697407232) пакетно сохранены 1 039 из 1 039 записей. Каждая учтена один раз, ошибок импорта нет. Не расширять корпус и не возобновлять поштучную квалификацию ради хранения. [Квитанция и воспроизведение](../docs/family-food/retained-source-catalogue-v1-2026-12-14.md) · [CI, независимые проверки и подтверждение слияния](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7698116056).

На ветке поставки до слияния разрешено только завершение проверки и доставки #380. На `main` после проверенного слияния эта поставка закрыта. Прежние указания о продолжении перебора карточек ниже относятся к истории. [#320](https://github.com/Mitronomik/family-food-os/issues/320) остаётся открытой. Никаких назначений семье, активации Planner или развёртывания не было.

Точное дерево выпуска до обновления документации — `13490bbf7625c048993b10e92e13dadc4596ad10`, коммит `1beb683bf0037d2f2ff5a8d89caa213abd56756f`. Входы и восстановление описаны в [реестре](../docs/family-food/retained-source-catalogue-v1-2026-12-14.md). Проверка из чистой копии — `AI_ENABLED=false python3 -m scripts.build_retained_source_catalogue --check`. Сохранены 222 исходные карточки или фрагмента, 229 структурированных записей, 568 индексов, 14 ссылок и 6 записей с недоступными байтами. Для всех записей назначение в Planner выключено.

Следующая цель по [основному плану, раздел 5](../docs/family-food/master-roadmap.md#5-canonical-master-sequence) — [один составной обед для взрослых](../docs/family-food/menu-first-qualification-contract-2026-12-02.md) через штатные сервисы с индивидуальными порциями, проверкой исключений и воспроизводимым расчётом Shopping V2 с учётом Pantry. Нужен отдельный допуск к выполнению. Другие приёмы пищи и диагностическая неделя следуют за положительным результатом. PR10-A2/D3 и Gate 2 сохраняют прежние критерии.

## Предыдущие этапы

## 2026-12-12 — OWNER DECISION: bulk-retain and publish all retained source records

Owner explicitly changes #380 execution strategy: no per-recipe manual qualification is required merely to preserve or publish the source-catalogue record. Bulk-retain every source membership actually present in the frozen inputs, preserve exact source/edition/variant identity, payload/locator/digest and unknown fields, keep all variants and cross-links, and publish browseable source records with explicit states (retained-unqualified, reference-only, duplicate/edition link, or source bytes unavailable). Apply deterministic batch normalization; route exceptions by shared cause; reconcile every input to an auditable outcome; make replay idempotent. Do not silently drop records.

This does NOT authorize invented source bytes/facts, unlawful redistribution, or treating incomplete source records as executable household recipes. Keep source retention/publication separate from Planner/Nutrition/Shopping/Serving eligibility. Existing accepted RecipeVersions and receipts remain immutable. The current 1,039 figure is source memberships, not unique recipes; some retained entries are only indexes/references and the full source payload is not present in the repository. Record missing/private payloads explicitly and recover from their exact authorized source, never fabricate them.

Canonical owner decision: [bulk retention/publication](../docs/family-food/owner-decision-bulk-retain-and-publish-recipe-corpus-2026-12-12.md). First implementation target: one corpus-wide idempotent source-archive import and reconciliation receipt, not per-card PRs or approval gates.


## 12 декабря — #380: bulgur + cabbage R2 ordinary writer PASS

Exact installed HEAD `71132082ea3dfe007d2af0a4f771f1722ea5336f`: **32/32 workflows SUCCESS**. Actual [ordinary production-policy writer receipt](https://github.com/Mitronomik/family-food-os/actions/runs/48921002928/job/150459918913) in disposable nonpersonal DC4, `AI_ENABLED=false`: 4 FRESH / 4 EXACT_REPLAY / 48 available fields / 0 activation; School2022 V2 36 passed, legacy 233 passed; Core 11/11 SUCCESS; PR10 and Docs SUCCESS. Stable version IDs and exact positive ordinary path. Relative to accepted potato+beet: +2 inactive roots, +2 RecipeVersions, +2 prepared profiles, +24 available fields; cumulative 4 / 48 / 168 UNKNOWN. This is a disposable CI database, not deployed production or household release. [R2 acceptance + actual execution evidence](../docs/family-food/school2022-bulgur-cabbage-form-resource-r2-2026-12-12.md#actual-ordinary-publication-receipt--installed-head-2026-12-12). Exact R2 authority/pins unchanged. No activation, household assignment, deployment or merge. Full #320 retained-corpus qualification and independent final PR QA remain open; rice and all unaccepted candidates remain HOLD. #380 remains Draft.


## 12 декабря — #380: bulgur/cabbage R2 proposals, beet ordinary receipt PASS

[Bounded R2 packet](../docs/family-food/school2022-bulgur-cabbage-form-resource-r2-2026-12-12.md): exact unpinned manifests and three review-only prospective subset policy/compatibility hashes. Bulgur generic dry vs selective durum procurement recommendation; cabbage restricted source 20% tomato occurrence and published resource-budget closure proposed, actual operation allocation not proven. Independent Data review REQUIRED of exact selected subset; do not self-approve. R1 immutable. Actual b28c7e1 ordinary DC4 2 FRESH/2 replay/24 available/0 activation, +1 beet root/profile over potato; V2 36, legacy 233. Exact format-only correction d717a1d independently [accepted](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7640081433) and installed. Current head CI not yet demonstrated. Only accepted potato+beet pins; both R2 held until independent acceptance, rice held. No activation/household assignments, no merge, #380 Draft and #320 open. Follow packet verification and continue independent families.

## 12 декабря — #380: execute accepted beet subset

[Beet acceptance and execution](../docs/family-food/school2022-next-authority-batch-2026-12-12.md#beet-acceptance): [ACCEPTED review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7638244957) at `505037a1e26112eb3c43a44c35d0293da2c2eced`, 32/32 PASS. Exact policy 84b63122d5de3875063f3ebc345ba6712e87a71a and PR10 a2efea8349adabf8cf2bc1513f555399fc7ebf2b installed; do not reapprove beet or redo source facts. Verify new CI ordinary real-policy 2 FRESH/2 EXACT_REPLAY, 24/84, six-table 2/2/7/8/2/24, stable replay IDs/zero other writes/cold current+historical, rice/cabbage/bulgur absent, activation HOLD, rollback/revocation/A/B. New receipt not yet claimed. Resolve only cabbage source 20% tomato/resource coverage and bulgur generic/durum recommendation vs exact form; no invented mass or subtype, no new infrastructure. Full #320 scope and Draft maintained; no merge or household release.

## 12 декабря — #380: review exact 3-unit packet without more infrastructure

[Точные предложения пакетного допуска](../docs/family-food/school2022-next-authority-batch-2026-12-12.md): input `946e584910002d8d74701d5a7965aaf329eb5bfe` 32/32, actual target readback passed for cabbage/beet/bulgur. Exact intended final bytes and seven subset combinations frozen; all acceptance anchors PENDING. Independent reviewer must decide bounded source form/process adequacy (tomato 20% / unallocated resources; beet source net not measured; generic BULGUR vs source durum) and accept exact artifact/policy/compatibility hashes. No approval inferred from source verification or user continuation. Install only accepted subset with genuine review URLs; run ordinary DC4 and full CI/A/B. Preserve current potato pin, history, activation HOLD and full retained-corpus scope. Actual ordinary delta +1 root/profile, no household assignments; #380 Draft, no merge.

## 12 декабря — #380: next batch and exact target readback

[Simple sides batch and readback](../docs/family-food/school2022-simple-sides-and-shared-form-batch-2026-12-12.md); candidate `2026-12-12-simple-sides-candidate-r1` SHA-256 `d835e8219596f028d561473d711bb193dc5dc04f4c7f4e50050cd61950dfb0d2`. Verify new CI read-only identity/source lineage receipt for 3 candidates, no writes, 17 occurrences/13 unique codes. Independent Data review of cabbage process allocation and new beet AP/net basis and bulgur durum form, then distinct exact reviewed manifests/pin; preserve accepted potato policy and history until genuine acceptance. Apple role HOLD, chicken source branch/resources HOLD, grouped 40-route backlog retained. No infrastructure or activation, full #320 scope and Draft maintained.

## 12 декабря — #380: proceed beyond first ordinary publication

Runtime `f39c3dd0abf910ff9ef5ef8d0dbbfdaf6997082b` 32/32 PASS and [Первая штатная публикация](../docs/family-food/school2022-v2-potato-publication-authority-2026-12-11.md#ordinary-production-policy-receipt--2026-12-12). Do not repeat potato research, policy installation or broad runtime verification on byte-identical code without reason. [Следующая группа и кандидат капусты](../docs/family-food/school2022-carrot-next-batch-qualification-2026-12-12.md): exact 54-8г candidate SHA `2e36f7cc5b04a9cfdcdcaeb60f97e7579d72cf7d1070f867f822c06d58ae8f72`; 10 proposed forms, 12 fields/42 UNKNOWN, source facts verified; resource allocations not specified, target absence/actual UUID review required. Reviewer must accept exact bounded prepared-output facts, forms, process and new manifest/pin before publication; no home equivalence or activation. Pilaf 54-12м holds due butter vs sunflower conflict, rice and optional variant; 54-25м branch/form/resource review; other two prior process gaps. Full 13-route cohort tracked and remaining independent groups continue. Approved potato policy and PR10 pin unchanged. +1 inactive recipe/profile on disposable DC4, 0 assignments. Draft, independent final runtime review and full #320 remain open.

## 11 декабря — #380: execute accepted ordinary publication

[Bounded ACCEPTED](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7634336093) for exact frozen potato-reviewed-r1 and pins at `aa3a59542bc362bc174e885b34208e513417dc5e` 32/32. [Potato authority acceptance](../docs/family-food/school2022-v2-potato-publication-authority-2026-12-11.md) final-acceptance anchor now genuine; exact installed policy/compatibility hashes match approved proposal. Do not repeat Data research or add infrastructure. Verify ordinary real-policy test in retained replay on disposable nonpersonal DC4 AI_ENABLED=false, no SKIP or TEST_ONLY on positive path: 1 FRESH, 1 EXACT_REPLAY, stable ID, 12/42, cold current+historical, exactly six table increments 1/1/4/5/1/12 and replay zero writes, rice absent, activation HOLD; rollback/revocation, old A/B and full CI. Local checkout DNS unavailable in this session; use actual CI logs. Full independent final engineering/QA review of resulting runtime and full corpus scope still open. Keep #380 Draft, no D3/Gate2 change or household admission.

## 11 декабря — #380: review exact prepared potato artifact, not new infrastructure

[Data review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632629145) confirms source facts, all four forms and 12/42; [Exact potato publication authority proposal](../docs/family-food/school2022-v2-potato-publication-authority-2026-12-11.md) provides exact frozen review-ready manifest SHA `0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7`, proposed pin and prospective policy/compatibility blobs. Final acceptance anchor remains PENDING; obtain genuine independent ACCEPTED reference for exact bytes before installing pin. Do not repeat primary-source research or rewrite historical candidate. After acceptance apply precise block + exact compatibility blob, ordinary nonpersonal DC4 fresh/replay/cold/rollback/history, six-table delta, no rice, no activation; reproduce frozen A/B. Full #320 scope unchanged, other independent groups continue. Production 0, Draft, D3/Gate2 unchanged.

## 11 декабря — #380: после repeat engineering review

Input `08f48607683ccdcc9fc6a958435dd6c1e7c43af8` green 32/32; [repeat review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632309849) accepts P1/P2, no blocking correction defect. [Production-policy test readiness](../docs/family-food/school2022-v2-production-policy-test-readiness-2026-12-11.md). Reverify P3 exact changed tables (also TEST_ONLY potato) and conditional absence of rice under real policy, no new infrastructure. Independent final scientific review still missing: candidate blob 390faa26512f781c1edc02b807303d04da1574f8 / policy 43bfee4b1634e2bfd0a286af20096b87872f13dd. Only after independent acceptance freeze distinct reviewed revision and external pin, run ordinary nonpersonal DC4 writer and require positive test, fresh/cold/replay/rollback/history and counts; do not activate or self-approve. Continue full retained-corpus scope; #380 Draft, production 0, D3/Gate2 unchanged.

## 11 декабря — #380: review correction before first ordinary publication

Input `c2c65eba5353113741fc9f95991b115534a49b3a` green 32/32. [Исправление тестов production-policy](../docs/family-food/school2022-v2-production-policy-test-readiness-2026-12-11.md). Verify new HEAD focused Ruff, V2 tests (ordinary policy smoke explicitly SKIPPED if no admitted manifest), old replay/consumer tests, Core and A/B. Do not mistake skip or TEST_ONLY success for actual publication. After independent final review of exact promoted potato manifest/policy, run ordinary nonpersonal DC4 publisher without monkeypatch and require positive smoke, FRESH/EXACT_REPLAY/cold read and no activation. Keep shared-carrot recommendation candidate-only and continue all independent groups. Current PR description replaces stale timeline; historical receipt preserved. No production authorization, schema, API/UI or D3/Gate2 change.

## 11 декабря — #380: continuation after shared carrot check

Input `2bc933e92bd19d52142f52f0c2f8983a88a20a81` green 32/32. [Пакетная сверка моркови](../docs/family-food/school2022-carrot-shared-form-review-2026-12-11.md) contains all 61 row locators/masses, counts and proposed bounded generic CARROT reuse, exact source and accepted identity references. Do not repeat initial inventory; 54-8г next exact review of all ten forms and process, hold 54-27з/54-3т pending explicit missing process uses, 54-12м/54-25м require variant review. Independent reviewer not available in current context: final acceptance of potato-only manifest/policy remains HOLD; request exact review with separate context, no self-approval. Ordinary nonpersonal DC4 publication only after applicable approval; no TEST_ONLY in ordinary path. Keep historical CARROT_RED_RAW bindings, activation HOLD, full #380 corpus and all unrelated gates. Production 0.

## 11 декабря — #380: продолжение после зелёного CI и source-fact review

Runtime HEAD `60c22cccbeb09e8f6d3a1e56e68399dafd2b4aa8`: 32/32 SUCCESS; [Квитанция CI и предметной проверки](../docs/family-food/school2022-v2-review-checkpoint-2026-12-11.md) содержит новые факты, exact IDs, source hashes, локальные HOLD и команды/основания для следующей группы. Не повторять полный CI из-за byte-identical runtime docs checkpoint без конкретной причины; проверить актуальные docs CI и live HEAD. Точный School2022 member вновь проверен из parts 06/08, FNS PDF вновь проверен. Не принимать joint и potato-only manifest одновременно; финальное независимое принятие ещё не получено, allowlists пусты. После него ordinary writer на nonpersonal DC4, не TEST_ONLY, fresh/replay/cold/rollback, activation отдельно. Параллельная очередь: 40 priority routes с 1 нерешённым search lead, 23 carrot ambiguities; sauces output basis, salt conflict, rice form; FNS exact variant/method gate и все оставшиеся семьи. Не сужать #380 до первой карты. Production 0, Draft, никаких изменений release gates.

## 11 декабря — #380: независимый кандидат пюре; рис HOLD по форме

Исходный FIC HTML и raw JSON code 66 восстановлены/сверены с Step4 SHA; запись не задаёт шлифовку. Rice 54-6г HOLD_EXACT_FORM_REVIEW: прежние exact-edition R3-B/C связи — evidence для узкой повторной проверки, не универсальная эквивалентность. Пюре 54-11г: 4 исходные формы/существующие identity references сверены; подготовлен отдельный candidate-only manifest revision-2026-12-11-potato-only.json и тест независимой публикации под TEST_ONLY pins. [Доказательства и следующий шаг](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#source-form-resolution-and-independent-potato-candidate). Независимое принятие и новый CI pending; allowlists пусты, production 0, activation HOLD. Не принимать совместный и отдельный manifest для одного ключа; scope #380 unchanged.

## 11 декабря — #380: adversarial restore PASS, Ruff correction

HEAD `5c22b4925cb7e9ae66ef11fdd78f47dafe895ee0`: 31/32 workflows SUCCESS, Core and PR10 A/B workflow SUCCESS. Actual retained replay job 150111638199: 33 V2 + 233 legacy tests PASS, 11 ledger tests, 6/6 identity fingerprints, 0 writes. Only focused-format job 150111638881 failed SIM117 (nested with); combine contexts without changing assertions. New exact-head CI pending. No runtime, data or authority change. Next independent form/manifest review, ordinary publication only after approval. Keep Draft/full scope.

## 11 декабря — #380: DC4 identity receipt 6/6; исправление adversarial fixture

Фактические шесть кодов/UUID сохранены в [квитанции](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#actual-disposable-dc4-readback-and-adversarial-fixture-correction). Не повторять исходную инвентаризацию, не использовать случайные UUID как production pins. Проверить новый CI, включая исправленный restored-copy rebind test и прежние A/B. Отдельно проверить научную применимость форм, особенно RICE_GROATS vs polished groats; только после независимого принятия точного manifest включать пины и делать обычный writer. #380 Draft, scope unchanged.

## 11 декабря — #380: guard точной идентичности ингредиентов (candidate)

Вход `8bd30ac73f3267fcf4feb2449ab10ff2eb8130cb`, main `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. Source PDF уже сверён; шесть ожидаемых identity fields взяты из exact accepted creation files. Кандидатный guard и тесты готовы к CI, не считать runtime proof до результата. [Команда read-only receipt и STOP](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#exact-ingredient-identity-guard--continuation-candidate). Не переносить UUID тестовой БД в production manifest; actual target owner проверяется при чтении и записи. Отдельно квалифицировать соответствие polished rice/общая FIC крупа. После CI и независимого принятия — ordinary publisher на nonpersonal DC4, затем все пригодные группы. Не сокращать scope. Старые записи ниже исторические.

## 11 декабря — #380: CI-OPT-1 PASS и проверка двух первичных карт

Проверенный вход `b1c9b4d528ae73c1aa6f51f511d5bbc0eddcfbdd`, main `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. Не повторять поиск архивов: private source-artifacts содержит exact qualification ZIP и corpus segments; PDF SHA и визуальная проверка выполнены. [Подробная квитанция, шесть общих зависимостей, команды и STOP](../docs/family-food/school2022-v2-candidate-packet-2026-12-11.md#independent-source-recovery-and-factual-check--2026-12-11-continuation). 818 строк/376 ветвей — поисковые совпадения, не bindings. Кандидат уточнён по технологии; источник/числа/пины неизменны. Не включать production manifest до фактической проверки identity и независимого принятия. В следующем сеансе сначала сверить текущий HEAD/CI и исправить P1 формы в существующем V2 без новой схемы; затем реальные fresh/replay на неперсональной БД и продолжить весь корпус. Предыдущие записи ниже исторические.

## 11 декабря — #380: принятый контракт и V2 runtime

[Gate #382](https://github.com/Mitronomik/family-food-os/pull/382) MERGED, main c54517568f6ed668fb2face51c1d676ef40d198d. Интегрирован без переписывания истории. [Две конкретные карты](../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11.json): 54-6г и 54-11г, 150 г, 24 поля, 84 UNKNOWN; исходный digest строки риса исправлен из сохранённого source-fields.jsonl. На HEAD 2f141bae [CI](https://github.com/Mitronomik/family-food-os/actions/runs/48757751377/job/149889472374) подтвердил 22 V2 теста, 229 прежних тестов прошли, 4 setup errors выявили зависимость старого replay от позднего пакета. Исправление — отдельно закреплённый индекс identity/version/source для V2 dispatch; форматирование и новый CI обязательны. Тестовые pins не production authority. Независимая Data/Engineering/QA приёмка, все оставшиеся семейства и публикации/потребители ещё открыты; новых production записей 0, активации нет, PR остаётся Draft. Продолжать весь корпус, не сужать приёмку до двух карт.

## 11 декабря — решение владельца и продолжение #380

Пакетная квалификация всех соответствующих School2022 утверждена [в #320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521). [Gate #382](https://github.com/Mitronomik/family-food-os/pull/382) ещё требует независимого review и merge. [Результаты](../docs/family-food/retained-source-recovery-audit-2026-12-11.md): 265 карт, 471 ветвь; 84 новых карты / 85 ветвей приоритетной очереди, 6 с однозначными прежними поисковыми связями по всем строкам, не готовые bindings. Пакеты сохранены приватно. Оригинальный FNS430 PDF SHA совпал; 533 значения, 41 порция, исправлено 370 строк ингредиентов. Повторный запуск принятого #379 writer CI PASS. Новых production записей по #380 пока 0; продолжать независимую проверку других семейств и фактическую публикацию после необходимых допусков.

## 11 декабря — исходники #380

Использовать существующий private source-artifacts inventory и [проверенный пакет #380](../docs/family-food/retained-source-recovery-audit-2026-12-11.md). Не повторять скрининг. 350 точных USSR82 IDs и 214 retained MR IDs совпали по ID-set SHA256; 169 School2022 вне #379 требуют отдельной проверки права и родителя. CI replay только принятого публичного класса; новые публикации, независимое ревью и FNS PDF не закрыты.

## 10 декабря — полный сохранённый рецептурный корпус

База 0c604ef8 (#379). [Реестр и порядок приёмки](../docs/family-food/full-retained-recipe-catalogue-qualification-2026-12-10.md) содержит 1039 записей учёта, 41 панель/369 строк FNS-430 и точные ссылки на предыдущие индексы. В локальном контуре использовать уже подготовленный FNS430-curation-batch.zip с указанным SHA и архивы #378; не повторять скрининг. До публикации сверить исходники, варианты, права, существующие полномочия, выполнить независимое ревью и CI. Новых production записей нет.

## 10 декабря — продолжение после #378

На принятой базе `180648ecab94cd4e9bf026d939503bed1b9f72e4` сопоставить результаты runtime с [контрактом #377](../docs/family-food/school2022-prepared-nutrition-contract.md#оператор-и-фактическое-потребление). Проверить неизменный экспортёр PR10, его отказы, точные порции обоих участников, исторический Shopping и холодный replay 37 версий. Для продолжения квалификации использовать [результаты по двум домашним рецептам и двум салатам](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7588896064) и [каноническую инвентаризацию](../docs/family-food/corpus-v03-integration-plan.md).

## 10 декабря — после аудита активных RecipeVersion

[Построчный аудит](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7585616571) закрепляет исходные версии, наблюдаемое потребление Shopping и зависимые рецепты. Предложение по School2022 проверять на двух исходных таблицах точной готовой порции. До решения по источнику публикация удержана. [Предлагаемый контракт School2022](../docs/family-food/school2022-prepared-nutrition-contract.md)

## 10 декабря — продолжение после #375

Принятая база `4d243eca286b5b0ac24882d5186bdc426362d48f`, reviewed HEAD `89176e57070a68bc6c76b0f80c4588f7c9fa5ab2`. При возобновлении сверить live main и #320, выбрать активный каталог по действительным текущим версиям, зафиксировать состав и идентичность каждого контрольного набора. Применить [критерии пакетного аудита](../docs/family-food/data-corpus-v1.md#product-first-recipe-qualification) и воспроизвести результат на отдельной неперсональной копии. Исследованные строки School2022 остаются кандидатами, для новых полей этого источника требуется отдельное решение.

## Чтение сырья в Recipe Nutrition (#320)

Для приёмки #374 воспроизвести оба научных выпуска и сверить пять строк через штатный reader на неперсональной копии с действующими оценками B1. Контракт и оператор указывают точные пины. [Воспроизведение](../docs/family-food/recipe-raw-input-contribution-contract.md#воспроизведение-внутреннего-чтения)

# 2026-12-10 — жиры и тиамин готовых порций (#320)

Для приёмки реализации #372 проверить публикацию на неперсональной копии с принятыми v2, холодное воспроизведение обоих операторов, чтение истории и пины Shopping. [Путь воспроизведения](../docs/family-food/mr-prepared-fat-thiamin-contract.md#воспроизведение-на-неперсональном-каталоге)

# 2026-12-05 — Категории FoodOS и методы USDA (#320)

Пакет МР передаётся на независимое ревью. Точные исходные и совместимые blob R1-F/R3-D подлежат проверке вместе с артефактами A/B. [Минералы готовой порции](../docs/family-food/mr-prepared-minerals-contract.md)

Ветка codex/foodos-milled-grain-input от #367 передаётся на независимое ревью. Три новых версии читаются в Nutrition как INPUT, рост покрытия конкретных рецептов пока 0. [Доказательства и воспроизведение](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#измеренные-исходные-формы-зерна-и-муки)

По #364 готова техническая проверка от публикации превращения до чтения строки рецепта. Следующее положительное применение требует проверенного назначения сырого продукта и метода конкретной RecipeVersion. Существующий набор FoodOS оставляет 19 кандидатов без допуска. [Детали](../docs/family-food/recipe-expected-hot-yield-contract.md#реализация-внутреннего-чтения)

Пакет молочных продуктов на базе #365 принят в #367 (main `3def6f06`). На неперсональных копиях сохранились результаты 30 и 51 активных рецептурных проекций. [Результаты молочного пакета](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#измеренные-порции-молочных-продуктов-в-foundation)

Для воспроизведения сухих INPUT использовать две отдельные копии после публикации #361 с ASCII. Сверить четыре свежих профиля, 43 квитанции replay и диагностическое расхождение энергии в карте табуле. [Результаты по сухим продуктам](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#сухие-крупы-и-бобовые-как-измеренный-вход-рецепта)


База реализации 005794ec (#359). Использовать утверждённые в #358 таблицы категорий и методологии вместе с полномочиями #356. Пробная ветка узкого правила варёных овощей сохранена без публикации. [Границы и приёмка](../docs/family-food/foodos-category-methods-2026-12-05.md)

Для научного воспроизведения передать оператору дополнительный закреплённый SR-Leg_ASC.zip. Счётчики и команды описаны в отчёте; предыдущие профили проверяются через те же квитанции. Межрелизные пары имеют отдельный транзакционный gate по принятому #358. [Результаты](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

Для воспроизведения взять копию после #363. После добавления профиля FDC 748967 проверить вклад 50,3, 301,8 и 603,6 г и отдельный отказ для строки с яйцами в скорлупе. [Результаты по классу яйца](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md#измеренные-порции-съедобных-частей-яйца-в-foundation)

# 2026-12-04 — Пакетная публикация FoodOS V2 (#320)

База — `f94d30f6fb43c75d96342117c259917541fd33b9` (#356). Для воспроизведения использовать три закреплённых локальных архива, оператор пакетной публикации и уже инициализированный неперсональный каталог. В отчёте приведены команды просмотра, записи и поиска, исходы всех наблюдений, контроль истории и ограничения рецептурного расчёта. [Результат пакетной публикации](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

**Дополнение от 5 декабря 2026 года.** Для воспроизведения повторить штатный командный цикл #357 на двух копиях. Три новые квитанции относятся к FDC 2346409, 2346410 и 2346411. Результат для весовой строки опубликованной карты приведён рядом с измерениями. [Результаты и источник](../docs/family-food/foodos-batch-catalogue-results-2026-12-04.md)

# 2026-12-04 — Пакетное расширение каталога FoodOS (#320)

База 0c0019b10c7dcdb2681eea9a8d5d6bf0acecb0ca. Сверить исходы всех карточек и строки первоисточника, использовать исторические UUID, штатные REUSE_EXISTING / CREATE_REVIEWED, независимые UoW, холодный расчёт и проверку дедупликации. Продолжение по проверенному main после docs-only gate. [Контракт](../docs/family-food/foodos-batch-catalogue-contract-2026-12-04.md)

---

# 2026-12-04 — Обновления официальных выпусков USDA (#320)

База #354, `8999789a4ea8ca1a37e709078fb7af2d517f6558`. Команда из корня проекта в Python 3.12 — `python -m scripts.update_usda_releases --cache <локальный-каталог>`. Для сравнения с принятыми исходными архивами при первом запуске доступны `--baseline-foundation` и `--baseline-sr-legacy`. Исторический снимок проверяется командой с тем же каталогом и `--replay <foundation|sr_legacy> <SHA-256-снимка>` в соответствующей версии checkout. На чистом runner результат INITIAL описывает размер первого снимка. Еженедельный workflow USDA читает список и обрабатывает изменившиеся кандидаты во временном каталоге. Между запусками передаётся только публичная контрольная запись с версией, SHA-256 и извещением каждого набора. Её срок хранения в Actions — 90 дней. Если успешно сохранённая запись утрачена, нужно восстановить проверенную историю из сохранившейся копии или оформить точку возобновления с доказанным основанием через обычное инженерное ревью. Сетевой повтор из пустого каталога сам по себе такого основания не даёт. Для последующей публикации нужны принятая форма, существующий writer и отдельная проверка потребителя. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — Публикация профиля FoodOS в каталоге (#320)

База — #353, `65fefb6070bb383976d54b576833330caa8cd326`. В настроенном окружении backend запускать из корня: `PYTHONPATH=backend:. python -m scripts.publish_foodos_profile --foodos-zip <архив> --database <существующая-БД-каталога>`. Команда работает с уже инициализированным FoodIngredient и выдаёт UUID нового профиля и версии композиции. [Сверенный первичный источник](../data/curation/foodos-v7/cucumber-usda-foundation-2026-10-29.json) содержит пять наблюдений и их единицы. В [приёмке DC4](../docs/family-food/dc4-corpus-readiness-rerun-report.md) все 51 активные версии используют профиль готового блюда. Для сквозного роста покрытия нужна применимая RecipeVersion с явной привязкой к версии композиции. Форма ингредиента, права на рецепт и допуск его назначения проверяются отдельно. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — Адаптер SQLite FoodOS v7 (#320)

База реализации — #352, `9c7491b1d4f8297d335075c0dc2656bb0403c69d`. Из корня checkout запустить `python3 -m scripts.import_foodos_v7 <FoodOS_v7.zip> <закрытый-путь.jsonl>` в Python 3.12. Повтор с тем же путём проверяет байтовую идентичность. Для CI используются синтетические данные. SHA проверенного отчёта, CI и окончательный HEAD фиксируются в PR. Следующим шагом проверить публикацию допустимого нового поля и явное чтение версии через действующие сервисы. Результат staging хранить локально за пределами Git. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — FoodOS-first (#320)

База поправки `8d2b763b3d3a005d0d6d54a2f4b2ca01eda21e4c`. При продолжении проверить PR и текущий main. После принятия поправки первый runtime PR читает закреплённую SQLite без повторного получения USDA, изолирует исключения и демонстрирует точное локальное воспроизведение. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-04 — Научные источники и автоматическая интеграция (#320)

Проверены байты двух официальных CSV-архивов, 54 записи манифеста и исходные строки. Для десяти отрицательных значений углеводов в Foundation v7 хранит NULL. Первым после принятия контракта идёт импорт в staging с изоляцией исключений. [Контракт](../docs/family-food/scientific-data-authority-2026-12-04.md)

---

# 2026-12-03 — Предложение Original Recipe Pilot (#320)

[Предложение о контрольном приготовлении](../docs/family-food/original-recipe-pilot-2026-12-03.md) содержит три кандидатных компонента, листы взвешивания и раздачи, вопросы прав и ограниченное предложение о полномочиях. При продолжении проверить решение о проведении и условия работы с первичными записями. Досрочный локальный Pantry завершён в #345.

---

# 2026-12-03 — Продолжение Menu-first после локального среза «Дома» (#320)

Проверка экрана на main завершена в [#345](https://github.com/Mitronomik/family-food-os/pull/345). В [задании специалисту](../docs/family-food/menu-first-expert-brief-2026-12-03.md) доступны альтернативный семейный обед USDA и вопросы Rulebook. Для салата №3858 сверены подготовка яблока и порея и пределы сопоставления двух соков. Чтобы возобновить положительный сценарий, проверить новые материалы по выдаче взрослым в граммах, полному составу, формам, правам и области применения. Технические расчёты UUID и Shopping выполняет команда. Для D3 отдельно требуются проверяемые исполнимые действия на двух MealEvents.

---

# 2026-12-03 — Локальный просмотр партий «Дома» (#320)

Экран открывается из редактора «Не используем» для той же синтетической семьи. Контрольные действия для приёмки описаны в [контракте](../docs/family-food/early-pantry-read-contract-2026-12-03.md). Для продолжения Menu-first подготовлены [вопросы специалисту](../docs/family-food/menu-first-expert-brief-2026-12-03.md), карты SPKC и версия шведского салата. Домашняя применимость, выход и область прав проверяются отдельно. Контакт со специалистом требует разрешённого канала.

Параллельная ветка опубликовала [Rulebook v0.1](../docs/research/nutrition-culinary-rulebook-v0.1/README.md) в #344 со статусом DRAFT / RESEARCH_ONLY. Дальнейшая проверка порея, очищенного яблока, соков и семейного меню USDA зафиксирована в [#320](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7372673468). Эти материалы доступны для предметной проверки.

Контракт CMP-02 принят в [#349](https://github.com/Mitronomik/family-food-os/pull/349). Внутренний путь использует действующую редакцию источника и receipt 0047. Для применения к реальному меню нужны решение о классе, соответствующие версии рецептов и подтверждения по фактическим получателям. [Пакет специалистам](../docs/family-food/menu-first-expert-brief-2026-12-03.md).

Локальные проверки с AI_ENABLED=false прошли. В production-сборке Chromium выполнил 28 сценариев, включая шесть для Pantry. Проверены 4/1/0 лотов, переход A → B → A, ошибки, повтор, черновик, шесть ширин и сравнение строк запасов и движений. Также прошли typecheck, lint, 14 модульных тестов интерфейса и 112 затронутых тестов backend. Итоговые CI и проверка main фиксируются в PR.

---

# 2026-12-03 — Ранний срез экрана «Дома» (#320)

Владелец утвердил второй внутренний срез ADR 0033. На существующей странице frontend-next показать фактические партии, включая оценки и календарные даты. До реализации должен быть принят контракт. Состояния ошибок и повторов, защита черновиков, реальные запросы и неизменность записей входят в браузерную приёмку. [Контракт](../docs/family-food/early-pantry-read-contract-2026-12-03.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7370450169)

### Параллельное исследование правил питания · 03.12.2026

Пакет [Rulebook v0.1](../docs/research/nutrition-culinary-rulebook-v0.1/README.md) подготовлен к исследовательской публикации по прямому разрешению владельца. Основание редакции — main после #343. Предметные заключения, публикация новых данных и активация в Planner проходят отдельные процедуры. Для передачи материалов использовать четыре документа в каталоге исследования.

---

# 2026-12-03 — Покупки по первичному плану (#320)

Ветка `codex/initial-week-shopping-current` продолжает #340 по принятому #337. Внутреннему Shopping нужны действующие права и источники для генерации и архивные материалы для просмотра сохранённого списка. Обычные V1 и преемники #326 сохраняют свои пути. Для продуктовой приёмки взрослого обеда по-прежнему требуются предметные данные. Проверен дополнительный домашний обед FSS. Количества на тарелке известны, редакции карт и выход кастрюли расходятся. [Данные FSS](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7352179186) · [Предметные пробелы по картам SPKC](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7348242069)

---

# 2026-12-02 — Первичная диагностическая генерация (#320)

После #338 и #339 хранение и исторический контроль оснований доступны на main. Ветка `codex/initial-composite-week` реализует выбор обычных и составных обедов на новой неделе, проверку прав и источников под защитой от отзыва и атомарную запись MealPlan с основанием. Технический источник в тестах выдаёт свои версии до формирования недели. Семейный продуктовый источник требует отдельных проверяемых допусков. Положительный взрослый обед и этап E открыты. [Исследование домашнего обеда](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7349236890) · [Институциональные рецептурные карты](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7344724697)

---

# 2026-12-02 — Чтение исторического основания (#320)

База ce13f8ef044d197b280d513899bb664770d2e578, ветка codex/initial-admission-replay. Первый читатель связывает сохранённое основание с графом и разрешённым историческим источником. Уровень приёмки требует проверок целостности, повторного открытия, всей регрессии backend и launcher. Квалификация взрослого обеда остаётся открытой. [Контракт #337](../docs/family-food/menu-first-admission-receipt-migration-2026-12-02.md) · [Сверка меню](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7344724697).

---

# 2026-12-02 — Хранение основания допуска (#320)

База c2d319115c24ecaab648951eb5603442e3695dc7, ветка codex/0047-admission-storage. Перед слиянием проверить миграцию с 0046, неизменяемость таблицы, сохранность истории, backup/restore, обе полные регрессии. Реальный взрослый обед и текущая предметная применимость остаются отдельным этапом. [Контракт #337](../docs/family-food/menu-first-admission-receipt-migration-2026-12-02.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7343640171).

---

# 2026-12-02 — Проект миграции основания допуска (#320)

База ef9e326dbcd7750c5f72776e0b2494a2268beb10, ветка codex/fresh-admission-receipt-contract. Только docs-only gate для одной неизменяемой записи MealPlan. Отдельно остаются реализация после авторизации и [предметные вопросы для обеда](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7340452484). [Контракт миграции](../docs/family-food/menu-first-admission-receipt-migration-2026-12-02.md) · [Решение владельца](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7341180819).

---

# 2026-12-02 — Первичная запись составной недели (#320)

База 40939db6a8578e4dd0e7f855c2756e9627cbb41b, ветка codex/menu-first-fresh-boundary. Первичный составной план требует отличимой и атомарной привязки запроса и редакции допуска. Для обычного преемника сохраняется прежний путь. [Вопросы квалификации и российские кандидаты](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7340452484). [Контракт](../docs/family-food/menu-first-fresh-boundary-2026-12-02.md).

---

# 2026-12-02 — Пакет одного взрослого обеда (#320)

База ce50d9728a9e48575a7b9a4b59b385cf7badbe78, ветка codex/menu-first-lunch-pack. Пакет связывает меню, одну порцию и нутриентные строки с пробелами по каждому компоненту. Подготовить отдельный контракт первичной записи и консолидировать недостающие решения. [Пакет](../docs/family-food/menu-first-adult-lunch-pack-2026-12-02.md).

---

# 2026-12-02 — Menu-first Data Recovery (#320)

База `1db98ac67b23cb4dd6f4738fd1ff0bc8c7f138c7`, ветка `codex/menu-first-qualification-contract`. После приёмки проверить один ограниченный пакет источников и отдельную границу свежей записи. Не повторять #333 без новых данных. [Контракт](../docs/family-food/menu-first-qualification-contract-2026-12-02.md).

---

# 2026-12-02 — Отдельная диагностическая неделя (#320)

База `5d3c6fd4ab722fe3dce2200de9a49c51495a72eb`. Ветка `codex/composite-week-diagnostic`. Интервал 9–15 ноября отделён от принятой недели 2–8 ноября. Два прогона дали 7 MISSING_EVIDENCE и 14 UNSUPPORTED_ROLE. Для следующей попытки сначала проверить новые предметные сведения о составе, роли, порциях и сочетании применительно к назначению. Техническая фикстура Gate 2 и допуск D3 учитываются отдельно. [Отчёт недели](../docs/family-food/composite-week-diagnostic-2026-12-02.md).

---

# 2026-12-02 — Нутриентное покрытие двух компонентов (#320)

База `7914f0d46085bfe9d04ccadda95650620dad867d`, ветка `codex/composite-nutrition-coverage`. Сопоставить строки источников, точные UUID и действующие права публикации. Предметное заключение для новых значений и для взрослой порции отсутствует в проверенных спецификациях. [Отчёт этапа D](../docs/family-food/composite-nutrition-coverage-2026-12-02.md).

---

# 2026-12-02 — Joint member portions (#320)

Base `db28b3a049fa138903d3f33acdff601b7c112ef0`, branch `codex/composite-joint-portions`. Compare joint finite portion selection against a small exhaustive control. Re-read the canonical Nutrition vectors for the exact candidates. Production qualification for the 3 November lunch still requires a reviewed scope for its adult recipient, recipe versions, edible portions, combined dish and batch scale.

---

# 2026-12-02 — Composite lunch selection (#320)

[Contract #329](https://github.com/Mitronomik/family-food-os/pull/329) is accepted on base for this slice `9e3033cc20ad116ef0062ab2dc6b5ad84e9a94b5`. Verify the finite lunch selection controls and the real catalogue against a current Household revision and its actual event recipients. Physical and course applicability remain unverified for the real candidates.

---

# 2026-12-02 — Composite Meal Planning (#320)

Base `03b8a3c956380e82f996f86d56d68a9518401982`, branch `codex/composite-meal-planning-contract`. Check exact reviews, PR/CI and main. Follow the [amendment](../docs/family-food/composite-meal-planning-contract-2026-12-02.md) after merge. Keep frozen A/B, #328, D3 and public release gates intact.

---

# 2026-12-02 — Weekly quality baseline (#320)

The [weekly quality baseline](../docs/family-food/weekly-quality-baseline-2026-12-02.md) uses the frozen PR10-FF inputs, two real-service output traces and version-specific Nutrition readback. Verify the weekly-quality-baseline CI artifact, independent reviews and merge. Full nutrient and physical portion evidence remain open. The next decision is the bounded one-dish repair or technical fixture route in #320.

---

# 2026-12-02 — Real-source Shopping V2 integration (#320)

Branch `codex/shopping-v2-real-integration` starts from `c813e96f599f700f5c6fd8b11f4f27b35a0c20ed`. Verify the real Shopping receipt in the core recovery workflow and the tests for stale revisions, V1 history and rollback. Use the independent reviews, live CI and merge state to determine acceptance.

---

# 2026-12-01 — Composition Admission implementation (#320)

Branch `codex/composition-admission-implementation` integrates #324 and #325. Verify the #322 soup/goulash regression, the card 303 variant III per-member fixture, typed negative controls, and SQLite concurrency and rollback. Verify exact HEAD, CI, independent reviews and merge before beginning Shopping V2.

---

# 2026-12-01 — Composition Admission source addendum (#320)

Branch `codex/composition-source-addendum` starts at verified #324 merge `b8412d560a132dd14b0e327431888939613eb724`. Verify the live PR, CI, independent reviews and main before using the single-source rule. Continue runtime on its separate branch, then prove internal Shopping V2 in a separate step. Preserve the historical #322 evidence.

---

# 2026-12-01 — Composition Admission Contract ([#320](https://github.com/Mitronomik/family-food-os/issues/320))

[Contract](../docs/family-food/composition-admission-contract-2026-12-01.md) on `codex/composition-admission-contract`, accepted #323 merge `ca6c6e040db45be561b6adb507272595672c820b`. Verify the live PR, CI and exact-head reviews to determine its delivery state. After verified contract merge, implement and test the guarded diagnostic DRAFT, including real insert/readback with empty stored preferences and a discriminating saved-beef negative. Follow the documented STOP if a required case needs new authority. Shopping V2 integration follows separately. Preserve #322 as historical evidence, the synthetic household boundary and the closed Evidence Registry scope.

---

# 2026-12-01 — Delegated Engineering Autonomy ([#320](https://github.com/Mitronomik/family-food-os/issues/320))

Accepted base is #322 merge `7b0ab82197e36712393b0bca25bf4cb93171999b`. Branch `codex/delegated-engineering-autonomy` proposes the [merge procedure](../docs/family-food/agent-git-pr-workflow.md#delegated-engineering-autonomy). Check live PR state, exact HEAD, CI and independent review receipts before acting. This policy cannot authorize its own merge. Obtain the owner's explicit post-review authorization and verify main. Only then open the docs-only Composition Admission Contract under [#320](https://github.com/Mitronomik/family-food-os/issues/320).

---

# 2026-12-01 — Core Integration Recovery phase 1 (Issue #320)

Accepted main `fbf5c4d1352da8566f70a0273de060e7aeb41fea` (#321 merged). Owner requested next bounded diagnostic. [PR #322](https://github.com/Mitronomik/family-food-os/pull/322) adds developer-only disposable assessment, tests, CI and [report](../docs/family-food/core-integration-recovery-phase1.md); no production/runtime changes. [Actual focused execution](https://github.com/Mitronomik/family-food-os/actions/runs/46629634757/job/142580444680) on `300f668b0af1b95826393537f327bac28e5855b3`: 2 PASS, JSON artifact uploaded; Ruff I001 import formatting only failed, corrected, new exact-head CI pending. Actual 7/14 real Planner week; persisted beef exclusion applied to A in replan; legacy composition blocked by unreviewed allergens (14 rows / 12 foods). Separate synthetic control exposes missing authoritative persisted exclusion read (empty caller map reaches guarded insert boundary, explicit code rejects, no write). No real Shopping V2 run. Both source recipes have prepared energy only (1/54 nutrients); no reviewed course/physical/full Nutrition readiness. All assessment DB bytes and dump unchanged. Evidence Registry #317 closed; NO_GO_TO_CORRECTION_PUBLICATION and all release gates unchanged.

Stop at diagnostic review. Proposed next step is ONE bounded docs-only cross-context admission contract after owner acceptance: authoritative UUID sets plus commit-time guard and exact ingredient resolution, no blanket allergen flags, preserve independent four-axis evidence and V1 public isolation. No runtime, public composed admission, weekly quality baseline or further milestone authorized by this report.

---

# 2026-12-01 — Evidence Registry technical acceptance / next Core Integration Recovery (Issues #317 / #320)

Accepted main: `8ce40610e20023d0fec53aa7f1e98af5e6ab8e4d` ([#319 merged](https://github.com/Mitronomik/family-food-os/pull/319)), reviewed HEAD `4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8`, [31/31 workflows](https://github.com/Mitronomik/family-food-os/commit/4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8/checks), [307 tests / Ruff / AI_ENABLED=false](https://github.com/Mitronomik/family-food-os/actions/runs/46453657465/job/141970640893) PASS. [Simplified pilot approval](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7286155502); [actual local pilot TECHNICAL ACCEPTED](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7307055500) per operator report, Issue #317 closed. 7/7 original files verified/unchanged, FRESH, EXACT_REPLAY zero-write byte-identical DB, read-only COMMITTED and file_verification=VERIFIED, full graph/seals/IDs/times, SQLite Online Backup API and separate local restore with all 7 files and original binding/graph verified. Same disk/account self-check only; no independent private-byte/source verification, no physical-device-loss protection. Independent verification and optional source retrieval NOT_PERFORMED; qualified decisions NOT_PROVIDED; NO_GO_TO_CORRECTION_PUBLICATION. No source DB, production code or catalogue changes reported.

[Core Recovery #320](https://github.com/Mitronomik/family-food-os/issues/320) is next. After reviewed merge of [roadmap PR #321](https://github.com/Mitronomik/family-food-os/pull/321), perform only the bounded read-only source-backed composed-meal / persisted exclusions / Shopping V2 diagnostic in [addendum §3](../docs/family-food/master-roadmap-addendum-2026-11-30-core-recovery.md#3-core-integration-recovery--bounded-after-pilot-acceptance). Use disposable seeded DB, inspect actual current admission predicates, record exact blockers, no blind allergen flag changes, no runtime/persistence/authority/public API changes. Preserve independent four-axis evidence, legacy V1 and historical fixtures. Weekly quality baseline follows separately; then PR10 → PR10-PDF → Gate2. No further Registry automation unless specifically justified and approved.

---

# 2026-11-30 — Evidence Registry pilot and product-first core recovery (Issues #317 / #320)

Accepted main: `8ce40610e20023d0fec53aa7f1e98af5e6ab8e4d` ([#319 merged](https://github.com/Mitronomik/family-food-os/pull/319)), reviewed HEAD `4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8`, identical tree; [31/31 CI](https://github.com/Mitronomik/family-food-os/commit/4a62fe9b757e8ff337aa3f889cb63c4f8874dcd8/checks), [307 tests / Ruff / AI_ENABLED=false](https://github.com/Mitronomik/family-food-os/actions/runs/46453657465/job/141970640893) PASS. Implementation accepted; actual private registration NOT EXECUTED. Owner approved revised route [#320](https://github.com/Mitronomik/family-food-os/issues/320); [roadmap addendum](../docs/family-food/master-roadmap-addendum-2026-11-30-core-recovery.md) documents narrow ordering, pending reviewed docs merge. [Private pilot authorization / task](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7284897224) follows accepted [operator guide](../docs/family-food/pr10-evidence-registry-v1-operation.md).

Only next operational task: actual Candidate A 0045 receipt/proposal/Diff registration in separate 0046 target-scope workspace after approved private storage/access/retention/backup runbook. FRESH/EXACT_REPLAY, read-only reconcile and trace; no original input/app DB mutation, private bytes remain local. Missing prerequisites => BLOCKED. No invented subject decisions, NO_GO_TO_CORRECTION_PUBLICATION. After pilot acceptance, bounded core integration assessment and weekly quality baseline per addendum; then remaining PR10 → PR10-PDF → Gate2. No parallel runtime or release authorization. Future registry automation deferred unless separately justified.

---

# 2026-11-30 — PR10-DATA-EVIDENCE-1 (Issue #317)

Реализация [Issue #317](https://github.com/Mitronomik/family-food-os/issues/317) на `feat/pr10-evidence-registry-v1` начата с базы `da06ad62eb9d5e6c55eeaf92ca6bfb942d5f38a8`. Проверяйте точный HEAD [PR #319](https://github.com/Mitronomik/family-food-os/pull/319) и его CI перед независимым ревью и приёмкой владельцем. Синтетическую генерацию квитанции ведите на закреплённой 0045 в отдельной копии через историческую фикстуру. Реестр запускайте на отдельной текущей 0046. [Инструкция оператора](../docs/family-food/pr10-evidence-registry-v1-operation.md).

Фактические частные файлы Candidate A не использовались. Расположение, владелец хранения и политика резервного копирования реальных материалов остаются решениями для отдельного частного запуска после приёмки. Предметные согласования — `NOT_PROVIDED`, публикация — `NO_GO_TO_CORRECTION_PUBLICATION`. Порядок PR10 → PR10-PDF → Gate 2 сохраняется.

P2 review correction: CLI reconcile now reconstructs declaration/withdrawal intent from the original private manifest and operation key via the same read-only reference resolution and graph builders as write commands. No lost response/attempt file required; existing transaction service and migration unchanged. Added regressions for both commands, committed/not committed lost acknowledgement, read-only recovery, intent conflict and byte/row preservation. Exact-head tests and CI pending; no actual private pilot or publication authorization.

---

# 2026-11-30 — Evidence Registry v1 contract (Issue #317)

Accepted main: `f7c60c4cbdb582136602759978f1395da3d2718f` (#316 merged). [Real target Diff technical acceptance](https://github.com/Mitronomik/family-food-os/issues/315#issuecomment-7278462225) is operator-reported: two exit-0 identical CHANGES_DETECTED outputs; private bytes and target identity not independently inspected. [Owner agreed bounded scope](https://github.com/Mitronomik/family-food-os/issues/317#issuecomment-7278663757). Current authorized operation: docs-only [Evidence Registry v1 Implementation Contract Gate](../docs/family-food/pr10-evidence-registry-v1-contract.md), proposed five-table additive registry, private isolated workspace, unverified declaration history, strict scoped identities and registration replay. Independent review, exact-head Docs CI and owner merge required; no runtime until separately authorized. Actual private pilot separate. NO_GO_TO_CORRECTION_PUBLICATION, subject approvals NOT_PROVIDED; no D3, Prep, publication, historical replay or release gate change. PR10 → PR10-PDF → Gate 2.

Review corrections P1/P2 (owner requested): contract now pins historical 0045 fixture generation to #316 merge in isolated checkout/process, separates it from current registry migration, reserves three insert-only app_settings identity keys for explicit new private workspace setup, distinguishes immutable observation times from transient retry checks using intent/manifest seals, and requires exact scoped registration/record identity + digest for references and nullable optional-source gap metadata. Predicted migration incompatibility is not yet executed. These are docs-only changes; fresh exact-head Docs CI and independent review required; no runtime or migration authorized by this PR.

---

# 2026-11-30 — Recipe Diff Candidate A pilot (Issue #315)

Accepted base: `main@8c22d7300eac9436f62dce400e207caad7785ad6` (PR #314 merged, 23/23 CI). Owner authorized [Issue #315](https://github.com/Mitronomik/family-food-os/issues/315). Branch `feat/pr10-recipe-diff-pilot`: offline Candidate A receipt V2 + review-only proposal V1 comparison, private JSON/Markdown/checksum artifacts, pure byte-exact step diff, strict pinned source/Decimal/lineage/authority validation and synthetic regression tests. Owner considers the two Step 4 formulations technologically equivalent; the tool reports text change only and does not infer equivalence or disagreement. See [operator instructions](../docs/family-food/pr10-candidate-a-recipe-diff-operation.md). Exact-head verification and independent review pending; no merge. Target receipt remains CAPTURED_VERIFIED per operator, private; no real target comparison performed. No publication, no successor authority, no migration, no Planner/Prep/other release gate change. Recipe Diff is the only authorized slice. PR10 → PR10-PDF → Gate 2 remains.

PR #316 review correction P2: human-readable review.md explicitly distinguishes disposable synthetic and operator-declared target snapshot context (without independently authenticating provenance); blocked reports do not claim a context. Regression checks both statuses and contexts, unchanged comparison seal and Markdown artifact digest. Prior HEAD `625f9493d8452236c515b1dea0836ff38810db90`: 24/24 workflows, 235 focused tests PASS. New exact-head CI and independent review required. No runtime comparison, publication or authority change.

---

# 2026-11-30 — Handoff после приёмки экспортёра Candidate A

[PR #312](https://github.com/Mitronomik/family-food-os/pull/312) смержен в `dcad57d4b57e1872121261a3792eb63c2f284207`; [Issue #313](https://github.com/Mitronomik/family-food-os/issues/313) закрыт (completed). [Техническая AI-приёмка](https://github.com/Mitronomik/family-food-os/issues/313#issuecomment-7271880619) подтверждает 24/24 workflows и 194 теста R2-C на `644864658375f514fdceca7b672565e37558d6a1`; дерево merge совпадает с проверенным HEAD. Не представлять эту приёмку как независимое человеческое ревью.

Свидетельство целевой базы — `CAPTURED_VERIFIED` по [отчёту оператора](https://github.com/Mitronomik/family-food-os/issues/313#issuecomment-7271479479); полный комплект остаётся в приватном контуре. Использовать [операторскую инструкцию](../docs/family-food/pr10-candidate-a-receipt-operation.md) при повторной сверке. Приватные файлы и их хеши независимо в GitHub не проверялись.

После независимого review и принятия docs-only [PR #314](https://github.com/Mitronomik/family-food-os/pull/314) согласовать с владельцем отдельную постановку Recipe Diff, без автоматического начала реализации. Квалифицированная проверка всего процесса, применимость выхода и пищевой ценности к преемнику, согласие владельца на смену текущей версии — `NOT_PROVIDED`. Исторический zero-write replay, D3, Prep, safe-batch/portion и release gates сохраняются. `NO_GO_TO_CORRECTION_PUBLICATION`; PR10 → PR10-PDF → Gate 2.

---

# 2026-11-27 — Защита неидентифицированных исключений в PR #311

В [PR #311](https://github.com/Mitronomik/family-food-os/pull/311) исправлено
оставшееся замечание P2 на `74c8e4e5`. Редактор различает ошибку загрузки
сведений и отсутствие русского названия, предлагает повторную загрузку
и разрешает удаление только после идентификации. Сохранённые ID входят
в оба набора CAS при сохранении остальных изменений.

Браузерные регрессии выявили доступное удаление на исходном HEAD и прошли
с исправлением. Локально прошли typecheck, lint, production build, 6 тестов
Node.js и 22 Playwright-теста. Перед приёмкой проверяется CI нового HEAD.

---

# 2026-11-27 — Повторная приёмка Consumer PWA в PR #311

В [PR #311](https://github.com/Mitronomik/family-food-os/pull/311) исправлены три
замечания к ревизии `f65b480e`. При неопределённом сохранении редактор
блокирует правки до согласования с прочитанным списком. При 422 он читает
актуальный статус участника и сохраняет черновики в памяти. Команды Next.js
отключают телеметрию при запуске.

Локально прошли `npm ci`, оба npm-аудита (0 уязвимостей), typecheck, lint,
production build, 5 тестов Node.js, 21 тест Playwright и 50 backend-регрессий.
Два новых сценария на реальном FastAPI сначала выявили дефекты на
`f65b480e`, затем прошли с исправлениями.

Перед приёмкой владельцем нужны зелёный CI на HEAD и повторное независимое
ревью этого коммита. После приёмки продолжается PR10 → PR10-PDF → Gate 2.

---

# 2026-11-27 — Передача PR #311 по ADR 0033

[PR #311](https://github.com/Mitronomik/family-food-os/pull/311), ветка
`feat/consumer-pwa-member-exclusions`, baseline
`09df02510070439366f2c73483aa1d7ae55ec8aa`. На исходном HEAD `fdf5d794`
[проверка Consumer PWA](https://github.com/Mitronomik/family-food-os/actions/runs/45981699376)
остановилась на аудите npm. На исправленном дереве успешно выполнены
`npm ci`, оба аудита (0 уязвимостей), проверка типов, lint, production build,
4 unit-теста, 19 Playwright-тестов и 50 backend-регрессий с `AI_ENABLED=false`.
Настоящий FastAPI использовал отдельную мигрированную синтетическую SQLite.

В CI проверьте HEAD PR, результаты обоих заданий Consumer PWA и наличие
артефактов `consumer-pwa-browser-evidence` и `consumer-pwa-backend-report`.
Сравнение наборов не обнаруживает ABA. Для многопользовательского
развёртывания нужна отдельная авторизация. Следующий этап после независимого
ревью и приёмки владельцем — PR10 → PR10-PDF → Gate 2.

---

# 2026-11-26 — Owner-approved early consumer UI exception

Accepted base: `main@e7cd319d238a4a759ed6a594623079123f255fbf` (PR #309 merged). Owner approved Option B: one internal target PWA shell and adaptive member food exclusions editor before Gate 2, followed by strict return to backend roadmap. See [ADR 0033](../docs/decisions/0033-early-consumer-exclusions-ui-development.md). Current operation is governance documentation only; independent review and owner merge required before runtime. No gate pass, no release, no backend change. After governance acceptance, implement only the approved slice in `frontend-next/`; after its acceptance resume PR10/PR10-PDF/Gate2. No autonomous merge.

---

# 2026-11-26 — Retain inactive member exclusions during edits

Accepted base: main@ec1edce5a1f0baa1c86e184dda89b307cdc83802 (PR #308 merged). Owner authorized the deferred P2 correction before selector UI. Branch `fix/retain-inactive-member-food-exclusions` validates only newly added IDs after the existing scoped CAS check, permitting retained inactive selections without allowing new/re-added inactive IDs. Same migration 0045, UoW, full-set replacement, API and Planner. Regression covers retained inactive editing, replay, stale/unknown/other-member rejection, removal/re-addition, rollback with retained inactive ID. Exact-head focused/broad backend and launcher verification and independent review pending. No autonomous merge. ABA and shared deployment authorization remain open; UI follows only after acceptance.

---

# 2026-11-26 — PR #308 second CI correction

PR #308 second CI correction: 5e0de59 passed focused 49+23 tests, import lint and Shopping API workflow; remaining Ruff diff consists of two assert formatting changes. Partial nutrition broad shard 0: 918 passed, one obsolete catalogue architecture guard rejected existence of the newly authorized read-only API module. Replace file-absence proxy with exact mounted GET-only route allowlist and service read-call/adapter-import guards, retaining prohibition of catalogue mutation. No runtime behavior change, no test deletion, no CI bypass. Exact-head rerun required.

---

# 2026-11-26 — PR #308 CI formatting correction

PR #308 CI correction: on 3c942bdfdda50a5d6a30539cbf64a4271b9f75e2, Household exclusions workflow passed 49 focused and 23 migration/source tests before Ruff I001; Shopping API workflow passed 12 + 42 + 81 tests before Ruff format main.py. Correct import order and formatting only, no changed business behavior or weakened tests. Exact-head rerun required.

---

# 2026-11-26 — PR #308 P2 review correction

PR #308 P2 correction: GET/PUT map typed non-conflict HouseholdPersistenceError to a safe Russian 503 (no-store), with reread-before-retry guidance; conflicts remain 409. Tests inject a DBAPI commit failure in the real write UoW and assert rollback/readback, plus typed read failure. Unexpected exceptions are not caught as CAS conflicts. Retaining inactive IDs while adding active IDs remains a proposed separately authorized persistence follow-up (validate selected minus existing); do not change #307 semantics in this API PR. Exact-head verification pending.

---

# 2026-11-26 — Member Food Exclusions API after #307

Accepted base: `main@634d193a161b2b678102b7075eb58bba1223b813` ([#307](https://github.com/Mitronomik/family-food-os/pull/307) merged). Owner authorized the thin API slice. Branch `feat/member-food-exclusions-api` adds scoped GET/PUT member exclusions and read-only canonical food search/detail, explicit expected-set CAS, bounded UUIDv4 arrays and safe Russian errors. Existing migration 0045, Household service, repository and Planner unchanged. API integration tests cover real persisted selection and next-week RecipeVersion checks, previous-plan preservation, validation, cross-Household scope and rollback. CI and independent review pending; not release-ready. Local no-auth only; shared deployment authorization and ABA limitation remain. No UI, new schema or composed-meal release.

---

# 2026-11-23 — whole-catalogue allergen readiness, first executable PR underway

Latest explicit owner choice: address FoodIngredient allergen-readiness for **all current and future catalogue inputs** instead of repairing the 12 identified in PR #299 individually. Base `main@4b634febcbda5f8364ed25a0f3ee1132871854d2`; #299 remains review-ready but unmerged. Current branch `feat/catalogue-wide-allergen-readiness-inventory` creates `scripts/audit_food_allergen_readiness.py`: fresh owned DC4-A3-seeded SQLite by default, or read-only existing SQLite, all FoodIngredient identities including inactive, all RecipeVersion dependencies (active/old), exact unknowns and review status/provenance gaps, deterministic queue and semantic receipt. Review proposal validation is only structural `NOT_AUTHORIZED_REVIEW_ONLY`; an untrusted review string/URL/SHA cannot publish authority. Dedicated CI runs on food-data seed/curation changes. Tests check real soup/goulash blocker subset, unknown/positive/empty semantics, source identity mismatches, missing source evidence, duplicates, no new SQLite from missing path and fresh-process repeatability.

**Important source-architecture discovery:** current `FoodIngredient` stores `allergens_reviewed` and code set, but no immutable reviewer/evidence/version/anti-rollback trail; `reconcile_identity_seed` is fail-on-conflict, not an approved update/publisher. Do NOT implement a direct SQL UPDATE or add a migration quietly. Root AGENTS demands a **separately merged docs-only Implementation Contract Gate** before versioned attestation publication/revocation and any cross-context availability change. Deliver this read-only first PR with CI and independent review, then bounded publication contract and implementation followed by genuine reviewed whole-catalogue batches. No fake review flags, source/physical/nutrition claims or public family activation.

---

# 2026-11-19 — PR #298 reviewer P2: card/menu kcal mismatch, local-CI scope

Existing PR #298 branch `data/school2022-goulash-primary-source-crosscheck` has two focused review corrections. The School2022 source PDF searchable text separately supports `54-2м` **recipe card `185.6` kcal** and **typical-menu row `185.7` kcal** for the same 80 g dish. Preserve frozen R1-G `185.6` source-card energy; publish no replacement nutrient and infer no error cause. Research witness and CLI report `SOURCE_INTERNAL_DISCREPANCY` / delta `0.1` / `NOT_DETERMINED` explanation, with explicit no publication. CLI/CI now emit machine-readable negative external PDF provenance: local pinned manifest + witness only; full PDF bytes not downloaded/rehashed and visual screenshot not verified. Source authority and qualified review are **not** proven by successful CI. Adversarial tests protect this. Run exact-head focused CI and independently review, do not autonomously merge or expand into a fresh external-PDF research PR now. Consumer role/portion/safety/Nutrition remain NO_GO.

---

# 2026-11-19 — merged #297 → real School2022 54-2м source crosscheck branch

Accepted `main@73b1628bf2c8cc824cd991e366016f0a38301d7d` after [#297 merged](https://github.com/Mitronomik/family-food-os/pull/297). Current narrow branch `data/school2022-goulash-primary-source-crosscheck` verifies existing `data/curation/r1g-catalogue-capacity-expansion/prepared-publication-specs.json` (expected Git blob `394b35d3...`) against *actual original* School2022 PDF text card 54-2м (beef goulash, institutional 7–11 year context, printed p115, output beef 46.6 g + sauce 33.4 g = 80 g, seven source net inputs, energy 185.6 kcal). Source is `https://cas.niig.su/images/documents/science/Sbornik_receptur_blud_i_tipovyh_menyu_dlya_organizacii_pitaniya_obuchayushchihsya.pdf` (original niig.su locator is in manifest). Web PDF text was inspectable but web screenshot returned a cache miss; no fresh original PDF binary hash/independent qualified source signoff. Record those exact limitations; **do not** label transcript as independently byte-verified. Produces research-only witnessed JSON + executable read-only crosschecker, unit/CI regression and artifact. No schema, publication, recipe/Planner/Shopping/Prep runtime, public API or consumer activation. Role SECOND, individual physical serving, scale yield, freezer safety and full nutrients remain NO_GO. Check exact-head CI, independent review and owner merge separately; next move from real evidence to specific missing approved role/portion data, not another checklist.

---

# 2026-11-19 — PR #297 three P2 review findings addressed in same branch

On `feat/composed-week-source-evidence-inventory-v1` (base merged #296), review asked for (1) explicit weekly obligations beyond composition-only evidence rows, (2) machine-readable Nutrition V2 `UNAVAILABLE` cause and authority conflicts, (3) independently sourced recipe comparison. **Implemented (1)-(2) in existing PR #297**, with full sorted non-composed MealEvent rows and `NOT_IN_SCOPE` detailed assessment, whole-week/by-kind counts, specific binding/authority reason codes and protection against Prepared+Composition conflicts even if Nutrition calculation succeeds. Focused tests include heterogeneous 21-event source and LEFTOVER, stable diagnostics and no exception-text scraping; AI disabled. Await exact-head focused/Ruff/broad CI and independent review; PR remains Draft, no autonomous merge.

**(3) is explicitly deferred as recommended:** existing RecipeVersion metadata is source evidence only; `independent_source_review=NOT_PERFORMED`. Do not fabricate a real-source comparison in this PR. Next after accepted merge is one concrete bounded source/rights, recipe-role and finished-edible/output applicability review, using pinned identities and real external evidence, with explicit gaps and NO_GO until independently proven. No new intermediate docs-only gate or consumer activation.

---

# 2026-11-19 — #296 merged, actual four-axis source audit implementation underway

Accepted `main@6885c0ee90c97be6f24fe771c2d0a7962525d256`, [PR #296 merged](https://github.com/Mitronomik/family-food-os/pull/296). The next approved task is **read-only source/rights, role/structure, physical, Nutrition/downstream evidence inventory** from merged #295 — no serial docs-only gate. Branch `feat/composed-week-source-evidence-inventory-v1` adds developer CLI `scripts/composed_week_evidence.py` plus focused tests and Shopping-gate CI. Reuses one Household-scoped Shopping read scope, canonical `build_preview` V2 source replay, and separately reads existing RecipeNutrition V2 bindings; no DB writes, migration, public API, Nutrition policy or publication. Report source metadata as **recorded, not independently reviewed**; structural rule PASS never grants role suitability; raw `source_output_g` never becomes edible portion; nutrition missing facts remain UNKNOWN; final decision always `NO_GO_TO_CONSUMER_COMPOSED_MEALS`. Existing synthetic 0044 fixtures only prove tooling, **not a real approved week**. Run exact-head focused + broad CI, fix Ruff/test defects, independent review and owner merge separately. Next concrete source/portion research should target exact missing recipe/component authority listed in the inventory.

---

# 2026-11-19 — owner selects OPTION A for PR #296; safety P2 fixed

Owner explicitly approved **Option A** in the project conversation after the P2-2 review: [PR #296](https://github.com/Mitronomik/family-food-os/pull/296) may be delivered as **internal/offline, synthetic diagnostic composed-week HTML preview before** the read-only four-axis inventory from merged [#295](https://github.com/Mitronomik/family-food-os/pull/295). This resolves the **sequencing choice only**; it does **not** authorize consumer or real-family activation, changing any source/role/physical/Nutrition safety authority, waiving the inventory, nor merging #296 without independent review and separate post-review owner approval.

P2-1 has been corrected in the same branch: reject `--out` aliasing the SQLite source via `Path.resolve()/samefile()` (direct/relative/symlink/hardlink), protect unrelated existing files, use fsynced same-directory temp + atomic `os.replace`, clean up on failure. New adversarial tests verify unchanged database bytes/`PRAGMA quick_check`, failures and successful reruns. On the preceding runtime-frozen exact HEAD `2fe8b74930d38ac62d6f6c1f399d292ee7c1fafc`, focused CI: **88 tests PASS, Ruff check PASS, 7 files already formatted**; broad final result requires checking before readiness. State/PR metadata updates do not change runtime bytes. Continue exact-head CI and independent review, then owner merge decision; **next** real source/rights + role/structure + physical feasibility + Nutrition/downstream evidence inventory.

---

# 2026-11-19 — #296 active internal composed-week product preview

Accepted `main@b6af6a851cf1b56aa10a84a5347160574d0f96b7`, [#295 merged](https://github.com/Mitronomik/family-food-os/pull/295). Owner requested implementation output over further docs-only sequencing. New [PR #296](https://github.com/Mitronomik/family-food-os/pull/296) is a runnable internal, read-only, mobile-first HTML demonstration from persisted composed MealPlan + actual deterministic Shopping v1b. It maps complete seven-day cards, FIRST/SECOND/DESSERT exact component/member factors, canonical groceries, unknown-price and unreviewed physical/Nutrition/Prep warnings. CLI accepts explicit SQLite path, Household ID, plan ID and timezone-aware capture instant. Focused process/quantity/SQL nonwrite/cross-household/XSS tests and existing shopping-gate workflow require **exact-head CI**, independent code review and owner merge. No public API, migration, data publication or real-family admission. If this task is complete, next measurable product problem is getting genuine meal-course/source/portion/Nutrition proof, not writing a gate about writing a gate.

---

# 2026-11-19 — source/role/physical readiness docs gate after merged #294

Confirmed `main@af501e60911be3a393fa0eb3e2c611dc86b4fa28`, [PR #294 merged](https://github.com/Mitronomik/family-food-os/pull/294). Shopping `shopping-v1b-composition` with immutable V2 source+content replay and public V1a read isolation is **diagnostic-only**. The latest owner request was to continue after #294. Current bounded task is **docs-only** [composed-meal admission readiness preflight](../docs/family-food/composed-meal-admission-readiness-preflight-2026-11-19.md), independent review and owner merge pending.

Reviewer must challenge that the proposed next read-only evidence inventory neither converts structural/Shopping PASS to member-course suitability, final edible portion feasibility, full Nutrition, source/rights approval, nor changes PR10 D3/source/safe-batch release gates. Missing authority is NO_GO; no new numeric policy or runtime/model/API is allowed. After **reviewed and owner-merged docs gate**, separately authorize one read-only immutable-week evidence inventory; a new docs-only Implementation Contract Gate is required before any subsequent cross-context runtime activation. No self-merge; keep `main` operational.

---

# 2026-11-18 — Shopping v1b runtime PR #294 after merged #293

Accepted `main@d6fb30fdaed4babc4019dc7b0d007ab947479337`; Shopping cross-context Implementation Contract Gate [#293](https://github.com/Mitronomik/family-food-os/pull/293) is merged. **Draft runtime PR #294** on `feat/shopping-composition-demand-v1b` implements pure `shopping_composition_calculation.py` (exact Decimal contributions for every member/component/ingredient, combined dated Pantry FEFO), `shopping_diagnostic.py` (explicit internal synthetic-only UoW writer/readback), V2 provenance with independent source/content and contribution/FEFO replay, and public V1a-only read classification in `ShoppingService` and API projections. Existing `shopping-v1a` engine/code and 0043/0044 migrations remain unchanged. New `shopping-composition-v1b.yml` runs focused + full backend/launcher regression; integration tests include full 7/21-event weeks, multi-member, idempotency, rollback, public API isolation and new-process tamper rejection. **CI is still pending**; fix all task-local focused/broad failures, inspect no mutation/fingerprint invariants and require independent review. No self-merge, public diagnostics, Retail, AI, Prep/Nutrition activation, source publication, or family readiness.

---

# 2026-11-18 — Shopping composition demand proposed contract after #292 merge

Confirmed accepted `main@44adc9bf5cc0013c42d05a43fa1f3ed916f4d47e` (PR #292 merged). A **new docs-only** cross-context gate proposes `docs/family-food/shopping-composition-demand-implementation-contract-2026-11-18.md`: preserve `shopping-v1a` legacy fingerprints, derive each composed RecipeVersion ingredient amount from exact per-component member Servings, aggregate shared ingredients once per dated event, keep existing FEFO/0.001 rounding and snapshot atomicity, and fingerprint full ordered source/rule/participant provenance. Internal diagnostic only; normal Shopping API continues fail-closed for composed DRAFT. PR #293 independent review P2: all public Shopping read methods and V1 API projections must isolate V2 diagnostic lists, including STALE fallback; V2 requires the complete SHOPPING_SOURCE_SNAPSHOT_V2_COMPOSITION source/Serving/ingredient contribution ledger with exact Decimal and replay reconciliation. No new migration assumed, but must prove existing `0043` JSON provenance sufficiency before runtime. After independent review and **owner merge**, one Shopping-owned runtime PR can implement the accepted contract. No `main` changes in docs PR, no downstream activation or automatic merge.

---

# 2026-11-18 — PR #292: composed-readback completeness and validation layering P2 corrections

- A persisted composed DRAFT readback now validates pinned seven-day MealPattern coverage and exact semantic preservation against the prior immutable revision. Corruption regressions delete both an unrelated event and its Servings: a missing entire day (7-event week) or one missing slot while all seven dates remain (21-event week) must fail closed on reread; historical legacy plans keep their previous read behavior.
- Diagnostic admission is now a service use case, `persist_diagnostic_composition_revision(uow, ...)` in `services/meal_plan_composition_revisions.py`. The adapter provides typed source/ingredient/allergen facts and stored rule hashes through driver-independent contracts, and performs a private guarded insert in the same transaction. Domain/service owns source, member selection, rule drift, allergen and hard-exclusion decisions; no SQL imports in services/domain.
- Internal synthetic UoW capability stays default-off; Shopping, Nutrition, Prep, consumer API/UI, and historical frozen Planner evidence are unchanged. Exact-head CI and independent PR review still gate merge; do not merge automatically.

---

# 2026-11-17 — PR #292 independent P2 corrections (review pending)

Within the authorized MealPlan-only 0044 persistence PR, generic `SqlAlchemyMealPlanRepository.add_detail()` now unconditionally rejects composed records, including when internal UoW is enabled; only `add_diagnostic_composition_revision()` may call the private insertion helper after full-week, pin, recipe, exclusion and rule-revision validation. Its internal test/fixture contract requires **both** complete member-keyed `excluded_food_codes_by_member` and `excluded_allergen_codes_by_member` maps, with normalized allergen codes; source FoodIngredient `allergens_reviewed` must be true and allergen rows must be normalized. A member allergen conflict, missing map, unreviewed or malformed source fails closed before any write. This is **not** a Household allergy/preferences authority or consumer activation.

0043→0044 migration regression now starts with a populated historical ShoppingList, ShoppingItem and unresolved obligation FK to a pre-0044 MealEvent. It checks unchanged rows/fingerprints and that the original Shopping event-source trigger still enforces mismatches after the event-table rebuild. Keep historical source/Gate1/D4 frozen receipts untouched. **Acceptance remains pending exact-head focused/broad/launcher CI and independent review**. No Shopping component-demand implementation, AI, API/UI, Gate2 or merge authorized.

---

# 2026-11-16 — MealPlan component persistence PR after merged contract gate #291

Accepted `main@4f2a1fbc4b14e336b1bbb44d19183301f0798113`. User authorized MealPlan implementation separately from Shopping; reviewed merged contract requires immutable full ordered rule snapshot + canonical SHA replay and complete seven-day revision retaining all non-target slots, Serving factors and pins. Runtime branch `feat/mealplan-composition-persistence-v1` adds 0044 FK rebuild/new immutable child tables, explicit new source and typed readback, internal-only composition writer behind a **default-off** UoW flag, draft-only complete-week constructor and diagnostic source exclusion checks, migration/integration tests. Do not expose a new composed revision to operational `get_current()` callers until Shopping/consumer activation policy is accepted. Old Shopping must fail closed. Full backend+launcher CI and two-process frozen week are required. Review/owner merge separately; no downstream Shopping PR before this is accepted.

---

# 2026-11-16 — P2 corrections for docs-only MealPlan persistence gate

PR #291 contract review raised two P2 blockers. Within the **same contract PR**, choose a versioned immutable course-rule **snapshot** (ordered requirements min/max/coverage, schema/hash, strict new-process replay and same code/version drift rejection). Define new revision as the **full prior seven-day plan**, with new plan/event/Serving IDs, exact copied member/pattern/reference pins, source facts and portions for every unaffected meal; replace only one lunch with component Servings. If a prior revision already contains another composed event, copy its full rule/components/servings or fail closed. Neither rule-snapshot replay nor full-week migration tests are implemented in the docs-only gate; both are hard acceptance for the *later* separately authorized runtime PR. No Shopping activation.

---

# 2026-11-16 — PR #290 merged; next mandatory MealPlan persistence contract review

Owner reports and GitHub confirms [#290](https://github.com/Mitronomik/family-food-os/pull/290) merged at `main@e32ae5ef07937ed4ef545e7f9d77801a6757f7b9`. Owner explicitly requests versioned persistence for meal components, followed **later** by component-aware Shopping. Root `AGENTS.md` mandates a **docs-only Implementation Contract Gate** before any migration/runtime. Current branch prepares `docs/family-food/mealplan-multicourse-persistence-implementation-contract-2026-11-16.md`. Proposed: new source `COOK_COMPOSITION` with no fake parent RecipeVersion or legacy Serving, append-only DRAFT revision, header+component+member-serving tables, strict per-member FIRST+SECOND when covered, source verification/exclusions, migration 0044 only after runtime HEAD check, FK/table-rebuild fail-injection, old plans unchanged, Shopping/Prep/Nutrition NO_GO. No production code in this gate. After merge independently review runtime MealPlan PR scope and only then tackle Shopping in a separate PR.

---

# 2026-11-16 — MealPlan component DRAFT after merged #289

Owner reports and GitHub confirms #289 merged at main@c364eb3f5241bb0b7a3af97108ebe1c5d6f0c448. New bounded PR adds only a typed **non-persistent** MealPlan composition proposal: components with source RecipeVersion, per-component member Servings, and supplied prototype role-structure rules (not automatically published policy). Validation anchors to actual source MealPlan and member attendance. The existing accepted single 3-course lunch demonstration now uses this validator; past Plan/Serving semantics, Shopping, Prep and gates unchanged. Next check exact CI two-process evidence and obtain review/owner merge; no self-merge. A separate MealPlan migration and Shopping PR each require explicit scope/approval.

---

# 2026-11-11 — source-based Serving realism audit after merged #286

[PR #286](https://github.com/Mitronomik/family-food-os/pull/286) merged at `c0bd92d2e671acd6ec5f839b2ca6c769b964acf1`. The next product blocker is physical portion plausibility: accepted synthetic frozen forward week has 21 source-recipe MealEvents and 42 Serving factors ranging roughly ×2.03–×6.16, but no independently accepted finished-edible-mass/physical-policy PASS. New developer-only `portion-review.md` and JSON inventory actual verified source RecipeVersion output metadata, compare every factor against exact persisted Serving and authoritative energy-only candidate, and retain `PORTION_RELEASE_READY=NOT_PROVEN`. Do not infer finished mass, clip portions, invent serving bounds, change frozen A/B/Planner/Shopping or authorize real-family Prep. Verify exact-head two-process artifacts; stop for owner merge.

---

# 2026-11-11 — product-first water purchasing choice on existing proof

[PR #285](https://github.com/Mitronomik/family-food-os/pull/285) merged as `7873e1329f0b05a81d2b1dcd2925bd1762561c4b`. The next developer-only HTML improvement offers one explicit local choice for WATER: `UNKNOWN` (default), `BUY`, or user-declared `AVAILABLE`. A pending decision disables only the water purchase checkbox; `AVAILABLE` disables it as a *demo action*, not as authoritative Pantry coverage. No persisted setting or changed canonical Shopping demand. Backend source-attribution math/RecipeVersion/Serving, original input pins and all food-safety/release gates remain unchanged. Check real two-process artifact before owner merge.

---

# 2026-11-11 — Shopping ingredient origins from accepted real-week readback

Owner reports and GitHub confirms [#284](https://github.com/Mitronomik/family-food-os/pull/284) merged at `2c52e8acb3e32c602b4b27155a45b477b40edd97`. Existing offline week exposes `WATER=19925.989 g` as canonical Shopping demand but cannot establish whether that water must be bought. New bounded developer-only improvement provides per-recipe/per-event source quantity breakdown under each purchase, reconciled **before display** against unrounded RecipeIngredient×Serving and existing Shopping's 0.001 CEILING gross. Show unknown purchasing policy clearly; never discard water from Shopping or assume tap water/free supply. Preserve accepted source A/B, Planner, Shopping, UI boundary and gates. Exact-head tests/CI/review then owner merge only.

---

# 2026-11-11 — offline mobile product-week artifact

Owner confirmed PR #283 merged at `main@c6b0976a1d75a86a6ca8da84e7341df53b3817f9`; developer-only next step creates `week-preview.html` from the existing exact Planner+Shopping `product_preview_v1` without changing accepted source A/B, recipe facts, Planner/Shopping arithmetic, V1 semantic digest, or Prep authority. Local-only shopping checkboxes/search and upward-rounded readable quantities are display affordances; original 0.001-unit values remain present. The generated HTML is **not** a consumer app, persisted shopping mutation or confirmed batch. Review exact CI and archive artifact before merge.

---

# 2026-11-11 — product-first internal weekly preview (owner authorization)

PR #282 was closed without merge as SUPERSEDED; source evidence from merged #281 stays intact. One bounded, developer-only internal product preview is being produced from the existing genuine forward Planner two-process proof: 21 current source-backed meals, 42 exact recipe-serving factors, Shopping computed over the *same persisted MealPlan*, explicit empty Pantry and UNKNOWN prices; Prep actions and complete Nutrition are not represented as approved. No modified A/B, Planner, RecipeVersion, Shopping/Prep domain, migrations, API/UI/PDF or safety gates. Work is intentionally an inspectable weekly artifact, not another docs-only contract. Inspect exact-head CI and validate artifact before owner merge.

---

# 2026-11-03 — PR10-A1 read-only Planner → Shopping → Prep integration proof, review only

**Accepted base** `main@fb1840edf7391aeb97261b03949ff8510080c02b` after merged [PR #280](https://github.com/Mitronomik/family-food-os/pull/280). [PR #281](https://github.com/Mitronomik/family-food-os/pull/281) is a bounded test/workflow/state implementation: use accepted R2-C trusted catalogue in temporary SQLite, actual deterministic Planner/MealPlan persistence, mixed fixed `EAT_OUT` / shared `COOK_RECIPE`, read-only version/food/Pantry snapshots and unchanged Shopping+Prep calculators. Focused test receipts must show gross vs Pantry-net quantities, exact Decimal source, explicit Step unresolved, zero executable tasks and no writes after baseline.

**Important trust boundary:** captured generation request/PlannerTrace and explicit semantic member slot order are **test-only trusted context**, verified against current persisted Household/MealPlan. No persisted general-purpose exclusion/ordinal authority exists in the original HouseholdMember/MealPlan rows. `PASS` may only refer to this isolated captured-context vertical; a new process with no matching witness is **BLOCKED**, never default empty restrictions/UUID-sorted ordinals. Review must check the ambiguity before any implementation of a real generation reader.

**Hard gates:** Candidate A successor publication separate `NOT_READY`; Candidate A original `NO_GO`, B `INSUFFICIENT_EVIDENCE`; `APPROVED_IMMEDIATE=0`, executable/persistent `NO_GO_TO_PR10_CORE_RUNTIME`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`, technical kcal-only fixture reproducibility unchanged. No D3, schema, public API/PDF/UI, real-family use or Gate2.

**Next ONLY:** exact-head focused tests/CI + independent Architecture/Domain/QA review of PR #281, then owner merge decision. No further milestone automatically.

---

# 2026-11-03 — after merged #279: one-recipe correction gate handoff

**Accepted base** `main@f7193dd6c66f11fae82fe874de971f5945b9a1c9`; [#279 merged](https://github.com/Mitronomik/family-food-os/pull/279). New bounded [Candidate A publication contract gate](../docs/family-food/pr10-candidate-a-successor-publication-contract-gate-2026-11-03.md) is **docs-only, proposed, unmerged**, not a new revision or trusted review.

**Reviewer must challenge:** zero-write post-successor R2-C historical replay and no-repair of missing old authority; exact target DB predecessor/child/authority readback (missing), independent human source/process and output/energy applicability review (missing), atomic version + its own approved nutrition authority, explicit impact of latest verified on active Recipe/Planner, rollback compatibility, frozen A/B/historic v1 retention. Old fixture A stays `NO_GO` and B `INSUFFICIENT_EVIDENCE`. No test-only UUID as production identity. No D3 eligibility by unchanged Step 1.

**No promotion:** `CONTRACT_PROPOSED / IMPLEMENTATION_NOT_READY / NO_GO_TO_CORRECTION_PUBLICATION`, `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME` executable/persistent, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`, technical energy-only `PR10_FF_FIXTURE_REPRODUCIBLE=PASS`. No production/runtime, canonical data, migration/API/PDF, retailer, safe-batch release or fixture changes.

**Next ONLY:** independent docs/links/scope/CI review, obtain owner merge decision. Then independently request scoped authorization to produce actual read-only target DB receipt and qualified source/nutrition review. Do not start corrective RecipeVersion publication, D3 reader, PR10-A2/B/C/PDF or Gate2 automatically.

---

# 2026-11-03 — PR #279 Candidate A docs-only correction decision for review

**Base:** `main@1b7d307c7de1bb298611e019cc7e233dfa21040b`, PR #278 merged. Read the [Candidate A decision](../docs/family-food/pr10-core-candidate-a-immutable-correction-decision-2026-11-03.md) for the sole current bounded result and evidence. Earlier “A1 under review” / “PDF unavailable” statements below are historical; original PDF is now checked for A, while actual persisted Step/target identity and qualified human approval remain unproved.

**Outcome:** source Step 4 explicitly specifies evaporation under a closed lid; initial R2-C publication weakened it to generic completion. `IMMUTABLE_CORRECTION_REQUIRED` recommends a separately approved successor, not mutation of @1. Proposed draft is not source publication. No successor number/production ID or nutrition permission has been assigned. Existing current-version selection makes an active successor consequential; its own reviewed authority must be atomic with future publication. Read the exact R2-C replay gap and future negative matrix before proposing implementation.

**Preserve:** old v1/children/authority, A/B/pins/receipts and original MealEvent/Serving references; unchanged Step 1 SHA never transfers D3 eligibility. Old fixture Candidate A stays NO_GO; no substitute candidate or fixture regeneration. `APPROVED_IMMEDIATE=0`, executable/persistent `NO_GO_TO_PR10_CORE_RUNTIME`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`, technical-only `PR10_FF_FIXTURE_REPRODUCIBLE=PASS`; A1 diagnostics unexpanded.

**Review checkpoint:** [PR #279](https://github.com/Mitronomik/family-food-os/pull/279) is open, not merged; old/proposed Step 4 and complete-process SHA-256 independently match the document. This review confirms only the **documented plausibility** of the R2-C replay risk, not a reproduced bug or verified new recipe authority. Candidate A `NO_GO` on original fixture and Candidate B `INSUFFICIENT_EVIDENCE` remain; no eligibility publication or safe-use approval.

**Next ONLY:** independently review four-file docs/state scope and exact-head Docs CI, then obtain an explicit owner merge decision. Future source/process + nutrition applicability review, actual target readback and completed replay/rollback contract require separate authorization; only after their acceptance may implementation/publication be separately requested. No merge or runtime action is authorized by this handoff.

---

# 2026-11-03 — PR10-A1 pure diagnostic domain PR: verify and review, no merge

**Accepted base:** `main@17e9a7b844f9e1709d04d8d2603b8c6827a0ee2d`, [#277 merged](https://github.com/Mitronomik/family-food-os/pull/277). Bounded owner-authorized PR10-A1 implements only `backend/app/domain/prep_diagnostic.py` with tests, dedicated AI-off CI and state updates. Input: already-validated MealPlan/Serving, RecipeVersion/RecipeIngredient/Step and FoodIngredient snapshots plus mandatory member-exclusion map. Output: immutable event-specific source quantities (exact Decimal), non-executable step identity hashes, typed missing-approval/supply reasons, reproducible source/content fingerprints. No executable tasks, `INCOMPLETE` always. Scope is **not** PrepPlan publication, D3 eligibility, SQL/API/PDF, source step instructions or batch/freezer execution.

**Hard stop:** no trusted Step approval or D3 publisher/reader/anti-rollback; `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME` for executable/persistent Prep, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. Accepted `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` only for owner-frozen technical energy-only fixture. No Gate2 positive/negative acceptance or real-family permission from A1 diagnostics.

**Next ONLY:** exact-head focused domain/affected Shopping/MealPlan tests and Ruff/format, scope/CI review, independent QA/Architecture review and explicit owner merge approval. Don't start A2, trusted D3 source publication, PR10-B/C, PDF, batch stock or frontend automatically.

---

# 2026-11-02 — PR10-A1 sequencing amendment handoff (DOCS-ONLY, unmerged)

**Accepted `main@ff7a42cb132327177c15e9ea850d8bbc69e5077a`**, [PR #276 merged](https://github.com/Mitronomik/family-food-os/pull/276). Owner's latest directive authorizes **one docs-only sequencing proposal**, NOT code. New [PR10-A1 pure diagnostic amendment](../docs/family-food/pr10-pure-calculation-sequencing-amendment-2026-11-02.md) explicitly supersedes only the *pre-implementation positive-step permission prerequisite* in Option B §4/§5 and PR10-ARCH §9 for a future **pure in-memory, non-executable, unpersisted calculator**; original current-step research `NO_GO` remains factual and all existing Gate2/D3/release authority remains.

**PR10-A1 implementation is NOT authorized:** after independent docs review + owner merge, still need distinct owner instruction for A1. A1 bounded pure-domain input → Decimal quantities/candidate references/unresolved/fingerprint, executable tasks always empty; no SQL/API/UI/PDF/AI/Retail/Pantry/Shopping changes, no migrations, no executable Step assumptions. Option B technical Gate2 still needs **two distinct positively reviewed actionable MealEvents** and truthful unresolved/all-UNKNOWN negative; D3 signed publisher, rollback-independent current status and revoke/rollback rejection before any executable action. Retain `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` technical energy-only fixture, `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME` for executable/persistent capability, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`.

**Next ONLY:** check exact PR diff/scope/links/Docs CI, seek independent Architecture/Domain/QA review and separate owner merge authorization. Do not start PR10-A1, A2, PR10-B/C, D3 publisher or next milestone automatically. Earlier handoffs below are historical.

---

# 2026-11-02 — next only: independent review of forward two-Step research evidence

**Accepted `main@1297393a86f020b86a8b3ddbf7b8754e68d99318`** following PR #274 merged. `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` remains valid solely for the exact accepted **technical kcal-only** Planner fixture, not D3/Prep/Gate2/release.

[Issue #275](https://github.com/Mitronomik/family-food-os/issues/275) scopes the **two** actual Step1 candidates. This branch adds [bounded source/scale report](../docs/family-food/pr10-core-forward-two-step-source-review-2026-11-02.md) and [non-authoritative machine witness](../docs/family-food/pr10-core-forward-two-step-review-evidence-2026-11-02.json). Frozen A/real #269 receipts confirm Step texts, source/process, 3/2/1 member source projection; independent typed-ID derivation predicts Step UUIDs `11cb3e62-2f6c-4505-87be-cf162053c7d6` and `fd63a305-c919-40bf-be01-98783e8caa22`, **but those UUIDs were not independently read back from current SQLite Step rows**. Original PDF download timed out; no actual certified family-scale/washing method, separately useful same-day task, independent named reviewer, D3 trusted publisher/read/rollback-independent current status or executable eligibility exists.

**Verdict:** `GO_TO_QUALIFIED_INDEPENDENT_SOURCE_PROCESS_REVIEW_ONLY`; `NO_GO_TO_APPROVED_IMMEDIATE_ON_CURRENT_EVIDENCE` for both. Hold `NO_GO_TO_PR10_A_RUNTIME`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. No third candidate/Planner reroll, no production code or source/RecipeVersion changes.

**Next ONLY:** verify docs-only PR scope/links/CI and independent Architecture/Data/Domain/QA review; request separate owner merge decision. **After** accepted merge, explicitly request owner authorization for a qualified independent human source/whole-Step/scale review and the distinct D3 status/anti-rollback publication-reader contract. No automatic PR10-A, Prep, DB, PDF, AI, Retail or Gate2.

---

# 2026-11-02 — accepted #272 and forward PR10-CORE source evidence preflight handoff

**Current accepted main at branch creation** `418756bfc16af4b6786226725438d075f7ddd609` after PR #272 merged; owner-approved `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` applies only to exact synthetic `PR10_FF_FORWARD_3M_7D_V1` (kcal-only; A/B and semantic-input/provenance hashes already frozen). No Prep/Step source approval or broader Planner/nutrition/release claim.

[Issue #273](https://github.com/Mitronomik/family-food-os/issues/273) contains the bounded docs-only [forward actual-week preflight report](../docs/family-food/pr10-core-forward-positive-preflight-2026-11-02.md): 21 authentic selected 2026-11-02..08 RecipeVersion/provenance rows from unchanged #269 raw receipts; two separate **unapproved** research candidates are (1) 11-03 buckwheat breakfast Step 1 (`312.193218 g` grain source-scaled) and (2) 11-08 viscous corn-milk breakfast Step 1 (`304.762641 g`). Source-process and Decimal pins are verifiable; Step 1 review, current UUID/instruction status, source-form/scale/water/equipment suitability, D3 current-status/anti-rollback publisher/reader, and Prep three-table migration/UoW are NOT accepted. Historical salmon/pollock and cottage-cheese/corn review receipts are not substitute current grants.

**Evidence decision:** `GO_TO_INDEPENDENT_SOURCE_STEP_REVIEW_ONLY` while `NO_GO_TO_PR10_A_RUNTIME`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN` remain. No source/catalogue/Planner/Recipe/Nutrition/SQLite/API/UI/migration/Prep/PDF runtime changes; only docs/state.

**Next ONLY:** verify this exact docs-only PR's links, diff/CI and independent Architecture/Data/Domain/QA review, get explicit owner merge choice. Do not auto-merge or continue to Step approval/D3 reader, PR10-A/B/C or Gate2 without another separately scoped permission. Old handoffs are preserved as historical chronology.

---

# 2026-11-02 — accepted Owner Decision #271; test-only fixture gate documentation PR for review

**Current accepted main at task start:** `1880c76b5891dba6bd8138d0c2a0e64460eb645d` following [PR #270 merged](https://github.com/Mitronomik/family-food-os/pull/270). Independent evidence verdict `PR10_FF_FIXTURE_REPRODUCIBILITY_REVIEW=PASS` exists and was accepted for the **exact synthetic technical energy-only fixture only** by a distinct owner statement on 2026-11-02 (tracked by [Issue #271](https://github.com/Mitronomik/family-food-os/issues/271)). Full immutable fixture/source A+B and V1 semantic/V2 normalized/provenance SHA pins are preserved in [owner acceptance decision](../docs/family-food/pr10-ff-owner-fixture-acceptance-2026-11-02.md).

**This branch/PR is docs-only, NOT merged yet:** proposes the narrowly scoped `PR10_FF_FIXTURE_REPRODUCIBLE=PASS` transition *only after reviewed merge*. Current accepted `main` still has `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`. No sources, Planner, nutrition, schema, production logic, raw receipts or frozen inputs modified. Even after gate transition: `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`; 51/51 candidates nutrition-INCOMPLETE; D3, source-backed Russian two distinct actionable same-day MealEvents, unresolved negative case, technical Shopping→Prep→PDF Gate2 and safe-batch/real-family release remain separate.

**Next only:** inspect exact changed-file scope, docs/static checks, independent Architecture/QA review and explicit owner **merge approval**. Do not autonomously merge or start PR10-A/Prep/D3/Gate2/AI/Retail. Previous handoff sections are chronological history.

---

# 2026-11-02 — independent post-merge #269 evidence review handoff

**Accepted `main@366f40d9dc3a69b44e2262e18d6a4b407b0371de`** after PR #269 merged, PR #267 frozen A/B already accepted; Issue #268 closed. Previous below headings labeling #267/#269 as open/Draft are historical. New independent [review report](../docs/family-food/pr10-ff-final-evidence-review-2026-11-02.md) records `PR10_FF_FIXTURE_REPRODUCIBILITY_REVIEW=PASS` on the narrow synthetic **kcal-only** current-Planner fixture, from the actual final-HEAD [CI #41309700338](https://github.com/Mitronomik/family-food-os/actions/runs/41309700338) (26/26 overall green) and independently downloaded [raw artifact #13084512933](https://github.com/Mitronomik/family-food-os/actions/runs/41309700338/artifacts/13084512933): two fresh Python+SQLite DBs, genuine Planner→UoW→readback, 3/7/21/42, matching week `45c8773b...`, working normalized input `5f812e41...`, provenance `6e03e038...`; different opaque raw hashes explained by actual run-local Food/Selection UUID binding differences plus possible snapshot metadata. Only the reviewed semantic scope is PASS, **not** nutrient completeness or source-step/Prep/safety authority.

**Do not promote project gate automatically:** `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN` until a separately recorded explicit owner acceptance of the exact reviewed technical fixture. Retain `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. No changes to Planner, source A/B, historical #196/#254 receipts, D3 anti-rollback, Prep/Shopping/PDF or release gates. **Next ONLY:** independent review / owner merge choice for docs-only state reconciliation, then request distinct owner fixture acceptance; no automatic PR10-A implementation.

---

# 2026-11-01 — PR #269 re-review handoff (NOT MERGED)

Accepted `main@58e7752733c66d6acaf020c43ec62b1557614a85` includes #267 frozen A/B. Existing Draft [PR #269](https://github.com/Mitronomik/family-food-os/pull/269) implements Issue #268; original `5125b2ac` two-process raw week semantically matched but request/trace fingerprints differed because of possible run-local UUIDs. Independent reviewer requested changes (two P1, two P2), so this branch now extends the same proof: exact working `PlannerRequest`→B normalized parity *prior* to generation, separate UUID ordering and selection/FoodIngredient binding map, verified source/version/process/FK/roles/3-2-1 attendance/individual exclusions, compare v2 without changing v1 semantic SHA, NO_GO JSON on worker failure, adversarial tests, updated state. **Focused runtime evidence on `e1762568` passed**: [run 41309392588](https://github.com/Mitronomik/family-food-os/actions/runs/41309392588) with 17 tests/Ruff and two actual Planner→SQLite readback receipts, unchanged V1 semantic SHA `45c8773b...`, matching normalized real-request V2 SHA `5f812e41...` and provenance SHA `6e03e038...`. Raw trace/request fingerprints remain different; run-local Food/Selection IDs explicitly differ. **Independent Architecture/Domain/QA evidence review and owner merge approval are still required.** If differences are detected: preserve raw receipts and fail closed; do not reroll or modify approved A/B or production Planner.

Follow-up only: run/fix task-local checks on PR #269 branch, inspect real raw artifacts and report actual first divergence or PASS; owner separately decides merge. `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. No Prep, D3, Gate2 or release.

---

# 2026-10-30 — #267 post-#266 merge synchronization handoff

**Accepted main:** `8368c7bdf74037afaf02b53b561935e29ecb0304` after [#266 merged](https://github.com/Mitronomik/family-food-os/pull/266). [PR #267](https://github.com/Mitronomik/family-food-os/pull/267) branch now integrates this main as a second parent, preserves all merged #266 changes and old state chronology, and adds only 4 owner-pinned freeze files + the 3 state reconciliation edits. A/B exact Git blob IDs must stay `27f6ea8284b30785fe3c0fd512b3963b1166efb9` / `d2dd93987ec48109a73cbf1c7efe0ac0a56d9bbe`; raw SHA256 stay `d160b995b680d11cf9e04f3f97c0d01cd1c65ecd2518e685b8e3cfa783e0a885` / `9a9260a4a8d849fa4284ff64b861d8c2db74d15777b04ca5d3741d25f1f0089f`.

**Next only:** complete exact-head CI and verify both raw blobs and relative links. PR #267 Ready for review; separate explicit owner approval is still necessary to merge. After its accepted merge, separately authorize actual two-process `PlannerService.generate_authoritative` proof, never cherry-pick a successful week. `NO_GO_INPUT_MANIFEST_UNVERIFIED` until freeze PR merge, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`.

---

# 2026-10-30 — PR #266 follow-up Architecture/Data/QA re-review handoff

**Accepted main:** `0d390bdf0d620f711916287cf0d656aa9c8a6844` after #265 merge. In current [PR #266](https://github.com/Mitronomik/family-food-os/pull/266) Draft, fixed P1 incomplete B semantic validation and P2 source blob label-only/negative QA gaps. Now separately pinned Git blob SHA for 30 seed/source/Planner/nutrition/reference modules, exact configs/calendar and source-target energy, **independent live SQLite current-candidate/RecipeNutritionV2** checks of all B rows/admissions. Negative QA mutates B and supplies matching altered B SHA; invariant failures confirmed. [Focused #41068645092](https://github.com/Mitronomik/family-food-os/actions/runs/41068645092) at `20de7b412b06`: 17 tests PASS; Ruff/format PASS; two raw A/B input preparations byte-equal. See [detailed reviewer closure](../docs/family-food/pr10-ff-forward-input-materialization-evidence-2026-10-30.md).

**Next:** final-head docs/static and broader CI, independent reviewer checks, owner decision about PR only; **separate** owner acceptance of actual raw A and B external SHA/durable source before any real Planner run. Old observed A/B SHA remain unchanged and not approved. No Planner, schema, source, data, Prep, Gate2 or release authority changes. Keep `NO_GO_INPUT_MANIFEST_UNVERIFIED`, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`.

---

# 2026-10-30 — PR #266 pre-run source/input A/B evidence handoff

**Base:** `main@0d390bdf0d620f711916287cf0d656aa9c8a6844`, [PR #265 merged](https://github.com/Mitronomik/family-food-os/pull/265). Current [PR #266](https://github.com/Mitronomik/family-food-os/pull/266) is an explicit test-only pre-generation input materializer: source A (closed typed versions + 3 members), logical Planner B (calendar/three Member energy targets and 3/2/1 schedules, 51 source/provenance/energy candidates), run-bound UUID witness, caller-pinned validator and 2 adversarial tests. [CI 41062669466](https://github.com/Mitronomik/family-food-os/actions/runs/41062669466) proves two separate fresh SQLite/Python **A+B byte equality without generating a Planner week**; observed A raw SHA `d160b995...`, B `9a9260a4...`, not externally reviewed acceptance. Raw [artifact 12981151175](https://github.com/Mitronomik/family-food-os/actions/runs/41062669466/artifacts/12981151175) retained until 2026-11-29.

**Next only:** independent [evidence report](../docs/family-food/pr10-ff-forward-input-materialization-evidence-2026-10-30.md) Architecture/Data/QA review of source, rights, reference-energy, candidate completeness, unpinned selection/Food UUID influence; durably pin exact raw A+B with explicit owner decision. **Do not call real `generate_authoritative`** or rename observed hashes to approval before A+B reviewed. Pre-generation A+B PASS does not set `PR10_FF_FIXTURE_REPRODUCIBLE` or authorize PR10 core. No source/Planner/schema/AI/Prep changes.

**Blocked:** `NO_GO_INPUT_MANIFEST_UNVERIFIED`, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`.

---

# 2026-10-30 — PR10-FF post-#263 forward input freeze review handoff

**Source of truth:** `main@b734656562bca29cfb877e4e2827ff0adb81598f`; [PR #263 merged](https://github.com/Mitronomik/family-food-os/pull/263). Previous `state/current-focus.md` top describing #263 as Draft is historical only. Current bounded task is one **docs-only** [input freeze review packet](../docs/family-food/pr10-ff-forward-input-freeze-review-packet-2026-10-30.md): propose 2026-11-02..08 Europe/Moscow, current synthetic member/role/energy-share/exclusion and unchanged PlannerConfig, identify exact source SHA and unverified B manifest fields. **Not** an accepted `PR10_FF_INPUT_MANIFEST_V1` or authorization to run Planner.

**Next only:** exact-head docs/static CI, independent Architecture/Domain/QA + owner review of proposed values; subsequently materialize independently reviewed full source A + logical Planner input B bytes and external pins in separate authorized test-only operation. Hard NO_GO if candidate/energy/rights/FK/Member data cannot be independently validated BEFORE any real generated candidate week. The approved #263 Recipe ID seam does not certify Household operation-scoped member binding or a new semantic week. No self-hash as external approval; no output-derived adjustments.

**Blocked:** `NO_GO_INPUT_MANIFEST_UNVERIFIED`, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`. No Prep/Gate2/real-family release.

---

# 2026-10-30 — PR #263 P1/P2 second independent review closure handoff

**Current source:** [PR #263](https://github.com/Mitronomik/family-food-os/pull/263) on `feature/pr10-ff-typed-test-id-seam`, base `main@dc4f2ff41865ce7721dac90b8bc29e4cdce6a0b1`. The two latest user review items are implemented: guarded existing Recipe UUID on every relevant fixture append/reconcile/preflight and providerless DC4-A3 unchanged (conditional extra successor preflight). Added targeted actual SQLite regressions; [focused run #41053340733](https://github.com/Mitronomik/family-food-os/actions/runs/41053340733) at `96ccff16fae3d...`: 36 PASS, lint and format PASS. See [implementation spec §6](../docs/family-food/pr10-ff-test-only-manifest-implementation-2026-10-30.md) for exact evidence and safeguards.

**Next only:** check full CI on latest docs-only final HEAD, obtain independent Architecture/Domain/QA re-review and explicit owner merge approval. Do not treat the QA-only self-pinned 51-v1/7-v2 seed manifest as owner-approved real forward Planner evidence. Do not start 3/7/21/42 proof, D3, Gate2, Prep or release on this PR. `NO_GO_TO_PR10_CORE_RUNTIME`, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`.

---

# 2026-10-30 — PR #263 P1/P2 reviewer corrections: post-focused QA handoff

**Branch:** `feature/pr10-ff-typed-test-id-seam`; base `main@dc4f2ff41865ce7721dac90b8bc29e4cdce6a0b1`. Four Architecture/Domain/QA findings addressed in [PR #263](https://github.com/Mitronomik/family-food-os/pull/263) and recorded in [implementation evidence](../docs/family-food/pr10-ff-test-only-manifest-implementation-2026-10-30.md). Runtime SHA `a243287b242b4cb273b9431892e19858647dbdb5`: focused workflow [41048238795](https://github.com/Mitronomik/family-food-os/actions/runs/41048238795) 34 PASS, Ruff PASS.

**Next only:** check exact-head CI and independent review; owner merge approval separately required, no force-push/automatic merge. QA complete seed source inventory uses *test-only self-pinned input*, not owner-accepted real forward fixture. Any further immutable source, Planner scoring, schema, RecipeVersion domain or PR10 Prep changes require their own gates. `NO_GO_TO_PR10_CORE_RUNTIME`, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `APPROVED_IMMEDIATE=0`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN` persist.

---

# 2026-10-30 — PR #263 ongoing typed-ID implementation after #264 merge

**Baseline:** `main@dc4f2ff41865ce7721dac90b8bc29e4cdce6a0b1`. Owner explicitly authorized continuing draft [#263](https://github.com/Mitronomik/family-food-os/pull/263), no merge or Planner fixture execution approval. PR branch merged current main without overwriting #264 canonical docs. Accepted [#262](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md) + [#264 amendment](../docs/family-food/pr10-ff-publication-key-binding-amendment-2026-10-30.md) control implementation.

**Current code:** sealed external pinned manifest loader; provider `recipe_version_key_for` validates exact source projection and predecessor semantic ID; opt-in Recipe/Ingredient/Step allocation in existing UoW, same-UoW live v1 source/rights/Steps/ingredient check, 12-stage seed propagation through 22 calls with R3-A/B callbacks and DC4-A3. Ordinary no-provider keeps historical `uuid4`; no DB migration, source/corpus/Planner/Nutrition changes. `test_pr10_ff_*` + dedicated CI checks added. Focused first run 28 pass, lint adjustments ongoing; exact-head status MUST be checked.

**Critical unproven:** no independently owner-accepted complete actual 51-v1/7-v2 publication manifest/candidate inputs has been pinned for a two-process persisted real Planner week. Synthetic unit manifest is not production source authority. Never claim `PR10_FF_FIXTURE_REPRODUCIBLE`, approved Prep actions, D3/Gate2 or safe batch/portion release. **Next:** finish CI, independent Architecture/Domain/QA contract review and explicit owner merge decision only; real Planner 3/7/21/42 separately authorized later.

---

# 2026-10-30 — PR #264 P2 loader completeness handoff

**Reviewer P2 (non-blocking for #264):** draft [#263](https://github.com/Mitronomik/family-food-os/pull/263) currently constructs `ManifestPinnedFixtureIds` from an approved typed-key allowlist only. This is insufficient for manifest-bound `recipe_version_key_for`. [#264 §3.1](../docs/family-food/pr10-ff-publication-key-binding-amendment-2026-10-30.md) requires #263 to specify and test a separate explicit test-only loader with pinned bytes, full trusted version-seed projection, approved correction evidence, semantic predecessor lineage, frozen immutable snapshot, full expected 12/22/7 coverage and fail-closed negative tests **without searching generated UUIDs**. The final test-only schema/loader signature is a #263 implementation review deliverable, not approved runtime work by this docs PR.

**Next only:** independent #264 Architecture/Domain/QA review and owner decision; #263 stays draft, blocked. Preserve all PR10/Gate2, `APPROVED_IMMEDIATE=0`, fixture reproducibility, safe batch and portion release blocks.

---

# 2026-10-30 — PR10-FF publication-key resolver amendment: docs-only handoff

**Base:** `main@b1d6f88d55485fd91f9e6f65a8fb535678f44ef1` (merged #262). User authorized a **new docs-only** publication-key bridge proposal while draft [#263](https://github.com/Mitronomik/family-food-os/pull/263) remains partial. [Contract amendment](../docs/family-food/pr10-ff-publication-key-binding-amendment-2026-10-30.md) selects one additional opt-in `FixtureTypedIdProvider.recipe_version_key_for(*, canonical_code, seed, version_number, predecessor_id)` method; no other production-facing signatures beyond accepted #262, no domain/DB/Planner changes. Full seed rights/Steps/provenance plus independently pinned DC4-A3 corrections Git blob and SHA256, v1 predecessor via live same-UoW reader and exact v2 replay/fail-closed are specified.

**Next only:** review exact-head docs CI and get independent Architecture/Domain/QA + explicit owner amendment decision. After permitted merge reconcile overlapping `state/*` on draft #263, and seek separate owner permission to continue its runtime bridge. Two independent 3/7/21/42 real Planner runs are another later task, not claimed. No Gate2, D3, safe batch, portion release or Prep authorization; all old NO_GO states remain.

---

# 2026-10-30 — PR #262 typed-key schema follow-up handoff

**Current PR only:** [#262](https://github.com/Mitronomik/family-food-os/pull/262) remains docs/state-only. The [contract](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md) now includes exact six-kind JSON key schemas, explicit original-v1 / corrected-v2 predecessor construction, independently pinned process SHA and operation-scoped Household/Member identity binding. Original SHA256 v4-shaped golden vectors independently recomputed. **Next:** exact-head Docs CI and independent contract review, then explicit owner decision; do not implement/merge/advance runtime automatically. `NO_GO_TO_PR10_CORE_RUNTIME`, `APPROVED_IMMEDIATE=0`, `PR10_FF_FIXTURE_REPRODUCIBLE=NOT_PROVEN`, `SAFE_BATCH_READY=false`, `PORTION_RELEASE_READY=NOT_PROVEN`.

---

# 2026-10-30 — PR #262 reviewer P1/P2 corrections handoff

**Accepted main at review:** `c631daa523531474a2e1e4a809fb56e81c37e468`. [PR #262](https://github.com/Mitronomik/family-food-os/pull/262) remains docs-only on its original branch. [Contract](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md) now explicitly specifies domain-separated SHA256 v4-shaped test UUID bytes, canonical source-key fields and vectors (P1), 12 seed modules with per-function/caller signatures and all 22 catalogue composer locations/default leakage tests (P1), three identities and valid DC4-A3 correction v1→v2 / EXACT_REPLAY vs unauthorized same-version conflict (P2).

**Not approved:** ID provider, production-facing optional signatures, tests executing Planner, new 21×42 week, D3 publisher or any executable Prep. Next independently re-review exact-head docs and obtain owner approval for architecture before *another* bounded implementation PR. Original PR #196, #246/#254 NO_GO and #256/#258/#260 remain unchanged. All Gate2, D3, safe-batch and portion gates still blocked.

---

# 2026-10-30 — PR10-FF-ID-CONTRACT docs-only typed identity architecture handoff

**Accepted base:** `main@c631daa523531474a2e1e4a809fb56e81c37e468` after [PR #260 merged](https://github.com/Mitronomik/family-food-os/pull/260). Current [Issue #261](https://github.com/Mitronomik/family-food-os/issues/261) is one [proposed test-only ID implementation contract](../docs/family-food/pr10-ff-typed-test-identity-implementation-contract-2026-10-30.md). Read root `AGENTS.md`, [accepted #258 forward amendment](../docs/family-food/pr10-fixture-forward-contract-amendment-2026-10-29.md), [#260 preflight](../docs/family-food/pr10-fixture-forward-implementation-preflight-2026-10-30.md), [#256 ID audit](../docs/family-food/pr10-option-a-historical-input-parity-id-injection-decision-2026-10-29.md) and original [PR #196 archive](../docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json) before review.

**FACT:** 12 trusted Recipe seed modules contain 22 literal normal catalogue composer call sites. `FoodRecipeCatalogueService.id_factory` is unkeyed and mints Recipe/Version/Ingredient/Step; Household/FoodIngredient/MealPlan have separate owners. Planner candidate/member tie-order depends on UUID. Domain UUID constraints **require version 4**; raw uuid5 cannot fit. Proposed typed deterministic v4-shaped IDs are **test-only, predictable tokens**, not production random UUID4, and remain an **unapproved implementation option** requiring explicit owner permission for any production-facing optional service/seed signature change.

**Stop / next:** independently review proposal and doc CI, request owner selection. No code, schema, fixture generation, Planner tie-break/ranking or data source/rights edits; no automatic merge. Existing ordinary seed is not cross-process reproducible by accepted evidence; no new forward fixture PASS. Two currently active independent `APPROVED_IMMEDIATE` source-bound Prep actions, D3 revocation/rollback, Gate2 vertical chain, safe batch and complete portion release remain unproved.

---

# 2026-10-30 — PR10-FIXTURE-FORWARD post-#258 docs-only preflight handoff

**Accepted base:** `main@b73f060196aa2bb042f94395888390e0c338b979` with merged #258 forward technical fixture amendment. Owner directed continuation into the separate **docs-only** [Issue #259](https://github.com/Mitronomik/family-food-os/issues/259). Read [current preflight](../docs/family-food/pr10-fixture-forward-implementation-preflight-2026-10-30.md), accepted [forward contract](../docs/family-food/pr10-fixture-forward-contract-amendment-2026-10-29.md), [#256 ID-seam audit](../docs/family-food/pr10-option-a-historical-input-parity-id-injection-decision-2026-10-29.md), [#254 real negative evidence](../docs/family-food/pr10-option-a-issue252-two-process-no-go-2026-10-29.md) and root `AGENTS.md` first.

**Preflight finding:** two independent real normal-seed Planner runs did not match even one another at full semantic-week digest; normal default composition passes generated UUIDs to candidate/member tie-breaks, and the Recipe-service zero-argument `id_factory` does **not** expose a fully reviewed semantic typed test-only ID mechanism through all nested seed/cross-context owners. The old 21×42 comparator is historical only; a new manifest/week/digest has **NOT** been approved/generated. A proposed current input manifest must be frozen externally before output; runtime UUID binding is separately captured and tie-order checked.

**STOP:** `NO_GO_FORWARD_FIXTURE_IMPLEMENTATION_WITH_CURRENT_UNSTABILIZED_SEED`. Next requires independent review and **new owner-approved architecture/implementation contract** for any changed production-facing seed/composition API; no global UUID patch, Planner tie-break change, score manipulation, snapshot rehydration or automatic merge. Positive 2-event `APPROVED_IMMEDIATE`, D3, Gate2, `SAFE_BATCH_READY` and `PORTION_RELEASE_READY` unchanged.

---

# 2026-10-29 — Issue #257 PR10-FIXTURE-FORWARD docs-only review handoff

**Base:** `main@f29f2279fa92d5b9d2854105007fb124460b4466` after merged PR #256. [Issue #257](https://github.com/Mitronomik/family-food-os/issues/257) authorizes ONLY [the proposed contract amendment](../docs/family-food/pr10-fixture-forward-contract-amendment-2026-10-29.md); owner acceptance and runtime fixture implementation are NOT yet authorized.

**Review this first:** [D2 original decisions](../docs/family-food/pr10-data-recovery-approved-decisions-2026-10-11.md), [Option A](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md), [accepted #256 Decision Gate](../docs/family-food/pr10-option-a-historical-input-parity-id-injection-decision-2026-10-29.md), [Option B](../docs/family-food/pr10-option-b-staged-delivery-gates-2026-10-17.md), [D3 anti-rollback](../docs/family-food/pr10-core-step-eligibility-d3-contract-2026-10-22.md), immutable [PR #196 source](../docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json) and [#254 negative two-run evidence](../docs/family-food/pr10-option-a-issue252-two-process-no-go-2026-10-29.md).

**Proposed narrow contract diff:** replace only historic exact-schedule replay with independently accepted new current-Planner **3-member/7-day/21-event/42-positive-Decimal-Serving** fixture; allow its *technical* D2 replacement proposal without prior `B<A` shared-work proof. Require pre-frozen current input/candidate/seed provenance, then two isolated real Planner/persisted-readback runs with identical exact UUID-free event/role/source/member-Decimal semantics. No seed shopping/forced candidates or fabricated success. Independent selection of two actual eligible `COOK_RECIPE` event tasks still follows, and is *not* presumed; current `APPROVED_IMMEDIATE=0`.

**Stop / decision:** if week unstable or two approved steps absent, no Gate2. Original history and D2 safe-batch scope, D3 current-status/rollback, negative all-UNKNOWN, safe batch and 100% member portion release gates stay; no code/migration/API/Planner change. Independently review docs PR and obtain owner approval/merge before any separate preflight or runtime PR. No automatic merge.

---

# 2026-10-29 — PR10 Option A input parity / test-ID architecture decision handoff

**Current accepted starting main:** `8a096a4f74711d04bcc2abb8ddbf91ce4086ef15` after merged PR #254 negative evidence. **Issue #255** [full docs-only audit and proposed decision](../docs/family-food/pr10-option-a-historical-input-parity-id-injection-decision-2026-10-29.md) is the next scope. Historical raw [PR #196 source archive](../docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json), [Option A contract](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md) and merged [PR #254 evidence](../docs/family-food/pr10-option-a-issue252-two-process-no-go-2026-10-29.md) remain controlling. **Positive Issue #252 is not complete**.

**Verified:** original Actions run `38059374826` actual head `bd464237e7a3c96fc46558dd6f0efd88beea0414`; historical/current pure Planner and fixture-builder SHA identical, service compose request has known list_active vs list_all/filter change. 3 member roles are 3/2/1 per day, derived female/male/female reference energy 2371.790000/2757.490000/2371.790000 kcal, beef exclusion only ordinal3; these are **historical-code reconstruction**, not serialized actual request. Original catalogue 51 active (44 v1/7 v2, 191 Step fingerprints); no original candidate kcal/full IDs/candidate scoring trace. 12 seed modules include 22 composer call sites; `id_factory` is zero-argument and used for Recipe/Version/Ingredient/Step, but no end-to-end injection through their normal composition exists. Additional Household/FoodIngredient/MealPlan owner UUIDs matter.

**Proposed stop:** `NO_GO_TO_POSITIVE_OPTION_A_IMPLEMENTATION_FROM_CURRENT_EVIDENCE`. Need independent Architecture + QA review and explicit owner approval **before** any optional test-only ID passing through production-facing seed/composition signatures. No forced Planner selection, global UUID patch, SQL rewrite, forged snapshot or source change. No automatic merge or fixture runtime. All Gate2, D3, PR10 and safe batch/portion release gates persist.

---

# 2026-10-29 — Issue #252 test-only real Planner two-process NO_GO handoff

**Owner-authorized issue:** [#252](https://github.com/Mitronomik/family-food-os/issues/252); [PR #254 — negative evidence only](https://github.com/Mitronomik/family-food-os/pull/254) on `main@794302534a9f02a8452892aef62375daf0a13de2` (separate [PR #253](https://github.com/Mitronomik/family-food-os/pull/253) state/docs remains open, reconcile only before subsequent acceptance). No merge or next milestone authorized.

**Actual evidence:** [GitHub Actions 40897666121](https://github.com/Mitronomik/family-food-os/actions/runs/40897666121) with two isolated real `PlannerService.generate_authoritative` plus persisted MealPlan readbacks. Full raw [run1](../docs/family-food/evidence/pr10-option-a-issue252-2026-10-29-run1.json) SHA256 `87789288aadfeca6f2a3bd4ec63cb1c69d19630df0d8dce933928224979a53b5`, [run2](../docs/family-food/evidence/pr10-option-a-issue252-2026-10-29-run2.json) SHA256 `b8c90d753447e4781b97f6e3207ca29d8809919c1e1b546ac1813ca3a0d7c4c5`, [report](../docs/family-food/pr10-option-a-issue252-two-process-no-go-2026-10-29.md). Two independent portable week digests `4c1c574c…` and `a7948dcc…`; 0/21, 1/21 matching PR #196 slots. 51/51 canonical Step content parity; 0/51 UUID match. Source, tamper, lint **14/14 PASS**. Standalone real Planner probe deliberately exits 3 on semantic NO_GO; the updated CI performs independent negative-evidence verification and must fail on fake/partial source or an unexpected positive fixture, without treating CI green as Option A PASS.

**Required reading before follow-up:** `AGENTS.md`; this handoff; [Option A implementation contract](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md); original [raw historical source](../docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json); [frozen 21×42](../docs/family-food/pr10-core-option-a-frozen-semantic-reference-proposal-2026-10-27.json); real scripts `scripts/audit_pr10_meta_gate2_fixture.py`, `scripts/pr10_option_a_probe.py`, seeded catalogue composition, seed stages, `backend/app/domain/planner.py`, `backend/app/services/planner.py` and tests.

**Stop:** `NO_GO_CURRENT_UNSTABILIZED_SEED`. Do not infer an inherent impossibility from randomized-ID failure. `id_factory` exists on `FoodRecipeCatalogueService`, not exposed by `create_food_recipe_catalogue_service(engine)` or nested seed chain; archived full historical PlannerRequest parity not demonstrated. Independent architecture/QA review must judge any permitted strictly test-only injection, and explicitly return `NO_GO_OPTION_A_UNACHIEVABLE_AS_SCOPED` if it needs unapproved product changes. No global UUID patch, score/pool overrides, snapshot rehydration or source manipulation. `APPROVED_IMMEDIATE=0`, Gate2, D3, safe-batch/portion gates unchanged. PR #254 is reviewable **only as negative evidence** after exact-head CI; Issue #252 remains OPEN for positive original-week reproduction.

---

# PR #248 integration handoff after merged evidence PR #246 — 2026-10-29

**Accepted `main`:** `36ab339302557aafc2187f9d8a70b035869c8487` after independent [PR #246](https://github.com/Mitronomik/family-food-os/pull/246) 23/23 green CI + merge. Its raw negative 3/21/42 structural PASS vs **0/21 recipe-slot matches** remains authoritative *research evidence*, not Planner defect attribution or source/Prep approval.

**PR #248 focus:** docs-only Option A implementation contract with a bounded **QA-only regression test**. Correct V1 portable catalogue digest is `d19f11a0074d095eaac02fc1d414a1f3d6a5088a884c78d27436984a63023d36` (two independent archived CI receipts); prior `2e04ea18…` was erroneous. Original synthetic 21-event/42-Serving comparator `731ef32e7137740ed5b46a6044a85d8b2f818a847fdc039842460d442df5aeb6` and 110511-byte raw receipt SHA `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec` unchanged. See [contract](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md) and [offline regression test](../backend/app/tests/test_pr10_option_a_process_content.py). Original source archival in PR branch verified by Git blob `e82f147be4f7d1c67fe298ce973a968223910d03`.

**Only next:** inspect integrated ancestry, commit diff and CI; independent contract review + owner #248 merge decision. If historical Planner input parity/ID-factory test-only hook proves impossible, stop and return `NO_GO_OPTION_A_UNACHIEVABLE_AS_SCOPED`. No fixture runtime, eligibility authorization, new recipes or alternate Gate2 PASS.

---

# PR #248 checksum reviewer fix — 2026-10-29

This branch corrects the previously misreported process-content SHA from `2e04ea18…` to **`d19f11a0074d095eaac02fc1d414a1f3d6a5088a884c78d27436984a63023d36`** per the documented canonical two-level hash algorithm. Both independently verified #196/#246 CI receipts give exactly that digest. See [contract](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md) and [QA regression test](../backend/app/tests/test_pr10_option_a_process_content.py). Original UUID-free 21-event/42-Serving week SHA `731ef32e7137740ed5b46a6044a85d8b2f818a847fdc039842460d442df5aeb6` is **unchanged**.

PR #246 has a separate docs/state fix noting owner Option A approval, but remains unmerged until an authorized independent merge. **Next only:** exact-head checks and review #246; then synchronize this PR's `state/*` with the resulting `main`, recheck code/test/diff and obtain explicit owner merge decision. No Planner/Prep runtime or Gate2 advancement.

---

# 2026-10-29 — PR10-CORE-A evidence archive delivered

PR #248 now includes the **complete original PR #196 synthetic JSON** at [docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json](../docs/family-food/evidence/pr196-original-synthetic-fixture-receipt.json), verified after publication: SHA-256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`, 110511 bytes; [README](../docs/family-food/evidence/README-pr196-original-synthetic-fixture.md). The prior archive-blocked entry below is historical. Source retention on PR branch is complete, but historical Planner inputs/ID seeding, independent review, owner merge and Gate2 remain unresolved. Production Planner unchanged; `NO_GO_TO_PR10_CORE_RUNTIME` continues. Next: independent docs-only review and explicit owner merge decision.

---

# 2026-10-29 — PR10-CORE-A evidence retention + Planner input reproducibility handoff

**Task/branch:** PR #248, `docs/pr10-core-option-a-stable-fixture-gate`; [independent review](https://github.com/Mitronomik/family-food-os/pull/248#issuecomment-6491422149); [updated docs gate](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md). Original 21 MealEvents / 42 exact Decimal Servings from PR #196 remain untouched. No runtime changes or merge authorization.

**Verified source:** full PR #196 synthetic raw JSON 110,511 bytes and raw SHA `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`. Artifact ID 11672432141 expires 2026-11-09T14:24:01Z. The *private* user Library backup `/FamilyFoodOS/QA-Evidence/pr196-original-synthetic-fixture-receipt.json.xz.b64` is complete and reversible (base64 decode → xz decompress), but lacks independent GitHub reviewer access; publishing it to the PR was blocked. Require a separate permitted repo/reviewer-accessible archive upload and byte-verification before accepting the contract. **`NO_GO_EVIDENCE_NOT_DURABLY_PINNED`.**

**Fingerprint:** original/current receipts both have 51 same source/ordered Step semantic payloads and distinct all 51 run-local `process_hash` values because `recipe_step_id` is hashed; proposed QA-only UUID-free aggregate fingerprint `d19f11a0074d095eaac02fc1d414a1f3d6a5088a884c78d27436984a63023d36` matches both. This is **not** rights approval or D3 publication. Current `create_food_recipe_catalogue_service(engine)` does not pass the `id_factory` accepted by `FoodRecipeCatalogueService`; nested full seed chain and original PlannerRequest parity are unproven. Stop and request owner decision if Option A cannot reproduce same week through the untouched real PlannerService.

**Next only:** finish repository/reviewer-accessible evidence archival, independently pin historical seed/Planner inputs, then Docs CI and independent re-review/owner merge decision. No automatic fixture implementation, production tie-break changes, eligibility upgrades or PR10-A. `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME` persists.

---

# PR10-CORE-A — stable synthetic fixture Implementation Contract Gate handoff — 2026-10-27

**Accepted base:** `main@3c4645a27d675bb4464c913785aef3cd88de8681`, merged PR #244; PR #246 was still open at the historical 2026-10-27 snapshot (now **merged 2026-10-29** as negative drift evidence); PR #242 closed. **Current Issue #247**, branch `docs/pr10-core-option-a-stable-fixture-gate`. Owner explicitly approved **Option A**, not changing production Planner or Gate2 criteria. [Docs-only gate](../docs/family-food/pr10-core-option-a-stable-fixture-implementation-contract-2026-10-27.md) + [portable reference proposal (21 events/42 Decimal Servings)](../docs/family-food/pr10-core-option-a-frozen-semantic-reference-proposal-2026-10-27.json).

**Anchors:** original accepted PR #196 artifact SHA256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec`, old generated-ID semantic `2d6cb581…`, **portable ID-free historic digest `731ef32e7137740ed5b46a6044a85d8b2f818a847fdc039842460d442df5aeb6` (recomputed)**; current PR #246 reconstructed portable digest `1db25794…`, real 0/21 matching schedule slots. The Planner score tie-break depends on `RecipeVersion UUID.hex`; solely blaming it is **unproven**. Test-only fixture source/ID seam must NOT mutate Planner or fake/rehydrate persisted MealEvents as if generated. Requires real PlannerService + persisted readback twice with identical original 21 source/roles and exact member Ordinal Decimals.

**Next ONLY:** exact-head Docs CI, independent review of source fixture/reference trust and dependency/rollback/tamper matrix, owner merge decision. **AFTER contract merged**, separately authorize test-only fixture implementation; if service/seed cannot preserve original semantics, STOP and request explicit owner decision, never swap to Option B silently. After proven fixture, independent QA reviews two R2-E/R3-B source actions and D3 publishing/read/anti-rollback. `APPROVED_IMMEDIATE=0`, PR10-A/Gate2 blocked, real-family batch/portion gates unmet. No migrations, source mutability, new Planner algorithm or automatic merge.

---

# PR10-CORE — scalable source-step triage handoff — 2026-10-23

**Accepted base:** `main@5e5ee82f90a5f0f3103f96b09ac7a6d166565e3b`, #240 merged. **Current Issue #243**, branch `research/pr10-fixture21-action-class-triage-2026-10-23`. [21-event report](../docs/family-food/pr10-fixture21-action-class-review-2026-10-23.md); [87-step machine evidence](../docs/family-food/pr10-fixture21-action-class-triage-2026-10-23.json). PR #242 is an **unmerged concurrent** research PR; do not import it as main. This task is the owner's approved one-time research-strategy shift, *not* changed Gate2 criteria.

**FACT:** historical synthetic 2026-09-14..20 week has 21 distinct `COOK_RECIPE` recipe codes; all resolved to accepted source publication manifests and DC4 historical version IDs. 87 ordered steps inventoried and recomputed for PR #244 reviewer P2 (2026-10-27): triage 31 literal numerals, **35 heat/hot-state**, 17 ambiguous/compound, **4 other** source texts. The wheat-milk-porridge Step 2 «довести смесь до кипения» now correctly flags heat; full regex literals and regression cases are pinned in the JSON. Regex/heuristics do not grant eligibility. Selected 2 lower-complexity nonthermal first steps in different historical meal events: 2026-09-18 cottage cheese 54-1т rubbing `TVOROG_5`; 2026-09-19 corn groats porridge 54-1к sorting/rinsing `CORN_GROATS`. Actual fixture current MealEvent ID, Step IDs/hashes and member Decimal Servings not proven by summary; no physical capacity or source-process review. `APPROVED_IMMEDIATE=0`, `NO_GO_TO_PR10_CORE_RUNTIME`.

**NEXT ONLY:** exact-head Docs CI and independent review of this five-file proposal; no self merge. If accepted, separately authorize **one named independent Domain/QA two-step process/scale review** and exact current fixture re-pin, then D3 trusted publisher/read implementation with rollback-proof status, then PR10-A authorization (separate bounded task). Reject absent evidence; no new arbitrary recipe hunt, invented heat/water quantities, storage/freezer, Pantry writes, runtime/migrations, API/PDF/PWA/Gate2. Prior R3-C/R2-B NO-GO and safe-batch/portion-release gates unchanged.

---

# PR10-CORE exact two-step applicability NO-GO — source and publication handoff — 2026-10-23

**Accepted main:** `22a7f2ab9d94fe395739f0691e5fff3ba3928594`, merged #238. **Current:** Issue [#239](https://github.com/Mitronomik/family-food-os/issues/239), branch `research/pr10-core-two-steps-go-no-go-2026-10-23`. Files: [source/process/scale review](../docs/family-food/pr10-core-two-step-source-process-scale-review-2026-10-23.md), [JSON evidence](../docs/family-food/pr10-core-two-step-source-process-scale-decision-2026-10-23.json), [bounded publisher/reader acceptance](../docs/family-food/pr10-core-two-step-publisher-reader-acceptance-2026-10-23.md).

**FACT:** two original R3-C salmon and R2-B pollock first-step Russian strings match accepted manifests; primary School2022 PDF text provided original process corroboration, not independently hashed source bytes or successful web screenshot. Historic exact net onion projections: salmon `57.9846008g`, pollock `284.940912g`; **research-only** quantities, NOT approved kitchen execution. Salmon first step is compound, the oil sauté/tray split unverified; pollock blanching scale/source home protocol unresolved; original PDF subsequent milk-level says fraction of **tray** height while published R2-B subsequent step says **fish** height — source publication discrepancy **not repaired here**. No qualified independent QA approval; `APPROVED_IMMEDIATE=0`, `NO_GO` to publication/runtime.

**Next only:** exact-head docs/static CI and independent review; owner merge decision. Before any PR10-A, qualified reviewer must assess these two **entire immutable steps** against a newly pinned actual Gate2 fixture/scale, Data-owner must separately resolve process source discrepancy, and future publisher/reader with release-independent monotonic revocation authority must be independently approved + tested. No automated positive from no-digit heuristic. Retain `NO_GO_TO_PR10_CORE_RUNTIME`, `PR10-FD-META=BLOCKED/TIME_UNRESOLVED`, `SAFE_BATCH_READY` / `PORTION_RELEASE_READY` unmet. Do not reopen arbitrary source hunt, start runtime or merge automatically.

---

# PR #238 — anti-rollback reviewer correction handoff — 2026-10-22

[PR10-CORE-D3 contract](../docs/family-food/pr10-core-step-eligibility-d3-contract-2026-10-22.md) now requires rollback-resistant **current eligibility status** outside any locally revertible release/package. Every step admission must affirmatively check revocation status and a monotonic policy floor, even after deploy rollback. Authority unavailable/stale, record revoked or reader too old to check => fail closed, **zero executable tasks**; historical Prep snapshots remain auditable but not current. Adversarial acceptance: `approved A → revoked B → rollback to A → no executable task`; old reader must be blocked/disabled by deployment guard if it cannot enforce this. No database/network service was chosen in this docs correction; a later bounded publisher/reader contract must prove its trust/deploy/rollback semantics.

**Next:** exact-head docs/static review and independent PR #238 review; owner merge decision only. Two review-queue candidates remain `PENDING_INDEPENDENT_REVIEW` with **zero approvals**. `NO_GO_TO_PR10_CORE_RUNTIME`, `PR10-FD-META=BLOCKED/TIME_UNRESOLVED`, safe-batch/portion-release gates unchanged. Do not initiate source publication, runtime, migrations, Gate2 or automatic merge.

---

# PR10-CORE-D3 — reviewed RecipeStep source/read policy handoff — 2026-10-22

**Accepted base:** `main@04da57bd02df493336036ec1f52b9df626c721ab` (#236 merged). **Current Issue #237** branch `docs/pr10-core-step-eligibility-d3-gate`: [proposed D3-style publisher/read contract](../docs/family-food/pr10-core-step-eligibility-d3-contract-2026-10-22.md), [two-entry evidence queue](../docs/family-food/pr10-core-step-eligibility-review-queue-2026-10-22.json).

Both historic 2026-09-16 LUNCH salmon and DINNER pollock Russian first steps are source-matched but **unapproved** as executable; entire instructions include blanch/saute processes whose scale/operational adequacy must receive independent review. New proposed trusted read path delivers separately reviewed immutable `NO_NUMERIC_DIRECTION` and **independent same-day actionable applicability**; missing/revoked/mismatched authority => unresolved, NEVER automatic task. No accepted payload/reader/runtime currently exists. Historical MealEvent/Step UUIDs are disposable fixtures; next curation task must independently re-pin actual current Gate2 fixture, not trust code-only matching.

**Next ONLY:** static docs/scope/links/CI, independent review and owner merge decision. If this gate is accepted, request **one bounded exact-two-step curation/publication proof** with independent reviewer, D3 reader and actual source/Serving/scale pins before PR10-A. A failure returns a scoped `NO_GO`; do not start source hunting. `NO_GO_TO_PR10_CORE_RUNTIME`, `PR10-FD-META=BLOCKED/TIME_UNRESOLVED`, separate SAFE_BATCH / PORTION_RELEASE gates unchanged; no auto runtime, data/schema/migration, PDF, Gate2 or merge.

---

# PR10-CORE-PREFLIGHT — bounded source/three-table handoff — 2026-10-20

**Base:** `main@094ded5edfa13874bf63f1bc3b83e18c9218dc67`, merged PR #234. **Current Issue #235**, branch `research/pr10-core-positive-preflight-2026-10-20`, [preflight report](../docs/family-food/pr10-core-positive-preflight-2026-10-20.md) and [receipt JSON](../docs/family-food/pr10-core-positive-preflight-evidence-2026-10-20.json).

The accepted historical PR #196 three-member MealPlan evidence (21 events, 42 Servings) and subsequent source review pin **two** distinct `COOK_RECIPE` events on 2026-09-16: salmon/tomato lunch and pollock/milk dinner. Their first Russian source steps exactly match currently read accepted manifests; historical step IDs/hashes and member Decimal amounts are in receipt. **These are NOT executable authorized tasks.** Independent versioned step classification + process/scale suitability and (if new policy data/read) D3 publisher/reader contract are missing, and current accepted Gate2 fixture must be independently re-pinned for future execution. Therefore `NO_GO_TO_PR10_CORE_RUNTIME`, not global NO_GO. Existing three-table concept supports ungrouped same-day per-event tasks without new enum; no schema implemented, migration head 0043.

**Next only:** exact-head docs and links/format verification, independent review, owner merge decision. Any follow-on source-classification review is separately authorized; **no automatic PR10-A/B/C, new table, PDF, Gate2, PWA or safe freezer operation**. `PR10-FD-META=BLOCKED / TIME_UNRESOLVED`, release batch/serving gates unchanged.

---

# PR10-OPTION-B-STAGED-GATES — independent review handoff — 2026-10-17

**Accepted base:** `main@1c78bf033fecacf87ce62adc35a8bd34a33f4d11` (merged #233). **Owner approved PR10 Option B later in project chat on 2026-10-17**; the exact quoted instruction and its limited authorization are transcribed in [Issue #220 comment #6233466777](https://github.com/Mitronomik/family-food-os/issues/220#issuecomment-6233466777), **not** originally typed on GitHub. It authorizes one docs-only amendment PR, not immediate runtime or merge.

**Current branch:** `docs/pr10-option-b-staged-delivery-gates-2026-10-17`. [New contract](../docs/family-food/pr10-option-b-staged-delivery-gates-2026-10-17.md) proposes two non-interchangeable gates: technical **Gate2** needs >=2 different `COOK_RECIPE` events with genuine Russian reviewed executable same-day preparatory tasks and exact Decimal Servings, explicit UNKNOWN plus all-UNKNOWN NO-GO, full Planner → Shopping → Prep → PDF chain; **PR10-BATCH/SAFE-REUSE** remains mandatory before any real-family, consumer or paid release, with safe source/policy/time/batch/quality and confirmed-stock/execution boundary. Gate3 may demonstrate honest partial Prep UX, not freezer functionality. Historical PR10 three-table persistence and D2/D2-FD/D3 retained. Controlling document pointers adjusted in PR10-ARCH/FD-ARCH/D1-D3/master-roadmap/PR10 addendum.

**NEXT ONLY:** exact-head docs/link/format/scope checks, independent review, owner merge. Only **after** merged new contract + explicit bounded authorization may Codex prepare PR10-CORE positive-data/schema preflight; a NO-GO remains a blocker, never fake tasks. Keep `PR10-FD-META=BLOCKED/TIME_UNRESOLVED`; real-family/paid use additionally requires an **independently reviewed, versioned measurable `PORTION_RELEASE_READY=PASS`**, including every recipe-based member Serving in a complete 7-day three-member fixture, source-backed applicable physical evidence, and fail-closed unsupported member scenarios. A risk acknowledgement alone is **NO-GO**. No Planner/runtime/Prep migration/PDF/PWA work or automatic merge.

---

# P1-PLANNER-SERVING-POLICY-SOURCES — research-only source decision handoff — 2026-10-17

**Base:** merged #231 `main@702064b85e8f8d8decbd519a04b8d4204246dd5d`. **Current Issue #232**, branch `research/planner-serving-policy-sources-2026-10-17`; source applicability [Markdown](../docs/family-food/planner-serving-portion-policy-sources-2026-10-17.md) / [JSON](../docs/family-food/planner-serving-portion-policy-source-assessment-2026-10-17.json). External source research found enacted `СанПиН 2.3/2.4.4282-26` (2026-09-01) replacing `3590-20` and institutional child age/dish portion tables; adult regional Rospotrebnadzor material describes conditional food-group portions, **not a maximum completed recipe serving**. School MR 2.4.0179-20 (2026 revision) has different category endpoints; sources must not be reconciled by guessed averages. Source bytes/version/policy owner and actual member+form+scale mapping are **not** independently accepted. Any child's school-egg-breakfast contextual pilot is a **proposal for owner choice**, not an automatic task or published policy.

Next: verify exact-head Docs CI and independent PR review; human owner must separately approve/reject a single scoped source-ownership/applicability pilot. `RESEARCH_READY=false`, `RUNTIME_READY=NOT_EVALUATED`, Option A/B unapproved; no Planner/Pantry/Prep/Recipe/Catalogue runtime, new numbers or Gate2 work. `PR10-FD-META=BLOCKED / TIME_UNRESOLVED`; no autonomous merge.

---

# P1-PLANNER-SERVING-RESEARCH — handoff after merged #229 — 2026-10-17

**Accepted base:** `main@3c5663b3b87f6f9f83b511d8a9e465a9bc85e60d` (#229 merged). **In-progress independent evidence review:** [Issue #230](https://github.com/Mitronomik/family-food-os/issues/230), branch `research/planner-serving-readiness-after-229`, [readiness report](../docs/family-food/planner-serving-research-readiness-2026-10-17.md) and [JSON pins](../docs/family-food/planner-serving-research-evidence-2026-10-17.json). Three historical DC4-eligible School2022 recipes have pinned original output/manifest energy, but **not** accepted person/context physical portion policy or proved arbitrary serving-scale applicability; hence bounded `NO_GO`, not `RESEARCH_READY`. Historical DC4 three-member 21-event/42-serving Planner proof is **not** full-week strict `RUNTIME_READY`; no new fixture executed.

Next: exact-head Docs verification, independent review and owner merge decision only. **Do not** select Option A/B, implement strict Planner or publish fabricated norms. After accepted evidence, owner must separately decide whether/how to source and review an applicable, versioned physical portion-feasibility policy and a one-event research fixture. Keep historical Planner, FoodRecipe, Shopping, PR10-FD-META/TIME_UNRESOLVED and Gate2 unchanged.

---

# PR #229 — P2 findings addressed in documentation — 2026-10-17

PR #229 on `docs/planner-serving-plausibility-gate` now distinguishes **independent physical feasibility** (`PASS_REVIEWED_FEASIBILITY` only with applicable reviewed policy and verified final edible yield) from optional **Household user preference** (`MATCHES_USER_PORTION_PREFERENCE` never promotes unknown to PASS). Two readiness levels are specified: `RESEARCH_READY` for at least one source-backed positive member/event scenario plus negative control, and `RUNTIME_READY` for a **complete deterministic seven-day three-member fixture** whose every planned recipe-based Serving passes reviewed physical feasibility. Missing proof/unsatisfiable week => `NO_GO`, no partial writes or strict activation. **No fixture proof has been run**, no runtime or accepted policy version was changed; Option A/B, source/policy owner and full-week evidence remain pending explicit approval. Keep PR10-FD-META/TIME_UNRESOLVED and Gate2 blocked. Reverify exact HEAD and request independent review, no autonomous merge.

---

# P1-PLANNER-SERVING-CONTRACT — post-#227 product-quality policy review — 2026-10-17

`main@65c3aaeee8376a14a80af29c1a0fc6d0b5145c5b` includes merged #227 (exhaustive source-verified Planner candidate composition and corrected V2 test adapter). Current Issue [#228](https://github.com/Mitronomik/family-food-os/issues/228), branch `docs/planner-serving-plausibility-gate`, [draft contract](../docs/family-food/planner-serving-plausibility-contract-2026-10-17.md).
Planner v0.4/v0.5 selects recipes by score **before** computing individual `allocated_kcal/kcal_per_base_serving`, potentially physically enormous portions. Docs proposal requires reviewed final cooked output form and member-context bounds, per-member feasibility before selection, explicit UNKNOWN, no calorie clipping or fake kcal, and separate source-read/policy gates. **No runtime, no source/policy publication, no schema or Gate1/Gate2 switch.** Missing Household profile/under-3 fallback stays separate in Issue #225. After owner review, authorize one bounded data-readiness receipt only if specific evidence/acceptance prerequisites are agreed; no automatic merge or feature implementation. FD-META remains BLOCKED/TIME_UNRESOLVED.

---

# AUDIT-PLANNER — post-#226 test contract reconciliation — 2026-10-17

`main@2e2707349b1c677468e33aadd1a4d8cc411ce5ec` includes merged #226 operational placeholder fail-closed fix. PR [#227](https://github.com/Mitronomik/family-food-os/pull/227) implements exhaustive, source-backed candidate enumeration; original `_Recipes` test adapter in `test_step10b_planner_mealplan_v2.py` used only `list_active(limit=200)`, causing Nutrient registry V2 and Partial nutrition profiles CI failures. Updated adapter to `list_all()` returning active recipe, extended focused CI to execute the integration test. Branch reconciled with accepted main; no production Planner revert to bounded list.
Await exact-head focused + both V2 workflows, independent review, then owner merge. Source-specific cooked-food freezing remains **BLOCKED/TIME_UNRESOLVED**. Further audit tracks tracked separately in [Issue #225](https://github.com/Mitronomik/family-food-os/issues/225); no source/safety/Planner serving or Pantry contract changed.

---

# AUDIT-OPS-SAFETY — post-#224 safe operational scripts handoff — 2026-10-17

Confirmed #224 merged to `main@2de47a9bc5df78824a7596ac1614d4e33d556daa`; its exact-head research proof remains `FD-META=BLOCKED`/`TIME_UNRESOLVED` and **does not enable cooked-food freezing runtime**. Audit Issue [#225](https://github.com/Mitronomik/family-food-os/issues/225) tracks Planner/Pantry/source-snapshot/release follow-up. This branch changes only five unsupported TODO operational scripts to fail explicitly with exit 78, focused safety tests/CI, and these state headers. Do not conflate this with functional startup or backup/restore support.
After independent review/merge, prioritize a separately scoped Planner candidate-admission reliability investigation, then require owner-approved source-backed serving/missing-profile rules before modifying the Planner optimizer. Pantry `consume` is actual-use accounting, **not a food safety recommendation**. No unapproved contract/gate move, no auto merge.

---

# PR10-FD-META — finished goulash source + two-event research handoff — 2026-10-13

`main@89b13a61fbfb8bb6246b7fb39ad8b3a1a3acf352` (#222 merged). Issue #223 / `research/pr10-fd-meta-goulash`. Read [FD-ARCH](../docs/family-food/pr10-finished-dish-first-amendment-2026-10-12.md), [source review](../docs/family-food/pr10-fd-meta-goulash-source-review.md), [source evidence](../docs/family-food/pr10-fd-meta-goulash-source-evidence.json). Target = already source-verified `SCHOOL2022_54_2M_BEEF_GOULASH`, not a new catalogue import.
Research-only `scripts/audit_pr10_fd_meta_goulash.py` uses accepted temporary SQLite seed and `MealPlanService.create_plan_revision` to pin two different MealEvents to the same current RecipeVersion while preserving 7-day schedule, exact Decimal Servings and source step hashes; focused tamper tests / workflow must pass. External US stew/leftover and regional RU category advice is **unapproved research only**; no cooking/freezing/source rights assumptions promoted. **FD-META=BLOCKED, TIME_UNRESOLVED**, D2 fixture untouched and D3 reader/PR10 runtime unauthorized.
Next after review: explicit owner/data-policy decision resolving source-specific batch capacity, cooling/storage/thaw/reheat, jurisdiction and time authority, not another arbitrary scan. Do not merge autonomously.

---

# PR10-FD-ARCH — source-safe cooked-dish-first amendment handoff — 2026-10-12

Main `09e9f3fd670aa40e1f0efdfb9d1173538503640c`; #219 merged. Issue #221; proposed docs-only [Finished-Dish-First amendment](../docs/family-food/pr10-finished-dish-first-amendment-2026-10-12.md). Read root/scoped AGENTS, [PR10-ARCH](../docs/family-food/pr10-prep-freezer-implementation-contract.md), [roadmap](../docs/family-food/master-roadmap.md), approved [D1-D3](../docs/family-food/pr10-data-recovery-approved-decisions-2026-10-11.md) and new amendment. Product direction approved; detailed release/contract changes not accepted until independent review + merge.
Proposed plan: source-reviewed **fully cooked dish** once for >=2 MealEvents, Decimal member portion accounting, safe cool/store/thaw/reheat, no invented freezer eligibility; PrepPlan is an immutable proposal, **not PreparedBatch inventory**. Confirmed stored stock + consumption need another reviewed cross-context/migration contract; no legacy ProductionBatch reuse. Existing B<A changes are explicit proposal, not a silent waiver. **Next only after merge:** bounded PR10-FD-META source/policy case. No runtime, production data changes, migration, Gate2 switch or autonomous merge.

---

# PR10-EXT-PAIR — external pair gate handoff — 2026-10-12

**Main after #217:** `162ce34e1b4e96099c51f6e547531d414b5414cf`. Current Issue #218 / `research/pr10-ext-pair-pilot`. Read [exact source card review](../docs/family-food/pr10-ext-pair-source-review.md), [machine pins](../docs/family-food/pr10-ext-pair-source-evidence.json), approved D1-D3 and PR10-ARCH. Two ForkRecipe records + UniTools sample checked; no production write.
**Outcome:** `NO_GO_FOR_PR10_META_THIS_EXACT_EXTERNAL_PAIR`; still no verified jointly executable raw-onion stage or valid `B<A`. Next: independent review of this docs-only receipt, then explicit owner direction (curated evidence package vs formal scope change proposal). **Do not** start another pair search, Prep runtime/PDF, Gate2, migrations or autonomous merge.

---

# PR10-S1-PAIR — documentation handoff — 2026-10-11

**Accepted main:** `35d0787709d175fd11b8dece044854aa2a0b56f9`, #215 merged. Issue #216, `research/pr10-s1-onion-pair-gate`. Read [S1 review](../docs/family-food/pr10-s1-pair-review.md), [evidence](../docs/family-food/pr10-s1-pair-evidence.json), approved D1-D3 and PR10-ARCH.

Result: `NO_GO_NO_VERIFIED_TWO_RECIPE_DICED_RAW_ONION_STAGE`. Bounded manifest review did not prove same source-backed unheated diced intermediate output for two published recipe versions; NCHFP process guidance not an approved RecipeVersion pair. Stop recurring word-matching. Future specific curated recipe source/rights publication scope needs separate decision/review. PR10-META BLOCKED and PR10 runtime/PDF/Gate2 unauthorized. No autonomous merge.

---

# PR10-SOURCE-SHORTLIST — docs/evidence handoff — 2026-10-11

**Base:** `main@1b928b6583688e73f5933e702a30ebf6ffb12824` (#214 merged). Issue #213, branch `research/pr10-source-shortlist`. Read [review](../docs/family-food/pr10-source-shortlist.md), [approved decisions](../docs/family-food/pr10-data-recovery-approved-decisions-2026-10-11.md), PR10-ARCH and root/scoped AGENTS.

Exactly three NCHFP vegetable form/process families scoped. Public source methods are usable as research citations, not authoritative published recipe-stage bindings or implicit reproduction rights. No independently verified paired RecipeVersions, actual household prep session, provenance chain, or B<A; PR10-META BLOCKED. S1 diced onions suggested only for a separately bounded exact recipe-pair check after this PR's independent review. No autonomous merge, schema, fixture substitution, Prep runtime or PDF.

---

# PR10-DATA-RECOVERY — D1/D2/D3 decision handoff — 2026-10-11

**Base:** `main@700bdea2c9a08e3cb250aa6a9d65e01e76139a12`, #212 merged. Explicit user approval: D1=yes, D2=yes, D3=yes. See [decision record](../docs/family-food/pr10-data-recovery-approved-decisions-2026-10-11.md) and [proposal](../docs/family-food/pr10-data-recovery-proposal.md). Docs branch `docs/pr10-recovery-approved-decisions` requires independent review and merge, never autonomous merge.

Next authorized bounded source/rights review: at most three candidate prep-stage families, no speculative source authority, no automatic fixture substitution. Return NO-GO when needed. PR10-META remains BLOCKED; no PR10-A/B/C, PDF, migration, runtime or new source publication. Keep root/scoped AGENTS, latest roadmap/addenda and PR10-ARCH invariant.

---

# PR10-DATA-RECOVERY — proposal handoff — 2026-10-11

**Base:** `main@42b76adaed10a3a9b10e8600f71a5d1084b8fbbe` (#210 merged). Issue #211, branch `docs/pr10-data-recovery-proposal`. Read [bounded proposal](../docs/family-food/pr10-data-recovery-proposal.md), PR10-ARCH, latest roadmap/addenda and root/scoped AGENTS.

**Outcome proposed, not authorized:** bounded source-backed curation, explicit source/rights/form/safety/Decimal net B<A proof; only after acceptance may user approve a different Gate2 fixture and separate cross-recipe stage-publication/read-path contract. PR10-META stays BLOCKED; no PR10-A/B/C, PR10-PDF or Gate2 execution, migration, Pantry changes or AI/Retail. D1/D2/D3 await independent review and user approval; no autonomous merge.

---

# PR10-META-FORM — independent source review handoff — 2026-10-11

**Base:** `main@0a45188f79cf2eecdbd476715882e0f7cb97e4d6` (#208 merged). Issue #209, branch `docs/pr10-meta-form-source-check`. Read root/scoped AGENTS, current-focus, PR10-ARCH and [new form review](../docs/family-food/pr10-meta-form-source-review.md) with [JSON receipt](../docs/family-food/pr10-meta-form-source-evidence.json).

Exact School2022 SHA256 `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d` is pinned in R3-C/R2-B; the accepted salmon first step omits pre-blanch cut, pollock explicitly shreds. An external 2021 PDF candidate was found, but its bytes/source identity were not validated. Verdict `UNKNOWN_SOURCE_FORM_NOT_INDEPENDENTLY_VERIFIED`; PR10-META stays BLOCKED. Do NOT append recipe steps, publish shared stage, permit holding/freezing, or start PR10-A/B/C/PDF/Gate2.

Next after review: obtain byte-identical School2022 source/card and decide YES/NO/UNKNOWN. If not available, stop and request explicit approved alternative source/fixture strategy. No autonomous merge.

---

# PR10-META-ONION — two source-backed blanch steps, unapproved shared stage — 2026-10-11

**Base:** `f30a756476067ca99f66c71610aa80347286be7b` merged PR #206. Current docs-only Issue #207 branch `docs/pr10-meta-onion-blanch-evidence`. Read root/scoped AGENTS, current focus, accepted PR10-ARCH, [merged publication feasibility](../docs/family-food/pr10-meta-publication-path-feasibility.md), [new onion report](../docs/family-food/pr10-meta-onion-blanch-preflight.md) + [exact JSON receipt](../docs/family-food/pr10-meta-onion-blanch-evidence.json).

Wednesday 2026-09-16 lunch salmon tomato vegetable event `a3bd9a18-5ed6-4447-8a13-1b7b9416c45f`, RecipeVersion `155f5283-2f2a-4487-83ac-895877197b45`; dinner pollock in milk `bf60e784-bd3e-4d62-96dd-54318fd5920c`, RecipeVersion `16a04325-d532-45f6-82ca-2f30630467a6`. Their published R3-C vs R2-B source first steps explicitly blanch `ONION_BULB_FRESH` but text/step hashes differ, salmon onion input cut UNKNOWN while pollock shredding explicit. Two variants of **one** School2022 source PDF. Distinct downstream sauté vs fish-and-milk cooking. Common safe output stage, concurrent prep session/hold and physical operation saving not proven.

Decision CANDIDATE/REVIEW_REQUIRED only, `PR10-META=BLOCKED`. No shared_work_group_key, new stage metadata, recipe publication/migration, pantry writes or Prep/PDF runtime. Docs link/scope/whitespace exact-head CI before re-review. If accepted, target a single original-card exact cut/form compatibility YES/NO decision; if no evidence, return pair BLOCKED and seek separately approved source/fixture strategy. Do not merge autonomously.

---

# PR10-META-PUBLICATION — recipe-stage source authority feasibility handoff — 2026-10-11

**Base:** `main@506e4c9f6f493bf2c91ce698a2d6c2eee0a413cb` (#204 merged). Current docs-only Issue #205 / branch `docs/pr10-meta-publication-path-gate`. Start with `AGENTS.md`, `state/current-focus.md`, accepted PR10-ARCH, [publication feasibility](../docs/family-food/pr10-meta-publication-path-feasibility.md), [machine matrix](../docs/family-food/pr10-meta-publication-path-feasibility.json), [accepted stage preflight](../docs/family-food/pr10-meta-reviewed-stage-authority.md), `backend/app/services/food_recipes.py` append version and `backend/app/domain/food_recipes.py` RecipeStep contracts, R3-D frozen original source cards.

**Exact two-event example:** Tue 2026-09-15 ragout lunch `cf0e3fe3-4c59-4447-9fbd-7a9e19c6ff49`, RecipeVersion `063694fb-92cf-4731-adf6-041d36a532e4`; pea soup dinner `d000a213-d169-4f10-a2ad-08180f40aea6`, RecipeVersion `116e25fa-12f3-4926-8a2a-7aa2cf99bb9c`. Soup original source includes explicit sort/peel/wash preamble, published steps compressed; ragout source only says prepared carrot/onion with fine chop, no independent equivalent wash/peel provenance.

**Three options:** A immutable sidecar currently **not** runtime authoritative, B source-reviewed per-recipe immutable append mechanically available but soup-only process correction cannot clear cross-recipe threshold, C shared-stage registry/retrieval requires a **new reviewed implementation/data publication contract**; no silent new Prep table. **PR10-META BLOCKED**, no PR10-A/B/C, source data mutation, migrations, PDF or household Prep. Follow-up: independently verify source evidence covering both processes and actual shared physical work B<A before selecting any publication route; independently review PR and docs CI; no autonomous merge.

---

# PR10-META-DATA — source/stage authority decision handoff — 2026-10-10

Accepted base `main@577bbeab86ba77f1d05ae8c6a4cabd042e98d05d`, PR #202 merged. Current Issue #203, branch `docs/pr10-meta-reviewed-stage-authority-current`; read root `AGENTS.md`, `state/current-focus.md`, accepted PR10-ARCH, [reviewed stage preflight](../docs/family-food/pr10-meta-reviewed-stage-authority.md), [evidence JSON](../docs/family-food/pr10-meta-reviewed-stage-authority.json), [PR #202 same-day pair](../docs/family-food/pr10-meta-same-day-pair-evidence.json), R3-D primary source card 2.11/1.16.

Tuesday 2026-09-15 lunch event `cf0e3fe3-4c59-4447-9fbd-7a9e19c6ff49` ragout RecipeVersion `063694fb-92cf-4731-adf6-041d36a532e4`, dinner `d000a213-d169-4f10-a2ad-08180f40aea6` pea soup RecipeVersion `116e25fa-12f3-4926-8a2a-7aa2cf99bb9c`. Same CARROT/ONION_BULB_FRESH codes; source MR1.16 preamble **does** require clean/peel/wash but published consumer recipe step omits distinct stage. MR2.11 only says prepared onion/carrot and requires fine chop; different source RecipeSteps and internal water/sauce splits. No reviewed shared-output form identity or real net reduction after splitting/holding/cleanup, no pinned same prep session.

Proposed `ReviewedPrepStageBindingV1` only as **future reviewed source publication**, not production schema; accepted three Prep tables unchanged. Source-specific safety unknown, keep `PR10-META=BLOCKED`, PR10-A/B/C, PDF and Gate2 unauthorized. Docs CI and independent review required; do not merge autonomously. Next only if accepted: scope separate source/recipe-process authority publication review, possibly immutable RecipeVersion correction, before runtime.

---

# PR10-META-ALTERNATIVE — same-day raw-vegetable candidate handoff — 2026-10-10

**Base:** `main@9a8e978c5aecb5c5390e9189acb0a0536f05e426`, merged PR #200. Current docs-only Issue #201 and branch `docs/pr10-meta-same-day-pair-audit`. Read root/scoped AGENTS, accepted PR10 contract, [alternative audit](../docs/family-food/pr10-meta-same-day-pair-audit.md), [machine receipt](../docs/family-food/pr10-meta-same-day-pair-evidence.json), accepted [R3-D source cards](../data/curation/r3d-final-dc3-batch-gate/frozen-batch.json) and merged [safety NO-GO](../docs/family-food/pr10-meta-safety-source-scope.md).

Accepted #196 artifact JSON SHA256 `6c157ddead856ca2d109a698f221fc89472fda897c8f6473ceea0672afed04ec` was directly checked; 7 days with 3 MealEvents each produce **21 unordered same-day pairs**, **0 matching exact RecipeStep hashes**. Select Tue lunch `cf0e3fe3-4c59-4447-9fbd-7a9e19c6ff49` ragout and Tue dinner `d000a213-d169-4f10-a2ad-08180f40aea6` pea soup; both use CARROT/ONION_BULB_FRESH/POTATO but source directions differ and stage-specific butter/water distribution is unproven. Potential common raw veggie wash/peel is research only; no shared ready-to-cook action or action savings approved; MealPlan does not pin exact prep/use times or safe holds.

**PR10-META remains BLOCKED.** No PR10-A/B/C, migration, source publication or PDF. Verify docs-only CI, source-link scope and independent review; if accepted, next bounded source-authority/metadata publication contract can review **only** raw-vegetable prep stage equivalence and direct food-state evidence rather than more string matching. No autonomous merge.

---

# PR10-META-SAFETY — official guidance scope and pair NO-GO — 2026-10-10

**Accepted base:** `326480f42aa5f3bada5398a369eb75003d6cceaa`, merged #198. Current docs-only Issue #199, branch `docs/pr10-meta-safety-source-scope`. Read `AGENTS.md`, `state/current-focus.md`, PR10-ARCH and META decision, [two-event source preflight](../docs/family-food/pr10-meta-shared-process-preflight.md), [new source-applicability report](../docs/family-food/pr10-meta-safety-source-scope.md) plus its [JSON matrix](../docs/family-food/pr10-meta-safety-source-scope.json).

**Source facts:** Fri SCHNITZEL event `ece787f4-ac81-4390-b57f-211c220b02a9`, Sat BITOCHEK `63c2c701-ce68-4637-8a96-07252d32fde5`. Identical source first step prepares *raw beef mixed with milk-soaked bread*; source steps 2 shape different products. Official Rospotrebnadzor general minced-meat advice and prepared-product advice, and USDA general raw ground-beef storage/cooking guidance, **do not clear that exact raw composite through Friday→Saturday**. Fixture has dates, no cooking/holding clocks or cold-chain state. Product-ready action saving is not proven. Document **case NO-GO**, `PR10-META=BLOCKED`, without inventing storage/defrost/freezer numbers.

No production code/migration/seed/API changes; no PR10-A/B/C or PDF. After docs CI and independent review, next separate evidence task could rank a different actual 2-event pair requiring same-day preparation instead of indefinite repetition of an unsafe overnight assumption. No merge autonomously.

---

# PR10-META-SHARED — source process preflight review handoff — 2026-10-10

Merged base `main@c73f8a935a1c8ab39d1897310ed326005d0b68fd` (#196). Current docs-only Issue #197 / branch `docs/pr10-meta-shared-process-preflight`. Read root/scoped AGENTS, accepted PR10-ARCH, merged PR10-META blocked decision, [pair report](../docs/family-food/pr10-meta-shared-process-preflight.md), [frozen pair JSON](../docs/family-food/pr10-meta-shared-process-evidence.json), School2022 R3-A reviewed manifest and exact #196 artifact identity.

**Pair:** Fri 2026-09-18 SCHNITZEL event `ece787f4-ac81-4390-b57f-211c220b02a9`; Sat 2026-09-19 BITOCHEK event `63c2c701-ce68-4637-8a96-07252d32fde5`. Both in same 3-member synthetic plan, matching first step text/SHA, base source ingredient rows; different form step and no approved overnight raw mince/milk/soaked bread cold-chain. Identical third-step text is **not** identical actual cooking across different days.

**Decision:** candidate shared work identified; useful net physical action reduction and recipe-specific safety remain **BLOCKED**, so PR10-META stays BLOCKED and PR10-A/B/C cannot start. External Rospotrebnadzor/USDA safety context does not grant recipe-specific storage/defrost metadata. Separate narrow source-safety / shared-process evidence review needed next, no production process publication yet. Docs/links/whitespace CI, check JSON pair truth, independent review before merge; keep main working.

---

# PR10-META-FIXTURE — PR #196 receipt-validator review correction — 2026-10-10

Independent review at `50ed16aaac05bde3c66db3c54014be6c53499f26` requested stronger evidence integrity. Corrected `scripts/audit_pr10_meta_gate2_fixture.py` validates exact counts, positive finite Decimals, event/member unique Serving pairs, source-step-derived process hashes, and cross-checks event→recipe / event→Serving semantic digest against **independent pure Planner result**. Separate optional external baseline SHA catches edits to both receipt and its embedded baseline; externally logged JSON SHA anchors the whole artifact. Added adversarial tests for valid-ID reassignments, duplicate pairs, Infinity/NaN, arbitrary hashes, falsified counts and forged embedded digest.

Older receipt SHA256 `507bf8a18192f3edaec3d5ee295d3b8fab6fda872370c44ff74a598290b6158a` refers to pre-fix head and MUST NOT be used as post-fix evidence. Re-run exact-head specialized CI, docs and upload fresh artifact; preserve source authority and `PR10-META=BLOCKED`. No production Planner/Recipe/Shopping/Pantry service or migrations changed. PR #196 OPEN/unmerged and requires renewed independent review.

---

# PR10-META-FIXTURE — synthetic persisted event/recipe lineage handoff — 2026-10-10

Base `05610128ad7c1156e5908b809606a5cb7223acce` (#194 merged, PR10-META still BLOCKED). Issue #195, branch `evidence/pr10-meta-gate2-fixture`. Read root AGENTS/scoped scripts/backend tests/docs, accepted [PR10 contract](../docs/family-food/pr10-prep-freezer-implementation-contract.md), [BLOCKED META decision](../docs/family-food/pr10-meta-readiness-decision.md), [fixture evidence contract](../docs/family-food/pr10-meta-gate2-fixture-evidence.md) and `scripts/audit_dc4_corpus_readiness_rerun.py`.

The evidence script seeds an ephemeral SQLite DB through existing accepted DC4 seed + Planner/MealPlan services, builds 3-member seven-day fixture, validates persisted 21 events/42 Servings and current verified active RecipeVersion/step pins. It emits machine JSON as CI artifact with ephemeral fixture UUIDs and exact non-ephemeral recipe source version identities; deliberately `gate_decision=BLOCKED`. No Prep arithmetic/hold/freezer domain authority, migration or Pantry mutation. Verify focused TestClient/domain-style tests, exact-head CI, docs links and artifact SHA; any runtime script error is local to this one bounded evidence task. On successful independent review, source-backed shared-operation/food-state evidence is still required before PR10-META READY.

---

# PR10-META — blocked evidence gate handoff — 2026-10-10

**Accepted main:** `6189fc634030a6d011ed930ed70690e196af3ba0` (#192 PR10-ARCH merged; #190 Shopping API merged). Current docs-only Issue #193 branch `docs/pr10-meta-readiness-gate` with [decision](../docs/family-food/pr10-meta-readiness-decision.md) and [machine receipt](../docs/family-food/pr10-meta-candidate-evidence.json). Read root/scoped AGENTS, accepted PR10 contract and earlier metadata audit before continuation.

Truth boundaries: accepted historic DC4 receipt has **51 active RecipeVersions**, 3-member / 21-event / 42-Serving fixture summary, **no complete event→recipe pin trace**. Evidence receipt records 30 of 51 canonical recipe UUIDs joined to 7 reviewed source publication manifests, *not current SQLite or actual final Gate2 fixture*. Those 30 have no trusted batch/freezer/hold values; 109 source steps with 16 potential quantity-bearing steps in 12 recipes require reviewed classification. Decision **BLOCKED** because no reviewed source-backed safe shared operation across >=2 actual MealEvents and fewer unique actions exists on record.

Next source review: freeze *actual* complete Gate2 MealPlan/revision/member events + 30 currently verified recipe pins; source-review one real shared candidate's form/stage/storage/hold/reheat/defrost, numeric RecipeStep semantics and immutable publication. Return READY only after real measurable gain and full source/fixture proof; do not invent unknown metadata. No PR10-A/B/C, migration, Prep/PreparedBatch execution, Pantry writes, PR10-PDF or Gate2 approval. Verify docs-only links/whitespace/scope, stop for independent review.

---

# PR10-ARCH — corrections for #192 review — 2026-10-10

Accepted main `545c86b4dd39ba3b14e0c36fcbc4733da1137d14` (#190 merged). Corrected docs-only branch `docs/pr10-prep-freezer-contract`, Issue #191 / PR #192. Before next step read root `AGENTS.md`, this focus, [PR10 contract](../docs/family-food/pr10-prep-freezer-implementation-contract.md) and [30-candidate metadata audit](../docs/family-food/pr10-prep-metadata-readiness-audit.md).

Contract decisions prepared for independent review: **three fixed normalized immutable Prep tables**, unresolved reason enum + nullable-step expression unique index + composite Household FK + status equivalence; shared group keys preserving source event contributions; numeric RecipeStep fail-closed classification, original source process text not a scaled ingredient authority; immutable review classification/source hashes; quantitative benefit threshold >=1 reviewed safe shared/advance operation spanning >=2 MealEvents with decreased unique actions. Candidate audit demonstrates 0/30 batch/freezer/storage metadata, so PR10-META is mandatory, and **PR10-A/B/C not authorized before its READY evidence**. The 30 audited codes are accepted DC4 candidates, not falsely claimed as final Gate 2 pinned recipe selection; actual Gate2 fixture re-audit required.

Docs CI/link/whitespace and independent review still required before #192 merge. No changes to backend/migrations, Pantry, prepared inventory, PR10-PDF, Retail or AI. No autonomous merge.

---

# PR10-ARCH — independent docs contract review handoff — 2026-10-10

**Accepted main:** `545c86b4dd39ba3b14e0c36fcbc4733da1137d14` (merged PR #190, PR9-C). New docs-only Issue #191 / branch `docs/pr10-prep-freezer-contract`. Current artifact: [PR10 contract](../docs/family-food/pr10-prep-freezer-implementation-contract.md), **PROPOSED until independent review and merge**. Read root `AGENTS.md`, `state/current-focus.md`, scoped docs/state AGENTS, roadmap + 2026-09-13 addendum, architecture/addendum, PR9-ARCH and this contract.

Preflight: RecipeVersion has nullable prep/cook/total time, batch_friendly/freezable and fridge/freezer duration; RecipeStep has ordered instructions/stage_code; RecipeEquipment exists. There is no accepted per-step active/passive time, freeze_stage/defrost/reheat/storage_instruction or actual PreparedBatch inventory. The contract deliberately refuses invented food-safety/early prep authority; it separates immutable PrepPlan from confirmed execution, and leaves unresolved representation/shared-component provenance as explicit reviewer decisions.

No production code, new tables, migration 0044 reservation, Pantry writes, Retail, AI, PR10-PDF or Gate 2 closure. Contract must be independently accepted before separate scoped PR10-A pure calculator / PR10-B persistence / PR10-C API (candidate order). Verify docs-only links/scope/whitespace, report actual CI. Do not merge autonomously.

---

# PR9-C — query validation review blocker correction — 2026-10-10

The latest independent review of PR #190 requested strict rejection of **all Shopping query parameters** (none are supported in PR9-C). Correction is a single router-level FastAPI `Depends` gate on `APIRouter(dependencies=[...])`, executed before endpoint handlers and service/database writes. It returns exactly the existing `SHOPPING_INVALID_REQUEST` 422 JSON envelope, with Russian message/next_action; invalid body and path values still use existing Shopping-safe 422 translation. Focused TestClient verifies all five routes and that rejected POSTs do not create lists, child obligations or Pantry movements. No ShoppingService, PR9-A/B, migration or architecture change.

Verify **new exact head** with PR9-C specialized workflow, Ruff/format/whitespace, and full backend/launcher regression per verification policy; do not reuse old 23/23 as post-fix CI. PR #190 remains open, no merge. PR9-C next independent review; PR9 overall/PR10 still gated.

---

# PR9-C — HTTP API handoff — 2026-10-10

Accepted `main@9e9db57e7d8ffc8b155c662b0091555de7dc8a34`: PR #188 PR9-B merged after exact-head 26/26 SUCCESS. Current issue #189, branch `feat/pr9-c-shopping-http-api`. Read root/scoped AGENTS, Issue #189, frozen `docs/family-food/pr9-shopping-implementation-contract.md` §6, `backend/app/services/shopping.py`, `backend/app/api/shopping.py`, `backend/app/schemas/shopping.py`, `backend/app/persistence/sqlalchemy_core/shopping_composition.py`, `backend/app/tests/test_shopping_api.py`.

Implementation is adapter-only: ShoppingService remains numeric/lifecycle authority; Pydantic output retains exact quantity strings and separately translated Russian status/warning labels; allowlisted warnings/allocations from persisted source JSON; no raw provenance leakage; 404/409/422/503 safe machine codes; `main.create_app()` reuses household SQLite engine. Verify missing/current/stale, exact Pantry revert restoring older current snapshot, FEFO, wrong-household and invalid-input constraints, SQLite busy and concurrency. Required focus tests and full backend+launcher exact-head CI before review-ready. Do not start PR10/Prep, PWA, Retail, Auth, AI or alter the approved 0043 schema. Do not autonomously merge.

---

# PR9-B — CI verification follow-up — 2026-10-10

Review PR #188 on `feat/pr9-b-shopping-persistence` against accepted base `c83dba190b957300cad54c9c8df5afc01f86de60`. The two residual failed exact-head checks were R1-F/R1-H `Ruff UP017` in unchanged legacy fixture tests. The workflows installed unpinned Ruff; earlier exact-head SUCCESS installed 0.16.10, later failing runs installed 0.16.8/0.17.0. Pinned both legacy workflows to 0.16.10 (toolchain-only correction, no ignored lint rules or source rewrites). Confirm latest 26/26 exact-head workflows, especially R1-F/R1-H and full backend/launcher, before ready-for-review decision. Historical 24/26 failure remains factual evidence; do not reuse it as full regression PASS.

Shopping source identity, atomic UoW, errors and concurrency regressions remain unchanged. No merge, API/PR9-C, Prep/PR10 or Pantry writes authorized.

---

# PR9-B independent-review corrections — 2026-10-10

Same Issue #187 / PR #188 / branch feat/pr9-b-shopping-persistence; accepted base main@c83dba190b957300cad54c9c8df5afc01f86de60. The 2026-10-10 review identified missing FoodIngredient sort fields in the previously accepted PR9-A source fingerprint, raw SQLAlchemy exceptions during PR9-B repository INSERT, and missing two-Service same-input concurrency proof. The corrective changes are intentionally within PR9-B: pin category_code and canonical_name_key as well as canonical_code/default_unit, translate IntegrityError into ShoppingPersistenceConflictError and other DBAPI errors into ShoppingPersistenceError (busy/locked remains a retryable conflict), preserve exception chaining, and verify rollback/current/stale/successor semantics.

New regression tests specifically exercise category/name-key reorder, immutable historic snapshots, header UUID collision, FK and CHECK failures during child INSERT, and concurrent ShoppingService.generate() on separate SQLite engines with one snapshot/no fork. No schema/migration change, Pantry writes, API, Retail, Prep, AI or next milestone. Run exact-head focused Shopping tests, full backend/launcher checks and independent review; do not claim prior exact-head CI receipt applies to changed code. Leave PR unmerged pending review.

---

# PR9-B — active transaction/persistence handoff — 2026-10-09

Accepted main `c83dba190b957300cad54c9c8df5afc01f86de60` (#186 merged; PR9-A complete), #184 PR9-ARCH implementation contract merged. Current Issue #187, branch `feat/pr9-b-shopping-persistence`.

Read root AGENTS, current-focus, scoped backend/app/persistence AGENTS, [frozen PR9 contract](../docs/family-food/pr9-shopping-implementation-contract.md), migration rules, `backend/app/domain/shopping_calculation.py`, `backend/app/services/shopping.py` and `backend/app/persistence/sqlalchemy_core/shopping_uow.py`. DBAPI autocommit=False requires explicit physical BEGIN IMMEDIATE and commit/rollback; verify with two independent connections. Migration 0043 registered in custom runner and lineage for this branch; no 0043 existed on accepted main. Run fresh + upgrade + rollback/tenant tests, full backend/launcher regressions and scope lint before review-ready. Preserve Pantry read-only, immutable historical Shopping, and price_status UNKNOWN.

No API/consumer UI/Prep/Retail/AI. PR9-B NOT MERGED, PR9 overall NOT COMPLETE, PR9-C NOT STARTED.

---

# PR9-A — current implementation handoff — 2026-10-09

Accepted `main@b787dace4174ac9bf3bd6026efdfb64db5f43441` (PR #184 merged, PR9-ARCH accepted). Current bounded task Issue #185; branch `feat/pr9-a-shopping-calculation`.

Read `AGENTS.md` → `state/current-focus.md` → `docs/family-food/pr9-shopping-implementation-contract.md`, relevant roadmap/addenda and scoped AGENTS → `backend/app/domain/shopping_calculation.py` and `backend/app/tests/test_shopping_calculation.py` → existing MealPlan/Recipe/Pantry domain/tests. Pure PR9-A deliberately precedes persistence/SQLite UoW and API. No migration changes (accepted head 0042). Shopping input snapshot must be loaded atomically in a *future* PR9 service/UoW, not simulated as already integrated here.

Keep deterministic Decimal-only calculations, no Pantry mutation, current seven MealSourceKind, unknown prices separate. Review CI/test results before merge. Stop after PR; do not merge autonomously or begin PR9 persistence/API/Prep/Retail/AI. PR9 overall NOT COMPLETE.

---

# PR9-ARCH — contract-gate handoff — 2026-10-08

Accepted main `73cb7ee6b20d1af958639f75f6fa5db286381cb3` (merged PR #181); Gate1 Planning Core COMPLETE. Current bounded operation: Issue #183, docs-only PR9 Shopping Implementation Contract Gate; branch `docs/pr9-shopping-contract-gate`.

Read `AGENTS.md`, `state/current-focus.md`, `docs/family-food/master-roadmap.md` + later addenda, `docs/family-food/architecture.md`, [PR9 contract](../docs/family-food/pr9-shopping-implementation-contract.md), and `docs/family-food/verification-policy.md`. Review exact current MealPlan/Serving, Recipe/Assembly, Pantry, FoodIngredient and migration contracts. Accepted MealSourceKind values: COOK_RECIPE, ASSEMBLY, LEFTOVER, PREPARED, READY_MEAL, ORDER_OUT, EAT_OUT. Pantry has no aggregate revision; deterministic availability fingerprint proposed; no stock mutation. SQLite migration head 0042; 0043 is only a conditional future proposal. The contract lists explicit pre-runtime OPEN QUESTIONs requiring resolution/review.

Stop after publication for independent review. Do not merge autonomously. **PR9 runtime NOT STARTED** until contract approval/merge; no Prep/PDF/PWA/Retail/AI/Auth/PostgreSQL authorization.

---

# Handoff (historical entries below)

## Gate1-CLOSE — final review handoff — 2026-10-08

Accepted main:

`c85fae8e8e2c135855f1ba64ca6722de20e1bd29`
(merged PR #179).

Current operation:

- Issue #180;
- PR #181;
- branch `docs/gate1-close`.

Read first:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/master-roadmap.md`;
- `docs/family-food/master-roadmap-addendum-2026-09-19-data-corpus.md`;
- `docs/family-food/dc4-corpus-readiness-contract.md`;
- `docs/family-food/dc4-corpus-readiness-rerun-report.md`;
- `data/curation/dc4-corpus-readiness/rerun-summary.json`;
- `docs/family-food/gate1-closure.md`;
- `data/curation/gate1-close/decision.json`.

Closure evidence:

- validator exact head `4f3be9ad3d9c9ff929c86c7478a3881c65aa3c93`;
- workflow run `37808665837`;
- job `113419518103`;
- artifact `11563757892`;
- 227 active foods >= 80 required;
- 51 verified current recipes >= 30 required;
- DC4 rerun PASS / no blockers;
- planner-v0.5;
- all 3 mandatory fixtures complete;
- individualized Servings 7 / 21 / 42;
- hard exclusions respected;
- bounded infeasibility has no partial state;
- reused evidence/provenance/no-gate-only-authority matrix complete;
- migration 0042 / no 0043;
- AI disabled;
- Gate1 decision candidate = CLOSE.

Stop rule:

- do not merge PR #181 autonomously;
- do not start PR9 before #181 merge;
- closure review may challenge evidence/decision only; no Shopping implementation
  belongs in #181.

If #181 is independently accepted and merged:

```text
Gate1 — Planning Core COMPLETE
→ PR9 Shopping Engine
```

PR9 remains generic Shopping first: MealPlan/Servings → RecipeIngredients →
normalization/aggregation → Pantry subtraction → revisioned ShoppingList.
RetailSKU/prices/retailer connectors remain out of scope.

---

## DC4 corrected-runtime rerun — final review handoff — 2026-10-08

Accepted main:

`2482c52085d7ba9e530f650105a6664ed6d369a7`
(merged PR #177).

Accepted correction state:

- Track A complete: #168 → #173 → #177 merged;
- Track B complete: #169 → #175 merged;
- current deterministic Planner: `planner-v0.5`.

Current operation:

- Issue #178;
- PR #179;
- branch `evidence/dc4-rerun-v05`.

Read first:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/dc4-corpus-readiness-contract.md`;
- `docs/family-food/dc4-corpus-readiness-rerun-report.md`;
- `data/curation/dc4-corpus-readiness/rerun-summary.json`;
- historical `docs/family-food/dc4-corpus-readiness-report.md` for old BLOCKED evidence.

Exact rerun evidence:

- audited head `35cf1d154467ac4171979ea2943b600548c0fb27`;
- workflow run `37771436384`;
- job `113291728664`;
- artifact `11548231670`;
- 7 focused tests PASS;
- full Layer A: 51 active / 0 blocked;
- Planner supply 51 = 17/33/1;
- Fixture 1: 7 events / 7 Servings;
- Fixture 2: 14 events / 21 Servings;
- Fixture 3: 21 events / 42 Servings;
- hard exclusions respected;
- bounded milk+egg infeasibility fail-closed;
- `planner-v0.5`;
- migration 0042 / no 0043;
- AI disabled;
- `overall_status=PASS`, no blockers.

Historical #165 evidence must remain intact; it records the old pre-correction
BLOCKED state and is not superseded retroactively.

Current stop rule:

- #179 must be independently reviewed and merged;
- do not merge autonomously;
- do not start PR9;
- do not treat PASS rerun as an implicit Gate1-CLOSE.

After #179 merge:

```text
separate Gate1-CLOSE decision
→ PR9 only if Gate1-CLOSE passes
```

---

## DC4-A3 final review handoff — 2026-10-08

Accepted main:

`2a16521a69d48b6df6dcec944ef39fd270d0a95f`.

Merged prerequisites:

- PR #168 — A1 Russian RecipeStep evidence;
- PR #173 — A2 immutable correction Contract Gate;
- PR #169 — B1 Planner/MealPlan ordering investigation;
- PR #175 — B2 versioned Planner ordering correction; current Planner is
  `planner-v0.5`.

Current operation:

- Issue #176;
- PR #177;
- branch `feat/dc4-a3-russian-step-corrections`;
- runtime freeze `0aa949c7989f70658c2633e4792371c251bfcd7f`.

Read before continuation:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/dc4-a2-russian-step-correction-contract.md`;
- `docs/family-food/dc4-a3-post-correction-evidence.md`;
- `data/curation/dc4-a3-russian-step-corrections/corrections.json`;
- `data/curation/dc4-a3-russian-step-corrections/evidence.json`;
- `docs/family-food/dc4-corpus-readiness-contract.md`.

A3 evidence status:

- exact seven immutable successors;
- historical predecessors preserved;
- prepared authority 1 exact ENERGY_KCAL + 53 UNKNOWN;
- historical R3-A replay zero-write;
- focused Layer-A audit PASS: 51 active / 0 blocked;
- `RUSSIAN_STEPS_NOT_READY=0`;
- Planner supply 51 = 17/33/1 under `planner-v0.5`;
- exact-run predecessor/successor UUIDs frozen in the committed evidence receipt;
- workflow run `37762618205`, job `113262471748`, artifact `11543480822`.

Important: UUIDs in the evidence receipt belong to that exact SQLite evidence
instance. They prove the executed immutable lineage but are not portable
cross-database identifiers.

PR #177 is delivery/review-ready but **Track A remains incomplete until merge**.

Do not run full DC4 before #177 merge.

Required downstream sequence:

```text
PR #177 independent review + merge
→ Track A accepted
→ separate DC4 rerun using current catalogue + planner-v0.5
→ Gate1-CLOSE only if DC4 passes
→ PR9 only after Gate1-CLOSE
```

The post-A3 focused receipt is not permission to skip the full DC4 fixtures,
bounded infeasibility or separate closure decision.

---

## Post-DC4 correction reconciliation — 2026-10-07

Accepted main:

`d3e73072e4e24dde25a1251e19327731455e306f`.

Merged evidence/research:

- PR #165 — DC4 evidence, product gate BLOCKED;
- PR #168 / Issue #166 — seven genuine Russian RecipeStep language violations;
- PR #169 / Issue #167 — Planner Fixture 3 role/order root cause isolated.

Current reconciliation: Issue #170 / branch `docs/post-dc4-correction-reconciliation`.

Read before continuing:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/dc4-corpus-readiness-contract.md`;
- `docs/family-food/dc4-corpus-readiness-report.md`;
- `docs/family-food/dc4-russian-steps-investigation.md`;
- `docs/family-food/dc4-planner-mealplan-order-investigation.md`.

After this reconciliation is merged, two bounded tracks may run independently:

### A — immutable Russian RecipeStep correction

Exact sequence:

```text
A1 evidence                         MERGED #168
→ A2 docs-only immutable correction Contract Gate
→ A3 separately reviewed RecipeVersion runtime/data correction
→ A accepted
```

A2 must define a version-aware publication route preserving immutable RecipeVersion history, exact retained source/provenance, process bindings, rights, ingredient quantities and Nutrition authority. Do not edit prior versions in place.

**A2 merge alone does not complete Track A and does not authorize DC4 rerun.** A3 must be independently reviewed, merged and verified first.

### B — Planner ordering runtime correction

The accepted investigation classifies the current defect as a local Planner ordering bug. Implement a focused correction preserving per-member precedence and MealPlan completeness.

Critical review rule: deterministic output semantics are versioned. The known Fixture 3 fix changes event ordering for the same accepted inputs, so B2 is expected to introduce a new Planner algorithm/config version. Do not silently alter `planner-v0.4`. Preserving the old version identity requires explicit independently reviewed evidence that semantics are unchanged.

If B implementation reveals a necessary cross-context contract change, stop and create/merge a docs-only Contract Gate before further runtime work.

Required downstream order:

```text
Track B
B1 investigation                    MERGED #169
→ B2 versioned Planner ordering runtime correction
→ B accepted

A3 accepted + B2 accepted
→ separate DC4 rerun
→ separate Gate1-CLOSE
→ PR9 only if Gate1-CLOSE passes
```

Do not interpret A2 Contract Gate acceptance as Track A completion.

No DC4 rerun, Gate1-CLOSE or Shopping implementation belongs to this reconciliation PR.

---

## DC4 execution/evidence — 2026-10-06

Accepted main:

`0ce316009eb6223d05756f175f388869ae8debd8` (merged PR #163).

Current operation: Issue #164, branch `feat/dc4-corpus-readiness`.

Read first:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/dc4-corpus-readiness-contract.md`;
- `scripts/audit_dc4_corpus_readiness.py`.

The first execution slice adds a reproducible audit harness, tests and dedicated
CI. It must discover the full active catalogue dynamically and keep it separate
from the accepted 51-row Planner-eligible exact-energy baseline.

Durable evidence is now available:

- `data/curation/dc4-corpus-readiness/summary.json`;
- `docs/family-food/dc4-corpus-readiness-report.md`.

Observed DC4 = BLOCKED:

- active catalogue 51, 7 Russian-step readiness violations;
- Planner eligible exact-energy 51 / 17+33+1, PASS;
- fixtures 1 and 2 SUCCESS;
- fixture 3 produces complete pure Planner week but fails persisted
  MealPlan member-role/order validation;
- hard exclusions respected in selected pure Planner events;
- bounded MILK_2_5 + EGG failure has no partial plan.

Audit receipt: GitHub Actions #37569620771, exact audited head
`bc6c91b779fdd4c5d5c01b97e947a37ef049ca90`; focused 2 passed and
audit step SUCCESS, Ruff style corrected in later branch commits.

Do not repair these blockers inside DC4. They require independently scoped
corrections, re-audit and separate Gate1-CLOSE. PR9 remains NOT STARTED.

---

## DC4 Contract Gate — 2026-10-06

Accepted main:

`d3fc30d7eb677d3dc7aec8f6cb219fffa22762e4`
(merged PR #161).

Current operation: Issue #162, DC4 corpus readiness audit + Gate1 consumption
contract.

Read first:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/master-roadmap.md`;
- `docs/family-food/master-roadmap-addendum-2026-09-19-data-corpus.md`;
- `docs/family-food/data-corpus-v1.md`;
- `docs/family-food/dc4-corpus-readiness-contract.md`.

Current branch:

`docs/dc4-gate1-consumption-contract`.

This PR is docs/state plus one verification-only R3-D runtime workflow
compatibility correction. The workflow still executes its focused runtime and
invariant checks; only the historical changed-path restriction is skipped for
downstream PR bases, matching the already accepted R3-D gate pattern.

It must be independently reviewed and merged before DC4 execution begins.

After merge, the next bounded operation is a separate DC4 execution/evidence PR.
That execution must dynamically enumerate every active current production
RecipeVersion for corpus-wide audit, and separately reconcile the
Planner-eligible exact-energy subset to 51 (17 breakfast / 33 MAIN / 1 sandwich).
It may audit/test Gate1 fixtures but may not
silently publish new FoodIngredient/RecipeVersion/Nutrition authority, change
Planner rules, consume migration 0043 or start PR9.

Required sequence:

`DC4 execution → Gate1-CLOSE → PR9 Shopping Engine`.

---

## Post-R3-D reconciliation — 2026-10-05

Accepted main:

`bbab6a0899c74f995c988455fe57d8d1f63d79af`
(merged PR #160 — R3-D final DC3 runtime).

DATA-CORPUS-V1 / DC3 is COMPLETE.

Current repository truth:

- 51 active exact-energy RecipeVersions;
- 17 breakfast / 33 MAIN / 1 sandwich;
- MAIN: beef 14 / fish 9 / chicken 4 / meat-free 6;
- exact-beef unaffected MAIN 19 / capacity 57;
- hard exact `MILK_2_5` breakfast unaffected set 3 / capacity 9;
- migration head 0042 / no 0043;
- AI disabled;
- R3-D changed catalogue truth, not Planner algorithm or runtime architecture.

Read before continuation:

- `AGENTS.md`;
- `state/current-focus.md`;
- `docs/family-food/master-roadmap.md`;
- `docs/family-food/master-roadmap-addendum-2026-09-19-data-corpus.md`;
- `docs/family-food/data-corpus-v1.md`;
- relevant Gate1/Planner contracts.

Next bounded product operation after this reconciliation is reviewed/merged:

**DC4 — corpus readiness audit + Gate1 consumption.**

DC4 must consume ordinary accepted production catalogue truth. It must not
silently become R3-E/R3-F or introduce gate-only authoritative data.

After successful DC4 evidence:

`Gate1-CLOSE → PR9 Shopping Engine`.

Do not start PR9, Prep/PDF/PWA, Retail, AI or shared-deployment work early.

---

## R3-D final DC3 runtime — corrected review-ready — 2026-10-05

Accepted main:
`a6c1a0bd203e0ec21fd73eb4107282c2b144ff9a` (merged PR #158).

Issue #159 / PR #160 / branch `feat/r3d-final-dc3-batch-runtime`.

Corrected runtime/test freeze + broad verification:
`50934bca489e4c87204b56032dde6a4d0d3d1862`.

Read first:

- `docs/family-food/r3d-final-dc3-batch-gate.md`;
- `data/curation/r3d-final-dc3-batch-gate/frozen-batch.json`;
- `backend/app/seed/r3d_final_dc3_batch.py`;
- `backend/app/tests/test_r3d_final_dc3_batch.py`.

Independent-review correction:

- immutable RecipeVersion `change_note` now stores
  `review_contract_sha256=<hash>`;
- the hash covers exact frozen ingredients + `process_binding` + intermediates
  + alternatives + branch selection + household/medical context + prepared authority;
- changing only process-binding `status` or `rule` changes the hash (adversarial proof);
- prior misleading `source_partition_sha256` marker is no longer used.

All previous runtime semantics and catalogue result remain unchanged:

- 10 identity-only foods / no Nutrition-Vector-Composition authority;
- 10 MAIN RecipeVersions;
- 51 exact-energy / 33 MAIN;
- beef 14 / fish 9 / chicken 4 / meat-free 6;
- exact-beef unaffected 19 / capacity 57;
- hard MILK breakfast closure 3 / capacity 9;
- per-recipe atomic/resumable publication;
- batch one-UoW activation / replay / mixed-state / rollback.

Exact corrected freeze verification is fully green:

- R3-D #37281889334 — SUCCESS, **25 passed**;
- Gate #37281889429 / Docs #37281889396 / DC1 #37281889497 — SUCCESS;
- affected R1/R2/R3 workflows — SUCCESS;
- Nutrient registry #37281889714 — SUCCESS including backend/launcher;
- Partial nutrition #37281889327 — SUCCESS including backend/launcher.

Status: `READY_FOR_FINAL_REVIEW`.

After merge:
`post-runtime reconciliation → DC4`.

Do not merge autonomously. Do not create R3-E/R3-F.

---



## R3-D final DC3 Contract Gate — review-ready — 2026-10-04

Accepted main:
`1c82f34b960621aed3e1c43780270f8048edfe0f` (merged PR #156).

Issue #157 / PR #158 / branch `docs/r3d-final-dc3-batch-gate`.
Preflight is complete; PR #158 is open for independent review.

Read first:

- `docs/family-food/r3d-final-dc3-batch-gate.md`;
- `data/curation/r3d-final-dc3-batch-gate/frozen-batch.json`;
- `data/curation/r3d-final-dc3-batch-gate/candidate-audit.json`;
- `data/curation/r3d-final-dc3-batch-gate/source-verification.json`;
- `scripts/validate_r3d_final_dc3_gate.py`.

Preflight-frozen batch = 10 MAIN from retained MR 2.4.0162-19:

- 6 meat-free;
- 2 chicken;
- 2 beef;
- 0 fish.

Projected post-runtime = 51 usable exact-energy recipes / 33 MAIN.

Milk-free breakfast remains a known limitation (3 unaffected / capacity 9)
because no new candidate survives current source/process review.

Ten new FoodIngredient identities are identity-only; do not grant
NutritionProfile/NutrientVector/Composition authority.

Reviewer focus:

- whether four hot soups are truthful `main` candidates under current coarse
  MealType taxonomy and realistic Serving behavior;
- exact source mapping for MR 12+ rows;
- identity exactness (3.2% milk, first-grade flour, Dutch cheese, 72% butter);
- no hidden sub-recipe/intermediate truth;
- projected 51 means “eligible for DC4 audit”, not “DC4 passed”.

Pre-PR verification:
- exact review-ready branch run #37213223139 on `3a66e892a340274fc1bf86b601f98364f8e090b9` — SUCCESS;
- 10/10 committed MR source cards / output / energy rows — PASS;
- repo-derived 41 current / 51 projected — PASS;
- Ruff/format/scope/Markdown — PASS;
- independently materialized School2022 ZIP/PDF hashes and breakfast blocker
  replay — PASS.

After successful R3-D runtime + post-runtime reconciliation, next planned
operation is DC4. Do not create R3-E/R3-F for catalogue aesthetics.

Independent-review corrections now frozen:

- every selected recipe has REVIEWED_PASS household applicability,
  specialized_medical_scope=false, rationale and quarantined source context;
- soups remain current-coarse-taxonomy MAIN, with Serving feasibility deferred
  explicitly to DC4;
- MR 2.15 / 2.9 dietetic collection provenance does not become a therapeutic claim;
- every selected recipe freezes PREPARED_OUTPUT_V1 /
  RECIPE_PREPARED_OUTPUT_NUTRITION_V1 with exact ENERGY_KCAL only;
- all other frozen nutrient codes remain UNKNOWN; publication requires inactive Recipe;
- tested correction revision: `ae8418bac52a9d4459a26f16b6ada607f654241a`;
- R3-D #37224055581 / Docs #37224055575 / DC1 #37224055565 — SUCCESS.

Source completeness correction:

- every selected MR 12+ source row must be covered exactly once by
  RecipeIngredient / source_intermediate / explicit not-selected alternative;
- exact card-specific source URLs are pinned and validated 10/10;
- source intermediate labels are literal retained-source text; semantics are
  stored separately;
- MR 2.11 uses exact `варка крупным куском — 50`,
  semantic_role=`COOKED_MEAT_INTERMEDIATE`;
- branch selections bind to exact source row labels/quantities;
- tested completeness revision:
  `48fdfb3743e4a9c23ec022c7073dc8eeb489ced7`;
- R3-D #37229372543 / Docs #37229372530 / DC1 #37229372415 — SUCCESS.

Status: `READY_FOR_INDEPENDENT_REVIEW`.

---


## R3-C runtime — review-ready — 2026-10-04

Accepted main:
`3c5740b319e453715c5a58f5b65e6d216b7c4fdb` (merged PR #154).

Issue #155 / PR #156 / branch `feat/r3c-school2022-main-batch-runtime`.

Runtime freeze:
`c9e985eaad876fbc66519488d995d6e65975308a`.

Read first:

- `docs/family-food/r3c-post-r3b-catalogue-gate.md`;
- `data/curation/r3c-post-r3b-catalogue-gate/frozen-batch.json`;
- `backend/app/seed/r3c_school2022_main_batch.py`;
- `backend/app/tests/test_r3c_school2022_main_batch.py`.

Delivered exactly eight frozen MAIN RecipeVersions and exactly one identity-only
`ATLANTIC_SALMON_FILLET_RAW`. Reused R3-A/R3-B option B without shared-service,
schema, migration, Planner or Nutrition-authority changes.

Post-runtime projected truth verified in tests:

- 41 exact-energy recipes;
- 23 MAIN;
- 17 breakfast;
- 1 sandwich;
- hard MILK_2_5 breakfast proof unchanged at capacity 9;
- exact beef: 12/23 MAIN dependent, 11 unaffected / capacity 33;
- gap-to-50 = 9;
- DC4 remains blocked.

Exact runtime-freeze verification is all green, including dedicated R3-C
#37202224299 (22/22), R3-A/R3-B/R2-F regressions, and full backend/launcher
regression in Nutrient registry #37202224305 and Partial nutrition #37202224282.

Status: `READY_FOR_FINAL_REVIEW`.

Only state/PR metadata may change after the runtime freeze unless independent
review explicitly reopens runtime behavior. Do not merge autonomously. After
merge, reassess DC3 catalogue coverage before another batch or DC4.

---


## R3-C Contract Gate — merged historical — 2026-10-04

Merged as PR #154 at:
`3c5740b319e453715c5a58f5b65e6d216b7c4fdb`.

Issue #153 / PR #154 / branch `docs/r3c-post-r3b-catalogue-gate`.

Read first:

- `docs/family-food/r3c-post-r3b-catalogue-gate.md`;
- `data/curation/r3c-post-r3b-catalogue-gate/frozen-batch.json`;
- `data/curation/r3c-post-r3b-catalogue-gate/summary.json`.

Exact future batch: eight MAIN RecipeVersions. The only new identity is
`ATLANTIC_SALMON_FILLET_RAW`, identity-only.

Preserve R3-A/R3-B Option B and hard MILK_2_5 breakfast proof. No 0043,
schema, Planner or new Nutrition authority.

Projected exact-energy count after future runtime: 41; DC4 remains blocked.

Verification reproduction:

- `python scripts/validate_r3c_post_r3b_gate.py --repo-only --json`;
- full retained-source validation uses `--source-archive "$R3C_SOURCE_ARCHIVE"`;
- retained receipt: `data/curation/r3c-post-r3b-catalogue-gate/verification.json`.

Repo-derived validator facts:

- accepted current reuse food-code universe = 210;
- current exact-energy set derived from merged runtime seeds/specs = 33;
- derived meal split = 17 breakfast / 15 main / 1 sandwich;
- current Planner BREAKFAST compatibility yields 18 candidates;
- MILK_2_5 = 15 dependent, 3 unaffected, capacity 9;
- BEEF_CATEGORY_1_RAW = 7/15 MAIN, 8 unaffected, capacity 24.

Final status: `MERGED`; both independent-review verification blockers were
corrected before merge. Frozen eight-recipe content remained unchanged.

Runtime continuation is PR #156 / Issue #155 above. DC4/Gate1-CLOSE/PR9 remain
blocked until post-runtime DC3 reassessment.

---

## R3-B runtime — review-ready — 2026-10-04

Accepted main:
`dcc5f37f57a83283e4dee0d3c2957ed0704e9a46` (merged PR #150).

Issue #151 / branch `feat/r3b-school2022-breakfast-batch-runtime` / PR #152.

Runtime freeze:
`bf4580684140b00404bc91d16b8c7fcda016acb4`.

Delivered one runtime PR for exactly ten BREAKFAST RecipeVersions and exactly
three identity-only FoodIngredients.

Reused option B:

- per-recipe atomic inactive publication;
- partial exact inactive subset allowed after failure;
- rerun converges missing rows with exact rows zero-write;
- activation waits for all ten exact publications;
- all-inactive activation uses one batch UoW / one commit;
- all-active replay is zero-write;
- mixed active/inactive fails closed;
- activation failure rolls back all staged writes.

Source/product invariants preserved:

- Russian-only consumer Recipe Steps;
- omelet oven branch selected; steam branch provenance-only;
- hard `MILK_2_5` rejects all ten R3-B recipes;
- unaffected breakfast set remains exactly egg + cottage casserole + cheese
  sandwich, capacity 9, seven-breakfast authoritative generation succeeds;
- deliberate deactivation in the prior R3-A batch is preserved.

Verification on runtime freeze:

- R3-B #8 SUCCESS — 114 passed, Ruff/format/scope PASS;
- Docs #892 / DC1 #749 SUCCESS;
- R1-C #149 / R2 #133 / R2-B #123 / R2-C #111 / R2-E #94 /
  R2-F #66 / R3-A #32 SUCCESS;
- Russian methodologies #482 SUCCESS;
- Nutrient registry #949 SUCCESS including full backend/launcher regression;
- Partial nutrition #704 SUCCESS including full backend/launcher regression;
- migration remains 0042; AI disabled.

Status: `READY_FOR_FINAL_REVIEW`.

Only state/PR metadata may change after this freeze unless runtime verification is
explicitly reopened. Do not merge autonomously or start R3-C/DC4.

## R3-B breakfast Contract Gate — active — 2026-10-04

Accepted main:
`69c68f4153b25ac4e51cbe9ff54fb080201f08bd` (merged PR #148).

Issue #149 / branch `docs/r3b-school2022-breakfast-batch-gate`.

Read first:
`docs/family-food/r3b-school2022-breakfast-batch-gate.md`.

Exact batch: ten School2022 BREAKFAST cards
`54-2о/3о/4о/2т/1к/2к/6к/16к/23к/24к`.

New identity-only foods:
`CHEESE_SEMI_HARD_UNSPECIFIED`, `CORN_GROATS`, `MILLET_GROATS`.

Adversarial process audit removed `54-3т` / `54-21к` for unplaced quantified sugar and keeps `54-22к` deferred for unplaced quantified butter. Replacements are `54-2к` / `54-24к`.

Source archive/PDF independently re-hashed 2026-10-04 and match the accepted
School2022 receipt.

Future runtime must reuse merged R3-A option B in one PR. No migration/schema/
Planner/new-authority change.

Content freeze: `f72c7c51d6758dcb11573ab88e49d51272d80e73`.

Verification: cross-file/source/process audit PASS; Docs #876 SUCCESS; DC1 #733 SUCCESS.

Status: `READY_FOR_FINAL_REVIEW`.

Review corrections applied: Russian-only consumer steps for `54-23к/54-24к`; explicit oven-vs-steam branch selection for `54-2о/3о/4о`; mandatory hard `MILK_2_5` exclusion proof for all ten future runtime candidates.

Corrected content freeze: `6d043ba23e73a3373de95a22dd6fa226db35e8a3`.

Correction audit PASS. Docs #883 SUCCESS. DC1 #740 SUCCESS.

Do not start runtime before independent review and merge of PR #150.

## R3-A runtime — review-ready — 2026-10-04

Accepted main:
`e152b357528bb000cf5cf16e792a0d31b983f117` (merged PR #146).

Issue #147 / branch `feat/r3a-school2022-main-batch-runtime` / PR #148.

Runtime freeze:
`6887b58e2331c1324a8269c4f8778a4ef3a0b143`.

Delivered one runtime PR for exactly ten MAIN RecipeVersions and exactly three
identity-only FoodIngredients.

Option B is implemented:

- per-recipe atomic inactive publication;
- partial exact inactive subset allowed after failure;
- rerun converges missing rows with exact rows zero-write;
- activation waits for all ten exact publications;
- all-inactive activation uses one batch UoW / one commit;
- all-active replay is zero-write;
- mixed active/inactive fails closed;
- activation failure rolls back all staged writes;
- existing single-recipe activation remains regression-safe.

Source corrections preserved: 54-8м pre-soak liquid UNKNOWN; 54-11м exact
5–10 minute weak boil + 160 °C / 30–40 minute covered oven finish.

Verification on runtime freeze:

- R3-A #13 SUCCESS — 95 passed, Ruff/format/scope PASS;
- Docs #873 / DC1 #730 SUCCESS;
- R1-D #90 / R1-F #85 / R1-H #30 / R1-C #130 SUCCESS;
- R2 #114 / R2-B #104 / R2-C #92 / R2-E #75 / R2-F #47 SUCCESS;
- Russian methodologies #473 SUCCESS;
- Nutrient registry #929 SUCCESS including full backend/launcher regression;
- Partial nutrition #685 SUCCESS including full backend/launcher regression;
- migration remains 0042; AI disabled.

Status: `READY_FOR_FINAL_REVIEW`.

Only state/PR metadata may change after this freeze unless runtime verification is
explicitly reopened. Do not merge autonomously or start the next batch/DC4.

## R2-F cheese-sandwich runtime — active — 2026-10-03

Accepted base:
`2e4278cb06c2f683d1113434d04396c723409003`.

Issue #141 / branch `feat/r2f-cheese-sandwich-runtime`.

Read first:

`docs/family-food/r2f-sandwich-resilience-gate.md`.

Implement exactly:

`SAD28_SANDWICH_CHEESE_20_10`.

Retained source:
`data/curation/r2f-sandwich-resilience/raw-cheese-card.txt`,
1783 bytes,
SHA-256
`77bc74917305adb0d4fee7a54910c9675068b1ec093a051f7c58bd34cc7dd27c`.

Create only:
`WHEAT_BREAD_PLAIN`, `CHEESE_UNSPECIFIED`,
identity-only with no Nutrition/Composition.

Prepared authority:
`ENERGY_KCAL=83`; other 53 frozen nutrient codes UNKNOWN.

Required Planner proof:
hard exact `MILK_2_5` leaves egg + cottage casserole + cheese sandwich and a
persisted seven-BREAKFAST week succeeds under repetition=3.

No migration 0043, schema change, Planner mapping/scoring/repetition change,
butter publication or new Nutrition authority.

After this PR is reviewed/merged, reassess corpus readiness and switch future DC3
work to larger R3 batches (~10–12 recipes initially). Do not start that batch
while #141 is still under review.

Runtime freeze:
`a84395cfff2923881f78048b976f358333726419`.

Exact runtime verification: R2-F #4 SUCCESS, 169 focused/affected tests passed,
Ruff check/format and scope/whitespace SUCCESS. Docs #830, DC1 #687, R1-C #87,
R2 #71, R2-B #61, R2-C #49 and R2-E #32 are SUCCESS on the same head.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-F cheese-sandwich Contract Gate — provenance correction — 2026-10-03

Accepted main:
`561c13aad6ce978de399dfd807071232af06b71c`.

Issue #139 / branch `docs/r2f-sandwich-resilience-gate`.

Read first:
`docs/family-food/r2f-sandwich-resilience-gate.md`.

Selected runtime candidate:
`SAD28_SANDWICH_CHEESE_20_10`.

Do not publish the rejected butter candidate.

Future RecipeVersion source document:

`data/curation/r2f-sandwich-resilience/raw-cheese-card.txt`

SHA-256 `77bc74917305adb0d4fee7a54910c9675068b1ec093a051f7c58bd34cc7dd27c`, 1783 bytes.

Durable Library:
`library:/FamilyFoodOS/source-artifacts/sad28-cheese-card-raw-text-2026-10-03.txt`
Library file id: `[идентификатор приватного источника скрыт]`.

Library materialize/readback verification is PASS.

Provenance roles:

- SAD28 = official host only;
- card issuer = `NOT_ESTABLISHED_FROM_RETAINED_CARD`;
- upstream collection = Kutkina 2008.

Do not replace the raw-card source with live web/PDF data. The upstream PDF is
corroboration/discovery only. Future source-family expansion requires reacquisition
and a new review.

Projected hard exact-`MILK_2_5` capacity remains 9/week.

Verified content freeze:
`2f2deaff731a07c1937e44059106f8bfcc2f4778`.

Docs #824 / DC1 #681 are SUCCESS. Raw-card Git/Library hashes, provenance role
separation, source tuple coherence, derivative/card hashes, butter rejection and
capacity 9 all pass.

Status:
`READY_FOR_FINAL_REVIEW`.

## R2-E cottage casserole runtime review-ready — 2026-10-03

Accepted main:
`ea30ae82a253ee712d211b3b19caf53e9d2ccc45` (merged PR #136).

Issue #137 / branch `feat/r2e-cottage-casserole-runtime`.

Read first:
`docs/family-food/r2e-cottage-casserole-gate.md`.

Implement exactly one runtime candidate:
`SCHOOL2022_54_1T_COTTAGE_CHEESE_CASSEROLE`.

Four identity-only FoodIngredients are allowed and must remain without
Nutrition/Composition:
`TVOROG_5`, `SEMOLINA_GROATS`, `SOUR_CREAM_15`, `VANILLIN`.

Prepared Nutrition is ENERGY_KCAL-only at exact 301.2; all other frozen nutrient
codes remain UNKNOWN. Menu 301.3 is not authority.

Fresh publication must be atomic at RecipeVersion + prepared authority; activation
uses the existing guarded boundary. Replay is zero-write and deliberate
deactivation must remain deactivated.

The hard `MILK_2_5` proof must demonstrate two unaffected candidates and
capacity 6/week, therefore bounded seven-breakfast failure with no partial plan.
Do not claim 7/7 closure.

Delivered runtime:

- `SCHOOL2022_54_1T_COTTAGE_CHEESE_CASSEROLE` active at 150 g / 301.2 kcal;
- four identity-only foods remain without Nutrition/Composition;
- exact prepared replay is zero-write; deliberate deactivation stays deactivated;
- failure/tamper/conflict/partial-state paths fail closed;
- ordinary BREAKFAST pool becomes 7/capacity 21;
- hard `MILK_2_5` unaffected pool becomes exactly two/capacity 6, and the
  seven-BREAKFAST proof fails with no partial persisted plan.

Runtime freeze:
`fc75f5dcbc4e5e640b64cb37028f3f599b0df8f6`.

R2-E workflow #4 SUCCESS: 152 focused/affected tests, Ruff check/format,
scope/whitespace. Docs #802, DC1 #659, R1-C #59, R2 #43, R2-B #33, R2-C #21 and
Russian methodologies #452 are SUCCESS. Migration remains 0042; AI disabled.

PR #138 is READY FOR FINAL REVIEW.

Do not merge autonomously. Do not start the next resilience candidate before
review and merge.

## R2-E 54-1т Contract Gate review-ready — 2026-10-03

Accepted main:
`99a579e35b0a0fa6d09947b80ffecb222a45bf96` (merged PR #134).

Issue #135 / branch `docs/r2e-cottage-casserole-gate`.

Frozen future runtime candidate:
`SCHOOL2022_54_1T_COTTAGE_CHEESE_CASSEROLE` — School2022 54-1т — Запеканка из творога —
150 g / exact same-card 301.2 kcal.

Four new identity-only foods are required:
`TVOROG_5`, `SEMOLINA_GROATS`, `SOUR_CREAM_15`, `VANILLIN`.
Six existing exact identities are reused. No Nutrition/Composition is published
for the new identities.

Household applicability is reviewed PASS; source quantities/Nutrition remain
School2022 authority, while independent household recipes only corroborate that
the core oven-baking method is ordinary domestic cooking.

Do not use 54-7т as an ordinary shortcut: its source explicitly marks it for
children with celiac disease and current MVP wellness scope excludes therapeutic
diet admission.

This is docs/data only.

Evidence head:
`444651459e64b9699a034fb4c67d95a45b98b464`.

Pinned source/variant/process/10 ingredient-demand hashes PASS; medical-scope
54-7т hash PASS; evidence JSON PASS; Docs #795 SUCCESS; DC1 #652 SUCCESS.

PR #136 is READY FOR FINAL REVIEW. Runtime implementation requires independent
review and merge of this gate.


## R2-D milk-exclusion breakfast resilience Contract Gate — 2026-10-03

Accepted main:
`463fe46f7c40156c1b8ebab5402ca45698d8c2bc` (merged PR #132).

Issue #133 / branch `docs/r2d-milk-exclusion-breakfast-gate`.

The current product hole is not generic BREAKFAST capacity. It is hard-exclusion
resilience: five of six active exact-energy BREAKFAST recipes require
`MILK_2_5`; excluding it leaves one candidate and capacity 3/week.

The nearest retained candidates were audited before runtime:

- 54-1т exact same-card prepared energy is ready at 301.2 kcal / 150 g;
  the 301.3 kcal menu row is QA-only. Runtime publication still requires exact
  FoodIngredient/form and household-applicability review;
- 54-4т and 54-6т are blocked because required process water for vanillin is not
  quantified;
- USSR82-459 remains production-reconciliation-required and its secondary
  prepared nutrient row fails energy QA.

Durable source archive:
`[приватная ссылка на источник скрыта]`
SHA-256
`c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea`.

R2-D is a docs/data Contract Gate only. No runtime/data publication is authorized.

Independent final review found one contract blocker in the 54-1т authority
interpretation. It has been corrected to the accepted same-card
`PREPARED_OUTPUT_V1` rule.

Correction evidence head:
`21d768b243de4064292065ba10f36b9b5c900e54`.

Docs #793 SUCCESS; DC1 #650 SUCCESS; corrected evidence JSON parses; no
runtime/schema/migration diff.

PR #134 is READY FOR FINAL REVIEW.

After independent review/merge, separately decide whether to close the School2022
evidence gaps or investigate a clean BREAKFAST/SANDWICH source family. Do not
start either automatically.

## R2-C breakfast grain diversity final handoff — 2026-10-03

Accepted base:
`13a81d2497737f3b275b10055cd084548be02bf3`.

Issue #131 / PR #132 / branch `feat/r2c-breakfast-grain-diversity`.

Proof/runtime freeze:
`5dc3bda151d412662f75e7cd64ae7f1811bb25c7`.

Published and activated:

- `SCHOOL2022_54_13K_WHEAT_MILK_PORRIDGE` — 200 g / 270.3 kcal;
- `SCHOOL2022_54_20K_BUCKWHEAT_MILK_PORRIDGE` — 200 g / 187.3 kcal;
- `SCHOOL2022_54_25_1K_RICE_MILK_PORRIDGE` — 200 g / 184.5 kcal.

New identity-only food:
`WHEAT_GROATS`.

Existing exact identities cover buckwheat groats, reviewed rice groats, milk 2.5%,
butter, sugar, iodized salt and water. No Nutrition/Composition is published for
the new wheat-groats identity.

The recipes reuse PREPARED_OUTPUT_V1. ENERGY_KCAL is the sole AVAILABLE nutrient;
all other frozen codes stay UNKNOWN.

Ordinary active exact-energy BREAKFAST count is now 6 and capacity is 18/week
under unchanged repetition=3. A persisted seven-BREAKFAST week selects all three
new preferred recipes. Excluding `WHEAT_GROATS` removes only wheat porridge and
the week still succeeds.

Replay/failure semantics:
exact replay is zero-write; deliberate deactivation stays deactivated; frozen
contract tamper, partial Recipe/prepared state and conflicting wheat identity all
fail closed.

Source/consumer boundary:
institutional serving-temperature rules remain provenance-only. Source process
ranges remain explicit RecipeStep text and do not become invented scalar
cook-time values. Exact rice source amount text keeps the comma form `30,8`.

Exact proof/runtime-freeze verification:
136 passed; Ruff check/format SUCCESS; scope/whitespace SUCCESS; AI disabled;
migration head remains 0042.

PR #132 is READY FOR FINAL REVIEW.

Do not merge autonomously. After merge, reassess the next R2/R3 batch. Do not
start DC4/Gate1-CLOSE or PR9 automatically.

## R2-C breakfast grain diversity active — 2026-10-03

Accepted main:
`13a81d2497737f3b275b10055cd084548be02bf3`.

Issue #131 / branch `feat/r2c-breakfast-grain-diversity`.

Current batch:
- School2022 54-13к / wheat milk porridge / 200 g / 270.3 kcal;
- School2022 54-20к / buckwheat milk porridge / 200 g / 187.3 kcal;
- School2022 54-25.1к / rice milk porridge / 200 g / 184.5 kcal.

Only one new identity-only food is introduced:
`WHEAT_GROATS`.

Existing exact identities cover buckwheat groats, reviewed rice groats, milk 2.5%,
butter, sugar, iodized salt and water.

Prepared Nutrition remains ENERGY_KCAL-only PREPARED_OUTPUT_V1.

Institutional serving-temperature context is quarantined. No scalar cook-time is
invented from source ranges.

Next:
run focused R2-C CI, correct only task-local failures, freeze exact
runtime/evidence head and update state with the verification receipt.

Do not start another corpus batch, DC4/Gate1-CLOSE or PR9 before review/merge.

## R2-B fish MAIN diversity final handoff — 2026-10-02

Accepted base:
`1e4a0e137dee87f2aaef7d885481fef17f6e324c`.

Issue #129 / PR #130 / branch `feat/r2b-fish-main-diversity`.

Proof/runtime freeze:
`4fd0c946b43785c0eb242d26184c7a20441a6012`.

Published and activated:

- `SCHOOL2022_54_6R_PINK_SALMON_IN_MILK` — 80 g / 144.8 kcal;
- `SCHOOL2022_54_7R_POLLOCK_IN_MILK` — 80 g / 105.3 kcal.

New identity-only fish foods:
`PINK_SALMON_FILLET_RAW`, `POLLOCK_FILLET_RAW`.

No Nutrition/Composition is published for those identities.

The recipes reuse PREPARED_OUTPUT_V1. ENERGY_KCAL is the sole AVAILABLE nutrient;
all other frozen codes stay UNKNOWN.

Ordinary active exact-energy MAIN count is now 5 and capacity is 15/week under
unchanged repetition=3. A persisted seven-DINNER week selects both preferred fish
recipes. Excluding pink-salmon fillet removes only that candidate and the week
still succeeds through the remaining MAIN pool.

Replay/failure semantics:
exact replay is zero-write; deliberate deactivation stays deactivated; source
tamper, partial Recipe/prepared state and conflicting fish identity all fail
closed.

Source/consumer boundary:
the exact route hash is retained, but thawing logistics, paraconvection and
institutional serving-temperature rules are provenance-only. Consumer steps start
with already-thawed fillet.

Cod cutlet 54-1р remains deferred because its exact source does not establish the
narrower high-grade/stale wheat-bread form proposed in older R1-G evidence.

Independent audit correction:
- source range 20–25 min is no longer collapsed into `cook_time_minutes=25`;
  the scalar field stays null and the Russian step preserves the range;
- consumer Russian text now uses the grammatical `филе горбуши / филе минтая`;
- regression assertions lock both facts.

Exact corrected proof/runtime-freeze verification:
128 passed; Ruff check/format SUCCESS; scope/whitespace SUCCESS; AI disabled;
migration head remains 0042.

PR #130 is READY FOR FINAL REVIEW.

Do not merge autonomously. After merge, reassess the next R2/R3 batch. Do not
start DC4/Gate1-CLOSE or PR9 automatically.

## R2-B fish MAIN diversity active — 2026-10-02

Accepted main:
`1e4a0e137dee87f2aaef7d885481fef17f6e324c`.

Issue #129 / branch `feat/r2b-fish-main-diversity`.

Current batch:
- School2022 54-6р / pink salmon in milk / 80 g / 144.8 kcal;
- School2022 54-7р / pollock in milk / 80 g / 105.3 kcal.

Only two new identity-only FoodIngredients are introduced:
`PINK_SALMON_FILLET_RAW` and `POLLOCK_FILLET_RAW`.

Existing exact identities cover milk 2.5%, onion, sunflower oil and iodized salt.
Prepared Nutrition remains ENERGY_KCAL-only PREPARED_OUTPUT_V1.

Consumer RecipeSteps intentionally omit source thawing logistics, paraconvection
and institutional serving-temperature requirements. The selected source route is
retained only for deterministic provenance.

Cod cutlet 54-1р is deferred because its exact retained bread form does not support
the narrower high-grade/stale identity proposed in older R1-G evidence.

Next:
run focused R2-B CI, fix only task-local failures, freeze exact runtime/evidence
head and update state with the verification receipt.

Do not start another corpus batch, DC4/Gate1-CLOSE or PR9 before review/merge.

## R2 breakfast capacity final handoff — 2026-10-02

Accepted base:
`8995e85e4cda2ae30fc62fdc63daaf441f4226bd`.

Issue #127 / PR #128 / branch `feat/r2-breakfast-capacity`.

Proof/runtime freeze:
`1d93631b07a25a260b7d45cc0b91f3437865fd8a`.

R2 selection follows Issue #99's maximum-marginal-capacity rule. BREAKFAST was
the bottleneck at one active exact-energy RecipeVersion; MAIN already had three.

Published and activated:

- School2022 54-1о / natural omelet / 150 g / 225.5 kcal;
- School2022 54-9к / viscous milk oat porridge / 200 g / 272.9 kcal.

New identity-only foods:

- `MILK_2_5` — exact 2.5% fat identity without invented heat-treatment subtype;
- `OAT_GROATS` — exact oat-groats identity, not `OATS_ROLLED`.

No Nutrition/Composition is published for those identities.

The new RecipeVersions reuse the R1-F/R1-H
`PREPARED_OUTPUT_V1 / RECIPE_PREPARED_OUTPUT_NUTRITION_V1` seam. ENERGY_KCAL is
the sole AVAILABLE nutrient; the remaining frozen codes stay UNKNOWN.

The ordinary production Planner now has three active exact-energy BREAKFAST
candidates and proves a persisted seven-BREAKFAST week at repetition=3.

Failure semantics verified:
exact replay is zero-write, deliberate deactivation remains deactivated, frozen
artifact tamper fails, partial Recipe/prepared authority state fails, conflicting
FoodIngredient identity fails, and milk exclusion leaves no partial MealPlan.

Exact proof/runtime-freeze verification:
120 passed; Ruff check/format SUCCESS; scope/whitespace SUCCESS; AI disabled;
migration head remains 0042.

PR #128 is READY FOR FINAL REVIEW.

After merge, reassess the next R2/R3 batch. Do not start DC4/Gate1-CLOSE or PR9
automatically.

## R1-C final proof receipt — 2026-10-02

Accepted implementation base:

`5bf5127a238b8bb139903f008ad7c14b9b1309c7` (merged PR #125).

PR:

`#126 — R1-C: production persisted Planner proof`.

Proof freeze:

`2f643303308f3bb6b95d7161435474109ad91a34`.

R1-C uses the ordinary persisted application boundary end to end:

- persisted Household / HouseholdMember;
- persisted accepted CUSTOM MealPattern selection with exact v0.4 shares;
- active production RecipeVersions from R1-F/R1-H;
- current neutral Recipe Nutrition;
- `PlannerService.generate_authoritative(...)`;
- existing MealPlan / Serving persistence and revision history.

Proof result:

- complete seven-DINNER week persists successfully;
- all 3 MAIN candidates are used under repetition=3;
- Serving portions are positive and allocation-backed;
- replay has the same semantic week and trace fingerprint;
- BREAKFAST+DINNER is an explicit bounded infeasible pattern with no partial plan;
- hard FoodIngredient exclusion rejects the affected candidate and leaves
  unaffected candidates free of that exclusion code;
- persisted two-member exclusion/sharedness proof keeps six compatible dinner
  events shared, keeps meatballs available to the unaffected member, and never
  assigns meatballs to the excluded member;
- active exact-energy pool remains 1 BREAKFAST + 3 MAIN;
- migration head remains 0042;
- no Planner/runtime/schema/new-authority change;
- `AI_ENABLED=false`.

Verification at the proof freeze:

- R1-C focused/affected — 102 passed;
- Ruff check / format — SUCCESS;
- scope/whitespace — SUCCESS.

Independent review blocker closure:
the earlier one-member exclusion proof could not demonstrate preservation of
other members/sharedness. The corrected two-member persisted scenario proves
member-local exclusion plus preserved shared execution. No runtime/schema/Planner
or authority change was needed.

Earlier red attempts were task-local proof-fixture/hygiene issues only:
the unsupported `moderate` activity correctly failed closed at
`MISSING_REFERENCE_ENERGY`; the fixture now uses supported `active`, and
trace assertions use stable `applied_exclusions`/event participation semantics.

PR #126 is READY FOR FINAL REVIEW.

Do not merge autonomously. After explicit review and merge, do not start R2/R3
automatically; first reassess and authorize the next corpus-expansion operation.
DC4 / Gate1-CLOSE and PR9 remain later.

## R1-C authorized after merged R1-H — 2026-10-02

Accepted main:

`e50da0d21a6c740e5d60c257ac64de12e0c5d2b3` (merged PR #123).

R1-H production truth now provides:

- one active exact-energy breakfast RecipeVersion;
- three active exact-energy MAIN RecipeVersions;
- real seven-DINNER capacity under unchanged repetition=3;
- ordinary authoritative Planner loading;
- hard FoodIngredient exclusion behavior;
- no Planner algorithm/schema expansion.

This closes the minimum prerequisite in
`docs/family-food/r1c-production-planner-proof-prerequisite.md`.

Issue #124 is the next bounded operation:

`R1-C: production persisted Planner proof`.

R1-C must use materially different repository-backed accepted
Household/MealPattern scenarios and real RecipeVersion/Nutrition state, generate
and persist at least one complete seven-day week, persist individualized
Servings, prove deterministic replay, prove one atomic bounded infeasible case,
and prove hard FoodIngredient exclusion through the ordinary authoritative
Planner boundary.

Do not add migration 0043, publish additional food/recipe/nutrition authority,
change Planner scoring/repetition, weaken exclusions, or start DC4/Gate1-CLOSE,
PR9 Shopping, Prep/PDF/Retail/API/UI/Auth/PostgreSQL/AI or R2/R3.

If implementation discovers a new persisted contract or authority need, stop and
reopen the applicable Implementation Contract Gate.

Status:

`R1_C_AUTHORIZED_NOT_STARTED`.

After successful independent review and merge of R1-C, preserve the accepted
sequence: explicitly authorize the next R2/R3 corpus-expansion operation toward
the DATA-CORPUS-V1 baseline before DC4 / Gate1-CLOSE. Do not start R2/R3, DC4,
Gate1-CLOSE or PR9 automatically.

## R1-H final verification receipt — 2026-10-02

Accepted base:
`07af24cf1821bbb1ee9f70bdcc3311361d7b443b`.

Runtime freeze:
`c300118fd554829ddd9d6429c2abccba8dbb250b`.

Current PR #123 head after state/test-only finalization remains byte-identical for
all production runtime files.

Final verification is complete:

- R1-H runtime focused/affected: 135 passed;
- Ruff check / format: SUCCESS;
- Russian nutrition methodologies: SUCCESS;
- Docs verification: SUCCESS;
- DC1 corpus verification: SUCCESS;
- Nutrient registry V2: focused + backend shards 0/1/2/3 + launcher SUCCESS;
- Partial nutrition profiles: focused + backend shards 0/1/2/3 + launcher SUCCESS.

Delivered runtime truth:

- four identity-only FoodIngredients, without Nutrition/Composition authority;
- two exact School2022 MAIN RecipeVersions;
- 80 g / 153 kcal meatballs and 80 g / 185.6 kcal goulash;
- sparse prepared Nutrition with 1 AVAILABLE energy + 53 UNKNOWN codes;
- guarded activation;
- exact replay / conflict / partial / failure-injection coverage;
- real authoritative Planner loading and FoodIngredient exclusions;
- real seven-DINNER capacity under unchanged max repetition 3.

No migration/schema/Planner algorithm change exists.

PR #123 is READY FOR FINAL REVIEW.
Do not merge autonomously and do not start R1-C automatically.

## R1-H runtime freeze — 2026-10-02

Accepted base:
`07af24cf1821bbb1ee9f70bdcc3311361d7b443b` (merged PR #121).

Issue #122 / PR #123 / branch `feat/r1h-school2022-main-runtime`.

Runtime freeze:
`c300118fd554829ddd9d6429c2abccba8dbb250b`.

Delivered exactly the R1-G frozen batch:

- four identity-only FoodIngredients:
  `BEEF_CATEGORY_1_RAW`, `WHEAT_BREAD_HIGH_GRADE_STALE`,
  `SALT_IODIZED`, `TOMATO_PUREE_PASTE`;
- `SCHOOL2022_54_29M_BEEF_MEATBALLS` — 80 g / 153 kcal;
- `SCHOOL2022_54_2M_BEEF_GOULASH` — 80 g / 185.6 kcal.

No raw Nutrition/Composition was invented for the new identities.
Recipe + prepared authority fresh publication reuses the R1-F caller-owned UoW.
Activation reuses the R1-F guarded boundary. Replay is zero-write and deliberate
deactivation is preserved.

Focused receipt on the runtime freeze:
- 135 tests passed;
- Ruff check SUCCESS;
- Ruff format SUCCESS;
- Russian nutrition methodologies SUCCESS.

Ordinary authoritative Planner loading/exclusion is proven, and the existing
chicken + two new mains cover seven DINNER opportunities under max repetition 3.

This state commit is documentation-only. Runtime bytes after `c300118f...` must
remain unchanged while broad backend + launcher verification completes.

Do not merge autonomously. Do not start R1-C automatically.

## R1-G gate review-ready — 2026-10-01

Issue #120 / PR #121 now freeze the next runtime batch after merged PR #119.

Selected runtime Recipes:

- `SCHOOL2022_54_29M_BEEF_MEATBALLS` — School2022 54-29м — 80 g — exact 153 kcal;
- `SCHOOL2022_54_2M_BEEF_GOULASH` — School2022 54-2м — 80 g — exact 185.6 kcal.

Both passed the user-approved bounded per-recipe household-applicability review.
Institutional thaw/holding/serving rules remain source context and are not promoted
to consumer RecipeSteps.

Exact runtime provenance + Russian RecipeVersion seeds are frozen in
`data/curation/r1g-catalogue-capacity-expansion/prepared-publication-specs.json`.
Runtime must not choose alternative source/version/rights/step strings.

Prepared Nutrition reuses the proven R1-F seam:
`PREPARED_OUTPUT_V1 / RECIPE_PREPARED_OUTPUT_NUTRITION_V1`.
Only ENERGY_KCAL is promoted; all other unreviewed codes remain UNKNOWN.

Future runtime identity-only publications:
- BEEF_CATEGORY_1_RAW;
- WHEAT_BREAD_HIGH_GRADE_STALE;
- SALT_IODIZED;
- TOMATO_PUREE_PASTE.

Existing identities reused:
- BUTTER_PEASANT_72_5_UNSALTED;
- WATER;
- ONION_BULB_FRESH;
- FLOUR_WHEAT_HIGH_GRADE.

Projected MAIN capacity becomes 3 active exact-energy RecipeVersions, supporting
up to 9 MAIN opportunities/week under the unchanged max repetition 3. This is
enough for a seven-opportunity MAIN-only R1-C success fixture in principle.

467/492/1081/208 remain blocked exactly as recorded; 364 remains promising but is
not in the first runtime batch. 54-1р is the immediate School2022 follow-up.

No runtime/schema/Planner change is in PR #121. Do not start the runtime PR until
#121 is reviewed and merged.

## R1-G research checkpoint — 2026-10-01

Issue #120 / draft PR #121 are active on
`docs/r1g-catalogue-capacity-expansion-gate`.

Important correction to the post-R1-F expectation: no candidate is yet fully
runtime-ready.

Verified durable private corpus archive:
- size 206692075 bytes;
- SHA-256 `c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea`.

Current dispositions:
- USSR82-467 — blocked: unquantified required salt;
- USSR82-492 — blocked: unquantified required salt;
- USSR82-1081 — blocked: discovered 150/10 / 370 kcal row is not exact-linked to
  the selected III branch;
- USSR82-208 — not R1-F V1 ready because 250 g prepared nutrition vs 1000 g source
  Recipe basis would require forbidden scaling;
- USSR82-364 — strongest retained USSR82 MAIN candidate, but needs exact
  III+margarine receipt and `Жир кулинарный` identity/form closure.

School2022:
- exact source PDF in the pinned archive independently verifies at
  `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`;
- exact same-card output/kcal exists for many material-ready mains;
- leading shortlist is 54-29м / 54-2м / 54-1р;
- accepted R1-E truth still applies `HOUSEHOLD_APPLICABILITY` to 264 unpublished
  School2022 cards, and retained process evidence says
  domestic_applicability=unestablished for institutional rules.

Do not silently treat exact kcal as household publication readiness. A reviewed
per-recipe applicability decision/evidence path is required.

No runtime, migration, activation or Planner change has started.

## R1-G catalogue-capacity expansion gate started — 2026-10-01

PR #119 is merged into main at
`879d68087845dea09454089e822f5d8d8238d12d`.

Issue #120 now owns the next bounded operation:
`R1-G: catalogue-capacity expansion evidence and contract gate`.

Branch:
`docs/r1g-catalogue-capacity-expansion-gate`.

Initial evidence state:

- USSR82-1081: exact variant/output/ingredient quantities retained, but exact
  cooked prepared-output ENERGY_KCAL receipt is not yet proven; READY_RAW is not
  authority;
- USSR82-467: blocked on exact salt quantity;
- USSR82-492: blocked on exact salt quantity;
- current explicit historical MAIN alternatives 364/208 retain source/form
  blockers; broader cross-corpus MAIN ranking is required;
- no fixed number of additional Recipes is assumed for R1-C; capacity must be
  calculated from concrete repository-backed scenarios under the unchanged
  repetition limit.

R1-G is docs/data evidence only. No runtime, migration, publication, activation,
Planner change or R1-C execution is authorized.

## R1-F authoritative Planner acceptance closure — 2026-10-01

Runtime freeze remains:
`ac647a9fd0546876db743faf545d64ef2622c595`.

A final independent review found one acceptance-evidence gap: the R1-F ingredient
exclusion test manually constructed a PlannerCandidate instead of proving the
ordinary authoritative application boundary required by #118.

Closed on test-only head:
`2c35a0df7a6acafec09cbc107e12ac5e3e5a19a6`.

The R1-F test now:

- seeds the real pilot Recipes and prepared Nutrition authority;
- calls `PlannerService.compose_authoritative_request(...)`;
- lets the application service load active RecipeVersions, neutral Nutrition and
  RecipeIngredient identities itself;
- proves HARD_BOILED_EGG is loaded at exact 63 kcal and role-compatible;
- proves BOILED_CHICKEN_MAIN_PRODUCT is loaded at exact 167.7 kcal and role-compatible;
- applies EGG / CHICKEN_CATEGORY_2_RAW exclusions through
  `GenerationMemberConstraints`;
- proves the corresponding real candidate receives
  `MEMBER_EXCLUDED_INGREDIENT`;
- contains no manual PlannerCandidate construction.

Verification on that test-only head:

- R1-F focused/affected suite — 122 passed;
- Ruff check — SUCCESS;
- Ruff format --check — SUCCESS;
- Docs / DC1 / R1-D / Russian methodologies — SUCCESS.

No production/runtime bytes changed after the accepted runtime freeze, so the
already-green broad runtime receipt remains valid under verification-policy.md.
PR119 is READY FOR FINAL REVIEW. Do not merge autonomously.

## R1-F blocker closure final receipt — 2026-10-01

Runtime freeze:
`ac647a9fd0546876db743faf545d64ef2622c595`.

The final two review blockers are closed:

- `ReviewedPreparedRecipeNutritionSpec` now carries explicit
  `expected_unknown_codes`; validation requires AVAILABLE and UNKNOWN to be
  disjoint and together cover the frozen 54-code nutrient set;
- the pilot specs keep only ENERGY_KCAL AVAILABLE and explicitly keep the other
  53 codes UNKNOWN;
- an adversarial test proves an unreviewed PROTEIN value cannot be added while
  still declared UNKNOWN;
- `FoodRecipeCatalogueService` no longer exposes public unchecked
  `activate()`; the raw reversible mutation is internal and the public R1-F path
  remains `activate_prepared_recipe(...)`.

Exact runtime-head verification:

- R1-F runtime — SUCCESS; 122 tests passed;
- Ruff check / format — SUCCESS;
- Docs / DC1 / R1-D / Russian methodologies — SUCCESS;
- Partial nutrition profiles — focused + 4 backend shards + launcher SUCCESS;
- Nutrient registry V2 — focused + 4 backend shards + launcher SUCCESS.

No migration, Planner algorithm/scoring/role/repetition, historical Recipe truth,
Shopping/UI/Retail/Auth/PostgreSQL/AI scope, or 54/54 completeness requirement
was added.

PR119 is READY FOR FINAL REVIEW. Do not merge autonomously and do not start the
catalogue-expansion follow-up automatically.

## R1-F final-review corrections — 2026-10-01

User-authorized corrections to PR119 are implemented on runtime head
`6f7ea30c23cb8a16fd9863425026399439c371e8`.

Closed review blockers:

- canonical prepared Nutrition now materializes all 54 frozen nutrient codes;
- absent values remain explicit UNKNOWN; numeric zero remains AVAILABLE(0);
- PARTIAL nutrition is not an admission blocker when exact positive energy exists;
- R1-F activation uses a guarded application boundary that verifies exact prepared
  authority and Planner admission before flipping the reversible active flag;
- targeted adversarial coverage now proves rejection of wrong output/source/hash/
  rights, soft/medium egg, category-I chicken, 697/824 + 144 kcal, and
  missing/zero/negative ENERGY_KCAL.

Runtime verification at `6f7ea30...` proves R1-F runtime (120 focused tests +
Ruff check/format), Docs, DC1, R1-D admission, Russian methodologies, Partial
nutrition profiles with all backend shards + full launcher, and Nutrient registry
V2 focused + all backend shards. The Nutrient registry duplicate launcher was
cancelled only by a later state-only synchronize; its command is identical to the
full launcher regression that already passed on the same runtime bytes, so it is
not reported as a PASS and is not a separate runtime gate.

PR119 is READY FOR FINAL REVIEW. Do not merge autonomously and do not start
catalogue expansion automatically.

## R1-F runtime final handoff — 2026-10-01

PR119 runtime is frozen at:
`a20d13aacbd5222c696658fdde2cc4a0efbba075`.

All exact runtime-freeze CI is green:
R1-F runtime, Docs, DC1, R1-D admission, Russian methodologies,
Nutrient registry V2 and Partial nutrition profiles.

Production pilot truth on the branch:

- `HARD_BOILED_EGG` — breakfast — 40 g source output — exact 63 kcal —
  active — Planner eligible;
- `BOILED_CHICKEN_MAIN_PRODUCT` — main — 107 g category-II chicken input /
  75 g source output — exact 167.7 kcal — active — Planner eligible;
- `CHICKEN_CATEGORY_2_RAW` exists as identity-only FoodIngredient, with no
  invented raw Nutrition;
- `USSR82_697_BOILED_CHICKEN` remains historical/inactive;
- only ENERGY_KCAL is promoted for the prepared pilot; other unreviewed nutrient
  mappings stay UNKNOWN;
- prepared + Composition double authority fails closed;
- replay does not silently reactivate a deliberately deactivated Recipe.

Broad regression debt found/fixed during delivery was limited to strict tests
whose exact migration head/current-table inventory still stopped at 0041.

PR119 is READY FOR FINAL REVIEW. Do not merge autonomously.

After merge, do not jump to R2/R3. Continue R1 catalogue-capacity expansion and
R1-C only under the next explicit authorization.

## R1-F runtime implementation — 2026-09-30

Accepted main:
`e138d615802f7928946e419156f8c6905f04075b` (merged PR117).

Issue #118 / PR #119 / branch `feat/r1f-prepared-output-runtime`.

Implemented:

- migration 0042 prepared-output Recipe Nutrition persistence;
- immutable prepared header + sparse values;
- `PREPARED_OUTPUT_V1` neutral projection;
- fail-closed conflict with Composition authority;
- identity-only `CHICKEN_CATEGORY_2_RAW`;
- `HARD_BOILED_EGG` @ exact 63 kcal;
- `BOILED_CHICKEN_MAIN_PRODUCT` @ exact 167.7 kcal;
- explicit activation after exact-energy + admission proof;
- exact replay does not reactivate deliberate deactivation;
- historical USSR82-697 remains unchanged/inactive.

R1-F publishes ENERGY_KCAL only; unreviewed macro/carbohydrate mappings remain
UNKNOWN.

Focused runtime workflow is green on exact head
`9283a647e24c0c8c03b72005eb8255a07590a1b1`.

Broad exact-head workflows remain required before final review readiness.

Do not expand to 467/492/1081 or start R1-C until PR119 final review/merge.

## R1-F cooked-Nutrition authority gate — 2026-09-30

PR115 merged into main at:
`becc00f0e94c927598f930140c385f84f80aa21d`.

Issue #116 / branch `docs/r1f-cooked-nutrition-authority-gate` own the required
docs-only Implementation Contract Gate before any authoritative runtime change.

Selected contract direction:

- new RecipeVersion-level authority kind `PREPARED_OUTPUT_V1`;
- calculation version `RECIPE_PREPARED_OUTPUT_NUTRITION_V1`;
- migration 0042 with immutable prepared-authority header + sparse nutrient values;
- ENERGY_KCAL mandatory, unreviewed nutrients UNKNOWN;
- no double authority with Composition bindings;
- exact source artifact/hash required before publication.

Pilot evidence:

- 453: hard-boiled only; MR 2.4.0162-19 card 4.1 gives 40 g / 63 kcal;
- historical 697 v1 remains immutable/inactive;
- 1986 697/824 50/50 / 144 kcal is rejected as chicken + sauce;
- 1988 recipe 303 Variant III gives exact 155/107 → 75 g boiled chicken and
  167.7 kcal; it maps to a separate source-neutral Recipe
  `BOILED_CHICKEN_MAIN_PRODUCT` / `Курица отварная без гарнира`;
- historical `USSR82_697_BOILED_CHICKEN / Курица отварная` remains immutable/inactive;
- source receipts and rights are pinned in the gate, not deferred to runtime.

Runtime must not begin until this gate PR is reviewed and merged.

## R1-E corpus blocker clustering — 2026-09-30

Classification result:
547/547 retained identities preserved with evidence scope separated into known
blockers vs unproven later gates.

Reviewed first cooked-authority pilot:
USSR82-453 (breakfast) + USSR82-697 (main).

This replaces the earlier four-breakfast-first sequencing. The mixed pair is used
to decide the truthful cooked consumed-Nutrition authority mode before
mode-dependent Composition work. Mode-independent source/identity/publication
prerequisites close in the same bounded program. USSR82-467 / 492 / 1081 remain
the immediate expansion batch after the authority mode is proven.

PR113 merged at `48707e1e84eff260726609c4508f05407e9f9448`.

Issue #114 now owns the next bounded operation:
evidence-backed blocker classification of all 547 retained recipe identities and
selection of the first high-leverage Planner-capacity production batch.

Branch:
`data/r1e-corpus-blocker-clustering`.

Critical boundary: all recipes may be visible to admission/closure, but SIDE /
SALAD / OTHER are not silently promoted to standalone MAIN candidates. Current R1
batch selection prioritizes truthful BREAKFAST / MAIN capacity.

No Recipe activation, new Nutrition runtime, schema/migration or meal-bundle
implementation is authorized by this classification operation.

## R1-D corpus-wide Planner admission — 2026-09-30

Accepted main: `e350e747a9c6e06e74b2cd450637c25a442c8749` (merged PR111).

Issue #112 now owns corpus-wide Planner admission rather than a one-recipe pilot.
Branch: `data/r1d-planner-capacity-candidate-audit`.

Phase A adds full published-catalogue admission visibility while keeping selection
fail-closed. Inactive, unsupported-role, Nutrition-unavailable and exact-energy
blocked recipes remain visible with explicit blockers instead of disappearing
before Planner diagnostics.

No schema/migration or authority weakening is part of Phase A. The next data step
is a machine-readable closure inventory across retained Russian source families,
then blocker-based production batches.

## R1 candidate universe widened — 2026-09-29

PR110 merged into main at:
`076de7026a48809d68f314189455b29f35e32a04`.

The user explicitly approved expanding R1 beyond the narrow USSR82 set.

R1 may now select candidates from all retained/reviewable recipe source families
under DATA-CORPUS-V1, including USSR82, School2022 and RU-MR-2019.

This is not blanket publication authority. Every recipe still needs exact
source/variant, FoodIngredient/form, Nutrition/Composition, consumed-Nutrition,
immutable RecipeVersion and activation authority.

Next bounded operation after this docs/state decision:
Recipe Nutrition Consumed-Authority Implementation Contract Gate.

No runtime/schema/data publication starts automatically.

## R1 cross-corpus consumed-Nutrition feasibility review — 2026-09-29

PR109 merged into main at:
`03984aae526ddcd7765f6df6f43608bd4ef0e3fa`.

Current bounded operation is docs-only:
`docs/family-food/r1-cross-corpus-consumed-nutrition-review.md`.

Retained evidence reviewed from the hash-pinned
`FamilyFoodOS-corpus-0.3.0-2026-09-20.zip` plus current repository contracts.

Key findings:
- FIC `RU-NUT-DB` is a licensed production source family for bounded exact food
  composition use; old archive rights-unresolved status is superseded by the
  later repository license receipt;
- School2022 has 471 resolved routes, 420 non-clinical, 377 non-clinical material
  executable and 376 non-clinical procurement-mass ready, but zero retained
  Nutrition-ready routes;
- School2022 also retains 976 source-valid nutrient-reconciliation rows across
  244 recipes, all marked do-not-reapply-retention and not-independent food
  profile calculation;
- RU-MR-2019 retained routes are not currently the short ordinary-household path;
- the recurring product gap is consumed Recipe Nutrition authority across
  preparation modes, not only USSR82-697.

No candidate-set change is authorized by this review. Issue #99 still owns the
selected R1 set. If School2022 is to enter R1 before successful R1-C, that requires
an explicit sequencing/candidate-set decision.

No runtime/schema/data publication is authorized.

## R1 activation-authority prerequisite — 2026-09-28

PR108 merged into main at:
`b6973baa2f93ecfaded9c93cb7e5711300f247ee`.

Reviewed authority result for USSR82-697:

- R1-B source truth remains valid;
- USSR82 Table 23 corroborates the exact source-branch boiling mass path
  107 g net → 28% thermal loss → 3% portioning loss → 75 g finished chicken;
- the collection baseline and Table 23 75 g row align the selected recipe branch
  with semi-eviscerated category-II chicken (155 g gross / 107 g net);
- current R1-B binds CHICKEN_CATEGORY_1_RAW / category-I authority, so that
  source-to-canonical mapping is not exact enough for activation and must remain
  historical-only for this recipe;
- this is mass/process evidence, not V2 nutrient-retention evidence;
- current repository has no accepted exact ENERGY_KCAL retention authority for
  this exact chicken/process;
- current RECIPE_COMPOSITION_NUTRITION_V1 rejects transformed Composition
  bindings;
- recipe source has no cooked-output nutrient analysis supporting Route B.

Disposition:
`ROUTE_C / REMAIN_INACTIVE`.

Current branch:
`docs/r1-activation-authority-prerequisite`.

Contract:
`docs/family-food/r1-activation-authority-prerequisite.md`.

No activation/runtime/schema/data publication is authorized by this gate.
Next work remains inside R1: either correct the exact category-II FoodIngredient
authority first and then review exact consumed-Nutrition authority, without
preselecting retention/transformation as the only path, or review another selected
R1 candidate. A transformed Composition route requires exact reviewed
yield/retention evidence; a distinct exact cooked/prepared-product Nutrition route
requires source evidence and its own reviewed publication/calculation contract.
Any new Recipe Nutrition calculation/publication seam requires a versioned
Implementation Contract Gate.
R2 remains blocked until successful R1-C unless sequencing is explicitly changed.

## R1-C production-proof preflight — 2026-09-28

PR107 / #100 merged into main:
`b27ab1e6338fd0ae76f25ce0040416fc15780891`.

User explicitly authorized R1-C.

Preflight found a hard product-data prerequisite:

- R1-B active Planner-eligible RecipeVersions: 0;
- USSR82-697 is published but inactive;
- activation reason is pending reviewed transformation authority;
- four other R1-B candidates remain blocked;
- R1-B input energy 255.892000 kcal is not final cooked-dish Nutrition;
- Step 7 forbids unreviewed numeric transformation/yield/retention publication.

Current branch:
`docs/r1c-production-proof-prerequisite`.

Contract:
`docs/family-food/r1c-production-planner-proof-prerequisite.md`.

R1-C runtime/product proof must not use synthetic candidates or weaken authority.
The next support operation must review a truthful activation-authority route before
a successful R1 Planner week can be claimed.

No R2/R3, Gate1-CLOSE, Shopping or later scope is authorized.

## #100 Planner energy-allocation runtime authorized — 2026-09-27

PR105 merged into main:
`690a17a8c220e7e8f8e93bd63ba46356c73f0503`.

The user explicitly authorized continuation after the merged Contract Gate.

Current branch:
`feat/planner-energy-allocation-v04`.

Runtime contract:
`docs/family-food/planner-energy-allocation-contract.md`.

Bounded work:
- migration 0041;
- reviewed allocation-ready Meal Pattern program versions;
- immutable selection energy shares;
- planner-v0.4 allocation and trace;
- exact replay/conflict/rollback verification;
- preserve planner-v0.3 semantics.

No R1-C / Shopping / Recipe activation work is authorized.

## PR104 post-merge integrity correction — 2026-09-27

PR104 merged into main at:
`75e2854eff82955b5c01ccacaca35fe0fdc534bc`.

A full post-merge audit accepted the R1-B runtime/data result but found that
`state/progress.md` had been accidentally replaced in part by a truncated tool
rendering, deleting 1361 lines of durable historical receipts.

Current correction branch:
`fix/pr104-post-merge-integrity`.

Correction scope:
- restore exact accepted pre-PR104 progress history plus legitimate R1-B entries;
- replace RecipeVersion pre-0040 SQLite PRAGMA introspection with SQLAlchemy
  reflection;
- document the bounded shared transaction ownership used by R1-B atomic
  publication.

No migration, production data, RecipeVersion truth, Planner or R1-C behavior
changes are part of this correction.

PR105 (#100 Contract Gate) exists but must be synchronized after this correction
before merge.

## PR104 R1-B reviewed runtime disposition — 2026-09-27

Five candidates were reviewed against the retained hash-pinned corpus. Only
`USSR82-697` is published, with exact chicken/onion Composition bindings and
inactive status pending Step 7 numeric process authority. `USSR82-453` and
`USSR82-1081` are blocked by missing V2-compatible EGG/BUTTER_UNSALTED
Composition authority; `USSR82-467` and `USSR82-492` are blocked by an
unquantified salt ingredient in verified process text.

The package pins v20 and DC1 row receipts. PR104 must pass exact-head backend,
launcher, Docs, DC1 and nutrition CI before review-ready. Do not merge or begin
#100, R1-C, Shopping or API/UI as part of this operation.

## R1-B runtime authorized — 2026-09-27

PR103 merged into main:
`fb89cfeb84f4052233f82daa7dcc2d1c07aa971a`.

User explicitly authorized:
migration 0040 + publication of the five R1-B RecipeVersions.

Branch:
`feat/r1b-recipe-versions`.

Contract:
`docs/family-food/r1b-source-output-contract.md`.

Runtime scope:
- add immutable RecipeVersion source output fields;
- preserve historical rows as null;
- publish reviewed USSR82-453/467/492/1081/697 selected branches;
- pin exact Composition versions;
- validate deterministic V2 Recipe Nutrition;
- record activation disposition.

No Planner/#100/R1-C/Shopping work is authorized.

## R1-B source-output contract gate active — 2026-09-27

PR101 / R1-A merged into main:

`eb803cda82ce8073443981867291716a0eb0f0ad`.

User authorized continuation in the accepted sequence.

Current bounded operation is **docs-only**:
`#102 — R1-B source output/yield Implementation Contract Gate`.

Branch:
`docs/r1b-source-output-contract`.

Gate document:
`docs/family-food/r1b-source-output-contract.md`.

Reason:
the five R1-B source variants have exact source outputs 40/110/170/160/75 g, but
current RecipeVersion has no structured output/yield field. Persisting immutable
output truth requires a schema contract before runtime.

Proposed minimum:
- RecipeVersion.source_output_g nullable Decimal;
- RecipeVersion.source_output_text nullable text;
- expected migration 0040 after gate approval;
- no output→yield inference;
- no new retention factors;
- Recipe Nutrition remains input-Composition based;
- no Planner/Serving consumption yet.

Five candidate recipes remain:
USSR82-453, USSR82-467, USSR82-492, USSR82-1081, USSR82-697 exact chicken/main branch.

R1-A blockers USSR82-364 and USSR82-208 remain outside R1-B.

Do not start migration/runtime/RecipeVersion publication until this gate is merged
and R1-B runtime is separately authorized.

## R1-A WATER/SALT Planner-energy closure — 2026-09-27

Verified runtime/data head:
`c92a19bdc4f3760bb50f2957068682d62ac126cf`.

Correction after deep review:
- WATER and SALT were previously catalogue-ready but had V2 ENERGY_KCAL unknown;
- exact durable FIC records publish source-backed kcal=0.0;
- both existing identities receive non-current FIC profiles and ATOMIC v2;
- historical current profiles and ATOMIC v1 remain unchanged;
- R1-A result is now 11 publications + 7 late-state reuses + 2 blockers;
- all 5 declared R1-B-ready recipes have exact energy authority at dependency level.

Verification:
Docs #458 / DC1 #320 / Russian #193 / Registry #339 / Partial #251 — SUCCESS.
Registry and Partial focused, all backend shards and launchers are green.

No RecipeVersion or Planner change occurred.

## R1-A review-ready — 2026-09-27

Accepted base:
`9f72f6883e092cbf79930c7ac4a5a1314c7488d8`.

PR:
`#101`.

Verified runtime/data head:
`1f5cc62876a6985eb0d07f119de9b3ccaf9e35d9`.

Result:
- 20 dependencies;
- 9 accepted reuses;
- 9 exact FIC publications;
- 2 blockers;
- 5 of 7 selected recipes dependency-ready for R1-B.

Ready:
USSR82-453, USSR82-467, USSR82-492, USSR82-1081, USSR82-697 exact chicken/main branch.

Blocked:
- USSR82-364 on ING-0014 / Жир кулинарный;
- USSR82-208 on ING-0038 / anomalous FIC salted-cucumber source row.

The durable corpus archive was independently retrieved and all 11 published
source raw-record hashes rechecked.

Exact runtime verification:
Docs #446 / DC1 #308 / Russian #181 / Registry #317 / Partial #239 — SUCCESS.
Registry focused = 400 passed; all backend shards + launchers are green.

No RecipeVersion publication/activation and no Planner change occurred.

Stop after PR101 review/merge. R1-B requires separate explicit authorization.

## R1-A authorized — 2026-09-27

Accepted base:
`9f72f6883e092cbf79930c7ac4a5a1314c7488d8` (merged PR98).

The user explicitly authorized completing the original product meaning of Russian-data Steps 7–10.

Current bounded operation:
`R1-A — Planner-capacity dependency closure`.

Parent issue:
`#99`.

Separate Planner allocation issue:
`#100`.

R1 selected recipe set:
- USSR82-453 Яйца вареные;
- USSR82-467 Омлет (натуральный);
- USSR82-492 Сырники из творога;
- USSR82-1081 Блины;
- USSR82-697 chicken/main source-supported branch only;
- USSR82-364 Шницель из капусты;
- USSR82-208 Рассольник ленинградский.

R1-A owns only direct FoodIngredient/form/Nutrition dependency closure/publication.
No RecipeVersion publication/activation and no Planner change in R1-A.



## Post-PR96 sequencing correction — 2026-09-26

PR96 is merged into main at:
`7443f56b856184db6ddb040b9d68425db9f8d41a`.

PR97 is closed as **SUPERSEDED / DO NOT MERGE** and none of its commits are in main.

Correction:
- old DC1 statuses are historical inventory/planning evidence, not the current project state by themselves;
- later accepted Steps 4–10 established accepted source-authority decisions and precedents within their bounded scopes, reusable publication mechanics, Russian methodology, transformation applicability infrastructure, RecipeVersion publication precedent, V2 Recipe Nutrition authority, and Planner/MealPlan consumption integration;
- the durable corpus archive was later recorded at
  `[приватная ссылка на источник скрыта]`
  with SHA-256
  `c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea`;
- do not create a new per-recipe preflight milestone by default.

Correct continuation:
`accepted DATA-CORPUS-V1 contract/source foundation → dependency-ready DC2 where required → DC3 only after required dependencies are accepted → DC4 → Gate1-CLOSE → PR9`.

Recipe-specific form/Nutrition/classification/provenance checks remain normal bounded publication work when existing accepted publication paths and authority contracts are sufficient. If a batch requires a new or changed authoritative publication path, immutable authority contract, schema/migration boundary or cross-context rule, stop for the repository-required docs-only Implementation Contract Gate before runtime implementation.

PR98 restores sequencing only; it does not select or start the next production batch.

A dependent DC3 batch must not bypass unresolved required DC2 food/form/Nutrition dependencies. After PR98 merge, select one concrete bounded operation under Issue #67 before implementation begins.

## PR96 Step 10-B review-ready — 2026-09-26

Accepted base:
`1ef7d1ffd0896873034034b3eb629e62aa474803` (merged PR95).

Verified runtime/test head:
`8b38053697845c7c63936a6b462e98331f5bb7e1`.

Review:
`#5327127307 — READY TO MERGE STEP 10-B`.

Implemented:
- neutral Recipe Nutrition projection in Planner;
- exact-energy readiness with safe legacy default=false;
- exact `planner-v0.3`;
- unchanged `meal-role-recipe-v2`;
- neutral MealPlan/Serving Nutrition consumption;
- synthetic fully V2-bound PlannerService → MealPlan → Serving/day/week proof.

Verification:
- Docs #414 SUCCESS;
- DC1 #276 SUCCESS;
- Russian #163 SUCCESS;
- Registry #274: focused 391; backend 1074/804/776/968; launcher 643 passed, 2 skipped;
- Partial #207: focused 339; backend 1074/804/776/968; launcher 643 passed, 2 skipped;
- AI_ENABLED=false;
- mergeable=true; 0 behind; threads=0; diff audit clean.

No migration, production activation, meal_type or MealRole compatibility change occurred.

Stop for merge review. No self-merge.
After merge, any production activation/publication requires a separately authorized bounded operation.

## Step 10-B runtime started — 2026-09-26

PR95 / Step 10-A merged into main at:
`1ef7d1ffd0896873034034b3eb629e62aa474803`.

The user explicitly authorized the next bounded step.

Branch:
`feat/step10b-planner-mealplan-v2-nutrition`.

Implemented initial Step 10-B seam:
- PlannerConfig exact version = planner-v0.3;
- compatibility remains meal-role-recipe-v2;
- PlannerCandidate has additive exact_energy_ready=false by default;
- PlannerService reads Step10-A neutral Recipe Nutrition projection;
- legacy INCOMPLETE remains rejected unless exact V2 readiness is proven;
- MealPlan/Serving accepts the same neutral Nutrition consumption contract;
- legacy RecipeVersionNutrition remains structurally compatible;
- synthetic cross-context test proves V2 projection → Planner → MealPlan/Serving.

No migration or production Recipe activation is authorized or present.

Verification pending. Stop after review-ready Step 10-B PR.

## PR95 Step 10-A review-ready — 2026-09-26

Accepted base:
`4f9331a8fa73f8488a07295076b0425c00e6654e` (merged PR94).

Verified runtime head:
`3c779c7a0184be6f6838720b6fde78dbe482e8e8`.

Review:
`#5326633449 — READY TO MERGE STEP 10-A`.

Implemented:
- migration 0039 immutable Nutrition binding;
- exact Step 9 10 g butter binding publisher;
- canonical 54-code V2 Recipe Nutrition;
- RECIPE_COMPOSITION_NUTRITION_V1;
- neutral legacy/V2 consumption projection;
- BY_DIFFERENCE-only legacy carbohydrate mapping;
- fresh/replay/rollback/deactivation/immutability acceptance.

Verification:
- Docs #404 SUCCESS;
- DC1 #266 SUCCESS;
- Russian #153: 380 passed;
- Registry #257: focused 352; backend 1073/836/753/956; launcher 643 passed, 2 skipped;
- Partial #197: focused 300; full backend/launcher green;
- AI_ENABLED=false;
- mergeable=true; 0 behind; diff audit clean.

Production Step 9 Recipe remains inactive.

No Planner/MealPlan/planner-v0.3 work occurred.

Stop for merge review. No self-merge.
Step 10-B remains unauthorized until PR95 is merged and separately authorized.

## Step 10-A runtime started — 2026-09-26

PR94 merged at:
4f9331a8fa73f8488a07295076b0425c00e6654e.

The user explicitly authorized moving to the next bounded step.

Step 10-A branch:
feat/step10a-recipe-v2-nutrition

Draft PR:
#95

Implemented scope:
- migration 0039 binding table;
- Nutrition-owned binding repository/UoW;
- canonical 54-code Recipe V2 calculation;
- RECIPE_COMPOSITION_NUTRITION_V1;
- exact BY_DIFFERENCE-only legacy carbohydrate projection;
- exact Step 9 production binding entrypoint;
- focused migration/service/publication tests.

No Planner/MealPlan/activation work is authorized or present.

Verification pending. Stop after PR95 is review-ready; Step 10-B stays blocked.

 PR94 final compatibility correction review-ready — 2026-09-26

Semantic head:
5e2d9a9336a94798327e3a9445e0dffd41e05ff9.

Review:
#5326221930 — READY TO MERGE FINAL-CORRECTED STEP 10 CONTRACT GATE.

Review #5326205581 blocker is closed.

Exact V2 → legacy crosswalk under RECIPE_COMPOSITION_NUTRITION_V1:
- kcal ← ENERGY_KCAL;
- protein_g ← PROTEIN;
- fat_g ← FAT_TOTAL;
- carbohydrates_g ← CARBOHYDRATE_BY_DIFFERENCE only;
- fiber_g ← FIBER_TOTAL_DIETARY.

No AVAILABLE carbohydrate fallback and no STARCH+SUGARS synthesis.
Step 9 legacy carbohydrates remain None; legacy status remains INCOMPLETE.

Verification:
Docs #375 / DC1 #237 SUCCESS.
Registry focused 328 passed.
Partial focused 276 passed.
Sections 1–29 and acceptance 1–74 sequential.
mergeable=true; 0 behind; diff audit clean.

Stop for merge review. No self-merge.
Step 10-A requires separate authorization after PR94 merge.
Step 10-B remains unauthorized until Step 10-A merges.

## PR94 final compatibility blocker correction — 2026-09-26

Exhaustive review #5326205581 superseded the prior READY receipt and found one
remaining V2 → legacy projection ambiguity.

Correction implemented:

- legacy kcal ← ENERGY_KCAL;
- legacy protein_g ← PROTEIN;
- legacy fat_g ← FAT_TOTAL;
- legacy carbohydrates_g ← CARBOHYDRATE_BY_DIFFERENCE only;
- legacy fiber_g ← FIBER_TOTAL_DIETARY;
- CARBOHYDRATE_AVAILABLE never substitutes for legacy carbohydrates;
- STARCH + SUGARS_TOTAL never synthesizes legacy carbohydrates;
- the crosswalk is part of RECIPE_COMPOSITION_NUTRITION_V1;
- Step 9 legacy carbohydrates remain None and five-field status remains INCOMPLETE.

Adversarial acceptance now covers AVAILABLE/BY_DIFFERENCE disagreement, missing
BY_DIFFERENCE, forbidden starch+sugars synthesis and the exact Step 9 projection.

Current status: corrected semantic verification pending.
No runtime/schema/production mutation occurred.

## PR94 deep-corrected Contract Gate review-ready — 2026-09-26

Corrected semantic head:
560cce41e1c1ce54212052bd95dfc8fe4b0cdb13.

Corrected review:
#5326161326 — READY TO MERGE DEEP-CORRECTED STEP 10 CONTRACT GATE.

Deep review #5326074689 blockers are closed:

- RECIPE_V2_NUTRIENT_SET_V1 is the exact 54-code RU_NUTRIENT_REGISTRY_V2 snapshot;
- canonical Recipe Nutrition preserves every requested concept as AVAILABLE or UNKNOWN;
- RECIPE_COMPOSITION_NUTRITION_V1 separately versions row scaling, unknown
  propagation, aggregation, base-serving division and result rounding;
- V1 is intentionally gram-only, required-row-only and untransformed INPUT-basis;
- FOOD_COMPOSITION_APPLICABILITY_V2 remains the lower-level Composition version;
- Step 10-B Planner version is exactly planner-v0.3;
- meal-role compatibility remains exactly meal-role-recipe-v2;
- historical reads are independent of later mutable FoodIngredient active state;
- exact replay preserves original created_at and binding REPLACE is forbidden.

Verification:
Docs #373 SUCCESS; DC1 #235 SUCCESS; Registry focused 328; Partial focused 276;
54/54 request-set comparison PASS; sections 1–29 and acceptance 1–68 sequential;
mergeable=true; 0 behind; whitespace/conflict audit clean.

Stop for merge review. No self-merge.
Step 10-A requires separate authorization after PR94 merge.
Step 10-B remains unauthorized until Step 10-A merges.

## PR94 deep-review blocker correction — 2026-09-26

Deep review #5326074689 superseded the prior READY receipt and found three
additional Contract Gate gaps:

1. canonical V2 nutrient request set was not frozen;
2. lower-level FOOD_COMPOSITION_APPLICABILITY_V2 did not version the new
   recipe-level scaling/aggregation formula;
3. Planner version remained "planner-v0.3 or equivalent" rather than exact
   persisted replay identity.

Correction implemented:

- RECIPE_V2_NUTRIENT_SET_V1 = exact 54-code RU_NUTRIENT_REGISTRY_V2 snapshot;
- every requested code is AVAILABLE or UNKNOWN; omission is not unknown;
- RECIPE_COMPOSITION_NUTRITION_V1 separately versions Recipe Nutrition scaling,
  aggregation, optional handling, per-serving division and rounding;
- V1 is bounded to required rows and untransformed INPUT-basis Composition;
- historical reads do not depend on later FoodIngredient.is_active;
- Step 10-B Planner version is exactly planner-v0.3;
- meal-role compatibility remains exactly meal-role-recipe-v2.

Current status: corrected semantic verification pending.
No runtime/schema/production mutation occurred.

## PR94 corrected Contract Gate review-ready — 2026-09-26

Corrected semantic head:
c23bca0e6df4787f8f083a976fd6257e454d1777.

Corrected review:
#5325809090 — READY TO MERGE CORRECTED STEP 10 CONTRACT GATE.

Review #5325781916 blockers are closed:

- binding ownership is frozen as Nutrition-owned derived calculation authority;
- one focused Nutrition UoW owns all dependency reads/classification/binding write;
- FRESH and EXACT_REPLAY recheck active Step 8 dependency in that UoW;
- external preflight is fail-fast only;
- calculation policy is exactly FOOD_COMPOSITION_APPLICABILITY_V2 and matches
  CompositionResult.calculation_version;
- race/policy/rollback adversarial acceptance is frozen.

Verification on corrected semantic head:
Docs #368 SUCCESS; DC1 #230 SUCCESS; Registry focused 328; Partial focused 276;
mergeable=true; 0 behind; numbering/whitespace/conflict audit clean.

Stop for merge review. No self-merge.
Step 10-A requires separate authorization after PR94 merge.
Step 10-B remains unauthorized until Step 10-A merges.

## PR94 blocker correction — 2026-09-26

Independent exact-head review #5325781916 superseded the prior READY receipts and
found three Contract Gate blockers:

1. binding owner/UoW was not frozen;
2. active Step 8 dependency was not explicitly rechecked inside the binding UoW;
3. calculation_policy_version was arbitrary nonblank text.

Correction implemented on the same PR branch:

- binding is Nutrition-owned derived calculation authority;
- Step 10-A gets one focused Nutrition-owned authority UoW / one connection and
  transaction;
- Recipe/RecipeVersion/RecipeIngredient, FoodIngredient, Composition, vector and
  registry dependencies are read-only inside that UoW;
- FRESH and EXACT_REPLAY both re-resolve dependencies and require active
  FoodIngredient inside the UoW;
- external preflight is fail-fast only;
- persisted policy is exactly FOOD_COMPOSITION_APPLICABILITY_V2 and must match
  CompositionResult.calculation_version;
- adversarial acceptance covers deactivation-after-preflight, replay recheck,
  policy mismatch and late-write rollback.

Current status: corrected semantic verification pending.
No runtime/schema/production mutation occurred.
No Step 10-A or Step 10-B runtime work is authorized.

## PR94 Step 10 Contract Gate review-ready — 2026-09-26

Accepted base:
d0a1a217d3e23b0b930f14de37405a7ca7ba3d16 (merged PR93).

Semantic head:
761871e36a5a019621eb0c8e7900b2dfcf5e2773.

Review:
#5325759751 — READY TO MERGE CONTRACT GATE.

Canonical contract:
docs/family-food/recipe-v2-nutrition-planner-integration-contract.md.

Key decisions:
- runtime is split into Step 10-A and Step 10-B;
- Step 10-A owns migration 0039, immutable RecipeIngredient→Composition binding,
  canonical V2 Recipe Nutrition and neutral consumption projection;
- Step 10-B starts only after A merge and owns Planner V2 readiness,
  planner-version advance and MealPlan/Serving integration;
- production Step 9 butter Recipe stays inactive through both;
- meal-role compatibility remains unchanged;
- legacy NutritionService remains behavior-compatible;
- no latest/current Composition inference or partial required-row V1/V2 mixing.

Verification on semantic head:
Docs #366 SUCCESS; DC1 #228 SUCCESS; mergeable=true; 0 behind; docs/state-only
scope; numbering/whitespace/conflict audit clean.

Stop for merge review. No self-merge. Step 10-A requires separate authorization
after gate merge. Step 10-B remains unauthorized until Step 10-A merges.

## Step 10 Contract Gate started — 2026-09-26

PR93 is merged into main at:

d0a1a217d3e23b0b930f14de37405a7ca7ba3d16

The user explicitly authorized continuing to the next bounded operation.

Preflight found that general V2 RecipeVersion Nutrition cannot safely select a
mutable/latest FoodCompositionVersion because RecipeIngredient currently has no
persisted Composition pin.

Current docs-only decision:

- expected migration 0039 adds immutable RecipeIngredient → CompositionVersion binding plus registry/calculation-policy pin;
- legacy NutritionService remains unchanged;
- new canonical V2 RecipeVersion Nutrition path is explicit;
- Planner receives only a bounded V2-safe energy projection;
- legacy INCOMPLETE candidates are not globally enabled;
- ROLE_COMPATIBILITY_V1 stays unchanged;
- production School2022 butter Recipe remains inactive;
- real production activation is a later bounded data-publication decision.

Canonical draft:

docs/family-food/recipe-v2-nutrition-planner-integration-contract.md

No runtime/schema/production mutation belongs in this gate.
Stop after review-ready PR; no autonomous merge or runtime implementation.

## PR93 corrected runtime verified — 2026-09-26

Verified runtime head:
`99f3d2b9ae592e9370a0f432316828da7a3b6cfb`.

Both transaction/replay blockers from the independent exact-head review are closed:
- strict trusted-seed classification rechecks required active FoodIngredients
  inside the Recipe Catalogue write UoW for both FRESH and EXACT_REPLAY;
- loader external preflight is fail-fast only, while postconditions accept the
  actual transactional fresh or exact zero-write replay result.

Adversarial tests cover both races and pass in focused suites.

Verification:
Docs #360; DC1 #222; Russian #123; Registry #201; Partial #152 — SUCCESS.
Focused 328/276; backend 1202/751/650/991; launcher 643 passed, 2 skipped.
`AI_ENABLED=false`.

Current status: READY FOR FINAL RE-REVIEW / explicit merge authorization.
No merge performed. No Step 10 work is authorized.

## PR93 transaction/replay blocker correction — 2026-09-26

Independent exact-head review superseded the earlier READY TO MERGE receipt and
identified two blockers in the preflight/write-UoW boundary.

Correction implemented on the same PR branch:
- strict trusted-seed classification re-resolves required FoodIngredients and
  requires active state inside the Recipe Catalogue UoW;
- loader external preflight is fail-fast only;
- actual transactional result may be either exact fresh publication or exact
  zero-write replay;
- adversarial tests cover dependency deactivation after preflight and a
  concurrent exact publisher winning after a FRESH preflight.

The previous runtime verification at
`31751069adec7ada062c8b4b7fcb291f4cd89bed` is superseded for runtime bytes.

Current status: correction implemented; exact-head verification and final
re-review required. Do not merge yet. No Step 10 work is authorized.

## PR93 Step 9 runtime-data review-ready — 2026-09-26

Accepted main:
`2c50782b17584a5708a946e497d6a628977420e9`.

Branch:
`feat/step9-school2022-recipe-runtime`.

Verified runtime head:
`31751069adec7ada062c8b4b7fcb291f4cd89bed`.

Semantic review:
`#5325378822 — STEP 9 RUNTIME/DATA READY TO MERGE`.

Delivered:
- one inactive School2022 53-19з Recipe;
- one immutable SOURCE_VERIFIED RecipeVersion v1;
- one exact 10 g Step 8 butter ingredient;
- two material RecipeSteps;
- institutional holding/14 °C source context only;
- deterministic 17-value V2 validation;
- strict fresh/replay/conflict/rollback;
- no migration/source-corpus/Step 10.

Important shared seams:
- `TrustedRecipeSeed.initial_is_active: bool = true`;
- strict_history opt-in on trusted reconcile;
- read-only Composition `find_version(food_id, version)`.

Existing callers preserve prior behavior.

Verification on runtime head:
Docs #358; DC1 #220; Russian #121; Registry #198; Partial #150 all SUCCESS.
Focused 326/274; backend 1202/751/648/991; launcher 643 passed, 2 skipped.

Stop for merge review. After merge, Step 10 requires separate authorization.

## Step 9 runtime/data publication authorized — 2026-09-26

Accepted main:
`2c50782b17584a5708a946e497d6a628977420e9` (merged corrected PR92 Contract Gate).

Branch:
`feat/step9-school2022-recipe-runtime`.

Canonical contract:
`docs/family-food/russian-recipe-version-publication-contract.md`.

The user explicitly authorized continuing after PR92 merge.

Bounded runtime:
- one inactive `SCHOOL2022_53_19Z_BUTTER_PORTION` Recipe;
- one immutable SOURCE_VERIFIED v1 RecipeVersion;
- one exact 10 g Step 8 butter ingredient;
- two material source-backed RecipeSteps;
- institutional holding/14 °C stay context only;
- deterministic 17-value V2 composition validation;
- strict fresh/replay/conflict/rollback;
- no migration/source-corpus/Step 10.

Stop after review-ready PR. No self-merge.

## PR92 corrected Step 9 Contract Gate review-ready — 2026-09-26

Accepted main:
`88a22a3cdfdd13d5481875dcd499abf06939582c`.

Branch:
`docs/step9-russian-recipe-version-contract`.

Verified corrected semantic head:
`3f7a4276ca623c23b61cb344c75e3751f2f83f54`.

Corrected semantic review:
`#5324890694 — CORRECTED STEP 9 CONTRACT GATE READY TO MERGE`.

Blocker #5324872702 is closed.

Applicability:
- exact process-evidence:40 hash pinned;
- institutional-only refrigerated holding is not a domestic RecipeStep;
- 14 °C remains institutional context;
- home storage remains not granted;
- production RecipeSteps are only material facts: no thermal treatment + cut into
  portions.

Planner/activation:
- fresh Recipe is inactive;
- additive `TrustedRecipeSeed.initial_is_active` defaults true for historical
  callers;
- Step 9 sets false;
- replay preserves current activation state;
- inactive Recipe is absent from Planner candidate enumeration;
- Step 10 owns activation and V2 Planner integration.

Everything else remains as frozen by the Step 9 gate: exact 10 g Step 8 butter,
SOURCE_VERIFIED immutable version, deterministic 17-value V2 validation,
unknown WATER/carbohydrate, no migration/source-corpus/legacy Nutrition change.

Verification on corrected semantic head:
Docs #353 SUCCESS; DC1 #215 SUCCESS; mergeable=true; 0 behind main; threads=0;
scope/whitespace clean.

Stop for final review/merge. No Step 9 runtime until gate merge + separate
authorization.

## PR92 blocker correction — applicability + Planner activation — 2026-09-26

Accepted main:
`88a22a3cdfdd13d5481875dcd499abf06939582c`.

Branch:
`docs/step9-russian-recipe-version-contract`.

Independent re-review #5324872702 found two blockers.

### Applicability correction

Pinned exact process-evidence:
`ru-school2022:recipe:53-19з:process-evidence:40`
SHA-256
`5428e818127eceea1c69617e435666c6ce817666ba88bf7486b8c6ce4b60a6e4`.

It is explicitly institutional-only, domestic applicability unestablished and
not an executable domestic rule.

Corrected Gate publishes only:
1. no thermal treatment;
2. cut butter into portion pieces.

Refrigerated holding + 14 °C remain institutional source-context evidence.
`home_storage_status=not_granted` is preserved.

### Planner/activation correction

Current Planner enumerates all active Recipes.

Corrected Gate therefore:
- creates Step 9 Recipe inactive;
- authorizes additive `TrustedRecipeSeed.initial_is_active` with default true;
- Step 9 sets false;
- existing seed behavior remains active;
- replay preserves persisted activation state and never reactivates/deactivates;
- Step 9 Recipe is absent from Planner candidate pool before Step 10;
- Step 10 owns activation + V2 Planner integration.

No schema/migration/source-corpus expansion is introduced.

Current task: corrected Docs/DC1 + semantic re-review. No runtime work.

## PR92 Step 9 Contract Gate review-ready — 2026-09-26

Accepted main:
`88a22a3cdfdd13d5481875dcd499abf06939582c` (merged PR91).

Branch:
`docs/step9-russian-recipe-version-contract`.

Verified semantic head:
`b0b5f890ce850075ea91d43e54bc8f93a6497c0d`.

Canonical gate:
`docs/family-food/russian-recipe-version-publication-contract.md`.

Semantic review:
`#5324830015 — READY TO MERGE STEP 9 CONTRACT GATE`.

Frozen target:
School2022 `53-19з — Масло сливочное (порциями)`
→ exact Step 8 butter 10 g
→ one immutable SOURCE_VERIFIED RecipeVersion
→ deterministic available V2 nutrition.

Key boundaries:
- exact six-record source lineage hashes pinned;
- factual normative-card rights policy, no PDF/layout/media redistribution;
- historical v0.3 blockers explicitly adjudicated;
- no canonical carbohydrate/WATER invention;
- no legacy NutritionService/current-profile switch;
- read-only exact Composition lookup only if runtime needs it;
- strict fresh/replay/conflict wrapper around Recipe reconcile;
- no source-corpus persistence expansion;
- no migration; 0033 reserved / head 0038;
- no Step 10.

Verification on semantic head:
Docs #350 SUCCESS; DC1 #212 SUCCESS; mergeable=true; 0 behind main; threads=0;
scope/whitespace clean.

Stop for final review. No runtime Step 9 until gate merge + separate authorization.

## Step 9 Russian RecipeVersion Contract Gate — 2026-09-26

Accepted main:
`88a22a3cdfdd13d5481875dcd499abf06939582c` (merged PR91 / accepted Step 8 runtime).

Branch:
`docs/step9-russian-recipe-version-contract`.

Canonical gate:
`docs/family-food/russian-recipe-version-publication-contract.md`.

Target:
School2022 `53-19з — Масло сливочное (порциями)`.

Key preflight:
- one exact 10 g butter dependency is now closed by Step 8;
- exact source-card/variant/demand/process/selection/route hashes are pinned;
- historical v0.3 `publication_ready=false` is explicitly adjudicated rather
  than ignored;
- canonical project policy permits factual normative recipe publication while
  excluding publisher layout/photos/logos/third-party commentary;
- Recipe Catalogue schema/UoW is sufficient, no migration expected;
- narrow preflight must reject unexpected existing Recipe history rather than
  silently append;
- old NutritionService current-profile path is intentionally not used because
  Step 8 FIC profile is non-current;
- deterministic acceptance is exact ATOMIC v1 + V2 composition scaled to 10 g;
- carbohydrate and WATER remain unknown;
- Step 10 Planner integration remains separate.

Current authorization is docs-only. Stop after gate review-ready delivery.

## Step 8 runtime/data review-ready — PR91

Accepted main:
`76ca8f8ffba589576af4e0fad4d7a4817a84089f` (merged PR90).

Branch:
`feat/step8-recipe-dependency-butter-runtime`.

Verified runtime/test/workflow head:
`068847f4a3b886e6b8133558f2d4820a6a01474e`.

Delivered exact production bundle:

```text
BUTTER_PEASANT_72_5_UNSALTED
→ FIC RU-NUT-DB code 1417 / DB/533
→ non-current profile
→ 26 source observations
→ 17-value RU_NUTRIENT_REGISTRY_V2 vector
→ ATOMIC v1 / INPUT
```

Critical guards:
- exact source hash pinned;
- `salt_ad=0.0` is source-only no-added-salt form evidence;
- no sodium inference;
- non-zero/null/missing salt evidence rejects publication;
- `water=null` remains unknown and WATER is absent from vector;
- generic butter/USDA profile unchanged;
- no yield/retention/transformation/applicability;
- no RecipeVersion;
- no migration; 0033 reserved, head 0038.

Fresh publication creates one ingredient/profile/seal/composition with 17 values,
commits once and preserves foreign keys. Exact replay writes zero rows and retains
IDs. Identity conflict and injected late publication failure leave the database
unchanged.

Verified on `068847f4a3b886e6b8133558f2d4820a6a01474e`:
Registry #180 SUCCESS (focused 310; backend 1205/798/614/959; launcher 643/2
skipped), Partial #139 SUCCESS (focused 258; same broad counts), Russian #116,
Docs #347 and DC1 #209 SUCCESS.

An early pre-review GitHub blob transport attempt corrupted UTF-8 Python bytes.
It was detected before review readiness and replaced byte-for-byte from the
syntax-checked local source. Final committed files contain no mojibake/control
characters; CI above ran only after the corrected bytes and explicit Step 8
workflow coverage were in place.

Stop for final review. No self-merge and no Step 9.

## Step 8 runtime/data publication authorized — 2026-09-25

Accepted main:
`76ca8f8ffba589576af4e0fad4d7a4817a84089f` (merged PR90 / corrected Step 8 Contract Gate).

Branch:
`feat/step8-recipe-dependency-butter-runtime`.

Canonical contract:
`docs/family-food/recipe-dependency-food-batch-contract.md`.

The user explicitly authorized continuing after PR90 merge.

Bounded runtime target:
- one new exact FoodIngredient: `BUTTER_PEASANT_72_5_UNSALTED`;
- exact FIC DB/533 / code 1417 profile;
- source-only `salt_ad=0.0` guard for no added salt;
- `water=null` preserved as unknown;
- 17 V2 values;
- non-current profile;
- ATOMIC v1 / INPUT;
- existing generic butter/USDA history unchanged;
- no transformation/applicability;
- no migration.

Stop after review-ready PR. No Step 9.

## PR90 corrected Step 8 Contract Gate review-ready — 2026-09-25

Accepted main:
`8ae941a1f5c4f07177b2e80272e582f8690dd747`.

Branch:
`docs/step8-recipe-dependency-food-batch-contract`.

Verified corrected semantic head:
`f0b2fa24403589de8b6c16a20b3cc326772c0fbe`.

Corrected semantic review:
`#5314905510 — CORRECTED STEP 8 CONTRACT GATE READY TO MERGE`.

Re-review blocker #5312850815 is closed by exact source evidence:

- FIC DB/533 `salt_ad = 0.0`;
- source label `Добавленная соль`;
- disposition remains `SOURCE_ONLY_NO_V2_TARGET`;
- accepted only for the exact no-added-salt form binding;
- not V2 nutrition, not zero sodium, no sodium inference;
- non-zero/null/missing salt evidence fails closed.

All other Step 8 boundaries remain unchanged:
one exact butter food, 17-value sparse V2 vector, WATER unknown, non-current
profile, ATOMIC v1 / INPUT, no transformation, no migration, no Step 9/10.

Verification on corrected semantic head:
Docs #345 SUCCESS; DC1 #207 SUCCESS; mergeable=true; 0 behind main; threads=0;
scope/whitespace clean.

No runtime/schema/production data was changed.

Stop for final review/merge. After merge, Step 8 runtime publication requires
separate explicit authorization.

## PR90 Step 8 Contract Gate blocker correction — 2026-09-25

Accepted main:
`8ae941a1f5c4f07177b2e80272e582f8690dd747`.

Independent re-review #5312850815 found one blocker:
the contract had not explicitly bound School2022's unsalted requirement to the
salinity-unspecified FIC DB/533 display identity.

Correction:

- exact FIC DB/533 field `salt_ad = 0.0`;
- frozen source label `Добавленная соль`;
- existing Step 4 disposition `SOURCE_ONLY_NO_V2_TARGET` preserved;
- accepted only as Step 8 form-compatibility evidence for **no added salt**;
- not a V2 nutrient and not a zero-sodium claim;
- no inference from sodium;
- changed/non-zero/null/missing `salt_ad` fails closed.

All other Step 8 decisions remain unchanged: one butter food, 17-value V2 vector,
WATER unknown, non-current profile, ATOMIC v1 / INPUT, no transformation and no
migration.

Current task: exact-head Docs/DC1 re-verification and corrected final review.
No runtime/data publication or merge.

## Step 8 Contract Gate review-ready — PR90

Accepted main:
`8ae941a1f5c4f07177b2e80272e582f8690dd747` (merged PR89 / accepted Step 7 runtime).

Branch:
`docs/step8-recipe-dependency-food-batch-contract`.

Canonical contract:
`docs/family-food/recipe-dependency-food-batch-contract.md`.

Verified semantic head:
`49c291ab5e46a88e34a6f3ae897c32f4cccc6378`.

Review:
`#5303638521 — READY TO MERGE CONTRACT GATE`.

Frozen vertical slice:

```text
School2022 53-19з — Масло сливочное (порциями)
→ BUTTER_PEASANT_72_5_UNSALTED
→ licensed FIC RU-NUT-DB code 1417 / DB/533
→ non-current V2 profile
→ 17-value sparse sealed vector (WATER unknown)
→ ATOMIC v1 / INPUT
```

Critical preserved boundaries:

- existing generic `BUTTER_UNSALTED` / USDA FDC 173430 unchanged;
- School2022 source calculations are not production food-nutrition authority;
- FIC raw record hash pinned to
  `b21345dd5ffa8b1348931808067b116940a252abec6c26b01870c192829a711d`;
- `water=null` is not coerced/inferred;
- no current selector switch;
- no YieldModel/retention/Transformation/Applicability rows;
- no migration; 0033 remains reserved and head stays 0038;
- no Step 9/10.

Semantic verification:
Docs #343 SUCCESS; DC1 #205 SUCCESS; mergeable=true; 0 behind main;
unresolved review threads 0; patch whitespace/conflict audit clean.

This is a docs-only gate. No runtime/schema/production data was published.

Stop for final review/merge. After merge, Step 8 runtime/data publication needs
separate explicit authorization.

## Step 8 recipe-dependency food batch Contract Gate — 2026-09-24

Accepted main:
`8ae941a1f5c4f07177b2e80272e582f8690dd747` (merged PR89 / accepted Step 7 runtime).

Current branch:
`docs/step8-recipe-dependency-food-batch-contract`.

Canonical gate:
`docs/family-food/recipe-dependency-food-batch-contract.md`.

Bounded target:

```text
School2022 53-19з — Масло сливочное (порциями)
→ BUTTER_PEASANT_72_5_UNSALTED
→ licensed FIC RU-NUT-DB code 1417 / DB/533
→ non-current V2 profile
→ sparse 17-value sealed vector
→ ATOMIC v1 / INPUT
```

Critical evidence:

- School2022 PDF SHA-256
  `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`;
- §1.4 freezes butter at 72.5% fat for recipe norms;
- procurement-quality page 261 requires unsalted butter and identifies the
  peasant class at at least 72.5%;
- recipe 53-19з has gross=net=10 g and no thermal treatment;
- FIC DB/533 source code 1417:
  `Масло сливочное крестьянское, 72,5%`;
- exact FIC raw record hash:
  `b21345dd5ffa8b1348931808067b116940a252abec6c26b01870c192829a711d`;
- retained FIC archive independently reverified at the accepted
  206692075-byte / `c0d90020...` identity;
- DB/533 `water=null`: do not coerce or infer; expected vector has 17 values.

Preservation:

- generic `BUTTER_UNSALTED` and USDA FDC 173430 history unchanged;
- no current-profile selector switch;
- no transformation/yield/retention/applicability rows;
- no migration; 0033 stays reserved, head stays 0038;
- no Step 9/10.

The one-food size is intentional: it closes one exact Step 9 vertical dependency
without widening catalogue scope.

Boiled egg 54-6о was rejected as the immediate vertical slice because boiling
would require unsupported production transformation nutrition and the retained
FIC cooked-egg candidate is structurally quarantined.

Current authorization is docs/preflight only. Stop after Contract Gate delivery;
no runtime/data publication before review/merge.

## Step 7 runtime review-ready — PR89

Accepted main:
`71e4cfc63908440a54631e68b7507e94311980d2` (merged PR88 / accepted Step 7 Contract Gate).

Branch:
`feat/step7-transformation-applicability-runtime`.

PR:
`#89 — Step 7: transformation applicability runtime`.

Verified runtime/test/workflow head:
`e481b6cda42afa2f33e5239262dae3f3c6780797`.

Delivered contract-preserving runtime:

- one dependent immutable `TransformationApplicability` per exact
  `FoodTransformation`;
- additive `0038_transformation_applicability`, no accepted-table rebuild/backfill;
- registry-aware V2 retention read/write that proves persisted row registry identity;
- explicit V2 transformed-composition publication;
- separate applicability-aware V2 calculator;
- exact food, explicit season and sequential evidence-scope enforcement;
- DB- and repository-level late-applicability rejection;
- same-UoW failure rollback;
- legacy V1 calculator, retention snapshot/digest and legacy publication paths unchanged;
- zero production numeric Book2002 / School2022 / legacy loss-factor publication.

Verification on `e481b6cda42afa2f33e5239262dae3f3c6780797`:

- Russian nutrition methodologies #113 — SUCCESS;
- Nutrient Registry V2 #169 focused — 280 passed, including all three Step 7 suites;
- Partial nutrition profiles #130 — SUCCESS:
  - focused 228 passed;
  - full backend shards 1252 / 768 / 582 / 962 passed;
  - launcher 643 passed, 2 skipped;
- Nutrient Registry V2 launcher — 643 passed, 2 skipped;
- AI_ENABLED=false;
- GitHub PR patch audit: no trailing whitespace/conflict markers, bounded Step 7 scope;
- direct local git shell check unavailable because the container could not resolve github.com.

Review concerns closed during implementation:

- historical tests expecting 0037 as schema head were advanced without removing 0037 from the prefix;
- synthetic V2 persistence fixture now satisfies existing partial-profile invariants;
- rollback is proven by an injected exception after attempted Step 7 publication;
- registry-aware reader is tested against a physically mixed persisted V1/V2 retention profile;
- late applicability is rejected both by repository and direct SQLite trigger;
- focused CI explicitly includes the new Step 7 test suites.

Stop boundary:

- PR89 may be reviewed; no autonomous merge;
- no Step 8 / Step 9 / Step 10;
- no production numeric source-loss publication;
- after PR89 merge, stop and wait for separate Step 8 authorization.

## Step 7 Contract Gate review-ready — PR88

Accepted main:
`6ec1069d867388e5d1f4782ce6cdeed08c017694` (merged PR87).

Branch:
`docs/step7-transformation-applicability-contract`.

Verified semantic contract head:
`7068b4d7af9d0b8817e933daeaa89a08f68feb26`.

Canonical contract:
`docs/family-food/transformation-applicability-contract.md`.

Key frozen boundaries:

- existing CompositionCalculator / retention writer/reader remain V1-compatible;
- old retention snapshot digests are not rewritten;
- V2 retention requires explicit registry-aware publication/read validation;
- no same-code automatic V1→V2 carry-forward;
- TransformationApplicability is a one-to-one dependent record of an immutable
  FoodTransformation;
- exact food / season / source evidence scope are explicit;
- late applicability after composition publication is forbidden;
- explicit V2 transformed publication validates applicability before insertion;
- expected migration is 0038_transformation_applicability;
- initial runtime publishes zero production numeric source-loss factors.

Contract verification:
Docs #335 SUCCESS; DC1 #197 SUCCESS.
Final semantic review #5299903757: READY TO MERGE CONTRACT GATE.

After PR88 merge, stop. Step 7 runtime/0038 requires separate authorization.
Do not start Step 8/9/10 automatically.


## Step 7 transformation applicability Contract Gate — 2026-09-24

Accepted main:
`6ec1069d867388e5d1f4782ce6cdeed08c017694` (merged PR87 / accepted Step 6B).

Current branch:
`docs/step7-transformation-applicability-contract`.

Canonical gate:
`docs/family-food/transformation-applicability-contract.md`.

Current authorization is docs/preflight only.

Critical facts:

- current Composition calculation and retention writer are V1-pinned;
- 0035 made retention rows registry-version-aware but historical retention domain
  snapshots/digests intentionally omit registry identity;
- therefore Step 7 must not mutate old retention snapshot shape;
- V1/V2 same-code identity is not sufficient retention authority;
- exact food/season/operation/source applicability must be explicit;
- supplied loss/retention corpus evidence is not production-ready numeric
  authority.

Gate direction:

- one-to-one dependent `TransformationApplicability` per immutable
  `FoodTransformation`;
- no late applicability after a transformation is used by composition history;
- explicit registry-aware V2 retention publication seam;
- legacy `CompositionCalculator` remains V1;
- separate applicability-aware V2 calculator;
- expected additive migration `0038_transformation_applicability`;
- zero production numeric loss-factor publication in initial Step 7 runtime.

Stop after Contract Gate review/merge. No runtime 0038, Step 8, Step 9 or Step 10
without separate authorization.


## Step 6B runtime review-ready — PR87

Accepted main:
`ef021c44e3166fbd2aa930c35b57dcb258e11bcc` (merged PR86).

Branch:
`feat/step6b-meal-plan-reference-methodology-pins`.

Verified runtime/test head:
`8853d2a09240d26997c83915bc4167ab39979323`.

Step 6B implementation is review-ready.

Key delivered semantics:

- one optional complete-or-zero methodology pin set per MealPlan revision;
- pin references exact immutable Step 6A selection;
- member birth_date / sex / height / weight / activity / goal / updated_at are
  frozen from authoritative HouseholdMember state;
- member updated_at is guarded by SQLite-safe CAS/write intent before plan write;
- Russian group-reference selections are revalidated at `MealPlan.week_start`;
- methodology pins persist atomically with MealPlan, meal-pattern pins, events
  and Servings;
- old MealPlans remain zero-pin and receive no backfill;
- revision history preserves old snapshot/selection while a later revision may
  pin newer member state or methodology selection;
- Planner does not provide methodology IDs and remains zero-pin until Step 10.

Migration:
`0037_meal_plan_reference_methodology_pins`.

Exact runtime verification:
Docs #331 SUCCESS; DC1 #193 SUCCESS; Russian #98 380 passed; Registry #139
focused 257 + 4/4 backend shards + launcher 643/2 skipped; Partial #109 focused
228 + 4/4 backend shards + launcher 643/2 skipped.

After final docs/state verification, PR87 may be reviewed for merge. No autonomous
merge. Stop before Step 7 / Steps 8–10.


## Step 6B runtime authorized — 2026-09-23

Accepted main:
`ef021c44e3166fbd2aa930c35b57dcb258e11bcc` (merged PR86).

Branch:
`feat/step6b-meal-plan-reference-methodology-pins`.

Read first:
`docs/family-food/persisted-nutrition-methodology-selection-contract.md`.

Bounded runtime target:

- MealPlan-owned reference-methodology pins only;
- migration `0037_meal_plan_reference_methodology_pins`;
- exact Step 6A selection ID per pinned member;
- immutable authoritative member target-input snapshot;
- complete-or-zero pin coverage;
- MealPlan.week_start reference date;
- Russian applicability revalidation at week_start;
- member updated_at CAS guard before plan commit;
- zero backfill for historical plans;
- no Planner/default/API/UI/source-native-policy change.

After review-ready delivery, stop. No merge or Step 7/Step 10 without separate
authorization.


## Step 6A runtime review-ready — PR86

Accepted main:
`e38692f7839ecab2da9499dc968dd01638227046` (merged PR85).

PR86:
`feat/step6a-member-reference-methodology-selection`.

Verified runtime head:
`e03be7b0c4a9b7766a961026cdf8de7d1f56d8d8`.

Step 6A implementation is review-ready.

Important final corrections:

- migration 0036 DDL is rollback-atomic under the custom runner;
- global `acceptance_request_id` cross-scope reuse fails closed;
- real SQLite concurrent Household/member writer is converted to a deterministic
  Step 6A conflict through an exact-token CAS/write-intent guard;
- semantic no-op is zero-write and intentionally does not persist/consume its new
  request ID; later reuse is an ordinary new command.

Exact runtime verification:
Docs #314 SUCCESS; DC1 #176 SUCCESS; Russian #81 358 passed; Registry #110
focused 257 + 4 backend shards + launcher 643/2 skipped; Partial #92 focused 228
+ 4 backend shards + launcher 643/2 skipped.

No MealPlan/0037/Planner/API/UI/source-native-policy change is in Step 6A.

After PR86 merge, stop. Step 6B / migration 0037 requires separate explicit
authorization.


## Step 6A runtime authorized — 2026-09-23

Accepted main:
`e38692f7839ecab2da9499dc968dd01638227046` (merged PR85).

Branch:
`feat/step6a-member-reference-methodology-selection`.

Read first:
`docs/family-food/persisted-nutrition-methodology-selection-contract.md`.

Bounded runtime target:

- MemberReferenceMethodologySelection only;
- migration `0036_member_reference_methodology_selection`;
- FAMILY_FOOD_NUTRITION_V1 baseline + optional Step 5 Russian group-reference;
- acceptance_request_id exact retry identity;
- expected_current_selection_id ordinary concurrency;
- Household/member token binding and stale-read protection;
- no MealPlan/0037/Planner/API/UI changes.

After review-ready delivery, stop. No merge and no Step 6B without separate
authorization.


## Step 6 corrected Contract Gate — PR85 re-review blockers resolved

Accepted base:
`3de3c58ee898284f8d2168af1aae04af754a6bfc` (merged PR84).

Branch:
`docs/step6-persisted-methodology-selection-contract`.

Canonical contract:
`docs/family-food/persisted-nutrition-methodology-selection-contract.md`.

PR85 re-review blockers are now resolved in the contract:

1. **Split signal:** runtime Step 6 is mandatory Step 6A/6B, not one migration.
   - 6A: member reference-methodology selection, expected 0036.
   - 6B: MealPlan reference pins/snapshots, expected 0037.
2. **Policy ownership:** `RU_SOURCE_NATIVE_*` is removed from member selection;
   it remains food/calculation policy for a later calculation/plan receipt.
3. **Replay identity:** persisted `acceptance_request_id` identifies exact retry;
   stale `expected_current_selection_id` remains a conflict unless the exact
   request ID is replayed.

Member selection now owns only personal reference configuration:
`FAMILY_FOOD_NUTRITION_V1` plus optional Step 5 Russian group-reference table.

Existing plans are never backfilled. Step 6B later supports zero-pin legacy plans
or complete pins only.

Current task remains docs-only PR85. No runtime migration/code is authorized.


## Step 6 persisted methodology selection Contract Gate — frozen 2026-09-23

Accepted base:
`3de3c58ee898284f8d2168af1aae04af754a6bfc` (merged PR84).

Branch:
`docs/step6-persisted-methodology-selection-contract`.

Canonical gate:
`docs/family-food/persisted-nutrition-methodology-selection-contract.md`.

Key decisions:

- methodology choice is a Household-owned immutable/versioned member selection,
  not a mutable HouseholdMember field;
- it is separate from MemberMealPatternSelection;
- `FAMILY_FOOD_NUTRITION_V1` remains the required personal baseline;
- Russian group reference is optional/additive and must pair with an explicit
  Russian source-native policy;
- published-zero estimate remains opt-in;
- MealPlan historical replay requires an immutable member methodology pin plus a
  snapshot of birth_date/sex/height/weight/activity/goal/member_updated_at;
- existing historical plans remain zero-pin legacy state; no invented backfill;
- methodology-pinned plans must use complete-or-zero member pin sets;
- expected next migration is 0036; reserved 0033 remains untouched;
- Step 6 does not change current Planner/NASEM behavior.

Current work is docs-only Contract Gate. Do not implement 0036/runtime until the
gate is merged and separately authorized.


## Step 6 persisted methodology selection Contract Gate — 2026-09-23

Accepted main:
`3de3c58ee898284f8d2168af1aae04af754a6bfc` (merged PR84).

Current branch:
`docs/step6-persisted-methodology-selection-contract`.

The user explicitly authorized Step 6. Under the repository-wide
Implementation Contract Gate rule, current work is docs/preflight only.

Preflight facts:

- Step 5 reviewed Russian reference table is merged and available explicitly;
- current personalized target path is `FAMILY_FOOD_NUTRITION_V1` /
  NASEM/DRI-based and remains the existing default;
- Russian source-native policy is explicit/versioned
  (`RU_SOURCE_NATIVE_STRICT_V1` or
  `RU_SOURCE_NATIVE_PUBLISHED_ZERO_ESTIMATE_V1`);
- `HouseholdMember` is mutable and has no historical profile revisions;
- `MealPlan` is immutable/revisioned and already pins
  `MemberMealPatternSelection`, but not nutrition methodology;
- historical target replay therefore cannot rely on current member state;
- no current migration uses `0036`; reserved `0033_recipe_template_catalogue`
  must remain reserved.

The Step 6 gate must decide the immutable selection + plan-pin/snapshot contract
before implementation. No runtime/schema change is authorized on this branch.

After contract review/merge, stop. Do not begin Step 6 runtime automatically.


## Step 5 runtime publication — authorized 2026-09-23

Accepted main:
`f12a3f58279eb07c710d1ff889cc70d933da3310` (merged PR83).

Current branch:
`feat/step5-russian-reference-table-runtime`.

The user explicitly authorized runtime Step 5 after merging the Contract Gate.

Read first:
`docs/family-food/reviewed-russian-reference-table-contract.md`.

Frozen runtime target:

- methodology `RU_MR_2_3_1_0253_21_ADULT_MICRONUTRIENT_V1`;
- exact 48 rows / 24 definitions × male/female;
- tables 11/12 + 16/17 only;
- completed age 19+;
- KFA-independent;
- exact Decimal source values/source units;
- exact source claim/page/table/row/column provenance;
- all canonical codes/units validated against `RU_NUTRIENT_REGISTRY_V2`;
- existing `ReviewedRussianReferenceTable`, provider and selector reused;
- unknown/tampered/drifted package fails closed;
- no DB write, schema or migration;
- NASEM/default Planner/API/UI paths unchanged.

Important source-semantic boundary:
`BETA_CAROTENE` preserves source/reference `mg/day` while registry canonical
unit is `µg`; this is same-definition mass-unit compatibility, not source
rewriting or nutrient substitution.

Tables 13/18 remain deferred because adequate-level semantics are not represented
by the current row model. Do not add `reference_kind` in this runtime PR.

Before publishing rows, bind the runtime package to the pinned source transport
hashes and exact source claim identities. If the exact transport evidence cannot
be reproduced, stop rather than fabricate claim IDs.

After review-ready delivery, stop. No merge and no Step 6 without a separate
explicit instruction.

## Step 5 reviewed Russian reference table contract gate — 2026-09-22

Accepted main:
`aa5ebcb4c70c9adee0fd1242f520ef1298f6b167` (merged PR82).

Current branch:
`docs/step5-reviewed-russian-reference-table-contract`.

The user authorized Step 5. Under the repository Implementation Contract Gate
rule, current work is docs/preflight only.

Preflight source facts from the supplied corpus:

- source: `RU-NEEDS-MR-2.3.1.0253-21`;
- official PDF SHA-256:
  `cf96c7ea7fab087d16b478b2c8c097406d7572e495b2beb43405e4fd05917d79`;
- population-reference package: 147 groups / 218 source nutrient rows /
  872 claims / 735 scalar lookups / 137 withheld;
- source package itself is transport evidence, not runtime authorization.

Proposed first production table is intentionally only 48 adult micronutrient
rows:

- tables 11/12 men;
- tables 16/17 women;
- 24 exact V2 definition mappings per sex;
- source `Старше 18 лет` maps to completed age 19+;
- KFA-independent;
- no source null-sex coercion.

Important deferrals:

- tables 9/14 energy/macros: Far-North adjustment applicability is not represented
  by the current row model;
- tables 10/15 percent-energy/ranges: not current daily-amount comparison truth;
- Vitamin D and Calcium: source footnotes change >65 values and the corpus
  withholds those cells;
- tables 13/18 are adequate-level references and are deferred because the
  current row model does not preserve reference kind; fluoride is therefore
  deferred with them;
- folate/Vitamin K: no accepted exact target-definition mapping for this table;
- cobalt/silicon/vanadium: no V2 target;
- children and pregnancy/lactation: outside current selector/publication contract.

Read:
`docs/family-food/reviewed-russian-reference-table-contract.md`.

Do not publish numeric rows or start runtime until this gate is merged and the
user separately authorizes runtime Step 5.

## Step 4C runtime publication — 2026-09-22

Accepted main: `be6eed3591752d38ece3de5892e4306134e8d762` (merged PR81).
Branch: `feat/step4-ru-nut-db-runtime-publication`.

Authorized scope: publish the exact five licensed RU-NUT-DB records through the
merged Step 3 V2 publication path.

Runtime design:
- refactor Step 3 to expose one transaction-neutral bundle application operation;
- preserve public `ReviewedNutritionPublicationService.publish(bundle)` behavior;
- add `ReviewedNutritionBatchPublicationService.publish_batch(...)` owning one
  UoW and one commit;
- fresh batch = five bundles / two new identities / 90 V2 values / five seals /
  five ATOMIC versions;
- replay = zero writes and stable IDs;
- conflict/failure on any food = rollback entire attempted batch;
- no migration/schema;
- all FIC profiles non-current; current USDA profiles preserved.

Data package:
`data/curation/ru-nut-db-step4-runtime/`.
It contains only the five reviewed source records, exact license attribution and
source link. The full FIC database is not republished.

Verification is pending on the runtime implementation head. Stop after PR review;
no self-merge or Step 5.


## Step 4B RU-NUT-DB semantic closure — 2026-09-22

Accepted main: `f7ac885dde055900b3a6397aa64a15fe698abe5b` (merged PR80).
Current branch: `data/step4-ru-nut-db-semantic-closure`.

The licensed five-record source mapping is frozen in:
`data/curation/ru-nut-db-step4-semantic-closure/`.

Result: 18 approved numeric fields and **90 V2 values — 18 per food**.
Source-published zero is retained as numeric zero with `VALUE` source state and
explicit provenance; it is not reclassified as missing/below-detection.

Eight fields remain deferred/source-only:
`carbh, a_vit, pp, carot, cholest, ethanol, sugar_ad, salt_ad`.

No migration/schema change is required by the semantic closure.

After Step 4B merge/review, runtime can implement the accepted five-food batch
using the exact mapping manifest.

Read:
- `docs/family-food/first-russian-food-batch-contract.md`;
- `data/curation/ru-nut-db-step4-semantic-closure/README.md`.

## Step 4 licensed RU-NUT-DB source correction — 2026-09-22

PR80 remains the docs-only Step 4 Contract Gate.

The user supplied a signed FIC license plus the original corpus archive. The
source-authority blocker is cleared for the pinned electronic `RU-NUT-DB`
snapshot; do not treat Book2002 as production numeric authority.

Exact FIC records are codes 1150,1187,1184,1204,66 with DB indices
252,126,69,254,103.

User decision: DB126 `Морковь свежая красная` creates new
`CARROT_RED_RAW`; it must not reuse generic `CARROT`. The five-food batch is
3 reuse + 2 create (`CARROT_RED_RAW`, `RICE_GROATS`).

The archive shows RU-NUT-DB and Book2002 values differ, especially rice, so they
must not be merged.

The next blocker is scientific field semantics, not rights:
`carbh` definition unresolved; hidden field bindings unresolved; source zero
semantics unresolved.

Do not seal a 13-row sparse vector yet because the seal is immutable. First
complete the bounded mapping closure, then implement the one-UoW five-food batch.

Read:
- `docs/family-food/first-russian-food-batch-contract.md`;
- `docs/family-food/fic-nutrition-license-receipt.md`.


## Step 4 first Russian food batch contract gate — 2026-09-21

Accepted main: `0ee9e5a3335e876d5a1de6a2c32ea245efe8e5e6` (merged PR79).
Current branch: `docs/step4-first-russian-food-batch-contract`.

Step 3 transactional publication is accepted. Current work is docs-only Step 4A.

Candidate batch is exactly five Book2002 records:
`SUGAR`, `CARROT`, `CABBAGE_GREEN`, `BEET`, and new
`RICE_POLISHED_DRY`.

The contract freezes:

- identity reuse/new-rice decisions;
- explicit ATOMIC versions 2/2/2/1/1;
- all profiles non-current;
- 60 retained source cells / 37 positive V2 values;
- source-native carbohydrate → V2 `CARBOHYDRATE_AVAILABLE`;
- below-detection → no numeric row;
- ash/organic acids → source-only evidence;
- one atomic five-food batch transaction;
- a new batch-orchestration seam because Step 3 `publish()` currently owns and
  commits its own UoW; Step 4 must reuse a transaction-neutral bundle operation
  and commit all five once;
- no migration/schema change.

Source-authority update: accepted repository evidence still says
`BLOCKED_PENDING_RIGHTS_REVIEW`, but on 2026-09-21 the user explicitly stated
that they possess permission. Treat the remaining gate as permission
evidence/scope review, not an assumption that permission is absent. Runtime/data
publication starts only after the permission is inspected and an authority receipt
records the applicable use/distribution scope.

Read:
`docs/family-food/first-russian-food-batch-contract.md`.

Do not publish numeric Book2002 values, change current profiles, or start Step 5
automatically.


## Step 3 transactional V2 publication runtime — 2026-09-21

Accepted main: `e5466121e4958cf4fb95ba9041d1c7926daab17e` (merged PR78).
Current branch: `feat/transactional-nutrition-publication-v2`.
Delivery PR: #79.

Read the merged contract first:
`docs/family-food/transactional-nutrition-publication-contract.md`.

Runtime implementation is bounded to publication mechanics only. Key seams:

- generic complete-profile `add()` remains historical V1 behavior;
- Step 3 uses a dedicated `add_unsealed()` writer inside its publication UoW;
- V2 persisted evidence uses `FFO_NUTRIENT_VALUE_EVIDENCE_V2`; V1 JSON/decoder
  remains unchanged;
- existing or replayed V1 seals cannot be rebound to V2;
- Step 3 profiles are always non-current;
- vector values are inserted before the immutable V2 seal; ATOMIC follows the
  readable seal; commit occurs once;
- exact replay is zero-write; authoritative conflicts/partial state fail closed;
- legacy CompositionCalculator remains V1-pinned; V2 transformation applicability
  remains Step 7.

No migration/schema change, Book2002 numeric publication, rights decision,
Russian food batch, target table, methodology persistence, recipes, Planner,
Gate1, Shopping, API/UI or AI work is included.

After PR79 final review/merge, stop before Step 4. Do not publish a Russian food
batch automatically.


## Step 3 transactional publication contract gate — 2026-09-21

Accepted main: `5343734e620c9f36d24aad54320c2196588b004d` (merged PR #77).
Current branch: `docs/step3-transactional-publication-contract`.

The user accepted the new pre-implementation process. This branch contains no
runtime/schema/data publication. It freezes the Step 3 contract before code.

Critical preflight finding: generic complete-profile repository insertion
automatically creates a V1 vector seal. Since one profile can have only one
immutable seal, Step 3 requires a specialized reviewed profile writer that
persists the profile/observations without legacy V1 bootstrap. Existing generic
behavior must remain unchanged.

No new migration is expected: 0034 supports partial profiles, 0035 supports
versioned nutrient values/seals, and ATOMIC Composition already references the
sealed profile. If implementation later needs a schema change, stop.

Two further preflight boundaries are frozen:

- the current vector reader decodes historical V1/FDC-shaped provenance; Step 3
  must add source-neutral V2 provenance decoding without fabricating FDC fields
  or rewriting V1 evidence; `source_nutrient_nbr` becomes optional legacy/source
  metadata for V2 while historical V1 reads retain their exact value;
- legacy CompositionCalculator intentionally reads V1 definitions. Step 3 must
  not make it V2-aware. V2 ATOMIC validation uses the version-aware vector reader
  and NutritionMethodologyService; transformation applicability remains Step 7.

Read:
`docs/family-food/transactional-nutrition-publication-contract.md`.

After this contract PR is reviewed/merged, do not start runtime implementation
without the next explicit authorization. Step 4 production food publication and
source-use decisions remain separate.


## Nutrient Registry V2 handoff — 2026-09-21

Accepted base: PR76 merge `011f4b74abd29f7b5ec77ab0f15998f781f43c43`.
Current branch: `feat/nutrient-registry-v2-adapters`.

Step 2 owns versioned nutrient identity and adapters only. V1 remains immutable;
V2 uses `(registry_version, code)`, adds RE/NE/tocopherol-equivalent concepts
and requires explicit method provenance for V2 source-native calculations.
Existing Composition retention lookups stay V1-pinned.

Migration: `0035_versioned_nutrient_registry`; reserved 0033 remains unused.
No product publication, source-rights decision, target-table publication or
Planner/API/UI switch is in scope.

After final review/merge, stop before step 3 transactional publication.

## PR76 final verification trigger — 2026-09-20

Final task-local corrections are complete: historical regression jobs restore
full Git history for provenance tests, and the current-table guard now includes
`food_nutrition_profile_observations`. No production/domain semantics changed in
these last corrections.

The next `Partial nutrition profiles` workflow run on this exact head is the
final acceptance target. After it, do not modify the branch; record review
evidence only in the PR.

## Partial nutrition profile storage handoff — 2026-09-20

Accepted base: PR75 merge `33659866348bbc56d705bb764bb3c864c2cce0be`.
Current branch: `feat/partial-nutrition-profiles`.

This is plan step 1 only. Partial profiles persist SQL NULL plus immutable source
observation state/literal/method/locator; they remain non-current for the legacy
selector and intentionally have no automatic V1 vector seal. Existing complete
profiles and pinned vector/composition history must remain unchanged.

Schema work is `0034_partial_nutrition_profiles`; reserved
`0033_recipe_template_catalogue` is not consumed. Future 0033 must be appended
after accepted 0034 in the explicit migration list to preserve existing exact
prefix histories.

Required final verification: focused domain/repository/migration/vector tests,
populated upgrade + failure rollback + backup restore/re-upgrade, full backend and
full launcher regression, AI disabled.

Do not start registry/adapters (plan step 2) until this PR is reviewed/merged.

## PR75 Russian methodology sync — 2026-09-20

PR74 is accepted at `4c9598b623b9042924bb1f8d864c56d3d0a407c4`; PR75 has been
synchronized with that main state.

The user explicitly confirmed authorization for the PR75 Russian methodology
implementation and explicitly approved
`RU_SOURCE_NATIVE_PUBLISHED_ZERO_ESTIMATE_V1`. The policy is opt-in only:
below-detection provenance and unknown detection limit remain, interpreted zero
is estimated, and it is not exact-zero/allergen/default-Planner authority.

PR75 trial evidence is now bound to accepted PR74 input/verification receipts and
nonnumeric profile reviews. A numeric-free CI receipt owns merge-review evidence;
the earlier external byte-identical trial claim is not required for acceptance.
Source reuse remains blocked and no canonical profiles are imported.

After PR75 review/merge, schema/profile persistence, registry publication,
source-use approval, target-table publication and Planner/API/UI enablement remain
separate gated work.

## Preserved pre-PR74-sync Russian methodology receipt — historical

The following block records the original PR75 branch state before PR74 merged.
Its base/status, local A/B-trial and “PR74 not presumed merged” wording are
superseded by the PR75 synchronized section above. It is historical evidence only.

### Original Russian methodology layer — 2026-09-20

User approved Russian method support and broader compatibility adaptation.
Base a9472c2a0bb0534b70b41c541aa0ac9b4cb26ba0. New policy layer and internal
services preserve V1 rather than relabel its USDA/NASEM semantics.
322 focused/regression tests passed; SQLite vector/ATOMIC read tested.
Independent audits caught held-observation provenance and energy partition issues;
fixed with explicit held state, original evidence receipt, basis/form checks and
reviewed disjoint energy partition requirement.

Five locked book profiles:25 core observations,50 evaluations;5 source-native
available carbs accepted per policy,3 unknowns in strict mode,3 explicitly marked
zero estimates in alternate mode. Two final trial files byte-identical. Numeric
trial stays in local deliverables/ru-methodology-trial-v1-final.json outside Git.
No source profiles imported, no automatic Russian norm table enabled.

Read docs/family-food/russian-nutrition-methodologies.md before continuation.
The next implementation dependencies (already directionally authorized) are
partial-profile persistence/registry, accepted target tables and method selection
in Planner/API/UI. Source rights and scientific mapping remain separate gates.
PR74 is not presumed merged. No new migration or live production write.


## PR73 blocker corrections handoff — 2026-09-20

User authorization is now explicit for fixing PR73 blockers and completing this
bounded evidence review only. The package remains non-production: 211 exact
source-input annotations, four route holds, no canonical IDs, no nutrient
equivalence, no retention authority.

The validator now fails closed on form authority, mapping semantics/flags and the
separate School2022 §1.5 heat-loss policy. Current-focus is merge-stable. Reverify
the final head; after review/merge stop for separate authorization before any
DC2 production publication payload.

## Exact source-input mappings — 2026-09-20

Base PR72 merge: `0322d0a74a0edf53802adc394446011a7d8acc06`.
Continuation authorized by user. Prepared211 school2022 occurrence annotations:
sugar89, carrot69, cabbage24, beet12, rice17. Two suspicious source rows hold
four execution routes. Source evidence confirms polished rice and puree20%.
Immutable corpus0.3.0 and previous packages preserved. No runtime publication.

Verification: eight offline tests (including adversarial authority, mass,
exception, route, summary and manifest changes); two full builds byte-identical.
Independent source audit identified exceptions and validator gaps, now covered.
See [package](../data/curation/dc2-exact-input-mappings/README.md).
Next: review this bounded overlay, resolve nutrient method/reuse and exact
canonical profile equivalence before a separately reviewed production payload.
The user has not yet answered the nutrient-method choice; no approval inferred.


## PR72 review hardening handoff — 2026-09-20

The first DC2 source/form review remains evidence-only. Review blockers were
addressed by expanding CI input triggers, adding fail-closed committed-output
validation for input receipt/routes/summary, and making current-focus valid
before and after PR72 merge. Reverify the final head; after review/merge stop
pending explicit authorization for a production DC2 publication payload.

## Current update — first DC2 batch review, 2026-09-20

PR71 merged at `9b1d5c73da4f1d779336a35e0e7e2c2d32363e85`.
The user authorized the next source/form review stage. See
[first-batch review](../data/curation/dc2-first-batch-review/README.md) and
[current focus](current-focus.md), which supersede older execution statuses below.
25 group decisions account for1532 occurrences and24 source-record candidates;
14 profiles have earlier visual evidence. No publication, accepted canonical
mapping or nutrient-policy change. The next exact blockers are documented in
publication-decisions.md; do not restart source discovery without reading them.


Updated: `2026-09-20`.

## Current handoff after PR70 merge

Accepted main is `b9768984392982bd05d28fc0f7793453fe8378b5` (merged PR #70).
PR #71 is being synchronized and verified for the user-authorized merge.
See [current focus](current-focus.md), [integration plan](../docs/family-food/corpus-v03-integration-plan.md)
and [reconciliation package](../data/curation/corpus-v03-reconciliation/README.md).

The PR70 recovery artifacts and source input hashes are preserved. Its final
head `514c6b1` has the same tree as the historical `c23227b` input pin used by
v0.3 reconciliation. Generated historical merge-status flags remain capture
metadata, not live project state. All current statuses are owned by this section
and current-focus; the receipt below is historical.

Reconciliation retains 547 crosswalk records, 2693 food occurrences and 46
review queues, all without production publication. Exact form/source/rights/
nutrient decisions are next proposed work, not automatically authorized.
After the authorized PR71 merge, stop. DC2/DC3/DC4, Gate1 and PR9 remain open.

## Preserved pre-merge PR70 handoff receipt — historical

The following text records the earlier delivery state. Its REVIEW-READY and
not-merged wording is superseded by the current handoff above.

### Original handoff

Updated: `2026-09-20`.

## Accepted base and governance

Accepted current main:

`d8c76a64483e3d5814e702be33c12cbe2e144160`

Current bounded operation:

`DATA-CORPUS-V1 / DC1 — Source authority + coverage inventory` — ACTIVE under
Issue #67.

Recovered implementation is REVIEW-READY on:

`data/data-corpus-v1-dc1`

Accepted SQLite migration head remains:

`0032_meal_plan_serving`

Reserved future migration remains:

`0033_recipe_template_catalogue`

DC2, DC3, DC4, Gate1-CLOSE and PR9 are NOT STARTED.

## Recovery checkpoint

The inconsistent pre-rebuild GitHub package is preserved for recovery under:

`data/curation/data-corpus-v1-dc1/recovery/pre-rebuild-b7bc19e8881ddc90/`

The exact original pre-rebuild bytes remain available at commit
`b7bc19e8881ddc90b95bd8d13c75e72ee4623295`. The copied recovery README was
later whitespace-normalized only for repository Docs verification; its metrics/data
content was not changed.

Known pre-rebuild commit:

`b7bc19e8881ddc90b95bd8d13c75e72ee4623295`

Recovery checkpoint completion commit:

`0c311848341da397b837abf12fcca4b442de8acd`

The old package is historical evidence only.

## Root cause recovered

The interrupted package consumed a text-rendered spreadsheet view as if it were
the complete v22.5 relationship-row shards.

The raw source contract requires:

`1550 + 1550 + 1550 + 1529 = 6179` rows.

Direct raw-XLSX parsing recovers all 68 candidate families and 991 relevant
source relationship/calculation rows. Missing rendered rows had previously been
misinterpreted as zero ingredient demand.

## Rebuilt package

Evidence package:

`data/curation/data-corpus-v1-dc1/`

Generator and validator:

- `scripts/build_data_corpus_v1_dc1.py`;
- `scripts/validate_data_corpus_v1_dc1.py`.

Current reconciliation:

- 68 candidate families;
- 991 relationship/calculation rows;
- 96 external ingredient identities;
- 33 accepted existing/alias mappings;
- 63 identities requiring later DC2-level closure if pursued;
- full accepted PR39 input contract: 350 recipe rows / 363 ingredient identities;
- structural source-Variant split: 31 one / 37 multiple;
- safe publication-branch split: 5 simple / 63 review-required;
- 33 existing mappings have exact current USDA FDC profile provenance identified,
  but recipe-form suitability remains review-required;
- 28 non-existing identities have a preferred source-family search target;
  exact source presence, record identity and form compatibility remain unverified;
- 35 identities are blocked on identity/form semantics before exact authority
  assignment.

The previous 95-demand result is not retained: it depended on unsafe
display-name deduplication. In particular `ING-0014` and `ING-0069` remain
separate identities; the v22.5/v22.13 label conflict is explicit evidence debt.

## Compatibility limits

For all 68 candidates:

- v22.5 calculation rows match v22.13 `CalcRows`;
- accepted PR #39 mapping aggregates are reproduced;
- v22.5 Variant counts match v22.13 `VariantBlocks`.

Full row-level relationship equivalence is not claimed because the exact
v22.13 row-nutrient shards were unavailable during recovery.

Recorded blockers include:

- 20 candidates with additional v22.13 non-calculation relationship rows;
- 20 used identities with v22.5/v22.13 label differences;
- 63 candidate families needing variant/choice/optional/boundary/compatibility/
  semantic review;
- all 33 existing profiles still need exact recipe-form suitability review;
- preferred source-family search targets are not evidence that a compatible
  source record exists and are not exact-record authority closure;
- assortment gaps in the preserved 68-family funnel.

## Verification evidence

Current review-fix verification:

- exact GitHub package audit: PASS for 68 candidates / 991 relationships /
  96 demands / 33 existing mappings / 63 non-existing mappings;
- safe branch split: 5 simple / 63 review-required;
- full PR39 input metadata: 350 / 363;
- current production nutrition seed metadata: 183 rows and exact Git blob identity;
- DC2/DC3 batch partitions: exact coverage with no overlap;
- authority assignment state present for all 96 demands;
- package SHA-256 manifest: PASS for all 11 generated artifacts;
- committed adversarial harness:
  `scripts/test_data_corpus_v1_dc1.py`.

Current heavy verification applies to the generator/generated-package bytes
finalized on branch head `78c81ff7f55c6878be9112b75f766c78fe73c639` before the following state-only
finalization commits:

- exact repository PR39 mapping inputs restored byte-for-byte: PASS;
- exact production nutrition seed restored byte-for-byte: PASS;
- raw XLSX generator source-hash enforcement: PASS;
- build A: PASS;
- build B: PASS;
- validator A/B: PASS;
- 15-case adversarial suite: PASS;
- build A == build B: PASS.

The generated package at `78c81ff...` is the output of the current generator.
Subsequent finalization commits are state-only and do not alter the generator or
generated package bytes covered by this evidence. Final-head automatic package
verification rechecks checksums, validator behavior and the formatted
15-case adversarial suite.

Raw source XLSX bytes are operator-managed external evidence. Exact required
filenames/hashes are recorded in `source-artifacts.json`. The ZIP/container
hash is diagnostic only; canonical source identity is the exact file set plus
per-file SHA-256. The raw source ZIP must not be uploaded as a GitHub Actions
artifact in this public repository. Automatic PR CI runs package verification;
full raw-source rebuild is manual `workflow_dispatch` against explicit
`target_ref`, using the temporary authenticated URL only through
`DC1_SOURCE_BUNDLE_URL`.

Final Docs verification and automatic package verification must be GREEN on the
review head before merge.

## Scope boundary

No production FoodIngredient/Nutrition/Composition/RecipeVersion publication,
schema, migration, Planner, API or UI change belongs to this PR.

## Stop condition

After DC1 review/merge, stop.

Do not automatically start DC2, DC3, DC4, Gate1-CLOSE or PR9.

## 2026-12-05 — Маршруты горячего выхода USDA

Положительная запись по #362 ожидает доказательств связи строки исследования с протоколом и конкретным назначением. Для воспроизведения использовать режим --cooking-yields и отдельную неперсональную копию каталога. [Проверка и причины удержания](../docs/family-food/foodos-usda-cooking-yields-results.md)
