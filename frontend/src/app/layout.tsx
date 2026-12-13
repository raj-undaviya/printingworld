import "@fontsource-variable/inter/index.css";
import "./globals.css";
import { ThemeProvider } from "next-themes";
import { Toaster } from "sonner";
export const metadata = {
  applicationName: "PrintingWorld",
  title: "PrintingWorld",
  description: "PrintingWorld — Engineering Beyond Dimensions",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en-IN" suppressHydrationWarning>
      <body>
        <ThemeProvider
          attribute="class"
          defaultTheme="light"
          storageKey="printingworld-theme"
          enableSystem
          disableTransitionOnChange
        >
          {children}
          <Toaster
            toastOptions={{
              style: {
                background: "var(--card)",
                color: "var(--foreground)",
                borderColor: "var(--border)",
              },
            }}
          />
        </ThemeProvider>
      </body>
    </html>
  );
}
