/** Cover warming is only a speculative performance hint, never a route gate.
 * Old snapshots without campaign171 keep their prior behavior. A resumed
 * expedition or chapter II still benefits from the existing warm path;
 * later chapters fetch the cover only when needed. Shared JavaScript chunk
 * warming is preserved so the first bag opening does not regress. */
export function shouldWarmMireCover190(chapter:string|undefined,mustResume:boolean):boolean {
 return mustResume||chapter===undefined||chapter==="mire";
}
