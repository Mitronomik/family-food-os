type FamilyHeaderProps = {
  householdId: string;
  section: "exclusions" | "pantry";
  busy?: boolean;
};

export function FamilyHeader({ householdId, section, busy = false }: FamilyHeaderProps) {
  const familyUrl = "/?household=" + encodeURIComponent(householdId);
  return (
    <header>
      <div className="top">
        <span className="brand" aria-hidden="true">FF</span><span>FamilyFoodOS</span>
        <span className="internal">Внутренняя версия</span>
      </div>
      {householdId && (
        <nav className="section-nav" aria-label="Разделы семьи">
          {section === "exclusions"
            ? <span aria-current="page">Не используем</span>
            : <a href={familyUrl}>Не используем</a>}
          {section === "pantry"
            ? <span aria-current="page">Дома</span>
            : <a href={busy ? undefined : familyUrl + "&view=pantry"}
                role="link" aria-disabled={busy || undefined}>Дома</a>}
        </nav>
      )}
    </header>
  );
}
