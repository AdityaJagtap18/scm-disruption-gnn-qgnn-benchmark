/**
 * Standard, textbook single/two-qubit gate reference (title, rotation
 * axis/angle, matrix, description) -- not simulated or experimental
 * data, just accurate gate documentation, ported from the prototype's
 * own `quantum-visualization.js` GATE_INFO table (same content, same
 * source of truth) plus `Rot` (PennyLane's composite Z-Y-Z rotation),
 * which the prototype's table didn't cover but this app's real circuits
 * actually use.
 */
export interface GateInfo {
  title: string;
  axis: string;
  matrix: string;
  desc: string;
}

export const GATE_INFO: Record<string, GateInfo> = {
  H: {
    title: 'Hadamard (H)',
    axis: '(X+Z)/√2, 180°',
    matrix: '1/√2 [[1, 1], [1, -1]]',
    desc: 'Creates an equal superposition. Maps |0⟩ to |+⟩ = (|0⟩+|1⟩)/√2.',
  },
  X: { title: 'Pauli-X', axis: 'X-axis, 180°', matrix: '[[0, 1], [1, 0]]', desc: 'Bit-flip gate, the quantum analogue of a classical NOT.' },
  Y: { title: 'Pauli-Y', axis: 'Y-axis, 180°', matrix: '[[0, -i], [i, 0]]', desc: 'Combined bit- and phase-flip.' },
  Z: { title: 'Pauli-Z', axis: 'Z-axis, 180°', matrix: '[[1, 0], [0, -1]]', desc: 'Phase-flip gate. Leaves |0⟩ unchanged and maps |1⟩ to -|1⟩.' },
  RX: { title: 'RX(θ)', axis: 'X-axis, θ', matrix: 'exp(-iθX/2)', desc: 'Parameterized rotation about the X axis.' },
  RY: {
    title: 'RY(θ)',
    axis: 'Y-axis, θ',
    matrix: 'exp(-iθY/2)',
    desc: 'Parameterized rotation about the Y axis. This project\'s angle/basis encoding and strongly-entangling ansatz both use it.',
  },
  RZ: { title: 'RZ(θ)', axis: 'Z-axis, θ', matrix: 'exp(-iθZ/2)', desc: 'Parameterized rotation about the Z axis. Adjusts relative phase.' },
  Rot: {
    title: 'Rot(φ, θ, ω)',
    axis: 'Z-Y-Z, 3 angles',
    matrix: 'RZ(ω)·RY(θ)·RZ(φ)',
    desc: 'PennyLane\'s general single-qubit rotation (3 trainable angles). StronglyEntanglingLayers\' per-qubit rotation gate in this app\'s real circuits.',
  },
  CNOT: {
    title: 'CNOT',
    axis: 'two-qubit',
    matrix: 'control–target flip',
    desc: 'Entangling gate: flips the target qubit if the control qubit is |1⟩.',
  },
  CZ: { title: 'CZ', axis: 'two-qubit', matrix: 'control–target phase', desc: 'Entangling gate: applies a -1 phase only when both control and target are |1⟩.' },
  SWAP: { title: 'SWAP', axis: 'two-qubit', matrix: 'exchange qubits', desc: 'Exchanges the quantum states of two qubits.' },
  AngleEmbedding: {
    title: 'AngleEmbedding',
    axis: 'per-qubit RY',
    matrix: '⊗ exp(-iθᵢY/2)',
    desc: 'State preparation: encodes one classical feature per qubit as an RY rotation angle. This workspace\'s angle encoding.',
  },
  AmplitudeEmbedding: {
    title: 'AmplitudeEmbedding',
    axis: 'state prep',
    matrix: 'ψ = Σ xᵢ|i⟩',
    desc: 'State preparation: encodes an L2-normalized feature vector directly as quantum amplitudes. Opaque to this simulator\'s decomposition (see Circuit Designer\'s own note).',
  },
  MEASURE: {
    title: 'Measurement',
    axis: '—',
    matrix: 'expval(PauliZ)',
    desc: 'This circuit measures the PauliZ expectation value per qubit (not a projective single-shot measurement — no shots are run anywhere in this platform).',
  },
};

export function gateInfo(name: string): GateInfo | null {
  return GATE_INFO[name] ?? null;
}
