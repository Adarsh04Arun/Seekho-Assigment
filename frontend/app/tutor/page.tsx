import type { Metadata } from "next";
import { TutorView } from "@/components/TutorView";

export const metadata: Metadata = { title: "Check your working | Maths Tutor" };

export default function Page() {
  return <main><TutorView /></main>;
}
