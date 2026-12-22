import type {CraftingBook} from "../types/game";
type GearRecipe={name:string;cost:{code:string;quantity:number}[];lock?:string|null;workbench_level?:number|null;profession?:{rank:number;required:number}};
export function materialUses163(book:CraftingBook|null|undefined,code:string,level:number){
 const rows=new Map<string,Set<number>>();
 function add(name:string,n:number){if(!n||!name)return;const set=rows.get(name)??new Set<number>();set.add(n);rows.set(name,set);}
 const unlocked=new Set((book?.unlocked_recipes??[]).map(r=>r.recipe_code));
 const hidden=new Set((book?.riddles??[]).filter(r=>!r.is_solved&&!unlocked.has(r.recipe_code)).map(r=>r.recipe_code));
 for(const recipe of book?.catalog??[]){
  if(hidden.has(recipe.code)||!unlocked.has(recipe.code)&&(recipe.level>level||recipe.need>(book?.jobs.find(j=>j.id===recipe.job)?.rank??0)))continue;
  add(recipe.name,recipe.slots.filter(s=>s===code).length);
 }
 for(const recipe of book?.workshop125?.recipes??[])if(!recipe.lock)
  add(recipe.name,recipe.cost.filter(c=>c.code===code).reduce((n,c)=>n+c.quantity,0));
 // The equipment book contains only server-authorized known recipes.
 const equipment=(book as (CraftingBook&{equipment160?:{recipes?:GearRecipe[]}})|null|undefined)?.equipment160;
 for(const recipe of equipment?.recipes??[])if(!recipe.lock&&(recipe.workbench_level??0)<=level
     &&(!recipe.profession||recipe.profession.rank>=recipe.profession.required))
  add(recipe.name,recipe.cost.filter(c=>c.code===code).reduce((n,c)=>n+c.quantity,0));
 const recipes=Array.from(rows,([name,counts])=>{
  const values=[...counts].sort((a,b)=>a-b);
  return {name,quantity:values.length===1?String(values[0]):values.join(" / ")};
 });
 return {recipes,repair:!!book?.workshop125?.materials?.[code]?.repair};
}
