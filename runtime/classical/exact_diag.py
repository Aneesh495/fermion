import numpy as np
import scipy.linalg as la
from typing import List, Tuple
from numbers import Integral, Real
import math

# Single-qubit Pauli matrices
I_MAT = np.eye(2, dtype=complex)
X_MAT = np.array([[0, 1], [1, 0]], dtype=complex)
Y_MAT = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z_MAT = np.array([[1, 0], [0, -1]], dtype=complex)

PAULI_DICT = {
    "PauliI": I_MAT,
    "PauliX": X_MAT,
    "PauliY": Y_MAT,
    "PauliZ": Z_MAT,
}

class ExactDiagonalizationSolver:
    """
    Classical Full Configuration Interaction (FCI) Exact Diagonalization Solver.
    Constructs the dense matrix representation of arbitrary multi-qubit
    Hamiltonians and solves the eigensystem via Hermitian diagonalization.
    """

    def __init__(self, num_qubits: int):
        if isinstance(num_qubits, (bool, np.bool_)) or not isinstance(num_qubits, Integral) or num_qubits < 0:
            raise ValueError("num_qubits must be a nonnegative integer")
        self.num_qubits = int(num_qubits)
        self.dim = 1 << self.num_qubits

    def build_pauli_matrix(self, ops: List[str], qubits: List[int]) -> np.ndarray:
        """Kronecker product of Pauli operators over n qubits."""
        if len(ops) != len(qubits):
            raise ValueError("each Pauli operator must have one qubit index")
        full_ops = [I_MAT] * self.num_qubits
        seen = set()
        for op_name, q in zip(ops, qubits):
            if not isinstance(op_name, str) or op_name not in PAULI_DICT:
                raise ValueError(f"unknown Pauli operator: {op_name!r}")
            if isinstance(q, bool) or not isinstance(q, Integral) or not 0 <= q < self.num_qubits:
                raise ValueError(f"invalid Pauli qubit index: {q!r}")
            if q in seen:
                raise ValueError(f"duplicate Pauli qubit index: {q!r}")
            seen.add(q)
            full_ops[q] = PAULI_DICT[op_name]

        if self.num_qubits == 0:
            return np.eye(1, dtype=complex)
        # A one-qubit result must not expose the module's shared Pauli table.
        mat = full_ops[0].copy()
        for idx in range(1, self.num_qubits):
            mat = np.kron(mat, full_ops[idx])
        return mat

    def build_hamiltonian_matrix(self, terms: List[Tuple[float, List[str], List[int]]]) -> np.ndarray:
        """Assembles total Hamiltonian matrix from Pauli term tuples: (coeff, ops, qubits)."""
        h_mat = np.zeros((self.dim, self.dim), dtype=complex)
        for coeff, ops, qubits in terms:
            try:
                valid = isinstance(coeff, Real) and not isinstance(coeff, (bool, np.bool_)) and math.isfinite(coeff)
            except (OverflowError, TypeError):
                valid = False
            if not valid:
                raise ValueError("Hamiltonian coefficients must be finite real numbers")
            term_mat = self.build_pauli_matrix(ops, qubits)
            h_mat += coeff * term_mat
        if not np.isfinite(h_mat).all():
            raise ValueError("Hamiltonian matrix is not finite")
        return h_mat

    def _validated_matrix(self, h_mat: np.ndarray) -> np.ndarray:
        matrix = np.asarray(h_mat)
        if matrix.shape != (self.dim, self.dim) or matrix.dtype.kind not in "iufc":
            raise ValueError("Hamiltonian matrix must match the solver's Hilbert space")
        if not np.isfinite(matrix).all():
            raise ValueError("Hamiltonian matrix must be finite")
        # Hermitian solvers otherwise silently read only one triangle.
        if not np.allclose(matrix, matrix.conj().T, rtol=1e-12, atol=1e-12):
            raise ValueError("Hamiltonian matrix must be Hermitian")
        return matrix

    def solve_ground_state(self, h_mat: np.ndarray) -> Tuple[float, np.ndarray]:
        """Diagonalizes the Hamiltonian and returns the ground state energy and state vector."""
        eigenvalues, eigenvectors = la.eigh(self._validated_matrix(h_mat))
        return float(eigenvalues[0]), eigenvectors[:, 0]

    def solve_full_spectrum(self, h_mat: np.ndarray) -> np.ndarray:
        """Returns all sorted eigenvalues."""
        eigenvalues = la.eigvalsh(self._validated_matrix(h_mat))
        return np.sort(eigenvalues)
