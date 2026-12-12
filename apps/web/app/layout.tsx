import type { Metadata } from "next";
import "./styles.css";
export const metadata: Metadata = {
  title: "Odometer | Machine billing",
  description: "Evidence-backed CNC service billing",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
