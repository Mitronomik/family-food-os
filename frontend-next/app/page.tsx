import Editor from "../features/exclusions/editor";
import { isHouseholdId } from "../features/pantry/read.mjs";
import { PantryView } from "../features/pantry/view";

export const dynamic = "force-dynamic";

type PageProps = {
  searchParams: Promise<{ household?: string | string[]; view?: string | string[] }>;
};

export async function generateMetadata({ searchParams }: PageProps) {
  const { view } = await searchParams;
  return { title: view === "pantry" ? "Дома · FamilyFoodOS" : "Семья · FamilyFoodOS" };
}

export default async function Page({ searchParams }: PageProps) {
  const { household, view } = await searchParams;
  const id = isHouseholdId(household) ? household.toLowerCase() : "";
  if (view === "pantry") return <PantryView householdId={id} />;
  return (
    <>
      <a href="http://127.0.0.1:8742/family/">Семейная неделя · локальное приложение</a>
      <Editor key={id} householdId={id} />
    </>
  );
}
