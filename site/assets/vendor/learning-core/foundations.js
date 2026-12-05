/** Small real-valued teaching models. No DOM or external dependencies. */
function finite(x) {
  if (!Number.isFinite(x)) throw new TypeError('Expected a finite number.');
  return x;
}
function vector(v) {
  if (!Array.isArray(v) || !v.length) throw new TypeError('Expected a nonempty vector.');
  for (const x of v) finite(x);
  return v;
}
export function project(u, v) {
  vector(u); vector(v);
  if (u.length !== v.length) throw new RangeError('Vector dimensions must match.');
  const norm2 = finite(v.reduce((s, x) => s + x * x, 0));
  if (norm2 === 0) throw new RangeError('Projection direction must be nonzero.');
  const coefficient = finite(finite(u.reduce((s, x, i) => s + x * v[i], 0)) / norm2);
  const projection = v.map(x => finite(coefficient * x));
  return {coefficient, projection, residual: u.map((x, i) => finite(x - projection[i]))};
}
export function bayes(prior, likelihood, falsePositive) {
  [prior, likelihood, falsePositive].forEach(x => {
    finite(x);
    if (x < 0 || x > 1) throw new RangeError('Probabilities must be in [0, 1].');
  });
  const joint = prior * likelihood;
  const evidence = joint + (1 - prior) * falsePositive;
  if (evidence === 0) throw new RangeError('Conditioning event has zero probability.');
  return {joint, evidence, posterior: joint / evidence};
}
/** Finite sequences indexed from zero, zero outside their listed support. */
export function convolve(x, h) {
  vector(x); vector(h);
  const y = Array(x.length + h.length - 1).fill(0);
  x.forEach((a, i) => h.forEach((b, j) => { y[i + j] = finite(y[i + j] + a * b); }));
  return y;
}
/** Trajectory for f(x) = x^2 / 2, whose gradient is x. */
export function quadraticDescent(initial, rate, steps) {
  finite(initial); finite(rate);
  if (rate < 0 || !Number.isInteger(steps) || steps < 0 || steps > 100) {
    throw new RangeError('Use a nonnegative rate and 0–100 integer steps.');
  }
  const values = [initial];
  for (let i = 0; i < steps; i++) values.push(finite((1 - rate) * values.at(-1)));
  return values;
}

/** Rectangular complex numbers use [real, imaginary] pairs. */
export function complexOperation(operation, left, right) {
  vector(left);
  vector(right);
  if (left.length !== 2 || right.length !== 2) {
    throw new RangeError('Complex numbers must have two components.');
  }
  const [a, b] = left;
  const [c, d] = right;
  switch (operation) {
    case 'add':
      return [finite(a + c), finite(b + d)];
    case 'subtract':
      return [finite(a - c), finite(b - d)];
    case 'multiply':
      return [finite(a * c - b * d), finite(a * d + b * c)];
    case 'divide': {
      const scale = Math.max(Math.abs(c), Math.abs(d));
      if (scale === 0) throw new RangeError('Division by zero is undefined.');
      const real = c / scale;
      const imaginary = d / scale;
      const normSquared = real ** 2 + imaginary ** 2;
      const x = a / scale;
      const y = b / scale;
      return [
        finite((x * real + y * imaginary) / normSquared),
        finite((y * real - x * imaginary) / normSquared),
      ];
    }
    default:
      throw new RangeError('Choose add, subtract, multiply, or divide.');
  }
}

/** Unit complex exponential for a real angle in radians. */
export function unitPhasor(angle) {
  finite(angle);
  return [Math.cos(angle), Math.sin(angle)];
}
