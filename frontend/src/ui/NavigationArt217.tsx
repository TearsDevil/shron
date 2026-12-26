import {useState,type ReactNode} from "react";

/** Private approved atlas derivatives; legacy icon remains available in a
 * public build or if decoding fails. Only mounted icons fetch textures. */
export const shron217PrivateArt=import.meta.env.VITE_SHRON217_PRIVATE_ART==="1";
type Icon217="quest"|"map"|"chronicle"|"backpack"|"equipment"|"community"|"forge"|"lantern"|"horn";
export function NavigationArt217({name,fallback,className=""}:{name:Icon217;fallback:ReactNode;className?:string}){
 const [failed,setFailed]=useState(false);
 if(!shron217PrivateArt||failed)return <>{fallback}</>;
 return <img className={"navigation217-art "+className} src={"/assets/shron217-private/icons/"+name+".webp"}
   width={44} height={44} decoding="async" alt="" aria-hidden="true" onError={()=>setFailed(true)}/>;
}
