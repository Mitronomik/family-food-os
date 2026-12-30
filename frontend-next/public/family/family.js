"use strict";
const $ = id => document.getElementById(id);
const units = {g:"г", ml:"мл", pcs:"шт"};
const roles = {main:"Основное", breakfast:"Завтрак", salad:"Салат", soup:"Суп",
               side:"Гарнир", sauce:"Соус", drink:"Напиток", dessert:"Десерт"};
const numbers = new Intl.NumberFormat("ru", {maximumFractionDigits:3});
const fmt = x => x == null ? "—" : numbers.format(Number(x));
const macros = xs => xs.map((x,i) => fmt(x) + [" ккал"," Б"," Ж"," У"][i]).join(" · ");
const purchase = x => [x.basis==="по карте"?"основа не указана":x.basis==="из нетто"?"брутто из нетто":x.basis,x.detail].filter(Boolean).join(" · ");
const nutrition = c => {
  if(c.macros.every(x=>x==null))return "КБЖУ готового блюда неизвестны";
  return (c.macro_basis.includes("estimated")?"Оценка готового блюда · ":"По карте · ")+macros(c.macros);
};
const variantLabel = value => (value || "").replace(/-garnish$/, " · с гарниром");
const display = c => [c.title, variantLabel(c.variant), c.source, c.ref, c.historical?"из сохранённой недели":""].filter(Boolean).join(" · ");
const element = (tag, text, cls) => {
  const x = document.createElement(tag);
  if (text != null) x.textContent = text;
  if (cls) x.className = cls;
  return x;
};
function button(text, fn, cls) {
  const b = element("button", text, cls);
  b.type = "button";
  b.onclick = () => run(fn);
  return b;
}
function option(label, value) { return new Option(label, value); }
const mealRoles={BREAKFAST:"Завтрак",LUNCH:"Обед",DINNER:"Ужин",SNACK:"Перекус",PRE_WORKOUT:"До тренировки",POST_WORKOUT:"После тренировки",OTHER:"Другой приём"};
const weekdays=["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"];
let cards, state, saved, tab = 0, busy = false, settingsDirty = false, v2Editing = false, v3Editing = false, scheduleDirty = false, earlySettlement = false;
const openDated = () => state.schema_version===3 && !state.closed && state.historical_plan?.schema_version===3;
function calendarDay(start,offset){const day=new Date(start+"T12:00:00Z");day.setUTCDate(day.getUTCDate()+offset);return day.toISOString().slice(0,10);}
async function run(fn) {
  if (busy) return;
  busy = true;
  // Do not let a second settings edit race a pending open-week commit/reload.
  if(v3Editing && openDated())$("setup").inert=true;
  $("status").textContent = "";
  try { await fn(); }
  catch(e) { $("status").textContent = e.message; }
  finally { $("setup").inert=false; busy = false; }
}
async function request(path, data) {
  const r = await fetch("/family-api/"+path, {method:data?"POST":"GET",
    headers:{"X-Family-Week":"1","Content-Type":"application/json"},
    body:data ? JSON.stringify(data) : undefined});
  if (!r.ok) throw Error((await r.json().catch(()=>({}))).error || "Не удалось выполнить операцию. Обновите страницу.");
  return r.json();
}
function input(parent, title, type, value, required=false) {
  const label = element("label",title), x = element("input");
  x.type = type; x.value = value ?? ""; x.required = required;
  if (type === "number") { x.min = "0"; x.step = ".001"; }
  label.append(x); parent.append(label);
  return x;
}
function person(p={name:"",servings:1,goals:[]}) {
  if(v2Editing){$("people").append(personV2(p));return;}
  const row = element("div",null,"person");
  input(row,"Имя","text",p.name,true);
  input(row,"Порция","number",p.servings,true).min = ".001";
  ["Ккал","Белки, г","Жиры, г","Углеводы, г"].forEach((t,i)=>input(row,t,"number",p.goals[i]));
  input(row,"Исключить","text",p.avoid);
  input(row,"Предпочитаю","text",p.like);
  input(row,"Аллергия","text",p.allergies);
  row.append(button("Убрать",()=>{row.remove(); dirty();},"light"));
  $("people").append(row);
}
function selectField(parent,title,values,value) {
  const label=element("label",title), x=element("select");
  // Keep the accessible name independent of the option text in the wrapping label.
  x.setAttribute("aria-label",title);
  x.replaceChildren(...values.map(([key,label])=>option(label,key)));
  x.value=value??""; label.append(x); parent.append(label); return x;
}
function scheduleEditor(row,p){
  const prior=p.schedule??state.canonical_schedules?.[p.member_id]??null;
  const programs=state.schedule_programs||[], root=element("details",null,"schedule-editor");
  root.append(element("summary","Расписание участника"));
  const kinds=[["","Выберите расписание"],...(prior?[["current","Принятое расписание"]]:[]),...programs.map(x=>[x.id,x.title]),["custom","Своё расписание"]];
  const kind=selectField(root,"Расписание",kinds,prior?"current":"");
  const days=element("div");root.append(days);row.append(root);
  let confirmFixed=null;
  if(prior?.fixed_review_required || prior?.eat_out.length){
    if(prior.fixed_review_required)root.append(element("p","Расписание изменилось. Прежние отметки «Вне дома» не перенесены. Проверьте приёмы: подтверждение принятого расписания означает сброс старых отметок. Чтобы отметить питание вне дома заново, выберите «Своё расписание»."));
    const label=element("label","Подтверждаю питание вне дома для нового расписания");
    confirmFixed=element("input");confirmFixed.type="checkbox";label.prepend(confirmFixed);root.append(label);
  }
  function changed(){if(openDated()){scheduleDirty=true;$("status").textContent="Сохраните расписание для следующей недели.";}else dirty();}
  root.addEventListener("input",e=>{e.stopPropagation();changed();});
  root.addEventListener("change",e=>{e.stopPropagation();changed();});
  const stored=()=>prior?prior.weekdays.map((day,i)=>day.map((o,j)=>({...o,out:prior.eat_out.some(x=>x.weekday===i+1&&x.position===j+1)}))):Array.from({length:7},()=>[{role:"BREAKFAST",share:"",out:false}]);
  function dayRow(day,data){
    const group=element("details");group.append(element("summary",weekdays[day]));
    const entries=element("div");group.append(entries);
    function add(o){const item=element("div",null,"bar");const role=selectField(item,"Приём пищи",Object.entries(mealRoles),o.role);const share=input(item,"Доля энергии (0–1)","number",o.share);share.step="any";share.min="0";share.max="1";
      const outside=element("label","Вне дома"), check=element("input");check.type="checkbox";check.checked=!!o.out;outside.prepend(check);item.append(outside);
      item._op=()=>({role:role.value,share:share.value,out:check.checked});
      item.append(button("Убрать приём",()=>{item.remove();changed();},"light"));entries.append(item);}
    data.forEach(add);group.append(button("+ Приём пищи",()=>{if(entries.children.length<6){add({role:"DINNER",share:""});changed();}},"light"));
    group._day=()=>Array.from(entries.children,x=>x._op());return group;
  }
  function populate(data=stored()){
    days.replaceChildren();
    if(kind.value==="current"){
      if(prior)prior.weekdays.forEach((day,i)=>days.append(element("small",weekdays[i]+": "+day.map((o,j)=>mealRoles[o.role]+" "+fmt(+o.share*100)+"%"+(prior.eat_out.some(x=>x.weekday===i+1&&x.position===j+1)?" · вне дома":"")).join(" · "))));
    }else if(kind.value==="custom"){
      const copy=button("Повторить понедельник во все дни",()=>{const first=days.querySelector("details")._day();populate(Array.from({length:7},()=>first));changed();},"light");
      days.append(copy,...data.map((d,i)=>dayRow(i,d)));
    }else {const program=programs.find(x=>x.id===kind.value);if(program)days.append(element("p",program.opportunities.map(o=>mealRoles[o.role]+" "+fmt(+o.share*100)+"%").join(" · ")+". Применяется после подтверждения."));}
  }
  kind.onchange=()=>populate();populate();
  row._schedule=(acceptedOnly=false)=>{
    // Open-week profile commits reference the accepted (possibly pending)
    // selection. Never validate, confirm or publish the separate editor draft.
    if(acceptedOnly){
      if(!prior || prior.fixed_review_required)throw Error("Сначала подтвердите изменившееся расписание и питание вне дома.");
      return {kind:"current",expected_token:prior.token,eat_out:prior.eat_out};
    }
    if(!kind.value)throw Error("Выберите расписание каждого участника.");
    if(confirmFixed&&(prior.fixed_review_required||kind.value!=="current")&&!confirmFixed.checked)throw Error("Подтвердите питание вне дома для изменившегося расписания участника.");
    const base={expected_token:prior?.token??null,eat_out:[],confirm_eat_out:!!confirmFixed?.checked};
    if(kind.value==="current")return {...base,kind:"current",eat_out:prior.eat_out};
    if(kind.value!=="custom")return {...base,kind:"program",program_version_id:kind.value};
    const groups=Array.from(days.querySelectorAll(":scope > details"),x=>x._day());
    if(groups.some(g=>!g.length||g.length>6||g.some(o=>!o.share||+o.share<=0||+o.share>1)||g.reduce((a,o)=>a+Math.round(+o.share*1000000),0)>1000000))throw Error("Укажите от одного до шести приёмов в день и положительные доли, суммарно не более 1.");
    const eat_out=[];groups.forEach((g,i)=>g.forEach((o,j)=>{if(o.out)eat_out.push({weekday:i+1,position:j+1});}));
    return {...base,kind:"custom",weekdays:groups.map(g=>g.map(({role,share})=>({role,share}))),eat_out};
  };
}
function personV2(p={}) {
  const row=element("div",null,"person");
  const links=(state.canonical_members||[]).map(m=>[m.member_id,m.name]);
  if(p.member_id&&!links.some(([id])=>id===p.member_id))links.push([p.member_id,p.name||"Недоступный участник"]);
  const link=selectField(row,"Профиль участника",[["","Новый участник"],...links],p.member_id||"");
  const name=input(row,"Имя","text",p.name,true);
  const serving=input(row,"Порция","number",p.servings??1,true);serving.min=".001";
  const mode=selectField(row,"Ориентиры питания",[["reference","Автоматически"],["manual","Вручную"],["unscored","Без ориентиров"]],p.mode||"reference");
  const born=input(row,"Дата рождения","date",p.birth_date);born.max=state.today;
  const sex=selectField(row,"Пол для расчёта",[["","Не указан"],["male","Мужской"],["female","Женский"]],p.sex||"");
  const height=input(row,"Рост, см","number",p.height_cm);height.step=".1";
  const weight=input(row,"Вес, кг","number",p.weight_kg);
  const activity=selectField(row,"Активность",[["unspecified","Не указана"],["inactive","Малоподвижный"],["low_active","Низкая"],["active","Активный"],["very_active","Очень активный"]],p.activity_level||"unspecified");
  const goal=selectField(row,"Цель",[["unspecified","Не указана"],["maintain","Поддержание веса"],["lose_weight","Снижение веса"],["gain_weight","Набор веса"]],p.goal||"unspecified");
  const confirmation=element("label","Подтверждаю: обычное питание взрослого от 19 лет для поддержания веса, без особого медицинского контекста, беременности или кормления.");
  const check=element("input");check.type="checkbox";check.checked=!!p.context_confirmed;
  confirmation.prepend(check);row.append(confirmation);
  let confirm=null;
  check.onchange=()=>{confirm=check.checked;};
  const goals=Array.from({length:4},(_,i)=>input(row,["Ккал","Белки, г","Жиры, г","Углеводы, г"][i],"number",p.goals?.[i]));
  function modeFields(){
    confirmation.hidden=mode.value!=="reference";
    goals.forEach(x=>{x.parentElement.hidden=mode.value!=="manual";x.disabled=mode.value!=="manual";});
  }
  function invalidate(){check.checked=false;confirm=false;}
  for(const x of [born,sex,goal])x.onchange=invalidate;
  mode.onchange=()=>{invalidate();modeFields();};modeFields();
  const avoid=input(row,"Исключить","text",p.avoid);
  const like=input(row,"Предпочитаю","text",p.like);
  const allergies=input(row,"Аллергия","text",p.allergies);
  if(p.reference_message)row.append(element("small",p.reference_message));
  row._pc1=()=>({member_id:p.member_id||null,member_token:p.member_token||null,name:name.value.trim(),
    servings:serving.value,mode:mode.value,goals:goals.map(x=>x.value||null),avoid:avoid.value.trim(),
    like:like.value.trim(),allergies:allergies.value.trim(),birth_date:born.value||null,sex:sex.value||null,
    height_cm:height.value||null,weight_kg:weight.value||null,activity_level:activity.value||"unspecified",
    goal:goal.value||"unspecified",confirm});
  link.onchange=()=>{
    const selected=(state.canonical_members||[]).find(m=>m.member_id===link.value);
    const local=row._pc1(), next={...local,...(selected||{member_id:null,member_token:null,name:"",birth_date:null,sex:null,height_cm:null,weight_kg:null,activity_level:"unspecified",goal:"unspecified"}),context_confirmed:false};
    row.replaceWith(personV2(next));dirty();
  };
  if(v3Editing)scheduleEditor(row,p);
  if(v3Editing&&openDated())link.disabled=true;
  if(!v3Editing||!openDated())row.append(button("Убрать",()=>{row.remove();dirty();},"light"));
  return row;
}
function enableV2(){
  const previous=family();v2Editing=true;
  $("people").replaceChildren(...previous.people.map(p=>personV2({...p,mode:"reference"})));
  $("reference-mode").hidden=true;$("reference-note").hidden=true;dirty();
}
$("reference-mode").onclick=()=>run(enableV2);
$("dated-mode").onclick=()=>run(()=>{
  if(settingsDirty)throw Error("Сначала сохраните текущий профиль.");
  if(!state.dated_upgrade_allowed)throw Error("Сначала завершите текущую неделю.");
  v3Editing=true;v2Editing=true;$("dated-settings").hidden=false;$("dated-mode").hidden=true;
  $("people").replaceChildren(...(state.family?.people||[]).map(personV2));
  if(!$("people").children.length)person();dirty();
});
$("save-schedule").onclick=()=>run(async()=>{
  if(!openDated())throw Error("Обновите данные открытой недели.");
  const draft=!saved&&!settingsDirty?state.plan:null;
  const people={};for(const row of $("people").children)people[row._pc1().member_id]=row._schedule();
  await request("commit",{schema_version:3,action:"schedule",key:crypto.randomUUID(),revision:state.revision,schedule:{schema_version:3,people}});
  await load({keepSchedule:false,keepProfile:settingsDirty});
  // A future-only change must not discard a preview of the current week.
  if(draft&&!state.held_week)await preview(draft);
  $("status").textContent="Расписание сохранено для следующей недели."+
    (settingsDirty?" Изменения профиля ещё не сохранены.":"");
});
function family() {
  if(v2Editing){
    const people=Array.from($("people").children,row=>v3Editing?{...row._pc1(),schedule:row._schedule(openDated())}:row._pc1());
    if(!people.length)throw Error("Добавьте участника.");
    return {schema_version:v3Editing?3:2,people,start:$("start").value,batch_grams:+$("batch").value||null,batch_share:$("share").value||null,...(v3Editing?{serving_mode:$("serving-mode").value}:{})};
  }
  const people = Array.from($("people").children, row=>{
    const v = Array.from(row.querySelectorAll("input"), x=>x.value.trim());
    return {name:v[0], servings:v[1], goals:v.slice(2,6).map(x=>x||null),
            avoid:v[6],like:v[7],allergies:v[8]};
  });
  if (!people.length) throw Error("Добавьте участника.");
  return {people,start:$("start").value,batch_grams:+$("batch").value||null,batch_share:$("share").value||null};
}
function dirty() {
  settingsDirty = true;
  $("workspace").hidden = true;
  $("status").textContent = "Для новых настроек составьте неделю заново.";
}
$("setup").oninput = dirty;
$("person").onclick = ()=>{person();dirty();};
$("setup").onsubmit = e=>{
  e.preventDefault();
  // Future schedule inputs belong to their own action. A partially
  // entered share must not prevent validation of the current profile.
  if(openDated()&&Array.from($("setup").elements).some(
      field=>!field.closest(".schedule-editor")&&!field.reportValidity()))return;
  run(async()=>{
    tab=0;
    if(v2Editing){
      const version=v3Editing?3:2;
      if(settingsDirty||!state.family||state.schema_version!==version){
        await request("commit",{schema_version:version,action:"profile",revision:state.revision,key:crypto.randomUUID(),family:family()});
        await load();
      }
      if(state.held_week)return;
      await preview();$("settings").open=scheduleDirty;
      if(scheduleDirty)$("status").textContent="Расписание следующей недели ещё не сохранено.";
      return;
    }
    if (settingsDirty || !state.family) {
      const updated=await request("commit",{action:"profile",revision:state.revision,key:crypto.randomUUID(),family:family()});
      state.revision=updated.revision;
      state.family=family();
      state.plan=null;
      saved=true;
    }
    await preview(); $("settings").open=false;});
};
async function preview(plan) {
  const data=state.schema_version>=2?{schema_version:state.schema_version,revision:state.revision,plan:plan?candidate(plan):null}:{family:family(),plan};
  const r = await request("preview",data);
  if (r.revision !== state.revision) throw Error("Данные изменились. Обновите страницу.");
  state = {...state,...r}; settingsDirty=false; saved=false; render();
}
async function edit(fn) {
  const p = structuredClone(state.plan);
  fn(p);
  try { await preview(p); }
  catch(e) { render(); throw e; }
}
function candidate(p){return {schema_version:p.schema_version,token:p.token,meals:p.meals};}
async function commit(action, data={}) {
  if (settingsDirty) throw Error("Сначала составьте неделю.");
  if (scheduleDirty&&action==="close") throw Error("Перед завершением недели сохраните расписание.");
  if (!saved && action!=="save" && !(state.schema_version>=2&&action==="stock")) throw Error("Сначала сохраните неделю.");
  if(state.schema_version>=2&&action==="save")data={schema_version:state.schema_version,plan:candidate(data.plan)};
  await request("commit",{action,revision:state.revision,key:crypto.randomUUID(),...data});
  await load();
  $("status").textContent = {save:"Неделя сохранена",buy:"Покупки добавлены в остатки",
    stock:"Остаток добавлен",close:"Расход учтён. Составьте следующую неделю."}[action];
}
$("save").onclick = ()=>run(()=>commit("save",{plan:state.plan}));
$("buy").onclick = ()=>run(()=>confirm("Добавить все оставшиеся позиции в домашние запасы?") && commit("buy"));
$("close").onclick = ()=>run(()=>confirm("Подтверждаете расход всех продуктов по меню за неделю?") && commit("close"));
$("addstock").onsubmit = e=>{
  e.preventDefault();
  run(()=>commit("stock",{stock:$("stock").value,amount:$("amount").value,
    purchased_on:$("purchased").value||null,expires:$("expires").value||null}));
};
function detail(c,d) {
  const root = $("detail");
  root.replaceChildren(element("h2",c.title),element("small",display(c)),
    element("p",(c.batch?"На закладку":"На порцию")+" · "+fmt(c.output)+" г · "+nutrition(c)));
  if(c.native_partition){
    root.append(element("p","Исходная закладка на "+fmt(c.base)+" порц. · "+c.carb_scope));
    if(d && d.sizes.filter(Number).length>+c.base)
      root.append(element("p","Количество указано суммарно. Готовьте каждую закладку отдельно."));
  }
  if(c.macro_basis.includes("conflict"))
    root.append(element("p","Декларации расходятся. Спорные показатели исключены из итогов."));
  if(c.panels.length){
    const panels=element("details");
    panels.append(element("summary","Источники КБЖУ и вклад сырья"));
    for(const x of c.panels) {
      const kind={input:"Сырьё, вне итогов",published:"Готовое блюдо по карте",estimated:"Оценка готового блюда"}[x.kind];
      panels.append(element("p",kind+" · "+macros(x.values)),
        element("small",[x.source,x.ref,variantLabel(x.variant),x.edition].filter(Boolean).join(" · ")));
    }
    root.append(panels);
  }
  root.append(element("h3",d?"На всю семью":"Исходная закладка · "+fmt(c.base)+(c.batch?" партий":" порц.")));
  c.lines.forEach((x,i)=>{
    const amount = d ? d.quantities[i] : x.qty;
    root.append(element("div",x.name+" · "+fmt(amount)+" "+units[x.unit],"row"));
    if(x.note) root.append(element("small",(c.native_partition?"На одну исходную закладку · ":"")+x.note));
    if(d && x.buy==null && amount!=null) root.append(element("small"," · количество указано семьёй"));
  });
  if (d) d.nutrients.forEach((v,i)=>root.append(element("p",state.plan.people[i].name+" · "+macros(v))));
  root.append(element("h3","Приготовление"),element("div",c.steps||"В доступной записи нет технологии. Перед приготовлением откройте исходную карту."));
  if (c.aliases.length) {
    const links=element("details");
    links.append(element("summary","Другие записи той же рецептуры"),
      ...c.aliases.map(r=>element("div",r.filter(Boolean).join(" · "))));
    root.append(links);
  }
  if (c.source_steps && c.source_steps!==c.steps) {
    const source=element("details");
    source.append(element("summary","Текст исходной карты"),element("div",c.source_steps));
    root.append(source);
  }
  if (/^https?:\/\//.test(c.url)) {
    const link=element("a",c.source==="Diabetes UK"?"Diabetes UK ↗":"Исходная карта ↗");
    link.target="_blank";link.rel="noopener noreferrer";link.href=c.url;root.append(link);
  }
  $("recipe").showModal(); $("recipe").scrollTop=0;
}
// Each action selects one complete offer for this event. Never combine offers or
// calculate an amount here. Preview still validates the entire proposed week.
function automaticChoices(p,index){
  const meal=p.meals[index], options=state.joint_alternatives?.[index]||[];
  const weights=state.joint_grams?.[index]||[];
  const portions=i=>weights[i]?.flatMap((g,j)=>+g?[p.people[j].name+" "+fmt(g)+" г"]:[]).join(" · ");
  const assigned=c=>c.sizes.flatMap((x,i)=>+x?[p.people[i].name+" × "+fmt(x)]:[]).join(", ");
  const same=(a,b)=>a.id===b.id && a.sizes.length===b.sizes.length &&
    a.sizes.every((x,j)=>+x===+b.sizes[j]) && !Object.keys(b.supplied).length;
  const current=options.findIndex(other=>other.length===meal.length && other.every((c,k)=>same(c,meal[k])));
  const apply=i=>edit(next=>{
    if(!options[i])throw Error("Выберите сочетание.");
    next.meals[index]=structuredClone(options[i]);
  });
  const additions=[], replacements=meal.map(()=>[]), removals=[];
  if(current>=0)options.forEach((other,i)=>{
    // Ordered roles are unique. Skip the first difference and require an
    // identical suffix, including every zero for non-recipients.
    const delta=other.length-meal.length;
    if(Math.abs(delta)>1)return;
    let k=0;
    while(k<Math.min(meal.length,other.length) && same(other[k],meal[k]))k++;
    if(delta===0 && k===meal.length)return;
    for(let j=k+(delta>0?0:1);j<meal.length;j++){
      if(!same(other[j+delta],meal[j]))return;
    }
    if(delta<0){
      if(k>0)removals[k]=i;
    }else if(delta>0){
      if(k>0)additions.push([i,other[k]]);
    }else{
      const a=meal[k], b=other[k];
      if(a.id!==b.id && cards[a.id].role===cards[b.id].role &&
          a.sizes.length===b.sizes.length && a.sizes.every((x,j)=>(+x>0)===(+b.sizes[j]>0))){
        replacements[k].push([i,b]);
      }
    }
  });

  // A native select can clip the names and amounts on a narrow phone.
  function offerField(parent,title,items,selected){
    const select=selectField(parent,title,items,selected);
    const description=element("p");
    description.setAttribute("aria-live","polite");
    select.onchange=()=>{description.textContent=select.selectedOptions[0]?.text||"";};
    select.onchange();
    parent.append(description);
    return select;
  }
  function picker(caption,choices,title,action){
    const open=button(caption,()=>{
      const panel=element("div");
      panel.style.minWidth="0";
      const items=choices.map(([i,c])=>[String(i),roles[cards[c.id].role]+" · "+cards[c.id].title+
        " · "+assigned(c)+(weights[i]?" · Итого "+portions(i):"")]);
      const select=offerField(panel,title,items,items[0][0]);
      panel.append(button(action,()=>apply(select.value)),button("Отмена",()=>{panel.replaceWith(open);open.focus();},"light"));
      open.replaceWith(panel);
      select.focus();
    },"light");
    return open;
  }
  return {
    row(parent,k){
      if(replacements[k].length)parent.append(picker("Заменить",replacements[k],"Блюдо на замену","Применить"));
      if(removals[k]!=null)parent.append(button("Убрать",()=>apply(removals[k]),"light"));
    },
    footer(box){
      if(weights[current])box.append(element("p","Всего с напитками · "+portions(current)));
      if(additions.length)box.append(picker("+ Дополнение",additions,"Дополнительное блюдо","Добавить"));
      if(!options.length || (options.length===1 && current>=0))return;
      const all=element("details");
      all.append(element("summary","Изменить весь приём"));
      all.ontoggle=()=>{
        if(!all.open)return;
        all.ontoggle=null;
        const select=offerField(all,"Подтверждённое сочетание",options.map((other,i)=>[
          String(i),(weights[i]?portions(i)+" · ":"")+other.map(c=>cards[c.id].title+" · "+assigned(c)).join(" + ")
        ]),String(current));
        all.append(button("Применить сочетание",()=>apply(select.value),"light"));
      };
      box.append(all);
    }
  };
}

