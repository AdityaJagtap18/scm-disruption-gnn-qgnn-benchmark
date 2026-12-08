/*
  Quantum visualization utilities: 3D Bloch sphere (Three.js) + SVG circuit renderer.
  Single-qubit gate -> Bloch vector rotation formulas (standard, physically meaningful):
    X  : (x,y,z) -> ( x,-y,-z)          180° about X
    Y  : (x,y,z) -> (-x, y,-z)          180° about Y
    Z  : (x,y,z) -> (-x,-y, z)          180° about Z
    H  : (x,y,z) -> ( z,-y, x)          180° about (X+Z)/sqrt(2)
    RX(t): x'=x;                 y'=y*cos t - z*sin t;  z'=y*sin t + z*cos t
    RY(t): x'=x*cos t + z*sin t; y'=y;                   z'=-x*sin t + z*cos t
    RZ(t): x'=x*cos t - y*sin t; y'=x*sin t + y*cos t;   z'=z
  These are rotations of the Bloch vector by the gate's physical rotation axis/angle,
  consistent with how single-qubit unitaries act on the Bloch sphere.
*/

const QSCQuantum = (() => {
  const GATE_INFO = {
    H: { title: 'Hadamard (H)', axis: '(X+Z)/√2, 180°', matrix: '1/√2 [[1, 1], [1, -1]]',
      desc: 'Creates an equal superposition. Maps |0⟩ to |+⟩ = (|0⟩+|1⟩)/√2. Used here to initialize qubits before angle encoding.' },
    X: { title: 'Pauli-X', axis: 'X-axis, 180°', matrix: '[[0, 1], [1, 0]]',
      desc: 'Bit-flip gate, the quantum analogue of a classical NOT. Rotates the Bloch vector 180° about the X axis.' },
    Y: { title: 'Pauli-Y', axis: 'Y-axis, 180°', matrix: '[[0, -i], [i, 0]]',
      desc: 'Combined bit- and phase-flip. Rotates the Bloch vector 180° about the Y axis.' },
    Z: { title: 'Pauli-Z', axis: 'Z-axis, 180°', matrix: '[[1, 0], [0, -1]]',
      desc: 'Phase-flip gate. Leaves |0⟩ unchanged and maps |1⟩ to -|1⟩. Rotates the Bloch vector 180° about the Z axis.' },
    RX: { title: 'RX(θ)', axis: 'X-axis, θ', matrix: 'exp(-iθX/2)',
      desc: 'Parameterized rotation about the X axis by angle θ. A trainable gate in variational circuits.' },
    RY: { title: 'RY(θ)', axis: 'Y-axis, θ', matrix: 'exp(-iθY/2)',
      desc: 'Parameterized rotation about the Y axis by angle θ. Commonly used for angle-encoding classical features into qubit amplitudes.' },
    RZ: { title: 'RZ(θ)', axis: 'Z-axis, θ', matrix: 'exp(-iθZ/2)',
      desc: 'Parameterized rotation about the Z axis by angle θ. Adjusts relative phase; trainable in variational layers.' },
    CNOT: { title: 'CNOT', axis: 'two-qubit', matrix: 'control–target flip',
      desc: 'Entangling gate: flips the target qubit if the control qubit is |1⟩. Creates correlations the classical GNN embedding alone cannot express as a product state.' },
    CZ: { title: 'CZ', axis: 'two-qubit', matrix: 'control–target phase',
      desc: 'Entangling gate: applies a -1 phase only when both control and target are |1⟩.' },
    SWAP: { title: 'SWAP', axis: 'two-qubit', matrix: 'exchange qubits',
      desc: 'Exchanges the quantum states of two qubits. Used to route qubits on hardware with limited connectivity.' },
    MEASURE: { title: 'Measurement', axis: '—', matrix: 'projective, Z basis',
      desc: 'Collapses the qubit state and returns a classical bit with probability given by the Born rule |amplitude|².' },
  };

  function gateInfo(name) { return GATE_INFO[name] || null; }

  function normalize(v) {
    const n = Math.hypot(v[0], v[1], v[2]) || 1;
    return [v[0] / n, v[1] / n, v[2] / n];
  }

  function applyGateToVector(vec, gate, theta) {
    const [x, y, z] = vec;
    const t = theta !== undefined ? theta : Math.PI / 2;
    const c = Math.cos(t), s = Math.sin(t);
    switch (gate) {
      case 'X': return normalize([x, -y, -z]);
      case 'Y': return normalize([-x, y, -z]);
      case 'Z': return normalize([-x, -y, z]);
      case 'H': return normalize([z, -y, x]);
      case 'RX': return normalize([x, y * c - z * s, y * s + z * c]);
      case 'RY': return normalize([x * c + z * s, y, -x * s + z * c]);
      case 'RZ': return normalize([x * c - y * s, x * s + y * c, z]);
      default: return vec;
    }
  }

  function blochToState(vec) {
    const [x, y, z] = vec;
    const thetaPolar = Math.acos(Math.max(-1, Math.min(1, z)));
    const phi = Math.atan2(y, x);
    const alpha = Math.cos(thetaPolar / 2);
    const beta = Math.sin(thetaPolar / 2);
    return { alpha, beta, phi, thetaPolar };
  }

  /* ---------------- 3D Bloch sphere (Three.js, manual orbit drag) ---------------- */
  function createBlochSphere(container, opts = {}) {
    if (!window.THREE) {
      container.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-tertiary);font-size:13px;">3D renderer unavailable (Three.js failed to load)</div>';
      return { applyGate() {}, reset() {}, getState: () => ({}) };
    }
    const THREE = window.THREE;
    const width = container.clientWidth || 320;
    const height = container.clientHeight || 320;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 100);
    camera.position.set(0, 0, 5.6);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const world = new THREE.Group();
    scene.add(world);

    // Sphere surface (translucent)
    const sphereGeo = new THREE.SphereGeometry(1.5, 32, 24);
    const sphereMat = new THREE.MeshBasicMaterial({ color: 0xb4d0ec, transparent: true, opacity: 0.08 });
    world.add(new THREE.Mesh(sphereGeo, sphereMat));

    // Wireframe
    const wire = new THREE.LineSegments(
      new THREE.WireframeGeometry(new THREE.SphereGeometry(1.5, 16, 12)),
      new THREE.LineBasicMaterial({ color: 0xcfc9c0, transparent: true, opacity: 0.55 })
    );
    world.add(wire);

    // Equator + meridian great circles
    function greatCircle(axis, color) {
      const pts = [];
      for (let i = 0; i <= 64; i++) {
        const a = (i / 64) * Math.PI * 2;
        let p;
        if (axis === 'xy') p = new THREE.Vector3(Math.cos(a), Math.sin(a), 0);
        else if (axis === 'xz') p = new THREE.Vector3(Math.cos(a), 0, Math.sin(a));
        else p = new THREE.Vector3(0, Math.cos(a), Math.sin(a));
        pts.push(p.multiplyScalar(1.5));
      }
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      const mat = new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.35 });
      return new THREE.Line(geo, mat);
    }
    world.add(greatCircle('xy', 0x2f71b0));
    world.add(greatCircle('xz', 0x2d8a5b));

    // Axes with cones
    function axisLine(dir, color, label) {
      const g = new THREE.Group();
      const points = [dir.clone().multiplyScalar(-1.75), dir.clone().multiplyScalar(1.75)];
      const geo = new THREE.BufferGeometry().setFromPoints(points);
      const line = new THREE.Line(geo, new THREE.LineBasicMaterial({ color }));
      g.add(line);
      const cone = new THREE.Mesh(
        new THREE.ConeGeometry(0.05, 0.16, 12),
        new THREE.MeshBasicMaterial({ color })
      );
      cone.position.copy(dir.clone().multiplyScalar(1.75));
      cone.lookAt(dir.clone().multiplyScalar(3.5));
      cone.rotateX(Math.PI / 2);
      g.add(cone);
      if (label) g.add(makeLabel(label, dir.clone().multiplyScalar(2.05), color));
      return g;
    }
    world.add(axisLine(new THREE.Vector3(1, 0, 0), 0xc84f3d, 'X'));
    world.add(axisLine(new THREE.Vector3(0, 1, 0), 0x2d8a5b, 'Y'));
    world.add(axisLine(new THREE.Vector3(0, 0, 1), 0x2f71b0, 'Z'));

    function makeLabel(text, pos, hexColor) {
      const canvas = document.createElement('canvas');
      canvas.width = 128; canvas.height = 64;
      const ctx = canvas.getContext('2d');
      ctx.font = '600 40px Inter, sans-serif';
      ctx.fillStyle = '#' + (hexColor || 0x5e564a).toString(16).padStart(6, '0');
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(text, 64, 34);
      const tex = new THREE.CanvasTexture(canvas);
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true }));
      sprite.scale.set(0.42, 0.21, 1);
      sprite.position.copy(pos);
      return sprite;
    }

    world.add(makeLabel('|0⟩', new THREE.Vector3(0, 0, 1.95), 0x332c26));
    world.add(makeLabel('|1⟩', new THREE.Vector3(0, 0, -1.95), 0x332c26));

    // State vector arrow
    let currentVec = [0, 0, 1];
    const arrowDir = new THREE.Vector3(...currentVec);
    const arrow = new THREE.ArrowHelper(arrowDir, new THREE.Vector3(0, 0, 0), 1.5, 0x5a4fc4, 0.22, 0.11);
    arrow.line.material.linewidth = 2;
    world.add(arrow);
    const tip = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 16), new THREE.MeshBasicMaterial({ color: 0x5a4fc4 }));
    tip.position.copy(arrowDir.clone().multiplyScalar(1.5));
    world.add(tip);

    world.rotation.x = -0.35;
    world.rotation.y = 0.5;

    // Manual drag-to-orbit
    let dragging = false, lastX = 0, lastY = 0;
    renderer.domElement.style.cursor = 'grab';
    renderer.domElement.addEventListener('pointerdown', (e) => {
      dragging = true; lastX = e.clientX; lastY = e.clientY;
      renderer.domElement.style.cursor = 'grabbing';
    });
    window.addEventListener('pointerup', () => { dragging = false; renderer.domElement.style.cursor = 'grab'; });
    window.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      const dx = e.clientX - lastX, dy = e.clientY - lastY;
      lastX = e.clientX; lastY = e.clientY;
      world.rotation.y += dx * 0.008;
      world.rotation.x = Math.max(-1.4, Math.min(1.4, world.rotation.x + dy * 0.008));
    });

    function render() { renderer.render(scene, camera); }
    (function loop() { requestAnimationFrame(loop); render(); })();

    function setArrow(vec) {
      const dir = new THREE.Vector3(...vec).normalize();
      arrow.setDirection(dir);
      tip.position.copy(dir.clone().multiplyScalar(1.5));
    }
    setArrow(currentVec);

    function animateTo(targetVec, duration = 420) {
      const start = currentVec.slice();
      const startV = new THREE.Vector3(...start).normalize();
      const endV = new THREE.Vector3(...targetVec).normalize();
      const angle = startV.angleTo(endV);
      const t0 = performance.now();
      function step(now) {
        const p = Math.min(1, (now - t0) / duration);
        const eased = 1 - Math.pow(1 - p, 3);
        if (angle < 1e-4) {
          setArrow(targetVec);
        } else {
          const interp = new THREE.Vector3().copy(startV).lerp(endV, eased).normalize();
          setArrow([interp.x, interp.y, interp.z]);
        }
        if (p < 1) requestAnimationFrame(step);
        else { currentVec = targetVec; opts.onStateChange && opts.onStateChange(blochToState(currentVec)); }
      }
      requestAnimationFrame(step);
    }

    opts.onStateChange && opts.onStateChange(blochToState(currentVec));

    return {
      applyGate(gateName, theta) {
        const next = applyGateToVector(currentVec, gateName, theta);
        animateTo(next);
      },
      reset() { animateTo([0, 0, 1]); },
      getState() { return blochToState(currentVec); },
      resize() {
        const w = container.clientWidth, h = container.clientHeight;
        renderer.setSize(w, h);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
      },
    };
  }

  /* ---------------- SVG circuit renderer ---------------- */
  function buildCircuitConfig({ qubits, variationalBlocks, entanglement, encoding }) {
    const layers = [];
    layers.push({ kind: 'encoding', title: 'Data Encoding', gate: encoding || 'RY', sub: 'θ' });
    for (let b = 0; b < variationalBlocks; b++) {
      layers.push({ kind: 'entangle', title: `Entanglement (L${layers.length + 1})`, topology: entanglement || 'ring' });
      layers.push({ kind: 'rotation', title: `Rotation (L${layers.length + 1})`, gate: b % 2 === 0 ? 'RZ' : 'RY', sub: b % 2 === 0 ? 'φ' : 'λ' });
    }
    layers.push({ kind: 'measure', title: 'Measure' });
    return { qubits, layers };
  }

  function entanglePairs(qubits, topology) {
    const pairs = [];
    if (topology === 'linear') {
      for (let i = 0; i < qubits - 1; i++) pairs.push([i, i + 1]);
    } else if (topology === 'all') {
      for (let i = 0; i < qubits; i++) for (let j = i + 1; j < qubits; j++) pairs.push([i, j]);
    } else { // ring (default)
      for (let i = 0; i < qubits; i++) pairs.push([i, (i + 1) % qubits]);
    }
    return pairs;
  }

  function renderCircuit(svg, config, onGateClick) {
    const { qubits, layers } = config;
    const rowH = 46, colW = 92, leftPad = 56, topPad = 28, wireStartX = leftPad + 10;
    const colXs = layers.map((_, i) => wireStartX + 46 + i * colW);
    const totalW = colXs[colXs.length - 1] + 70;
    const totalH = topPad + qubits * rowH + 10;
    svg.setAttribute('viewBox', `0 0 ${totalW} ${totalH}`);
    svg.innerHTML = '';

    const ns = 'http://www.w3.org/2000/svg';
    const el = (tag, attrs) => {
      const n = document.createElementNS(ns, tag);
      Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v));
      return n;
    };

    // Column headers
    layers.forEach((layer, i) => {
      const t = el('text', { x: colXs[i], y: 16, 'text-anchor': 'middle', class: 'circuit-col-label' });
      t.textContent = layer.title;
      svg.appendChild(t);
    });

    // Qubit wires + labels
    for (let q = 0; q < qubits; q++) {
      const y = topPad + q * rowH + rowH / 2;
      const label = el('text', { x: leftPad - 14, y: y + 4, 'text-anchor': 'end', class: 'circuit-qubit-label' });
      label.textContent = `q${q}  |0⟩`;
      svg.appendChild(label);
      const wire = el('line', { x1: wireStartX, y1: y, x2: colXs[colXs.length - 1] + 40, y2: y, class: 'circuit-wire' });
      svg.appendChild(wire);
    }

    // Layers
    layers.forEach((layer, li) => {
      const x = colXs[li];
      if (layer.kind === 'encoding' || layer.kind === 'rotation') {
        for (let q = 0; q < qubits; q++) {
          const y = topPad + q * rowH + rowH / 2;
          const g = drawGateBox(el, x, y, layer.gate, `${layer.sub}${q}`, 'rotation');
          g.style.cursor = 'pointer';
          g.addEventListener('click', () => onGateClick && onGateClick({ gate: layer.gate, qubit: q, layer: layer.title }));
          svg.appendChild(g);
        }
      } else if (layer.kind === 'entangle') {
        const pairs = entanglePairs(qubits, layer.topology);
        pairs.forEach(([a, b]) => {
          const ya = topPad + a * rowH + rowH / 2;
          const yb = topPad + b * rowH + rowH / 2;
          const connector = el('line', { x1: x, y1: Math.min(ya, yb), x2: x, y2: Math.max(ya, yb), class: 'circuit-connector' });
          svg.appendChild(connector);
          const ctrl = el('circle', { cx: x, cy: ya, r: 6, class: 'circuit-ctrl' });
          const targetRing = el('circle', { cx: x, cy: yb, r: 10, class: 'circuit-target-ring' });
          const targetCross1 = el('line', { x1: x - 7, y1: yb, x2: x + 7, y2: yb, class: 'circuit-target-cross' });
          const targetCross2 = el('line', { x1: x, y1: yb - 7, x2: x, y2: yb + 7, class: 'circuit-target-cross' });
          [ctrl, targetRing, targetCross1, targetCross2, connector].forEach((n) => {
            n.style.cursor = 'pointer';
            n.addEventListener('click', () => onGateClick && onGateClick({ gate: 'CNOT', qubit: `${a}→${b}`, layer: layer.title }));
          });
          svg.appendChild(ctrl); svg.appendChild(targetRing); svg.appendChild(targetCross1); svg.appendChild(targetCross2);
        });
      } else if (layer.kind === 'measure') {
        for (let q = 0; q < qubits; q++) {
          const y = topPad + q * rowH + rowH / 2;
          const g = drawMeasureBox(el, x, y);
          g.style.cursor = 'pointer';
          g.addEventListener('click', () => onGateClick && onGateClick({ gate: 'MEASURE', qubit: q, layer: 'Measurement' }));
          svg.appendChild(g);
        }
      }
    });

    return { width: totalW, height: totalH };
  }

  function drawGateBox(el, x, y, gateName, sub, kind) {
    const g = el('g', { class: `gate-box gate-${kind}` });
    const rect = el('rect', { x: x - 20, y: y - 16, width: 40, height: 32, rx: 6 });
    const label = el('text', { x, y: y - 1, 'text-anchor': 'middle', class: 'gate-name' });
    label.textContent = gateName;
    const subLabel = el('text', { x, y: y + 11, 'text-anchor': 'middle', class: 'gate-sub' });
    subLabel.textContent = `(${sub})`;
    g.appendChild(rect); g.appendChild(label); g.appendChild(subLabel);
    return g;
  }

  function drawMeasureBox(el, x, y) {
    const g = el('g', { class: 'gate-box gate-measure' });
    const rect = el('rect', { x: x - 20, y: y - 16, width: 40, height: 32, rx: 6 });
    const arc = el('path', { d: `M ${x - 10} ${y + 6} A 10 10 0 0 1 ${x + 10} ${y + 6}`, class: 'measure-arc' });
    const needle = el('line', { x1: x, y1: y + 7, x2: x + 7, y2: y - 5, class: 'measure-needle' });
    g.appendChild(rect); g.appendChild(arc); g.appendChild(needle);
    return g;
  }

  return { gateInfo, applyGateToVector, blochToState, createBlochSphere, buildCircuitConfig, entanglePairs, renderCircuit };
})();
