import "./globals.css";

export const metadata = {
  title: "FitCheck — AI Wardrobe Agent",
  description: "Your AI-powered personal fashion stylist. Manage your wardrobe, get outfit recommendations, discover trends, and find deals.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
