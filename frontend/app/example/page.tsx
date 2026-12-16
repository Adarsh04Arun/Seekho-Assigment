import type { Metadata } from "next";
import { ExampleView } from "@/components/ExampleView";

export const metadata: Metadata = { title: "Example: same mistake, different help | Maths Tutor" };

export default function Page() {
  return (
    <main>
      <h1 className="title">Same mistake, different help</h1>
      <ExampleView />
    </main>
  );
}
