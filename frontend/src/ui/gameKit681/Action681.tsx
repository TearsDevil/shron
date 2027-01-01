import {forwardRef,type ReactNode,type ButtonHTMLAttributes} from "react";
import "./gameKit681.css";

type ActionProps=ButtonHTMLAttributes<HTMLButtonElement>&{tone?:"primary"|"quiet"|"danger";icon?:ReactNode};
export const Action681=forwardRef<HTMLButtonElement,ActionProps>(function Action681({tone="quiet",icon,type="button",children,...props},ref){
 return <button {...props} type={type} ref={ref} data-kit681="action" data-tone681={tone}>{icon&&<span className="kit681-action-icon" aria-hidden="true">{icon}</span>}<span className="kit681-action-text">{children}</span></button>
});
