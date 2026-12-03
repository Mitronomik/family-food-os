import { Suspense } from "react";
import { FamilyHeader } from "../../app/family-header";
import { readPantry, type PantryItem } from "./read.mjs";

const unitLabels = { g: "г", ml: "мл", pcs: "шт" };
const locationLabels = { PANTRY: "Кладовая", FRIDGE: "Холодильник", FREEZER: "Морозильник" };

function CalendarDate({ value }: { value: string | null }) {
  if (value === null) return <>не указана</>;
  const [year, month, day] = value.split("-");
  return <time dateTime={value}>{day}.{month}.{year}</time>;
}

function Lot({ item }: { item: PantryItem }) {
  const [whole, fraction = ""] = item.quantity.split(".");
  const digits = fraction.replace(/0+$/, "");
  const quantity = digits ? whole + "," + digits : whole;
  return (
    <li className="panel pantry-lot">
      <div className="lot-heading">
        <h2>{item.name ?? "Название продукта недоступно"}</h2>
        <p className="lot-quantity">{item.estimated && "примерно "}{quantity} {unitLabels[item.unit]}</p>
      </div>
      <p className="lot-location">{locationLabels[item.location]}</p>
      <dl className="lot-dates">
        <div><dt>Дата покупки</dt><dd><CalendarDate value={item.purchased_on} /></dd></div>
        <div><dt>Дата открытия</dt><dd><CalendarDate value={item.opened_on} /></dd></div>
        <div><dt>Дата окончания срока</dt><dd><CalendarDate value={item.expires_on} /></dd></div>
      </dl>
    </li>
  );
}

async function Inventory({ householdId }: { householdId: string }) {
  const result = await readPantry(householdId);
  const retryUrl = "/?household=" + encodeURIComponent(householdId) + "&view=pantry";
  if (result.kind === "error") {
    return (
      <section className="panel">
        <p role="alert">Не удалось загрузить запасы семьи.</p>
        <a className="retry-link" href={retryUrl}>Повторить</a>
      </section>
    );
  }
  if (result.items.length === 0) {
    return <p className="panel" role="status">Учтённых запасов пока нет</p>;
  }
  return (
    <>
      {result.items.some(item => item.name === null) && (
        <div className="panel pantry-notice">
          <p role="status">Не все названия удалось загрузить. Количества показаны по учёту.</p>
          <a className="retry-link" href={retryUrl}>Повторить</a>
        </div>
      )}
      <ul className="pantry-lots" aria-label="Партии продуктов">
        {result.items.map(item => <Lot key={item.id} item={item} />)}
      </ul>
      <p className="pantry-footnote">Дату окончания срока вносит пользователь. Она не подтверждает безопасность хранения.</p>
    </>
  );
}

export function PantryView({ householdId }: { householdId: string }) {
  return (
    <main className="shell">
      <FamilyHeader householdId={householdId} section="pantry" />
      <div className="intro"><h1>Дома</h1><p>Учтённые запасы семьи по партиям и местам хранения.</p></div>
      {householdId ? (
        <Suspense key={householdId} fallback={<p className="panel" role="status">Загружаем запасы…</p>}>
          <Inventory householdId={householdId} />
        </Suspense>
      ) : (
        <section className="panel">
          <h2>Семья не выбрана</h2><p>Откройте ссылку на тестовую семью, предоставленную разработчиком.</p>
        </section>
      )}
    </main>
  );
}
