/**
 * Default Procedural Obsidian Theme (Layer 0)
 * Strictly deterministic: zero Date.now(), performance.now(), rAF, or Math.random().
 */
(function () {
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function hashString(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  // Precompute deterministic star/filament nodes once per niche
  const cachedNodes = {};
  function getNodes(niche) {
    if (cachedNodes[niche]) return cachedNodes[niche];
    const rng = mulberry32(0x0B51D1A4 ^ hashString(niche || "obsidian"));
    const nodes = [];
    for (let i = 0; i < 42; i++) {
      nodes.push({
        x: rng(),
        y: rng(),
        r: 1.0 + rng() * 2.2,
        speed: 0.015 + rng() * 0.04,
        phase: rng() * Math.PI * 2,
      });
    }
    cachedNodes[niche] = nodes;
    return nodes;
  }

  window.renderObsidianTheme = function (canvas, ctx, t, amp, mood, niche, accentHex) {
    const w = canvas.width;
    const h = canvas.height;
    const cx = w * 0.5;
    const cy = h * 0.44;

    // 1. Deep Obsidian Base Gradient (#050507 -> #0D0E12)
    const bgGrad = ctx.createRadialGradient(cx, cy, w * 0.05, cx, cy, Math.max(w, h) * 0.85);
    if (mood === "tense") {
      bgGrad.addColorStop(0, "#101119");
      bgGrad.addColorStop(0.55, "#090A0E");
      bgGrad.addColorStop(1, "#050507");
    } else if (mood === "analytical") {
      bgGrad.addColorStop(0, "#0C0F16");
      bgGrad.addColorStop(0.55, "#08090D");
      bgGrad.addColorStop(1, "#050507");
    } else {
      bgGrad.addColorStop(0, "#0D0E12");
      bgGrad.addColorStop(0.55, "#07080B");
      bgGrad.addColorStop(1, "#050507");
    }
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    // 2. Subtle Perspective Architectural / Cryptographic Grid
    ctx.save();
    ctx.strokeStyle = mood === "tense"
      ? `rgba(212, 175, 55, ${0.045 + amp * 0.04})`
      : `rgba(120, 145, 190, ${0.04 + amp * 0.035})`;
    ctx.lineWidth = 1;
    const gridStep = Math.round(w / 12);
    const driftY = (t * 14) % gridStep;
    for (let x = 0; x <= w; x += gridStep) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = -gridStep; y <= h + gridStep; y += gridStep) {
      ctx.beginPath();
      ctx.moveTo(0, y + driftY);
      ctx.lineTo(w, y + driftY);
      ctx.stroke();
    }
    ctx.restore();

    // 3. Orbital Telemetry / Hexagonal Lattice Rings
    ctx.save();
    ctx.translate(cx, cy);
    const ringCount = 3;
    for (let rIdx = 0; rIdx < ringCount; rIdx++) {
      const baseR = w * (0.22 + rIdx * 0.13) + amp * 12 * (rIdx + 1);
      const rot = t * (0.08 * (rIdx % 2 === 0 ? 1 : -1)) + rIdx * 0.7;
      ctx.save();
      ctx.rotate(rot);
      ctx.strokeStyle = rIdx === 1
        ? `rgba(212, 175, 55, ${0.10 + amp * 0.10})`
        : `rgba(140, 165, 210, ${0.07 + amp * 0.07})`;
      ctx.lineWidth = rIdx === 1 ? 1.5 : 1.0;
      ctx.setLineDash([12 + rIdx * 8, 18 + rIdx * 6]);
      ctx.beginPath();
      ctx.arc(0, 0, baseR, 0, Math.PI * 2);
      ctx.stroke();

      // Hexagonal vertices on middle ring
      if (rIdx === 1) {
        ctx.setLineDash([]);
        ctx.beginPath();
        for (let k = 0; k <= 6; k++) {
          const ang = (k / 6) * Math.PI * 2;
          const px = Math.cos(ang) * baseR * 0.86;
          const py = Math.sin(ang) * baseR * 0.86;
          if (k === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = `rgba(212, 175, 55, ${0.06 + amp * 0.08})`;
        ctx.stroke();
      }
      ctx.restore();
    }
    ctx.restore();

    // 4. Deterministic Neural / Lattice Filaments
    const nodes = getNodes(niche);
    ctx.save();
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      const nx = ((n.x + Math.sin(t * n.speed + n.phase) * 0.03 + 1) % 1) * w;
      const ny = ((n.y + Math.cos(t * n.speed * 0.8 + n.phase) * 0.03 + 1) % 1) * h;
      const alpha = 0.12 + 0.15 * Math.sin(t * 1.1 + n.phase) + amp * 0.12;
      ctx.fillStyle = `rgba(190, 205, 235, ${Math.max(0.03, alpha)})`;
      ctx.beginPath();
      ctx.arc(nx, ny, n.r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // 5. Volumetric Vignette
    const vig = ctx.createRadialGradient(cx, h * 0.5, w * 0.25, cx, h * 0.5, Math.max(w, h) * 0.72);
    vig.addColorStop(0, "rgba(5, 5, 7, 0.0)");
    vig.addColorStop(1, "rgba(3, 3, 5, 0.78)");
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, w, h);

    // 6. Subtle Deterministic Film Grain (per-frame seeded)
    const frameSeed = (Math.floor(t * 30) * 2654435761) >>> 0;
    const grainRng = mulberry32(frameSeed);
    ctx.save();
    ctx.fillStyle = "rgba(255, 255, 255, 0.025)";
    for (let g = 0; g < 160; g++) {
      const gx = grainRng() * w;
      const gy = grainRng() * h;
      ctx.fillRect(gx, gy, 1.5, 1.5);
    }
    ctx.restore();
  };
})();
