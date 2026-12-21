import {destroyPixiScene139} from "./destroyPixiScene139";
import React, { useEffect, useRef } from "react";
import { Application, Container, Graphics, Sprite, Text, Texture } from "pixi.js";
import type { DayPhase, HutRoomState, ModalKind, ResidentPublic } from "../types/game";
import { loadSurvivorTextures, type SlicedSurvivors } from "./spriteChromaKey";
interface ShelterCanvasProps {
  phase: DayPhase;
  hasChill: boolean;
  onboardingStep: number;
  rooms: HutRoomState[];
  meId: string;
  residents: ResidentPublic[];
  onOpenModal: (modal: ModalKind) => void;
  onUnlockHatch: () => void;
  onMoveCharacter: (roomLocation: string, posX: number, posY: number) => void;
}
interface PuppetNode {
  container: Container;
  sprite: Sprite | null;
  fallbackBody: Graphics | null;
  label: Text;
  targetX: number;
  targetY: number;
  phaseOffset: number;
}
const STAGE_W = 540;
const STAGE_H = 960;
async function loadTextureSafe(src: string): Promise<Texture> {
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(Texture.from(img));
    img.onerror = () => resolve(Texture.EMPTY);
    img.src = src;
  });
}
export const ShelterCanvas: React.FC<ShelterCanvasProps> = ({
  phase,
  hasChill,
  onboardingStep,
  rooms,
  meId,
  residents,
  onOpenModal,
  onUnlockHatch,
  onMoveCharacter,
}) => {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const latestPropsRef = useRef({
    phase,
    hasChill,
    onboardingStep,
    rooms,
    meId,
    residents,
    onOpenModal,
    onUnlockHatch,
    onMoveCharacter,
  });
  latestPropsRef.current = {
    phase,
    hasChill,
    onboardingStep,
    rooms,
    meId,
    residents,
    onOpenModal,
    onUnlockHatch,
    onMoveCharacter,
  };
  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    let destroyed = false;
    let mounted = false;
    const app = new Application();
    const puppets = new Map<string, PuppetNode>();
    const boot = async () => {
      await app.init({
        width: STAGE_W,
        height: STAGE_H,
        backgroundAlpha: 0,
        antialias: true,
      });
      if (destroyed || !hostRef.current) {
        destroyPixiScene139(app);
        return;
      }
      mounted = true;
      hostRef.current.innerHTML = "";
      app.canvas.style.width = "100%";
      app.canvas.style.height = "100%";
      app.canvas.style.objectFit = "cover";
      hostRef.current.appendChild(app.canvas);
      const [dayTex, nightTex, sliced]: [Texture, Texture, SlicedSurvivors | null] =
        await Promise.all([
          loadTextureSafe("/assets/01_izba_day.jpg"),
          loadTextureSafe("/assets/02_izba_night.jpg"),
          import.meta.env.VITE_SURVIVOR_SHEET_URL
            ? loadSurvivorTextures(import.meta.env.VITE_SURVIVOR_SHEET_URL)
            : Promise.resolve(null),
        ]);
      if (destroyed) return;
      const outfits = ["m_hunter","m_wanderer","m_guardsman","m_fisherman","f_herbalist","f_craftsman","f_fisher","f_scout"];
      const textures = await Promise.all(outfits.map(o => loadTextureSafe("/assets/0.3.0/characters/preset_" + o + "_0.png")));
      if (destroyed) return;
      const bg = new Sprite(latestPropsRef.current.phase === "DAY" ? dayTex : nightTex);
      bg.width = STAGE_W;
      bg.height = STAGE_H;
      bg.eventMode = "static";
      bg.on("pointertap", (ev) => {
        const local = ev.getLocalPosition(app.stage);
        const normX = Math.max(0.1, Math.min(0.9, Number((local.x / STAGE_W).toFixed(3))));
        const normY = Math.max(0.22, Math.min(0.88, Number((local.y / STAGE_H).toFixed(3))));
        const canEnterCellar = latestPropsRef.current.onboardingStep >= 3;
        const targetRoom = canEnterCellar && normY > 0.56 ? "cellar_1" : "izba";
        latestPropsRef.current.onMoveCharacter(targetRoom, normX, normY);
      });
      app.stage.addChild(bg);
      const zoneLayer = new Container();
      const charsLayer = new Container();
      app.stage.addChild(zoneLayer);
      app.stage.addChild(charsLayer);
      const hotspots: Array<{
        id: string;
        x: number;
        y: number;
        w: number;
        h: number;
        title: string;
        stepHint: number;
        onTap: () => void;
      }> = [
        {
          id: "stove",
          x: 42,
          y: 255,
          w: 155,
          h: 185,
          title: "Русская печь",
          stepHint: 0,
          onTap: () => latestPropsRef.current.onOpenModal("STOVE"),
        },
        {
          id: "chest",
          x: 205,
          y: 355,
          w: 112,
          h: 72,
          title: "Общий ларь",
          stepHint: 4,
          onTap: () => latestPropsRef.current.onOpenModal("CHEST"),
        },
        {
          id: "door",
          x: 378,
          y: 252,
          w: 118,
          h: 192,
          title: "Дубовая дверь",
          stepHint: 1,
          onTap: () => latestPropsRef.current.onOpenModal("MAP"),
        },
        {
          id: "hatch",
          x: 222,
          y: 442,
          w: 120,
          h: 82,
          title: "Люк в подвал",
          stepHint: 2,
          onTap: () => {
            const props = latestPropsRef.current;
            if (props.onboardingStep === 2) {
              props.onUnlockHatch();
            } else {
              props.onOpenModal("WORKBENCH");
            }
          },
        },
        {
          id: "workbench",
          x: 235,
          y: 660,
          w: 165,
          h: 135,
          title: "Верстак",
          stepHint: 3,
          onTap: () => latestPropsRef.current.onOpenModal("WORKBENCH"),
        },
      ];
      const zoneGraphics = hotspots.map((h) => {
        const g = new Graphics();
        g.eventMode = "static";
        g.cursor = "pointer";
        g.on("pointertap", (ev) => {
          ev.stopPropagation();
          h.onTap();
        });
        const caption = new Text({
          text: h.title,
          style: { fontFamily: "PT Serif", fontSize: 12, fill: 0xf4e4c1 },
        });
        caption.x = h.x + 8;
        caption.y = h.y + 6;
        g.addChild(caption);
        zoneLayer.addChild(g);
        return { spec: h, gfx: g };
      });
      let timeAcc = 0;
      app.ticker.add((ticker) => {
        const dt = ticker.deltaTime / 60;
        timeAcc += dt;
        const cur = latestPropsRef.current;
        const targetBg = cur.phase === "DAY" ? dayTex : nightTex;
        if (bg.texture !== targetBg) bg.texture = targetBg;
        // Подсветка целевой зоны текущего шага обучения
        for (const item of zoneGraphics) {
          const isPulse = cur.onboardingStep === item.spec.stepHint;
          const pulseAlpha = isPulse ? 0.55 + Math.sin(timeAcc * 5) * 0.35 : 0.35;
          item.gfx.clear();
          item.gfx
            .roundRect(item.spec.x, item.spec.y, item.spec.w, item.spec.h, 10)
            .fill({ color: 0xd4a359, alpha: isPulse ? 0.14 : 0.04 })
            .stroke({
              color: isPulse ? 0xffc65c : 0x8f6c40,
              width: isPulse ? 2.5 : 1.2,
              alpha: pulseAlpha,
            });
        }
        const activeIds = new Set(cur.residents.map((r) => r.id));
        for (const [id, node] of puppets.entries()) {
          if (!activeIds.has(id)) {
            charsLayer.removeChild(node.container);
            node.container.destroy({ children: true });
            puppets.delete(id);
          }
        }
        cur.residents.forEach((res, idx) => {
          const px = res.pos_x * STAGE_W;
          const py = res.pos_y * STAGE_H;
          let node = puppets.get(res.id);
          if (!node) {
            const container = new Container();
            container.x = px;
            container.y = py;
            let sprite: Sprite | null = null;
            let fallbackBody: Graphics | null = null;
            const look = outfits.findIndex(o => "preset_" + o + "_0" === res.appearance?.preset);
            const art = textures[look < 0 ? res.avatar_variant % textures.length : look];
            if (art && art !== Texture.EMPTY) {
              sprite = new Sprite(art);
              sprite.anchor.set(0.5, 1);
              sprite.scale.set(110 / sprite.height);
              container.addChild(sprite);
            } else if (sliced && sliced.variants.length > 0) {
              sprite = new Sprite(sliced.variants[res.avatar_variant % sliced.variants.length]);
              sprite.anchor.set(0.5, 0.95);
              sprite.scale.set(110 / Math.max(1, sprite.height));
              container.addChild(sprite);
            } else {
              fallbackBody = new Graphics()
                .ellipse(0, -2, 16, 5).fill({ color: 0x18110b, alpha: 0.7 })
                .poly([-10, -32, 10, -32, 12, 0, 3, 0, 0, -18, -4, 0, -13, 0])
                .fill({ color: 0x32241b })
                .poly([-8, -65, 8, -65, 15, -57, 20, -30, 12, -26, 9, -46, 13, -22, -13, -22, -9, -46, -12, -26, -20, -30, -15, -57])
                .fill({ color: res.id === cur.meId ? 0xaf7139 : 0x726052 })
                .rect(-11, -41, 22, 4).fill({ color: 0x4b3023 })
                .ellipse(0, -73, 9, 12).fill({ color: 0xc9a380 })
                .poly([-12, -73, -10, -84, 3, -87, 11, -82, 13, -73])
                .fill({ color: 0x3e2b22 });
              container.addChild(fallbackBody);
            }
            const label = new Text({
              text: res.name,
              style: { fontFamily: "PT Serif", fontSize: 11, fill: 0xffe4ad },
            });
            label.anchor.set(0.5, 1);
            label.y = -112;
            container.addChild(label);
            charsLayer.addChild(container);
            node = {
              container,
              sprite,
              fallbackBody,
              label,
              targetX: px,
              targetY: py,
              phaseOffset: idx * 0.9,
            };
            puppets.set(res.id, node);
          } else {
            node.targetX = px;
            node.targetY = py;
          }
          const dx = node.targetX - node.container.x;
          const dy = node.targetY - node.container.y;
          const dist = Math.hypot(dx, dy);
          if (dist > 2) {
            const step = Math.min(dist, 160 * dt);
            node.container.x += (dx / dist) * step;
            node.container.y += (dy / dist) * step;
            node.container.rotation = Math.sin(timeAcc * 14 + node.phaseOffset) * 0.06;
          } else {
            node.container.x = node.targetX;
            node.container.y = node.targetY;
            node.container.rotation = res.has_chill
              ? Math.sin(timeAcc * 30 + node.phaseOffset) * 0.04
              : 0;
          }
          node.label.text = res.has_chill ? `${res.name} • Озноб` : res.name;
        });
      });
    };
    void boot().catch(() => {
      if (!destroyed) host.classList.add("shelter-canvas-unavailable");
    });
    return () => {
      destroyed = true;
      puppets.clear();
      if (mounted) destroyPixiScene139(app);
    };
  }, []);
  return <div ref={hostRef} className="shelter-canvas-host" />;
};
