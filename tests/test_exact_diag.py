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

    def test_single_qubit_results_do_not_mutate_shared_paulis(self):
        solver = ExactDiagonalizationSolver(1)
        for ops, qubits, expected in (
            ([], [], np.eye(2)),
            (["PauliX"], [0], np.array([[0, 1], [1, 0]])),
            (["PauliZ"], [0], np.diag([1, -1])),
        ):
            result = solver.build_pauli_matrix(ops, qubits)
            saved = result.copy()
            try:
                result[0, 0] = 99
                np.testing.assert_array_equal(solver.build_pauli_matrix(ops, qubits), expected)
            finally:
                result[:] = saved
        np.testing.assert_array_equal(solver.solve_full_spectrum(
            solver.build_hamiltonian_matrix([(1., ["PauliZ"], [0])])), [-1, 1])

    def test_identity_and_site_order(self):
        solver = ExactDiagonalizationSolver(2)
        x = np.array([[0, 1], [1, 0]])
        z = np.diag([1, -1])
        np.testing.assert_array_equal(solver.build_pauli_matrix([], []), np.eye(4))
        np.testing.assert_array_equal(solver.build_pauli_matrix(["PauliX", "PauliZ"], [1, 0]), np.kron(z, x))
        ground, _ = solver.solve_ground_state(solver.build_hamiltonian_matrix([
            (1.0, ["PauliZ"], [0]), (0.5, ["PauliX"], [1])]))
        self.assertAlmostEqual(ground, -1.5)


    def test_rejects_nonhermitian_nonfinite_or_wrong_shape_before_diagonalization(self):
        solver = ExactDiagonalizationSolver(2)
        bad = [np.eye(2), np.ones((4, 3)), np.diag([1., 2., np.nan, 4.])]
        asymmetric = np.eye(4, dtype=complex)
        asymmetric[0, 1] = 5j
        bad.append(asymmetric)
        for matrix in bad:
            for operation in (solver.solve_ground_state, solver.solve_full_spectrum):
                with self.subTest(shape=matrix.shape, operation=operation), self.assertRaises(ValueError):
                    operation(matrix)
        complex_h = np.kron(np.array([[0, -1j], [1j, 0]]), np.eye(2))
        np.testing.assert_allclose(solver.solve_full_spectrum(complex_h), [-1, -1, 1, 1])

    def test_hermiticity_is_independent_of_hamiltonian_scale(self):
        solver = ExactDiagonalizationSolver(1)
        for scale in (1., 1e-15, 1e-150):
            bad = scale * np.array([[0., 1.], [0., 0.]])
            for operation in (solver.solve_ground_state, solver.solve_full_spectrum):
                with self.subTest(scale=scale, operation=operation), self.assertRaises(ValueError):
                    operation(bad)
            good = scale * np.array([[0., 1.], [1., 0.]])
            np.testing.assert_allclose(solver.solve_full_spectrum(good) / scale, [-1, 1])

    def test_rejects_nonfinite_or_complex_hamiltonian_coefficients(self):
        solver = ExactDiagonalizationSolver(1)
        for coefficient in (float("nan"), float("inf"), 1j, True):
            with self.subTest(coefficient=coefficient), self.assertRaises(ValueError):
                solver.build_hamiltonian_matrix([(coefficient, ["PauliZ"], [0])])

    def test_zero_qubit_scalar_identity_and_invalid_dimensions(self):
        solver = ExactDiagonalizationSolver(0)
        np.testing.assert_array_equal(solver.build_pauli_matrix([], []), np.eye(1))
        h = solver.build_hamiltonian_matrix([(2.5, [], []), (-1., [], [])])
        np.testing.assert_array_equal(h, [[1.5]])
        energy, state = solver.solve_ground_state(h)
        self.assertEqual(energy, 1.5)
        self.assertEqual(abs(state[0]), 1.)
        for n in (-1, True, 2.5, "2", np.bool_(True)):
            with self.subTest(n=n), self.assertRaises(ValueError):
                ExactDiagonalizationSolver(n)
        self.assertEqual(ExactDiagonalizationSolver(np.int64(2)).dim, 4)


if __name__ == "__main__":
    unittest.main()
