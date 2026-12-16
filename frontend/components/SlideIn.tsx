"use client";

import { useEffect } from "react";

/**
 * Brings in each [data-in] part of the page the first time it is scrolled to, like items on a slide.
 * Parts are hidden only once this runs, so the page is complete without JavaScript.
 */
export function SlideIn() {
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const seen = new IntersectionObserver((entries) => {
      for (const { isIntersecting, target } of entries) {
        if (!isIntersecting) continue;
        target.removeAttribute("data-wait");
        seen.unobserve(target);
      }
    }, { threshold: 0.15, rootMargin: "0px 0px -8% 0px" });
    const parts = document.querySelectorAll("[data-in]");
    for (const part of parts) {
      if (part.getBoundingClientRect().top < innerHeight) continue; // already on screen
      part.setAttribute("data-wait", "");
      seen.observe(part);
    }
    return () => { seen.disconnect(); parts.forEach((part) => part.removeAttribute("data-wait")); };
  }, []);
  return null;
}
