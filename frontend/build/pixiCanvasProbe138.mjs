/** Canvas ignores unsupported assignments, so inspect property support without rendering/reading pixels. */
export function reflectsMultiply138(context) {
  if (!context) return false;
  const previous = context.globalCompositeOperation;
  try {
    context.globalCompositeOperation = "multiply";
    return context.globalCompositeOperation === "multiply";
  } finally {
    context.globalCompositeOperation = previous;
  }
}

const target = /(?:^|\/)pixi\.js\/lib\/rendering\/renderers\/canvas\/utils\/canUseNewCanvasBlendModes\.mjs$/;
export function pixiCanvasProbe138() {
  return {
    name: "shron-pixi-canvas-blend-without-readback",
    enforce: "pre",
    transform(source, id) {
      if (!target.test(id.replace(/\\/g, "/"))) return null;
      // Guard the private upstream path and re-review the shim on a Pixi update.
      if (!source.includes("getImageData(2, 0, 1, 1)") || !source.includes("canUseNewCanvasBlendModes")) {
        throw new Error("Review Pixi Canvas readback shim against the installed Pixi version");
      }
      return {
        code: `import { DOMAdapter } from "../../../../environment/adapter.mjs";
${reflectsMultiply138.toString()}
let result;
export function canUseNewCanvasBlendModes() {
  if (result !== undefined) return result;
  try {
    const canvas = DOMAdapter.get().createCanvas(1, 1);
    result = reflectsMultiply138(canvas.getContext("2d", {willReadFrequently:true}));
  } catch {
    result = false;
  }
  return result;
}`,
        map: null,
      };
    },
  };
}
