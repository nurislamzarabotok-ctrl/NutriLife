/**
 * NutriLife Interactive 3D Avocado (Three.js WebGL + graceful Canvas 2D 3D-projection fallback)
 * Spins smoothly in response to scroll, touch swipe, and direct pointer drag!
 */
(function () {
  function init3DVegetable(canvasId, options = {}) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;

    const state = {
      rotY: options.initialRotY || 0.4,
      rotX: 0.18,
      velY: 0.008,
      velX: 0,
      dragging: false,
      lastX: 0,
      lastY: 0,
      scrollBoost: 0,
    };

    // Interactive swipe / drag handlers on canvas
    const onDown = (x, y) => {
      state.dragging = true;
      state.lastX = x;
      state.lastY = y;
    };
    const onMove = (x, y) => {
      if (!state.dragging) return;
      const dx = x - state.lastX;
      const dy = y - state.lastY;
      state.velY = dx * 0.014;
      state.velX = dy * 0.008;
      state.rotY += state.velY;
      state.rotX = Math.max(-0.55, Math.min(0.65, state.rotX + state.velX));
      state.lastX = x;
      state.lastY = y;
    };
    const onUp = () => {
      state.dragging = false;
    };

    canvas.addEventListener("pointerdown", (e) => {
      onDown(e.clientX, e.clientY);
      canvas.setPointerCapture?.(e.pointerId);
    });
    canvas.addEventListener("pointermove", (e) => onMove(e.clientX, e.clientY));
    canvas.addEventListener("pointerup", onUp);
    canvas.addEventListener("pointercancel", onUp);

    // Global scroll & touch-swipe spin reactivity
    let lastScrollY = window.scrollY;
    window.addEventListener(
      "scroll",
      () => {
        const delta = window.scrollY - lastScrollY;
        lastScrollY = window.scrollY;
        state.velY += delta * 0.0018;
      },
      { passive: true }
    );

    let touchSwipeX = null;
    window.addEventListener(
      "touchstart",
      (e) => {
        if (e.touches[0]) touchSwipeX = e.touches[0].clientX;
      },
      { passive: true }
    );
    window.addEventListener(
      "touchmove",
      (e) => {
        if (touchSwipeX !== null && e.touches[0]) {
          const dx = e.touches[0].clientX - touchSwipeX;
          state.velY += dx * 0.0012;
          touchSwipeX = e.touches[0].clientX;
        }
      },
      { passive: true }
    );

    // Try Three.js WebGL first
    if (window.THREE) {
      try {
        const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        const rect = canvas.getBoundingClientRect();
        const w = Math.max(rect.width || 280, 180);
        const h = Math.max(rect.height || 280, 180);
        renderer.setSize(w, h, false);

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(36, w / h, 0.1, 100);
        camera.position.set(0, 0.15, 5.4);

        // Warm botanical studio lighting
        scene.add(new THREE.AmbientLight(0xfff6e5, 0.72));
        const keyLight = new THREE.DirectionalLight(0xfff1d6, 1.35);
        keyLight.position.set(4, 5, 5);
        scene.add(keyLight);

        const rimLight = new THREE.DirectionalLight(0x88e0a4, 0.85);
        rimLight.position.set(-4, 2, -3);
        scene.add(rimLight);

        const warmFill = new THREE.PointLight(0xe4c278, 0.9, 12);
        warmFill.position.set(1.5, -2.5, 3);
        scene.add(warmFill);

        // Build sculpted halved organic Avocado group
        const avoGroup = new THREE.Group();

        // Pear-like sculpted lathe profile for outer dark green skin (half shell)
        const skinPts = [];
        for (let i = 0; i <= 24; i++) {
          const t = i / 24; // 0 bottom -> 1 top
          const y = (t - 0.5) * 2.55;
          // Classic avocado pear silhouette
          const r = Math.sin(Math.pow(t, 0.72) * Math.PI) * (1.02 - 0.28 * t);
          skinPts.push(new THREE.Vector2(Math.max(0.001, r), y));
        }

        const outerGeo = new THREE.LatheGeometry(skinPts, 40, -Math.PI * 0.5, Math.PI);
        const skinMat = new THREE.MeshStandardMaterial({
          color: 0x1e472b,
          roughness: 0.58,
          metalness: 0.06,
        });
        const outerShell = new THREE.Mesh(outerGeo, skinMat);
        outerShell.rotation.y = Math.PI;
        avoGroup.add(outerShell);

        // Creamy lime-green flesh inner layer (slightly scaled & recessed)
        const fleshShape = new THREE.Shape();
        fleshShape.moveTo(0, -1.22);
        fleshShape.bezierCurveTo(0.88, -1.22, 1.02, -0.35, 0.82, 0.35);
        fleshShape.bezierCurveTo(0.66, 0.92, 0.34, 1.24, 0, 1.24);
        fleshShape.bezierCurveTo(-0.34, 1.24, -0.66, 0.92, -0.82, 0.35);
        fleshShape.bezierCurveTo(-1.02, -0.35, -0.88, -1.22, 0, -1.22);

        const fleshGeo = new THREE.ExtrudeGeometry(fleshShape, {
          depth: 0.14,
          bevelEnabled: true,
          bevelSegments: 5,
          steps: 1,
          bevelSize: 0.06,
          bevelThickness: 0.06,
        });
        const fleshMat = new THREE.MeshStandardMaterial({
          color: 0xcfe27b,
          roughness: 0.38,
          metalness: 0.02,
        });
        const fleshMesh = new THREE.Mesh(fleshGeo, fleshMat);
        fleshMesh.position.z = -0.1;
        avoGroup.add(fleshMesh);

        // Inner chartreuse ring highlight
        const innerRingGeo = new THREE.ExtrudeGeometry(fleshShape, {
          depth: 0.04,
          bevelEnabled: false,
        });
        const innerRingMat = new THREE.MeshStandardMaterial({
          color: 0xe9f0a4,
          roughness: 0.45,
        });
        const innerRing = new THREE.Mesh(innerRingGeo, innerRingMat);
        innerRing.scale.set(0.84, 0.84, 1);
        innerRing.position.z = 0.07;
        avoGroup.add(innerRing);

        // Glossy roasted-walnut avocado pit
        const pitGeo = new THREE.SphereGeometry(0.45, 32, 32);
        pitGeo.scale(0.95, 1.12, 0.82);
        const pitMat = new THREE.MeshStandardMaterial({
          color: 0x6b3b1e,
          roughness: 0.22,
          metalness: 0.12,
        });
        const pit = new THREE.Mesh(pitGeo, pitMat);
        pit.position.set(0, -0.26, 0.14);
        avoGroup.add(pit);

        // Cute organic stem & floating emerald leaf at top
        const stemGeo = new THREE.CylinderGeometry(0.055, 0.08, 0.24, 12);
        const stemMat = new THREE.MeshStandardMaterial({ color: 0x4b351e, roughness: 0.8 });
        const stem = new THREE.Mesh(stemGeo, stemMat);
        stem.position.set(0, 1.32, -0.05);
        stem.rotation.z = -0.15;
        avoGroup.add(stem);

        const leafShape = new THREE.Shape();
        leafShape.moveTo(0, 0);
        leafShape.quadraticCurveTo(0.32, 0.24, 0.65, 0.06);
        leafShape.quadraticCurveTo(0.32, -0.18, 0, 0);
        const leafGeo = new THREE.ExtrudeGeometry(leafShape, { depth: 0.025, bevelEnabled: true, bevelSize: 0.01, bevelThickness: 0.01 });
        const leafMat = new THREE.MeshStandardMaterial({ color: 0x3b8c52, roughness: 0.42 });
        const leaf = new THREE.Mesh(leafGeo, leafMat);
        leaf.position.set(0.04, 1.34, -0.04);
        leaf.rotation.set(0.25, -0.2, 0.35);
        avoGroup.add(leaf);

        // Orbiting golden nutrient sparkles
        const orbGroup = new THREE.Group();
        const dotGeo = new THREE.SphereGeometry(0.055, 12, 12);
        const dotMat = new THREE.MeshStandardMaterial({
          color: 0xe6c373,
          emissive: 0x8a6a24,
          emissiveIntensity: 0.5,
          roughness: 0.2,
        });
        for (let i = 0; i < 6; i++) {
          const angle = (i / 6) * Math.PI * 2;
          const dot = new THREE.Mesh(dotGeo, dotMat);
          dot.position.set(Math.cos(angle) * 1.55, Math.sin(angle * 2) * 0.65, Math.sin(angle) * 1.15);
          orbGroup.add(dot);
        }
        scene.add(orbGroup);
        scene.add(avoGroup);

        let clock = 0;
        function animate() {
          requestAnimationFrame(animate);
          clock += 0.016;
          if (!state.dragging) {
            state.rotY += state.velY;
            state.velY = state.velY * 0.94 + 0.0085 * 0.06;
            state.rotX = state.rotX * 0.96 + Math.sin(clock * 0.7) * 0.14 * 0.04;
          }
          avoGroup.rotation.y = state.rotY;
          avoGroup.rotation.x = state.rotX;
          avoGroup.position.y = Math.sin(clock * 1.6) * 0.12;
          orbGroup.rotation.y = -clock * 0.45;
          renderer.render(scene, camera);
        }
        animate();

        window.addEventListener("resize", () => {
          const r = canvas.getBoundingClientRect();
          if (r.width > 40 && r.height > 40) {
            camera.aspect = r.width / r.height;
            camera.updateProjectionMatrix();
            renderer.setSize(r.width, r.height, false);
          }
        });

        return {
          boostSpin(amount) {
            state.velY += amount;
          },
        };
      } catch (e) {
        // Fall through to 2D Canvas 3D-projection fallback
      }
    }

    // Graceful pure Canvas 2D fallback (works 100% offline with zero external CDN!)
    const ctx = canvas.getContext("2d");
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const size = 280;
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.scale(dpr, dpr);

    let t = 0;
    function drawFallback() {
      requestAnimationFrame(drawFallback);
      t += 0.025;
      if (!state.dragging) {
        state.rotY += state.velY;
        state.velY = state.velY * 0.94 + 0.012 * 0.06;
      }
      ctx.clearRect(0, 0, size, size);
      const cx = size / 2;
      const cy = size / 2 + Math.sin(t) * 7;
      const cosR = Math.cos(state.rotY);
      const scaleX = Math.max(0.24, Math.abs(cosR));

      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(scaleX, 1);

      // Outer dark skin
      ctx.beginPath();
      ctx.ellipse(0, 12, 68, 86, 0, 0, Math.PI * 2);
      ctx.fillStyle = "#1d4a2d";
      ctx.fill();

      // Inner flesh (visible on front side)
      if (cosR > -0.15) {
        ctx.beginPath();
        ctx.ellipse(0, 12, 56, 73, 0, 0, Math.PI * 2);
        const grad = ctx.createRadialGradient(0, 18, 12, 0, 12, 74);
        grad.addColorStop(0, "#eef3a4");
        grad.addColorStop(1, "#a7cb54");
        ctx.fillStyle = grad;
        ctx.fill();

        // Glossy pit
        ctx.beginPath();
        ctx.ellipse(0, 26, 26, 30, 0, 0, Math.PI * 2);
        const pitGrad = ctx.createRadialGradient(-8, 18, 4, 0, 26, 30);
        pitGrad.addColorStop(0, "#9b5e34");
        pitGrad.addColorStop(1, "#522810");
        ctx.fillStyle = pitGrad;
        ctx.fill();
      }
      ctx.restore();
    }
    drawFallback();
    return {
      boostSpin(amount) {
        state.velY += amount;
      },
    };
  }

  window.NutriLife3D = { init3DVegetable };
})();
