import type {ReactNode} from "react";

export function HutFold({title,badge,children}:{title:string;badge?:string;children:ReactNode}){
 return <details className="hut-fold">
   <summary><strong>{title}</strong>{badge&&<small>{badge}</small>}<span className="hut-chevron" aria-hidden="true"/></summary>
   <div className="hut-fold-body">{children}</div>
 </details>
}
