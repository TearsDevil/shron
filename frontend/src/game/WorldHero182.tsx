import {lazy,Suspense,type ReactNode} from "react";
import type {InventoryItem} from "../types/game";
import type {Hero179dKit} from "../combat061/hero179d";
import {rigModel179d} from "../combat061/hero179dModel";
import {wardrobeKit179e} from "../ui/wardrobe179e";

const SharedRig=lazy(()=>import("../combat061/hero179d").then(m=>({default:m.HeroRig179d})));
type Props={gender?:string;preset?:string;inventory?:readonly InventoryItem[];kit?:Hero179dKit;height:number;moving?:boolean;active?:boolean;hurt?:number|string;facing?:1|-1;light?:boolean;fallback:ReactNode;name?:string};
/** Zero-size anchor inside the existing scene's foot placement. No route,
 * collision, camera, inventory or server state belongs to this adapter. */
export function WorldHero182({gender,preset,inventory,kit,height,moving=false,active=true,hurt,facing=1,light=false,fallback,name="Герой"}:Props){
 const model=rigModel179d(gender,preset);
 // A missing authoritative gear projection is not permission to infer clothes
 // from a remote sprite/look. An actual empty kit is distinct from unknown.
 if(!model||!active||!Number.isFinite(height)||height<12||kit===undefined&&inventory===undefined)return <>{fallback}</>;
 const real=kit??wardrobeKit179e(inventory!);
 return <Suspense fallback={fallback}><SharedRig model={model} preset={preset} name={name} kit={real} left={0} ground={0}
  height={Math.min(460,height)} facing={facing} light={light} world={{moving}} wardrobeWidth={Math.min(840,height*1.9)}
  cue={hurt!==undefined?{pose:"hurt",revision:hurt}:undefined} fallback={fallback}/></Suspense>;
}
