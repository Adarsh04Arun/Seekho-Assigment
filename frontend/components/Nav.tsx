"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [["/tutor", "Tutor"], ["/example", "Example"], ["/design", "Design"], ["/docs", "Docs"]] as const;

export function Nav() {
  const path = usePathname();
  return (
    <header className={path === "/" ? "bar-top float" : "bar-top"}>
      <div>
        <Link href="/" className="brand">Maths <mark>Tutor</mark></Link>
        <nav aria-label="Main">
          {LINKS.map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{label}</Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
