import { Texture } from "pixi.js";
export interface SlicedSurvivors {
  variants: Texture[];
  poses: {
    shiver: Texture;
    walk: Texture;
    craft: Texture;
  };
}
function loadHtmlImage(src: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = src;
  });
}
function chromaKeyRegionToTexture(
  img: HTMLImageElement,
  sx: number,
  sy: number,
  sw: number,
  sh: number,
  tolerance = 46
): Texture {
  const canvas = document.createElement("canvas");
  canvas.width = sw;
  canvas.height = sh;
  const ctx = canvas.getContext("2d");
  if (!ctx) return Texture.EMPTY;
  ctx.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh);
  const frame = ctx.getImageData(0, 0, sw, sh);
  const data = frame.data;
  // Определяем фоновый тон по угловым пикселям (однотонный серый / оливковый фон)
  const bgR = data[0];
  const bgG = data[1];
  const bgB = data[2];
  for (let i = 0; i < data.length; i += 4) {
    const dr = Math.abs(data[i] - bgR);
    const dg = Math.abs(data[i + 1] - bgG);
    const db = Math.abs(data[i + 2] - bgB);
    if (dr + dg + db < tolerance * 3) {
      data[i + 3] = 0;
    }
  }
  ctx.putImageData(frame, 0, 0);
  return Texture.from(canvas);
}
export async function loadSurvivorTextures(
  sheetSrc = "/assets/12_survivors_spritesheet.jpg"
): Promise<SlicedSurvivors | null> {
  const img = await loadHtmlImage(sheetSrc);
  if (!img || img.width === 0 || img.height === 0) {
    return null;
  }
  // Сетка 4 колонки × 2 ряда (4 облика в верхнем ряду + 4 позы в нижнем)
  const cols = 4;
  const rows = 2;
  const cellW = Math.floor(img.width / cols);
  const cellH = Math.floor(img.height / rows);
  const variants: Texture[] = [];
  for (let c = 0; c < cols; c += 1) {
    variants.push(chromaKeyRegionToTexture(img, c * cellW, 0, cellW, cellH));
  }
  const shiver = chromaKeyRegionToTexture(img, 0, cellH, cellW, cellH);
  const walk = chromaKeyRegionToTexture(img, cellW, cellH, cellW, cellH);
  const craft = chromaKeyRegionToTexture(img, cellW * 2, cellH, cellW, cellH);
  return {
    variants,
    poses: { shiver, walk, craft },
  };
}
