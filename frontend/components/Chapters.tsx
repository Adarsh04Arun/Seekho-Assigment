"use client";

import { useState } from "react";

const CHAPTERS = [
  ["Real Numbers", "Find the HCF of 12 and 18.", "2² × 3² = 36", "2 × 3 = 6", "For the HCF, take the smallest power of each shared prime."],
  ["Polynomials", "Find the sum of the zeroes of x² − 5x + 6.", "−5", "5", "The sum is −b/a, so the sign changes."],
  ["Pair of Linear Equations", "Put y = 10 − x into 2x − y = 5.", "2x − 10 − x = 5", "2x − 10 + x = 5", "The minus sign applies to everything that replaces y."],
  ["Quadratic Equations", "Solve x² = 9.", "x = 3", "x = 3 or x = −3", "A negative number also has a positive square."],
  ["Arithmetic Progressions", "Find d for 9, 6, 3, …", "d = 3", "d = −3", "Take each term away from the next one, in that order."],
  ["Triangles", "DE is parallel to BC, AD = 2 and DB = 3. Find DE/BC.", "2/3", "2/5", "BC belongs to the whole triangle, so compare AD with all of AB."],
  ["Coordinate Geometry", "Find the distance from (1, 2) to (4, 6).", "√(3 + 4)", "√(3² + 4²) = 5", "Square the differences before adding them."],
  ["Introduction to Trigonometry", "Find sin 60°.", "2 × sin 30° = 1", "√3/2", "Doubling an angle doesn't double its sine."],
  ["Applications of Trigonometry", "A 10 m ladder makes 60° with the ground. How high does it reach?", "10 cos 60°", "10 sin 60°", "The height is opposite the angle, so use sine."],
  ["Circles", "The radius is 3 and P is 5 from the centre. Find the tangent from P.", "√(5² + 3²)", "√(5² − 3²) = 4", "The right angle is where the tangent touches, so 5 is the longest side."],
  ["Areas Related to Circles", "Find the arc length of a 90° sector.", "¼ × πr²", "¼ × 2πr", "An arc is part of the circumference, not of the area."],
  ["Surface Areas and Volumes", "A cone sits on a hemisphere of the same radius. Find the surface area.", "πrl + πr² + 3πr²", "πrl + 2πr²", "The joined faces are hidden inside, so leave them out."],
  ["Statistics", "Which value stands for the class 10–20 when finding the mean?", "10", "15", "Use the middle of the class, not its lower end."],
  ["Probability", "A die is rolled. Find P(prime).", "1, 2, 3, 5 gives 4/6", "2, 3, 5 gives 3/6", "1 is not a prime number."],
] as const;

export function Chapters() {
  const [at, setAt] = useState(3);
  const [name, question, wrong, right, why] = CHAPTERS[at];
  return (
    <div className="chapters">
      <div className="chapter-list" data-in="left">
        {CHAPTERS.map(([n], i) => <button key={n} aria-pressed={i === at} onClick={() => setAt(i)}>{n}</button>)}
      </div>
      <div data-in="right">
      <div className="slip" aria-live="polite" key={name}>
        <h3>{name}</h3>
        <p>{question}</p>
        <p className="m"><span className="sr">Wrong: </span><s>{wrong}</s></p>
        <p className="m"><span className="sr">Right: </span><mark>{right}</mark></p>
        <p>{why}</p>
      </div>
      </div>
    </div>
  );
}
