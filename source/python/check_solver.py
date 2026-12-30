import numpy as np
from models import laplace_objective
from scipy.optimize import check_grad


def check_derivative():
    generator = np.random.default_rng(54)
    fixed = generator.normal(size=(30, 8, 3))
    fixed[:, :, 0] = 1
    fixed[:, :, 1] = np.array([1, 1, 0, 0, 1, 0, 0, 1])
    response = generator.binomial(1, 0.4, size=(30, 8, 1))
    for dimension, parameters in [
        (1, [0.3, -0.2, 0.4, 0.8]),
        (2, [0.3, -0.2, 0.4, 0.8, -0.3, 0.9]),
    ]:
        random = fixed[:, :, :dimension]
        error = check_grad(
            lambda values: laplace_objective(values, fixed, random, response)[0],
            lambda values: laplace_objective(values, fixed, random, response)[1],
            np.array(parameters),
        )
        if error > 0.0001:
            raise ArithmeticError(error)
        print(f"Random dimension {dimension}, gradient difference {error:.2e}")


if __name__ == "__main__":
    check_derivative()