function renderMenu() {
  const root=$("menu"), p=state.plan, r=state.result;
  const summary=element("div",null,"macro");
  p.people.forEach((a,i)=>{
    const box=element("div");
    box.append(element("b",a.name),element("div","≈ "+macros(r.days[tab][i])),
      element("small","За неделю ≈ "+macros(r.week[i])));
    const target=p.targets?.[i];
    if(target&&target.mode==="reference"){
      const ranges=target.objectives.map((o,k)=>o?(o.lower===o.upper?fmt(o.lower):fmt(o.lower)+"–"+fmt(o.upper))+[" ккал"," Б"," Ж"," У"][k]:"—");
      box.append(element("small","Расчётный ориентир на день · "+ranges.join(" · ")),
        element("small","Отклонение за день · "+macros(r.day_delta[tab][i])),
        element("small","Отклонение за неделю · "+macros(r.week_delta[i])));
      if(target.reference){
        const source=element("details");source.append(element("summary","Методика и дата"),element("p","Оценка на "+target.reference.as_of_date+". Не медицинское назначение."));
        for(const [j,ref] of target.reference.sources.entries())if(/^https:\/\//.test(ref.url)){const a=element("a",["Энергия — NASEM, 2023","Диапазоны — DRI","Клетчатка — DRI","Энергетические коэффициенты"][j]||"Источник");a.href=ref.url;a.target="_blank";a.rel="noopener noreferrer";source.append(a,element("br"));}
        box.append(source);
      }
    }else if (a.goals.some(x=>+x>0))box.append(
      element("small","Ориентир на день · "+macros(a.goals)),
      element("small","Отклонение за день · "+macros(r.day_delta[tab][i])),
      element("small","Отклонение за неделю · "+macros(r.week_delta[i])));
    if(p.schema_version===3){const a=r.allocations[tab*p.people.length+i];box.append(element("small","Дома по плану: "+fmt(a.planned_energy)+" ккал · вне дома: "+fmt(a.fixed_energy)+" · вне плана: "+fmt(a.outside_energy)));if(+a.planned_share!==1)box.append(element("small","БЖУ показаны только для запланированной части дня; сравнение с полной нормой не выполняется."));}
    if (r.days[tab][i].some(x=>x==null))box.append(element("p","Часть показателей неизвестна. Проверьте блюда и порции."));
    summary.append(box);
  });
  root.replaceChildren(summary);
  const dated=p.schema_version===3;
  const events=dated?p.schedule.events.map((e,index)=>({e,index,title:mealRoles[e.role]+(e.occurrence>1?" · "+e.occurrence:"")})).filter(x=>x.e.day===calendarDay(p.start,tab)):["Завтрак","Обед","Ужин"].map((title,j)=>({title,index:tab*3+j,e:null}));
  events.forEach(({title,index,e})=>{
    const box=element("article"), allowed=(dated?state.allowed_by_event[index]:state.allowed).map(id=>cards[id]).filter(c=>!c.historical).sort((a,b)=>a.title.localeCompare(b.title,"ru"));
    box.append(element("h2",title));
    const participants=dated?e.attendees.filter(a=>a.source==="COOK_RECIPE").map(a=>a.member_id):[];
    if(dated)box.append(...e.attendees.map(a=>element("small",p.people[p.schedule.member_ids.indexOf(a.member_id)].name+" · "+(a.source==="EAT_OUT"?"вне дома, состав неизвестен":"дома · ориентир "+fmt(a.energy_target)+" ккал"))));
    const automatic=dated&&participants.length&&p.serving_mode==="automatic"?automaticChoices(p,index):null;
    r.dishes.filter(d=>d.index===index).forEach((d,k)=>{
      const c=cards[d.id], row=element("div",null,"row");
      const label=element("span");
      label.append(element("small",roles[c.role]+" · "+c.source+" "+variantLabel(c.variant)),
        element("br"),button(c.title,()=>detail(c,d),"link"),element("br"),
        element("small",nutrition(c)+(c.batch?" на закладку":" на порцию")));
      row.append(label);
      const controls=element("div",null,"portions");
      p.people.forEach((a,i)=>{
        if(dated&&!participants.includes(p.schedule.member_ids[i]))return;
        const x=input(controls,a.name+(c.batch?" · партий":""),"number",d.sizes[i],true);
        if(dated&&p.serving_mode==="automatic"){
          x.disabled=true;
          if(c.native_partition && +d.sizes[i])controls.append(element("small",a.name+" · "+fmt(c.output)+" г по карте"));
        }
        else x.onchange=()=>run(()=>edit(next=>{next.meals[index][k].sizes[i]=x.value;}));
      });
      const replace=button("Заменить",()=>{
        const panel=element("div"), filter=input(panel,"Найти блюдо","search","");
        const select=element("select");
        select.setAttribute("aria-label","Блюдо");
        function populate(){
          const q=filter.value.toLowerCase();
          select.replaceChildren(...allowed.filter(a=>a.id!==d.id && (!dated||a.role===c.role) && [display(a),...a.aliases.flat()].join(" ").toLowerCase().includes(q))
            .sort((a,b)=>Number(b.role===c.role)-Number(a.role===c.role))
            .map(a=>option(roles[a.role]+" · "+display(a)+(a.batch?" · вся закладка":""),a.id)));
        }
        populate();filter.oninput=populate;
        panel.append(select,button("Применить",()=>edit(next=>{
          if (!select.value) throw Error("Выберите блюдо.");
          const chosen=cards[select.value], entry=next.meals[index][k];
          if (chosen.batch || c.batch) {
            let share;
            if (chosen.batch) {
              const scale=chosen.output && p.batch_grams?p.batch_grams/chosen.output:null;
              share=scale || +p.batch_share || Number(prompt("Введите долю исходной партии на одну базовую порцию. Выход, г — "+fmt(chosen.output)));
              if (!(share>0)) throw Error("Без указанной доли партии прежнее блюдо сохранено.");
            }
            // Attendance alone does not assign an optional dish. Keep explicit zeros.
            entry.sizes=entry.sizes.map((size,i)=>{
              if (!(+size>0) || (dated&&!participants.includes(p.schedule.member_ids[i]))) return "0";
              const servings=p.people[i].servings;
              if (!chosen.batch) return servings;
              const amount=(+servings*share).toFixed(3);
              if (!(+amount>0)) throw Error("Доля партии слишком мала. Укажите большую долю.");
              return amount;
            });
          }
          entry.id=select.value;
          entry.supplied={};
        })),button("Отмена",render,"light"));
        replace.replaceWith(panel); filter.focus();
      },"light");
      automatic?.row(row,k);
      if(!dated||p.serving_mode==="manual")row.append(replace);
      if (p.meals[index].length>1&&(!dated||p.serving_mode==="manual"&&k>0)) row.append(button("Убрать",()=>edit(next=>next.meals[index].splice(k,1)),"light"));
      box.append(row,controls);
    });
    if(automatic){
      box.append(element("small",saved?"Порции по исходным картам сохранены. Индивидуальная пригодность не проверена.":"Порции по исходным картам. Индивидуальная пригодность не проверена. Подтвердите количества при сохранении недели."));
      automatic.footer(box);
    }
    if(dated&&participants.length&&p.serving_mode==="manual"){
      const structure={BREAKFAST:["breakfast","drink"],LUNCH:["main","side","soup"],DINNER:["main","side","salad"]}[e.role]||[];
      const used=p.meals[index].map(x=>cards[x.id].role), optional=allowed.filter(c=>structure.slice(1).includes(c.role)&&!used.includes(c.role)&&!c.batch
        &&!(c.role==="side"&&cards[p.meals[index][0].id].variant.includes("-garnish")));
      if(optional.length)box.append(button("+ Дополнение",()=>{
        const panel=element("div"), select=selectField(panel,"Дополнительное блюдо",optional.map(c=>[c.id,display(c)]),optional[0].id);
        panel.append(button("Добавить",()=>edit(next=>{next.meals[index].push({id:select.value,sizes:p.people.map((a,i)=>participants.includes(p.schedule.member_ids[i])?a.servings:"0"),supplied:{}});next.meals[index].sort((a,b)=>structure.indexOf(cards[a.id].role)-structure.indexOf(cards[b.id].role));})),button("Отмена",render,"light"));box.append(panel);
      },"light"));
    }
    root.append(box);
  });
}
function renderShopping(){
  const root=$("list"), r=state.result;
  root.replaceChildren();
  r.unknown.forEach(([dish,food,slot,k,i])=>{
    const row=element("div",null,"row"), c=cards[state.plan.meals[slot][k].id];
    row.append(element("span",(state.schema_version===3?state.plan.schedule.events[slot].day:"День "+(1+Math.floor(slot/3)))+" · "+dish+" · "+food));
    const x=input(row,"На исходную закладку, "+units[c.lines[i].unit],"number","");
    x.min=".001";
    row.append(button("Уточнить",()=>edit(p=>{p.meals[slot][k].supplied[i]=x.value;}),"light"));
    root.append(row);
  });
  let pending=0;
  r.shopping.forEach(x=>{
    const row=element("div",null,"row"), name=element("span");
    name.append(element("b",x.name),element("br"),
      element("small",purchase(x)+" · нужно "+fmt(x.need)+" · покрыто "+fmt(x.covered)+" "+units[x.unit]));
    row.append(name,element("b",fmt(x.buy)+" "+units[x.unit]));
    if (+x.past_missing) {
      name.append(element("p","За прошлые дни не учтено "+fmt(x.past_missing)+" "+units[x.unit]+
        ". Проверьте блюда или внесите фактическую покупку в «Дома»."));
    }
    if (+x.buy) {
      pending++;
      const b=button("Куплено",()=>commit("buy",{stock:x.stock}),"light");
      b.disabled=!saved;
      row.append(b);
    } else row.append(element("small","Покупать не нужно"));
    root.append(row);
  });
  $("buy").disabled=!saved||!pending;
  $("closeReason").textContent=r.close_issue||"";
  $("close").disabled=!saved||!!r.close_issue;
}
function renderRecovery(){
  const root=$("held-week");root.replaceChildren();
  root.hidden=!(state.schema_version>=2&&(state.held_week||earlySettlement&&state.schedule_settlement||state.historical_plan&&!state.plan));
  if(root.hidden)return;
  if(state.historical_plan){
    const old=state.historical_plan, history=element("details");
    history.append(element("summary","Сохранённая история с "+old.start),element("p","Исторический план, не рекомендация к приготовлению."));
    for(let i=0;i<7;i++)history.append(element("p","День "+(i+1)+": "+(old.schema_version===3?old.meals.filter((_,j)=>old.schedule.events[j].day===calendarDay(old.start,i)):old.meals.slice(i*3,i*3+3)).flat().map(x=>cards[x.id]?.title||"Сохранённая карточка").join(", ")));
    root.append(history);
  }
  if(!state.held_week&&!(earlySettlement&&state.schedule_settlement)){if(state.settled_held)root.append(element("p","Прерванная неделя завершена. Остатки сверены."));return;}
  const h=state.held_week||state.schedule_settlement;
  root.append(element("h2","Прерванная неделя"),element("p",state.warning||"Текущая неделя завершится досрочно. Новое расписание применяется со следующей даты начала недели."),element("p","Укажите только фактический неучтённый расход или пересчитанный остаток. Будущие блюда не списываются."));
  const controls=h.lots.map(lot=>{
    const row=element("article"), title=element("b",lot.name+" · "+fmt(lot.quantity)+" "+units[lot.unit]);row.append(title,element("small",[lot.basis,lot.purchased_on,lot.expires].filter(Boolean).join(" · ")));
    const kind=selectField(row,"Сверка",[["","Не проверено"],["unchanged","Без изменения"],["consumption","Неучтённый фактический расход"],["count","Пересчитанный остаток"]],"");
    const amount=input(row,"Количество, "+units[lot.unit],"number","");amount.disabled=true;
    kind.onchange=()=>{amount.disabled=!(kind.value==="consumption"||kind.value==="count");if(amount.disabled)amount.value="";};root.append(row);
    return {lot,kind,amount};
  });
  async function settle(all){
    if(settingsDirty||scheduleDirty)throw Error("Сохраните настройки или обновите страницу.");
    const lots=all?[]:controls.map(({lot,kind,amount})=>{
      if(!kind.value||(!amount.disabled&&!amount.value))throw Error("Сверьте все партии.");
      return {lot_id:lot.lot_id,unit:lot.unit,kind:kind.value,amount:amount.disabled?null:amount.value};});
    if(!confirm(all?"Подтверждаете, что все остатки уже сверены и изменений не требуется?":"Подтверждаете указанный фактический расход и остатки?"))return;
    const version=state.schema_version;
    await request("commit",{schema_version:version,action:"settle_held_week",key:crypto.randomUUID(),revision:state.revision,settlement:{schema_version:version,open_revision:h.open_revision,plan_digest:h.plan_digest,pantry_token:h.pantry_token,all_unchanged:all,lots,...(version===3?{intent:state.held_week?"held":"schedule_change",confirm:true,...(state.held_week?{}:{future_token:h.future_token})}:{})}});
    await load();
  }
  root.append(button("Завершить прерванную неделю и сверить остатки",()=>settle(false)),button("Все остатки уже сверены, изменений нет",()=>settle(true),"light"));
}
function render(){
  const notice=$("schedule-notice");notice.replaceChildren();notice.hidden=!state.schedule_pending;
  if(!notice.hidden){notice.append(element("p","Расписание изменено для следующей недели. Текущие блюда и покупки сохранены."));if(state.schedule_settlement&&!state.held_week&&saved&&!settingsDirty)notice.append(button(earlySettlement?"Отменить досрочное завершение":"Завершить текущую неделю досрочно",()=>{earlySettlement=!earlySettlement;render();},"light"));}
  renderRecovery();
  $("workspace").hidden=!state.plan||settingsDirty;
  $("lots").replaceChildren(...state.inventory.map(x=>element("div",
    x.name+" · "+purchase(x)+" · "+fmt(x.quantity)+" "+units[x.unit]+(x.purchased_on?" · куплено "+x.purchased_on:"")+(x.expires?" · до "+x.expires:""),"row")));
  if(!state.plan) return;
  $("period").textContent="Неделя с "+state.plan.start.split("-").reverse().join(".");
  $("save").disabled=saved; $("save").textContent=saved?"Сохранено":"Сохранить неделю";
  const first=new Date(state.plan.start+"T12:00:00");
  $("tabs").replaceChildren(...Array.from({length:8},(_,i)=>{
    const date=new Date(first);date.setDate(first.getDate()+i);
    return button(i===7?"Покупки":date.toLocaleDateString("ru",{weekday:"short",day:"numeric"}),
      ()=>{tab=i;render();},i===tab?"active":"");
  }));
  $("menu").hidden=tab===7;$("purchases").hidden=tab!==7;
  if(tab===7)renderShopping();else renderMenu();
}
function catalog(){
  const q=$("search").value.toLowerCase();
  $("catalog").replaceChildren(...Object.values(cards).filter(c=>
    [display(c),c.original,...c.aliases.flat(),...c.lines.map(x=>x.name)].join(" ").toLowerCase().includes(q))
    .sort((a,b)=>a.title.localeCompare(b.title,"ru"))
    .map(c=>button(display(c),()=>detail(c),"link row")));
}
$("search").oninput=catalog;
$("catalogue").ontoggle=()=>{if ($("catalogue").open) catalog();};
async function load({keepSchedule=scheduleDirty,keepProfile=false}={}){
  const next=await request("state");
  // Move the unsubmitted controls by member ID. This retains incomplete
  // inputs, custom days, confirmations and the original optimistic tokens.
  const drafts=new Map();
  if(keepSchedule||keepProfile){
    for(const row of $("people").children)drafts.set(row._pc1().member_id,row);
    const members=next.family?.people;
    if(next.schema_version!==3||next.closed||!members||members.length!==drafts.size||
        members.some(p=>!drafts.has(p.member_id)))throw Error("Состав семьи изменился. Обновите страницу.");
  }
  state=next;cards=state.cards;saved=true;settingsDirty=keepProfile;scheduleDirty=keepSchedule;earlySettlement=false;v2Editing=state.schema_version>=2;v3Editing=state.schema_version===3;
  $("dated-mode").hidden=!(state.schema_version===2&&state.dated_upgrade_allowed);
  $("dated-settings").hidden=!v3Editing;
  $("generate").formNoValidate=openDated();
  if(!keepProfile)$("serving-mode").value=state.family?.serving_mode||"manual";
  $("save-schedule").hidden=!openDated();$("person").disabled=openDated();
  const unavailable=["UNSUPPORTED_CONTEXT","MISSING_EVIDENCE"].includes(state.automatic_quantity_status);
  $("amount-status").textContent=v3Editing&&state.family?.serving_mode==="automatic"&&unavailable?
    (state.automatic_quantity_message||"Автоматические количества пока не подтверждены. Можно сохранить индивидуальные ориентиры и использовать ручные порции."):"";
  $("reference-mode").hidden=v2Editing;$("reference-mode").disabled=!state.upgrade_allowed;
  $("reference-note").hidden=v2Editing;
  if(state.warning)$("status").textContent=state.warning;
  else if(state.stale_reference)$("status").textContent="Ориентиры сохранённой недели отличаются от текущих настроек. Составьте неделю заново для обновления.";
  if(!keepProfile){
    $("batch").value=state.family?.batch_grams??"";
    $("share").value=state.family?.batch_share??"";
  }
  $("tech").hidden=!state.technology.length;
  $("route").replaceChildren(...state.technology.map((r,i)=>option(
    [r.product_ru,r.method,r.input_basis+" → "+r.output_basis,r.technology_id].join(" · "),i)));
  const routes=state.technology, full=state.profiles;
  let generation=0;
  async function showYield(){
    const token=++generation;
    const t=routes[$("route").value], grams=$("raw").value;
    const out=$("yield");
    out.replaceChildren();
    if (!t || !(+grams>0)) return;
    try {
      const result=await request("technology",{route:t.technology_id,grams});
      if(token!==generation) return;
      out.append(element("h3","≈ "+fmt(result.output)+" г · "+t.source_id+" · "+t.output_basis));
      if(result.notes)out.append(element("p",result.notes));
      if(result.macros)out.append(element("p","Оценка по профилю готового продукта · "+macros(result.macros)));
      if(result.retained?.length){
        const values=element("details");
        values.append(element("summary","Из исходного состава с учётом сохранности"),
          ...result.retained.map(([k,v,u])=>element("div",k+" · "+fmt(v)+" "+u)));
        out.append(values);
      }
    } catch(e){if(token===generation)out.textContent=e.message;}
  }
  $("fdc").hidden=!full;
  $("fdcTitle").textContent="Состав продуктов · "+full+" профилей USDA";
  let searchToken=0;
  async function foodDetail(){
    const id=$("foods").value;
    if(!id)return;
    const values=await request("foods/"+id);
    if(id!==$("foods").value)return;
    const details=element("details");
    details.append(element("summary","Все известные показатели на 100 г"),
      ...Object.values(values).map(x=>element("div",x.name+" · "+fmt(x.value)+" "+x.unit)));
    $("nutrition").replaceChildren(element("p","На 100 г · "+macros(["208","203","204","205"].map(k=>values[k]?.value))),details);
  }
  async function searchFood(){
    const token=++searchToken;
    const rows=await request("foods?q="+encodeURIComponent($("foodSearch").value));
    if(token!==searchToken)return;
    $("foods").replaceChildren(...rows.map(r=>option([r.name,r.id,r.original].join(" · "),r.id)));
    $("nutrition").textContent=rows.length?"":"Совпадений нет";
    await foodDetail();
  }
  $("foodSearch").oninput=()=>searchFood().catch(e=>$("nutrition").textContent=e.message);
  $("foods").onchange=()=>run(foodDetail);
  $("fdc").ontoggle=()=>{if($("fdc").open)$("foodSearch").oninput();};
  $("raw").oninput=$("route").onchange=showYield;
  showYield();
  $("purchased").max=state.today; $("purchased").value="";
  $("start").value=state.family?.start||state.today;
  $("start").disabled=!!state.plan||state.closed||!!state.family;
  $("people").replaceChildren();
  if(!state.family)person();
  else for(const p of state.family.people){
    const old=drafts.get(p.member_id);
    if(!old){person(p);continue;}
    if(keepProfile){
      old.querySelector(".schedule-editor").remove();
      scheduleEditor(old,p);
      $("people").append(old);
    }else{
      const fresh=personV2(p);
      fresh.querySelector(".schedule-editor").replaceWith(old.querySelector(".schedule-editor"));
      fresh._schedule=old._schedule;
      $("people").append(fresh);
    }
  }
  $("settings").open=!state.plan||keepProfile||keepSchedule;
  $("catalogueTitle").textContent="Каталог · "+Object.keys(cards).length+" вариантов";
  const stocks=new Map();
  Object.values(cards).forEach(c=>c.lines.forEach(x=>stocks.set(x.stock,
    x.name+" · "+units[x.unit]+" · "+purchase(x))));
  $("stock").replaceChildren(...Array.from(stocks).sort((a,b)=>a[1].localeCompare(b[1],"ru")).map(([id,t])=>option(t,id)));
  $("report").replaceChildren(...Object.entries(state.report).map(([name,s])=>{
    const info=element("details");
    info.append(element("summary",name+" · "+s.imported+" вариантов"),
      element("p","Карт или идентификаторов "+(s.cards??s.expected??s.found)+" · разобрано "+s.found+" · дублей "+s.duplicates));
    Object.entries(s.skipped).forEach(([ref,msg])=>info.append(element("div",ref+" · "+msg)));
    return info;
  }));
  const records=Object.entries(state.retained);
  const total=records.reduce((n,[,r])=>n+r.found,0);
  $("report").prepend(element("h3","Сверка исходного реестра · "+total+" записей"),
    ...records.map(([cohort,r])=>element("p",cohort+" · записей "+r.found+" · подключено "+r.matched+
      " · повторов "+r.duplicates+" · пропущено "+r.missing.length)),
    element("h3","Доступные варианты по поставкам"));
  if ($('catalogue').open) catalog();
  render();
}
run(load);
