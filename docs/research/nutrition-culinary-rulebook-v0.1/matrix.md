# Матрица правил и источников

**DRAFT / RESEARCH_ONLY · 3 декабря 2026 года.** Одна строка соответствует одному утверждению, сформулированному в третьем столбце. Категория указывает, кому принадлежит решение об этом утверждении. Класс действия (жёсткое условие, предпочтение, справка) указан в связанной карточке.

| Категория | Как использовать результат |
|---|---|
| Принято · 10 | Применима указанная часть действующей методологии FamilyFoodOS в её существующих границах. |
| Подтверждено владельцем · 7 | Решение владельца от 03.12.2026 действует для формулировки в третьем столбце, в исходных определениях и областях. Повторное экспертное согласование этой части не требуется. |
| Экспертиза · 7 | Есть первичное основание. Для указанного переноса требуется квалифицированное заключение. |
| Мало данных · 1 | Нет достаточного основания для решения по заявленной области. Указано, что именно нужно получить. |

| ID | Категория | Что классифицировано | Основание и локатор | Предел вывода или следующий шаг |
|---|---|---|---|---|
| [ENE-01](README.md#ene-01) | Принято | Расчёт личной EER, 19+, по поддерживаемой строке NASEM. | [NASEM 2023, гл. 5, табл. 5-16][eer] | Перенос на конкретный приём требует основания распределения. |
| [ENE-02](README.md#ene-02) | Подтверждено владельцем | Показ групповой ячейки МР с маркировкой возраста, пола и КФА. | [МР 2.3.1.0253-21, табл. 9, 14][mr] | При неполной группе ячейку не показывать как личную цель. |
| [NUT-01](README.md#nut-01) | Экспертиза | Оценка планового меню по AMDR за выбранный период. | [IOM 2005, Summary Tables, AMDR][amdr] | Сам расчёт референтных граммов уже принят. Уточнить период и совместимость углеводного определения. |
| [NUT-02](README.md#nut-02) | Принято | Выбор опубликованной строки Step 5 по принятой методике. | [МР 2.3.1.0253-21, табл. 11, 12, 16, 17][mr] | Проверить возраст и определение. Одно отклонение не доказывает дефицит. |
| [NUT-03](README.md#nut-03) | Экспертиза | Сопоставление меню с долей энергии из свободных сахаров. | [ВОЗ 2015, Sugars intake, Recommendations and remarks, с. 16][sugar] | Подтвердить числитель и знаменатель при напитках и смешанных блюдах. |
| [NUT-04](README.md#nut-04) | Экспертиза | Сопоставление меню с рекомендацией ВОЗ по натрию. | [ВОЗ 2012, Sodium intake, Recommendations and remarks][sodium] | Проверить натрий из соли, соусов и готовых продуктов без двойного учёта. |
| [NUT-05](README.md#nut-05) | Принято | Раздельный учёт определений волокон, сравнение с выбранной строкой DRI. | [ВОЗ 2023, Carbohydrate intake, рек. 4][carb] · [МР, с. 27][mr] · [DRI, прил. J, Total Fiber][fiber] | ВОЗ и МР приведены справочно. Переход на иной ориентир требует отдельного обоснования. |
| [MEAL-01](README.md#meal-01) | Принято | Соблюдение выбранных участником возможностей приёма. | [FamilyFoodOS, Meal Pattern Programs, §§3–6, 12–13][pattern] · [USDA/NESR 2024, табл. 4][nesr] | Новая программа или распределение энергии нуждается в собственном основании. |
| [GRP-01](README.md#grp-01) | Подтверждено владельцем | Указывать методику рядом с группой продукта. | [Health Canada, Figure 1][plate] · [ГИС ЗПП № 57827, таблица основных групп][rufood] | Выбор подписи не разрешает перенос группы между счётчиками. |
| [GRP-02](README.md#grp-02) | Экспертиза | Подсчёт вклада ингредиентов в суточный ориентир овощей и фруктов. | [ВОЗ 2023, Carbohydrate intake, рекомендация 2 и замечания][carb] | Квалифицировать включаемые формы и пересчёт съедобной массы. |
| [POR-01](README.md#por-01) | Подтверждено владельцем | Представить опубликованную иллюстрацию BNF в исходной форме. | [BNF, ноябрь 2021, Full portion size list, с. 1, 4–5][bnf] | Выход конкретной варки и персональная граница остаются отдельными утверждениями. |
| [POR-02](README.md#por-02) | Подтверждено владельцем | Представить российский пример условной порции рыбы или мяса. | [ГИС ЗПП № 57827, «Оптимальные наборы суточного рациона питания», группа 4][rufood] | Для зачёта смеси требуется отдельная масса продукта без соуса. |
| [CMP-01](README.md#cmp-01) | Подтверждено владельцем | Использовать визуальную модель тарелки как мягкий критерий. | [Health Canada, How to make a healthy meal, шаги 1–3, Mixed dishes][plate] | Расчёт процентов по массе или энергии исходником не установлен. |
| [CMP-02](README.md#cmp-02) | Принято | Требовать проверяемое основание ролей и совместной подачи для назначения. | [Контракт квалификации, «Повторное применение правила»][qual] · [FSS, Menu A, Friday/Lunch][fss] | Текущий контракт допускает повторное применение. Ограниченное полномочие по обычной подаче утверждено [отдельной поправкой](../../family-food/menu-first-qualification-contract-2026-12-02.md). |
| [DIV-01](README.md#div-01) | Подтверждено владельцем | Учитывать разнообразие как мягкий критерий ранжирования допустимых вариантов. | [ВОЗ, Healthy diet, 26.01.2026, Overview, принцип diversity][who] | Приоритет разнообразия уже предусмотрен. Доказательств универсальной недельной квоты нет. |
| [SUB-01](README.md#sub-01) | Принято | Требовать основания для автоматической замены в кулинарной роли. | [FamilyFoodOS, политика замены, §§9–11][sub] · [Контракт квалификации, строка о заменах][qual] | Технолог определяет применимые формы, пропорции и процессы для нового класса. |
| [YLD-01](README.md#yld-01) | Экспертиза | Перенос измерительной процедуры на класс домашней технологии. | [ГОСТ 31987-2012, §5.1][g87] · [ГОСТ 31988-2012, §§5.6.3–5.6.4, табл. 3–4][g88] | Формула воспроизводима. Для заявления о выходе нужны применимая карта или измерения. |
| [YLD-02](README.md#yld-02) | Принято | Проверять отдельно делимость продукта и возможность приготовить заявленную партию. | [Контракт квалификации, «Порция и масштаб»][qual] | Деление готовой порции не доказывает возможность уменьшить загрузку. |
| [SAFE-01](README.md#safe-01) | Экспертиза | Квалификация инструкции, защищающей готовую пищу от загрязнения при конкретном процессе. | [ВОЗ, Five keys to safer food manual, 2006, разд. II, ключи 1–2][keys] | ВОЗ даёт исходный принцип. Определить последовательность и применимость инструкции. |
| [SAFE-02](README.md#safe-02) | Мало данных | Назначение исполнимого срока повторного использования домашней партии в РФ. | [FoodSafety.gov 2023, Leftovers → Cooked meat or poultry][cold] · [Роспотребнадзор, 30.12.2025, готовые блюда из птицы][hold] | Нет цельного основания для указанной цепочки охлаждения, температуры и хранения. Отложить назначение срока. |
| [SAFE-03](README.md#safe-03) | Экспертиза | Перенос режима приготовления птицы на конкретный процесс в РФ. | [FoodSafety.gov, 21.11.2024, Safe Minimum Internal Temperature Chart, строка птицы][heat] | Значение таблицы США справочное. Нужен применимый режим и метод измерения. |
| [ING-01](README.md#ing-01) | Принято | Расчёт вклада по сопоставимому продукту, форме и определению нутриента. | [FAO/INFOODS v1.2, §I.4, табл. 1, §§III–IV][match] · [USDA SR Legacy, табл. 6][sr] | Подтверждать каждое новое сопоставление и применимость выхода и сохранности. |
| [ING-02](README.md#ing-02) | Принято | Проверять известный состав назначения против эффективных исключений его получателя. | [FamilyFoodOS, Composition Admission, 01.12.2026, Admission и оговорка 303/III][admission] | Полнота покупного продукта и основания для медицинского утверждения требуют отдельных доказательств. |
| [POP-01](README.md#pop-01) | Подтверждено владельцем | Ограничить область этого свода обычным питанием взрослых. | [МР, §§5.2–5.3, табл. 19–22][mr] · [NASEM 2023, табл. 5-15–5-19][eer] | Действительность методики для человека определяется её входами. За границей свода завершить только зависимый вывод. |
| [POP-02](README.md#pop-02) | Принято | Различать неизвестное, подтверждённый ноль и явно разрешённую оценку. | [FamilyFoodOS, Russian nutrition methodologies, Components and uncertainty][unknown] | Показывать известную часть с охватом. Проверять основание каждого нового преобразования. |

[eer]: https://www.nationalacademies.org/read/26818/chapter/7
[amdr]: https://www.nationalacademies.org/read/10490
[fiber]: https://www.ncbi.nlm.nih.gov/sites/books/NBK545442/?report=printable
[sugar]: https://www.who.int/publications/i/item/9789241549028
[sodium]: https://www.who.int/publications/i/item/9789241504836
[carb]: https://www.who.int/publications/i/item/9789240073593
[pattern]: https://github.com/Mitronomik/family-food-os/blob/3eaafc4641a89e015035b9cff63443183f1a0e20/docs/family-food/meal-pattern-programs.md
[nesr]: https://nesr.usda.gov/sites/default/files/2024-11/Frequency-meals-snacks_diet-quality-2025DGACSystematicReview.pdf#page=16
[plate]: https://www.canada.ca/en/health-canada/services/food-guide/eating-support/cooking/make-healthy-meals-plate.html
[rufood]: https://zpp.rospotrebnadzor.ru/advices/57827
[bnf]: https://www.nutrition.org.uk/media/pwdjfvj5/your-balanced-diet_16pp_final_web.pdf#page=4
[qual]: https://github.com/Mitronomik/family-food-os/blob/3eaafc4641a89e015035b9cff63443183f1a0e20/docs/family-food/menu-first-qualification-contract-2026-12-02.md
[fss]: https://www.foodstandards.gov.scot/consumer-advice/healthy-eating/planning-and-shopping/meal-ideas/set-menu-one
[who]: https://www.who.int/news-room/fact-sheets/detail/healthy-diet
[sub]: https://github.com/Mitronomik/family-food-os/blob/3eaafc4641a89e015035b9cff63443183f1a0e20/docs/family-food/recipe-localization-and-substitution.md
[g87]: https://protect.gost.ru/gost/details/c85f9ada-7b1c-4971-a85a-82eeca78c44c
[g88]: https://protect.gost.ru/gost/details/12e96dc5-c208-44d9-981e-e9e5be46a6d9
[keys]: https://www.who.int/publications/i/item/9789241594639
[cold]: https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts
[hold]: https://zpp.rospotrebnadzor.ru/news/federal/570096
[heat]: https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures
[match]: https://www.fao.org/4/ap805e/ap805e.pdf
[sr]: https://www.ars.usda.gov/ARSUserFiles/80400525/Data/SR-Legacy/SR-Legacy_Doc.pdf
[admission]: https://github.com/Mitronomik/family-food-os/blob/3eaafc4641a89e015035b9cff63443183f1a0e20/docs/family-food/composition-admission-contract-2026-12-01.md
[unknown]: https://github.com/Mitronomik/family-food-os/blob/3eaafc4641a89e015035b9cff63443183f1a0e20/docs/family-food/russian-nutrition-methodologies.md
[mr]: https://ion.ru/upload/medialibrary/e70/xq18hm3mm1f1b3izde8kcb5136l8373z/%D0%9D%D0%BE%D1%80%D0%BC%D1%8B%20%D1%84%D0%B8%D0%B7%D0%B8%D0%BE%D0%BB%D0%BE%D0%B3%D0%B8%D1%87%D0%B5%D1%81%D0%BA%D0%B8%D1%85%20%D0%BF%D0%BE%D1%82%D1%80%D0%B5%D0%B1%D0%BD%D0%BE%D1%81%D1%82%D0%B5%D0%B8%CC%86%202021.pdf
