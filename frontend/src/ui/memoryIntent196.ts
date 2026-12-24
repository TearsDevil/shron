let intent:{viewer:string;story:string}|undefined;
// The shared book is opened only by an explicit tap in the actual active encounter.
export function requestMemory196(viewer:string,story:string){intent={viewer,story};}
export function takeMemory196(viewer?:string){
 const next=intent;intent=undefined;return viewer&&next?.viewer===viewer?next.story:undefined;
}

