import React, { useEffect, useRef } from "react";
import * as PIXI from "pixi.js";
import type { HotspotId, HutPhase, ResidentSummary } from "../types/game";

interface IzbaStageProps {
  phase: HutPhase;
  hasChill: boolean;
  hatchUnlocked: boolean;
  residents: ResidentSummary[];
  activeHintHotspot: HotspotId | null;
  onSelectHotspot: (id: HotspotId) => void;
}

export const IzbaStage: React.FC<IzbaStageProps> = ({
  phase,
  hasChill,
  hatchUnlocked,
  residents,
  activeHintHotspot,
  onSelectHotspot,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const onSelectRef = useRef(onSelectHotspot);
  onSelectRef.current = onSelectHotspot;

  useEffect(() => {
    const host = containerRef.current;
    if (!host) return;

    let destroyed = false;
    const app = new PIXI.Application();

    (async () => {
      await app.init({
        width: host.clientWidth || 390,
        height: 540,
        backgroundColor: phase === "DAY" ? 0x241a12 : 0x0e131f,
        antialias: true,
      });
      if (destroyed) {
        app.destroy(true);
        return;
      }
      host.innerHTML = "";
      host.appendChild(app.canvas);

      const bgUrl = phase === "DAY" ? "/assets/01_izba_day.jpg" : "/assets/02_izba_night.jpg";
      try {
        const tex = await PIXI.Assets.load<PIXI.Texture>(bgUrl);
        if (!destroyed && tex) {
          const sprite = new PIXI.Sprite(tex);
          sprite.width = app.screen.width;
          sprite.height = app.screen.height;
          app.stage.addChild(sprite);
        }
      } catch {
        // Fallback if asset is not present in local build
      }

      const spots: Array<{ id: HotspotId; label: string; x: number; y: number; w: number; h: number }> = [
        { id: "stove", label: "Печь", x: 0.2, y: 0.25, w: 108, h: 64 },
        { id: "chest", label: "Ларь", x: 0.5, y: 0.26, w: 96, h: 52 },
        { id: "door", label: "Дверь", x: 0.8, y: 0.25, w: 96, h: 68 },
        { id: "hatch", label: hatchUnlocked ? "Спуск" : "Люк", x: 0.52, y: 0.44, w: 96, h: 46 },
        { id: "workbench", label: "Верстак", x: 0.36, y: 0.72, w: 118, h: 62 },
        { id: "tunnel", label: "Подкоп", x: 0.74, y: 0.78, w: 108, h: 52 },
      ];

      const pulseCircles: PIXI.Graphics[] = [];

      spots.forEach((sp) => {
        const cx = app.screen.width * sp.x;
        const cy = app.screen.height * sp.y;
        const btn = new PIXI.Container();
        btn.x = cx;
        btn.y = cy;
        btn.eventMode = "static";
        btn.cursor = "pointer";

        const isHint = activeHintHotspot === sp.id;
        const g = new PIXI.Graphics();
        g.roundRect(-sp.w / 2, -sp.h / 2, sp.w, sp.h, 10);
        g.fill({ color: isHint ? 0xd98a2b : 0x1e150e, alpha: isHint ? 0.42 : 0.25 });
        g.stroke({ color: isHint ? 0xffcf70 : 0xd4a85c, width: isHint ? 2.5 : 1.2, alpha: 0.85 });
        btn.addChild(g);

        const txt = new PIXI.Text({
          text: sp.label,
          style: {
            fontFamily: "PT Serif, Georgia, serif",
            fontSize: 13,
            fontWeight: "bold",
            fill: 0xfff3d6,
          },
        });
        txt.anchor.set(0.5);
        btn.addChild(txt);

        btn.on("pointertap", () => onSelectRef.current(sp.id));
        app.stage.addChild(btn);
        if (isHint) {
          pulseCircles.push(g);
        }
      });

      const figGraphics: Array<{ node: PIXI.Container; chill: boolean; phaseOffset: number }> = [];
      residents.slice(0, 10).forEach((res, idx) => {
        const fig = new PIXI.Container();
        fig.x = app.screen.width * (res.pos_x || 0.42);
        fig.y = app.screen.height * (res.pos_y || 0.34);

        const body = new PIXI.Graphics();
        body.circle(0, -14, 7);
        body.fill({ color: 0xf0d5a8 });
        body.roundRect(-8, -6, 16, 20, 4);
        body.fill({ color: res.has_chill ? 0x5c8fb8 : 0x9e5628 });
        fig.addChild(body);

        const nameTag = new PIXI.Text({
          text: res.name.slice(0, 12),
          style: { fontSize: 10, fill: 0xf7ebd2 },
        });
        nameTag.anchor.set(0.5, 0);
        nameTag.y = 16;
        fig.addChild(nameTag);

        app.stage.addChild(fig);
        figGraphics.push({ node: fig, chill: res.has_chill || hasChill, phaseOffset: idx * 0.9 });
      });

      let elapsed = 0;
      app.ticker.add((ticker) => {
        elapsed += ticker.deltaTime * 0.05;
        pulseCircles.forEach((g, i) => {
          g.alpha = 0.72 + Math.sin(elapsed * 2.2 + i) * 0.22;
        });
        figGraphics.forEach((f) => {
          if (f.chill) {
            f.node.x += Math.sin(elapsed * 14 + f.phaseOffset) * 0.35;
          } else {
            f.node.scale.y = 1 + Math.sin(elapsed * 2 + f.phaseOffset) * 0.03;
          }
        });
      });
    })();

    return () => {
      destroyed = true;
      app.destroy(true, { children: true });
    };
  }, [phase, hasChill, hatchUnlocked, residents, activeHintHotspot]);

  return <div ref={containerRef} className="stage-wrap" />;
};
