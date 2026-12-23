"""Independent dense Pauli matrix controls; does not require Q#."""
import unittest
import numpy as np
from runtime.classical.exact_diag import ExactDiagonalizationSolver


class TestExactPauliInput(unittest.TestCase):
    def test_rejects_unpaired_unknown_or_repeated_operators(self):
        solver = ExactDiagonalizationSolver(2)
        for ops, qubits in ((["PauliX"], []), ([], [0]), (["PauliTypo"], [0]),
                            (["PauliX"], [-1]), (["PauliX"], [2]),
                            (["PauliX"], [True]), (["PauliX", "PauliZ"], [0, 0])):
            with self.subTest(ops=ops, qubits=qubits), self.assertRaises(ValueError):
                solver.build_pauli_matrix(ops, qubits)

    def test_hamiltonian_rejects_unknown_term_instead_of_shifting_spectrum(self):
        solver = ExactDiagonalizationSolver(2)
        with self.assertRaises(ValueError):
            solver.build_hamiltonian_matrix([(1.0, ["PauliTypo"], [0])])

    def test_identity_and_site_order(self):
        solver = ExactDiagonalizationSolver(2)
        x = np.array([[0, 1], [1, 0]])
        z = np.diag([1, -1])
        np.testing.assert_array_equal(solver.build_pauli_matrix([], []), np.eye(4))
        np.testing.assert_array_equal(solver.build_pauli_matrix(["PauliX", "PauliZ"], [1, 0]), np.kron(z, x))
        ground, _ = solver.solve_ground_state(solver.build_hamiltonian_matrix([
            (1.0, ["PauliZ"], [0]), (0.5, ["PauliX"], [1])]))
        self.assertAlmostEqual(ground, -1.5)


if __name__ == "__main__":
    unittest.main()
