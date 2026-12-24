"use strict";
const $ = id => document.getElementById(id);
const units = {g:"г", ml:"мл", pcs:"шт"};
const roles = {main:"Основное", breakfast:"Завтрак", salad:"Салат", soup:"Суп",
               side:"Гарнир", sauce:"Соус", drink:"Напиток", dessert:"Десерт"};
const fmt = x => x == null ? "—" : Number(x).toLocaleString("ru", {maximumFractionDigits:3});
const macros = xs => xs.map((x,i) => fmt(x) + [" ккал"," Б"," Ж"," У"][i]).join(" · ");
const purchase = x => [x.basis==="по карте"?"основа не указана":x.basis==="из нетто"?"брутто из нетто":x.basis,x.detail].filter(Boolean).join(" · ");
const nutrition = c => {
  if(c.macros.every(x=>x==null))return "КБЖУ готового блюда неизвестны";
  return (c.macro_basis.includes("estimated")?"Оценка готового блюда · ":"По карте · ")+macros(c.macros);
};
const display = c => [c.title, c.variant, c.source, c.ref, c.historical?"из сохранённой недели":""].filter(Boolean).join(" · ");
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
let cards, state, saved, tab = 0, busy = false, settingsDirty = false;
async function run(fn) {
  if (busy) return;
  busy = true;
  $("status").textContent = "";
  try { await fn(); }
  catch(e) { $("status").textContent = e.message; }
  finally { busy = false; }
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
function family() {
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
  run(async()=>{
    tab=0;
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
  const r = await request("preview",{family:family(),plan});
  if (r.revision !== state.revision) throw Error("Данные изменились. Обновите страницу.");
  state = r; settingsDirty=false; saved=false; render();
}
async function edit(fn) {
  const p = structuredClone(state.plan);
  fn(p);
  try { await preview(p); }
  catch(e) { render(); throw e; }
}
async function commit(action, data={}) {
  if (settingsDirty) throw Error("Сначала составьте неделю.");
  if (!saved && action!=="save") throw Error("Сначала сохраните неделю.");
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
  if(c.macro_basis.includes("conflict"))
    root.append(element("p","Декларации расходятся. Спорные показатели исключены из итогов."));
  if(c.panels.length){
    const panels=element("details");
    panels.append(element("summary","Источники КБЖУ и вклад сырья"));
    for(const x of c.panels) {
      const kind={input:"Сырьё, вне итогов",published:"Готовое блюдо по карте",estimated:"Оценка готового блюда"}[x.kind];
      panels.append(element("p",kind+" · "+macros(x.values)),
        element("small",[x.source,x.ref,x.variant,x.edition].filter(Boolean).join(" · ")));
    }
    root.append(panels);
  }
  root.append(element("h3",d?"На всю семью":"Исходная закладка · "+fmt(c.base)+(c.batch?" партий":" порц.")));
  c.lines.forEach((x,i)=>{
    const amount = d ? d.quantities[i] : x.qty;
    root.append(element("div",x.name+" · "+fmt(amount)+" "+units[x.unit],"row"));
    if(x.note) root.append(element("small",x.note));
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
    const link=element("a","Исходная карта ↗");
    link.target="_blank";link.rel="noopener noreferrer";link.href=c.url;root.append(link);
  }
  $("recipe").showModal(); $("recipe").scrollTop=0;
}
function renderMenu() {
  const root=$("menu"), p=state.plan, r=state.result;
  const summary=element("div",null,"macro");
  p.people.forEach((a,i)=>{
    const box=element("div");
    box.append(element("b",a.name),element("div","≈ "+macros(r.days[tab][i])),
      element("small","За неделю ≈ "+macros(r.week[i])));
    if (a.goals.some(x=>+x>0))box.append(
      element("small","Ориентир на день · "+macros(a.goals)),
      element("small","Отклонение за день · "+macros(r.day_delta[tab][i])),
      element("small","Отклонение за неделю · "+macros(r.week_delta[i])));
    if (r.days[tab][i].some(x=>x==null))box.append(element("p","Часть показателей неизвестна. Проверьте блюда и порции."));
    summary.append(box);
  });
  root.replaceChildren(summary);
  const allowed=state.allowed.map(id=>cards[id]).filter(c=>!c.historical).sort((a,b)=>a.title.localeCompare(b.title,"ru"));
  ["Завтрак","Обед","Ужин"].forEach((title,j)=>{
    const index=tab*3+j, box=element("article");
    box.append(element("h2",title));
    r.dishes.filter(d=>d.index===index).forEach((d,k)=>{
      const c=cards[d.id], row=element("div",null,"row");
      const label=element("span");
      label.append(element("small",roles[c.role]+" · "+c.source+" "+c.variant),
        element("br"),button(c.title,()=>detail(c,d),"link"),element("br"),
        element("small",nutrition(c)+(c.batch?" на закладку":" на порцию")));
      row.append(label);
      const controls=element("div",null,"portions");
      p.people.forEach((a,i)=>{
        const x=input(controls,a.name+(c.batch?" · партий":""),"number",d.sizes[i],true);
        x.onchange=()=>run(()=>edit(next=>{next.meals[index][k].sizes[i]=x.value;}));
      });
      const replace=button("Заменить",()=>{
        const panel=element("div"), filter=input(panel,"Найти блюдо","search","");
        const select=element("select");
        select.setAttribute("aria-label","Блюдо");
        function populate(){
          const q=filter.value.toLowerCase();
          select.replaceChildren(...allowed.filter(a=>a.id!==d.id && [display(a),...a.aliases.flat()].join(" ").toLowerCase().includes(q))
            .sort((a,b)=>Number(b.role===c.role)-Number(a.role===c.role))
            .map(a=>option(roles[a.role]+" · "+display(a)+(a.batch?" · вся закладка":""),a.id)));
        }
        populate();filter.oninput=populate;
        panel.append(select,button("Применить",()=>edit(next=>{
          if (!select.value) throw Error("Выберите блюдо.");
          const chosen=cards[select.value], entry=next.meals[index][k];
          if (chosen.batch) {
            const scale=chosen.output && p.batch_grams?p.batch_grams/chosen.output:null;
            const requested=scale || +p.batch_share || Number(prompt("Введите долю исходной партии на одну базовую порцию. Выход, г — "+fmt(chosen.output)));
            if (!requested) throw Error("Без указанной доли партии прежнее блюдо сохранено.");
            entry.sizes=p.people.map(a=>(+a.servings*requested).toFixed(3));
          } else if (c.batch) entry.sizes=p.people.map(a=>a.servings);
          entry.id=select.value;
          entry.supplied={};
        })),button("Отмена",render,"light"));
        replace.replaceWith(panel); filter.focus();
      },"light");
      row.append(replace);
      if (p.meals[index].length>1) row.append(button("Убрать",()=>edit(next=>next.meals[index].splice(k,1)),"light"));
      box.append(row,controls);
    });
    root.append(box);
  });
}
function renderShopping(){
  const root=$("list"), r=state.result;
  root.replaceChildren();
  r.unknown.forEach(([dish,food,slot,k,i])=>{
    const row=element("div",null,"row"), c=cards[state.plan.meals[slot][k].id];
    row.append(element("span","День "+(1+Math.floor(slot/3))+" · "+dish+" · "+food));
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
function render(){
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
async function load(){
  state=await request("state");cards=state.cards;saved=true;settingsDirty=false;
  if(state.warning)$("status").textContent=state.warning;
  $("batch").value=state.family?.batch_grams??"";
  $("share").value=state.family?.batch_share??"";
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
  if(state.family) state.family.people.forEach(person);else person();
  $("settings").open=!state.plan;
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
