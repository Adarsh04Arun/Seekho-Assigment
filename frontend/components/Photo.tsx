"use client";

import { useEffect, useRef, useState, type PointerEvent } from "react";

type Box = { x: number; y: number; w: number; h: number }; // fractions of the turned photo
const MAX = 1800;

function draw(image: ImageBitmap, turns: number) {
  const canvas = document.createElement("canvas");
  const side = turns % 2 === 1;
  const scale = Math.min(1, 3200 / Math.max(image.width, image.height));
  const [w, h] = [image.width * scale, image.height * scale];
  canvas.width = Math.round(side ? h : w);
  canvas.height = Math.round(side ? w : h);
  const pen = canvas.getContext("2d")!;
  pen.translate(canvas.width / 2, canvas.height / 2);
  pen.rotate((turns * Math.PI) / 2);
  pen.drawImage(image, -w / 2, -h / 2, w, h);
  return canvas;
}

/** Choose a photo, turn it upright and crop it. Sideways or cluttered photos are badly misread. */
export function Photo({ label, onChange }: { label: string; onChange: (photo: Blob | undefined) => void }) {
  const [image, setImage] = useState<ImageBitmap>();
  const [turns, setTurns] = useState(0);
  const [crop, setCrop] = useState<Box>();
  const [cropping, setCropping] = useState(false);
  const [start, setStart] = useState<{ x: number; y: number }>();
  const [error, setError] = useState("");
  const view = useRef<HTMLCanvasElement>(null);
  const report = useRef(onChange);
  report.current = onChange;

  useEffect(() => {
    if (!image || !view.current) return;
    const turned = draw(image, turns);
    const canvas = view.current;
    canvas.width = turned.width;
    canvas.height = turned.height;
    canvas.getContext("2d")!.drawImage(turned, 0, 0);
    if (start) return; // still dragging

    const box = crop ?? { x: 0, y: 0, w: 1, h: 1 };
    const [w, h] = [box.w * turned.width, box.h * turned.height];
    const scale = Math.min(1, MAX / Math.max(w, h));
    const out = document.createElement("canvas");
    out.width = Math.max(1, Math.round(w * scale));
    out.height = Math.max(1, Math.round(h * scale));
    out.getContext("2d")!.drawImage(turned, box.x * turned.width, box.y * turned.height, w, h, 0, 0, out.width, out.height);
    // Redrawing also drops location data from the photo.
    let current = true;
    out.toBlob((blob) => current && report.current(blob ?? undefined), "image/jpeg", 0.9);
    return () => { current = false; };
  }, [image, turns, crop, start]);

  async function choose(file?: File) {
    setError("");
    setCrop(undefined);
    setTurns(0);
    setImage(undefined);
    report.current(undefined);
    if (!file) return;
    try {
      setImage(await createImageBitmap(file));
    } catch {
      setError("That file can't be opened as an image. Use a JPEG or PNG photo.");
    }
  }

  const turn = (by: number) => { setTurns((turns + by + 4) % 4); setCrop(undefined); };

  const at = (e: PointerEvent) => {
    const r = e.currentTarget.getBoundingClientRect();
    const clamp = (n: number) => Math.min(1, Math.max(0, n));
    return { x: clamp((e.clientX - r.left) / r.width), y: clamp((e.clientY - r.top) / r.height) };
  };
  const drag = (e: PointerEvent) => {
    if (!start) return;
    const p = at(e);
    setCrop({ x: Math.min(p.x, start.x), y: Math.min(p.y, start.y), w: Math.abs(p.x - start.x), h: Math.abs(p.y - start.y) });
  };
  const finish = () => {
    if (!start) return;
    setStart(undefined);
    if (!crop || crop.w < 0.05 || crop.h < 0.03) setCrop(undefined); // a tap, not a drag
    else setCropping(false);
  };

  const pc = (n: number) => `${n * 100}%`;
  return (
    <div className="photo">
      <label>{label}<input type="file" accept="image/*" onChange={(e) => choose(e.target.files?.[0])} /></label>
      {error && <p className="notice" role="alert">{error}</p>}
      {image && (
        <>
          <div className="tools">
            <button type="button" className="secondary" onClick={() => turn(-1)}>Turn left</button>
            <button type="button" className="secondary" onClick={() => turn(1)}>Turn right</button>
            <button type="button" className="secondary" aria-pressed={cropping} onClick={() => { setCropping(!cropping); setCrop(undefined); }}>
              {cropping ? "Cancel crop" : crop ? "Crop again" : "Crop"}
            </button>
          </div>
          <p className="small">
            {cropping ? "Drag a box around the writing you want read."
              : "The writing should be the right way up. Crop out rough work and anything around the page."}
          </p>
          <div className={cropping ? "frame cropping" : "frame"} onPointerMove={drag} onPointerUp={finish} onPointerCancel={finish}
            onPointerDown={(e) => {
              if (!cropping) return;
              e.currentTarget.setPointerCapture(e.pointerId);
              setStart(at(e));
              setCrop(undefined);
            }}>
            <canvas ref={view} role="img" aria-label={`Preview: ${label}`} />
            {crop && <i style={{ left: pc(crop.x), top: pc(crop.y), width: pc(crop.w), height: pc(crop.h) }} />}
          </div>
        </>
      )}
    </div>
  );
}
